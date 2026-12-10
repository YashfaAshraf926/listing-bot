"""Competitor research for a keyword via the Etsy API (read-only).

    python -m bot.research --keyword "gantt chart excel" --also "gantt chart template"

Takes the top digital results, adds shop facts (age, sales), picks the 3 best
(sales and favorites per day of listing age, young shops count extra) and saves
their photos to references/<keyword>/ for analysis only (never published).
Writes references/<keyword>/competitors.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import requests
from dotenv import load_dotenv

from bot.config import PROJECT_ROOT
from bot.etsy import EtsyClient, EtsyError

log = logging.getLogger(__name__)
REFERENCES = PROJECT_ROOT / "references"


@dataclass
class Competitor:
    listing_id: int
    title: str
    url: str
    price: float
    currency: str
    views: int
    favorites: int
    listing_age_days: int
    shop_name: str
    shop_age_days: int
    shop_sales: int
    photos: list[str]
    score: float = 0.0


def _age_days(timestamp: int | None, today: dt.date) -> int:
    if not timestamp:
        return 0
    return max(1, (today - dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).date()).days)


def _price(listing: dict) -> tuple[float, str]:
    price = listing.get("price") or {}
    return round(price.get("amount", 0) / max(1, price.get("divisor", 1)), 2), price.get("currency_code", "")


def score(c: Competitor) -> float:
    """Momentum: favorites and views per day of listing age, plus shop sales per day of shop age."""
    days = max(1, c.listing_age_days)
    young = 1.5 if c.listing_age_days < 180 or c.shop_age_days < 365 else 1.0
    return round(young * (10 * c.favorites / days + c.views / days / 10 + 5 * c.shop_sales / max(1, c.shop_age_days)), 3)


def research(keywords: list[str], client: EtsyClient, *, top: int = 10, today: dt.date | None = None) -> list[Competitor]:
    today = today or dt.date.today()
    seen, digital = set(), []
    for keyword in keywords:
        for listing in client.search(keyword, limit=50):
            if listing["listing_id"] in seen or listing.get("listing_type") != "download":
                continue
            seen.add(listing["listing_id"])
            digital.append(listing)
    return [competitor(listing, client, today) for listing in digital[:top]]


def competitor(listing: dict, client: EtsyClient, today: dt.date | None = None) -> Competitor:
    """One listing with its shop facts and photo URLs (first photo = the thumbnail buyers see)."""
    today = today or dt.date.today()
    shop = client.shop(listing["shop_id"])
    price, currency = _price(listing)
    images = sorted(client.images(listing["listing_id"]), key=lambda img: img.get("rank") or 0)
    photos = [img.get("url_fullxfull") or img.get("url_570xN") for img in images]
    c = Competitor(
        listing["listing_id"], listing.get("title", ""), listing.get("url", ""), price, currency,
        listing.get("views", 0), listing.get("num_favorers", 0),
        _age_days(listing.get("original_creation_timestamp") or listing.get("creation_timestamp"), today),
        shop.get("shop_name", ""), _age_days(shop.get("create_date"), today),
        shop.get("transaction_sold_count", 0), [p for p in photos if p])
    c.score = score(c)
    return c


def shop_top(shop_name: str, client: EtsyClient, *, top: int = 4, max_listings: int = 500,
             today: dt.date | None = None) -> list[Competitor]:
    """A shop's active listings with the most favorites (brand-style study), with all their photo URLs."""
    shop = client.shop_by_name(shop_name)
    listings: list[dict] = []
    while len(listings) < max_listings:
        page = client.shop_listings(shop["shop_id"], limit=100, offset=len(listings))
        listings += page
        if len(page) < 100:
            break
    best = sorted(listings, key=lambda x: (x.get("num_favorers", 0), x.get("views", 0)), reverse=True)[:top]
    return [competitor(listing, client, today) for listing in best]


def download_photos(competitor: Competitor, folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, url in enumerate(competitor.photos, start=1):
        path = folder / f"{i:02d}.jpg"
        if path.exists() and path.stat().st_size:          # cached from an earlier run
            paths.append(path)
            continue
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
        except requests.RequestException as exc:           # one slow photo must not stop the research
            log.warning("Skipped photo %d of listing %s: %s", i, competitor.listing_id, exc)
            continue
        path.write_bytes(response.content)
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Etsy competitor research (read-only).")
    parser.add_argument("--keyword", required=True)
    parser.add_argument("--also", action="append", default=[])
    parser.add_argument("--pick", type=int, default=3)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    load_dotenv(PROJECT_ROOT / ".env")
    try:
        competitors = research([args.keyword, *args.also], EtsyClient())
    except EtsyError as exc:
        print(f"Stopped: {exc}")
        return 2
    folder = REFERENCES / args.keyword
    folder.mkdir(parents=True, exist_ok=True)
    best = sorted(competitors, key=lambda c: c.score, reverse=True)[:args.pick]
    for c in best:
        download_photos(c, folder / f"{c.listing_id}")
    (folder / "competitors.json").write_text(json.dumps(
        {"top": [asdict(c) for c in competitors], "picked": [c.listing_id for c in best]}, indent=2), encoding="utf-8")
    for c in competitors:
        mark = "*" if c in best else " "
        print(f"{mark} {c.listing_id} ${c.price:<6} views {c.views:<6} favs {c.favorites:<5} age {c.listing_age_days:<5}d "
              f"shop {c.shop_sales} sales / {c.shop_age_days}d  {c.title[:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
