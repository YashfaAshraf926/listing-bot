"""Winning-models audit of young Etsy shops that sell (official Etsy API, read-only, cached).

    python -m bot.models_audit fetch     # every shop's active listings -> .cache/etsy/shop_listings/
    python -m bot.models_audit report    # references/winning_models_audit.md + references/listing_queue.md

Shops: every young shop in references/young_shops_data.json with 200+ sales. For each shop, all active
listings; a listing "wins" when it collects favorites fast (favorites per day of listing age). Winners of all
shops are ranked together and grouped into product MODELS (bot.models_taxonomy), from which the ranked idea
queue for the daily system is built. Competitor art, titles and text are studied, never copied.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path

from bot.config import PROJECT_ROOT

log = logging.getLogger(__name__)

YOUNG_SHOPS = PROJECT_ROOT / "references" / "young_shops_data.json"
CACHE = PROJECT_ROOT / ".cache" / "etsy" / "shop_listings"
MIN_SALES = 200
MAX_LISTINGS = 1000                 # per shop (10 pages of 100)


def young_shops(min_sales: int = MIN_SALES) -> list[dict]:
    data = json.loads(YOUNG_SHOPS.read_text(encoding="utf-8"))
    return [s for s in data["all_young_shops"] if (s.get("sales") or 0) >= min_sales]


def shop_listings(client, shop: dict, today: dt.date | None = None) -> list[dict]:
    """All active listings of one shop, cached per day (the API is read-only and rate limited)."""
    today = today or dt.date.today()
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{shop['shop_id']}_{today}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    listings: list[dict] = []
    while len(listings) < MAX_LISTINGS:
        page = client.get(f"/shops/{shop['shop_id']}/listings/active", limit=100, offset=len(listings))
        results = page.get("results", [])
        listings += results
        if len(results) < 100:
            break
    keep = ("listing_id", "title", "tags", "price", "num_favorers", "views", "listing_type", "url",
            "original_creation_timestamp", "creation_timestamp", "quantity", "is_digital", "images")
    slim = []
    for x in listings:
        item = {k: x.get(k) for k in keep}
        images = x.get("images") or []
        item["images"] = len(images)
        item["thumb"] = (images[0].get("url_570xN") if images else None)
        slim.append(item)
    path.write_text(json.dumps(slim), encoding="utf-8")
    return slim


IMAGES = PROJECT_ROOT / ".cache" / "etsy" / "listing_images"


def listing_images(client, listing_id: int) -> dict:
    """Image count and thumbnail URL of one listing, cached (the shop endpoint returns no images)."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    path = IMAGES / f"{listing_id}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    images = sorted(client.get(f"/listings/{listing_id}/images").get("results", []), key=lambda i: i.get("rank", 0))
    info = {"images": len(images), "thumb": images[0].get("url_570xN") if images else None}
    path.write_text(json.dumps(info), encoding="utf-8")
    return info


def cached_images(listing_id: int) -> dict:
    path = IMAGES / f"{listing_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def fetch(client=None) -> dict[str, int]:
    from bot.etsy import EtsyClient
    client = client or EtsyClient()
    counts = {}
    for i, shop in enumerate(young_shops(), 1):
        try:
            counts[shop["name"]] = len(shop_listings(client, shop))
        except Exception as exc:                       # one shop must not stop the audit
            log.warning("Skipped %s: %s", shop["name"], exc)
        if i % 20 == 0:
            log.info("%d shops fetched", i)
    from bot.models_report import load
    winners = [x for x in load(young_shops(), CACHE) if x.wins]
    for x in winners:                                  # image counts and thumbnails: winners only
        try:
            listing_images(client, x.listing_id)
        except Exception as exc:
            log.warning("No images for %s: %s", x.listing_id, exc)
    log.info("Images of %d winners fetched", len(winners))
    return counts


def main(argv: list[str] | None = None) -> int:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(prog="python -m bot.models_audit")
    parser.add_argument("cmd", choices=("fetch", "report"))
    args = parser.parse_args(argv)
    if args.cmd == "fetch":
        counts = fetch()
        print(f"{len(counts)} shops, {sum(counts.values()):,} active listings")
    else:
        from bot.models_report import write_reports
        for path in write_reports():
            print(path)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
