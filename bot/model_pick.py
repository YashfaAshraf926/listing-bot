"""Rule 15: the model thumbnail. The MODEL comes only from listings with PROVEN sales that passed Rule 10 (eHunt,
saved in references/ehunt_data.md), never from API relevance or views alone (owner, Dec 3, 2026). Their main images
come from the official Etsy Open API by listing ID (read-only). Two sheets: `06 Notes/model_board.png` (the proven
listings with their sales, the model marked, the reason) and `06 Notes/model_vs_mine.png`.

    python -m bot.model_pick fetch "bridal shower games"            # the relevance top 10, for study only
    python -m bot.model_pick proven "bridal shower games" <listing_id>:<7-day>:<total>:"eHunt <date>" ...
    python -m bot.model_pick board "bridal shower games" "Bridal Shower Games Bundle" <listing_id> "reason..."
    python -m bot.model_pick compare "bridal shower games" "Bridal Shower Games Bundle"

Competitor images are saved for study only, never published. Sales without proof show as UNVERIFIED.
`proven --owner-override` records the owner's own written override (the owner verified the model on eHunt but only a
total is known); the row is marked and the board shows "owner override", never invented 7- or 30-day numbers.
"""
from __future__ import annotations

from bot.config import brand_name

import argparse
import datetime as dt
import json
import sys
import textwrap
from pathlib import Path

import requests

from bot.config import PROJECT_ROOT

REFERENCES = PROJECT_ROOT / "references"
OUTPUT = PROJECT_ROOT / "output"
TOP = 10
UNVERIFIED = "UNVERIFIED"
TOP10, PROVEN = "top10", "proven"           # the relevance study list, the Rule 10 proven sellers
RULE10_7DAY, RULE10_30DAY = 3, 10
GOLD = (176, 138, 62)


def folder(keyword: str) -> Path:
    return REFERENCES / keyword / "model"


def data_file(keyword: str, kind: str = TOP10) -> Path:
    return folder(keyword) / f"{kind}.json"


def load(keyword: str, kind: str = TOP10) -> dict:
    path = data_file(keyword, kind)
    if not path.is_file():
        how = "fetch" if kind == TOP10 else "proven"
        raise FileNotFoundError(f"No Rule 15 {kind} list for '{keyword}' yet: run `python -m bot.model_pick {how}`.")
    return json.loads(path.read_text(encoding="utf-8"))


def save(keyword: str, data: dict, kind: str = TOP10) -> Path:
    path = data_file(keyword, kind)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _row(listing: dict, shop_name: str, rank: int, today: dt.date) -> dict:
    price = listing.get("price") or {}
    created = listing.get("original_creation_timestamp") or listing.get("creation_timestamp")
    made = dt.datetime.fromtimestamp(created, dt.timezone.utc).date() if created else None
    return {"rank": rank, "listing_id": listing["listing_id"], "title": listing.get("title", ""),
            "shop": shop_name, "url": f"https://www.etsy.com/listing/{listing['listing_id']}",
            "price": round(price.get("amount", 0) / max(1, price.get("divisor", 1)), 2),
            "currency": price.get("currency_code", ""), "views": listing.get("views", 0),
            "favorites": listing.get("num_favorers", 0),
            "created": made.isoformat() if made else "", "age_days": (today - made).days if made else None,
            "image": f"{listing['listing_id']}.jpg", "sales_7d": None, "sales_30d": None, "sales_source": ""}


def fetch(keyword: str, client, today: dt.date | None = None, get=requests.get) -> dict:
    """The top 10 by relevance (the API's `score` order) with their main image. Keeps any sales already saved."""
    keyword = keyword.strip()
    if not keyword:
        raise ValueError("The main keyword is empty.")
    today = today or dt.date.today()
    old = {r["listing_id"]: r for r in load(keyword)["listings"]} if data_file(keyword).is_file() else {}
    out = folder(keyword)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for rank, listing in enumerate(client.search(keyword, limit=TOP)[:TOP], 1):
        shop = client.shop(listing["shop_id"]).get("shop_name", "") if listing.get("shop_id") else ""
        row = _row(listing, shop, rank, today)
        for key in ("sales_7d", "sales_30d", "sales_source"):
            row[key] = old.get(row["listing_id"], {}).get(key, row[key])
        images = sorted(client.images(listing["listing_id"]), key=lambda i: i.get("rank", 99))
        if images:
            url = images[0].get("url_fullxfull") or images[0].get("url_570xN")
            response = get(url, timeout=30)
            response.raise_for_status()
            (out / row["image"]).write_bytes(response.content)
        rows.append(row)
    data = {"keyword": keyword, "date": today.isoformat(), "sort": "relevance (Etsy Open API sort_on=score)",
            "listings": rows, "model": (load(keyword).get("model") if old else None)}
    save(keyword, data)
    return data


def set_sales(keyword: str, listing_id: int, sales_7d: int | None, sales_30d: int | None, source: str) -> dict:
    if not source.strip():
        raise ValueError("Give the source of the sales numbers (e.g. 'eHunt 2026-12-03').")
    data = load(keyword)
    for row in data["listings"]:
        if row["listing_id"] == listing_id:
            row.update(sales_7d=sales_7d, sales_30d=sales_30d, sales_source=source.strip())
            save(keyword, data)
            return row
    raise KeyError(f"Listing {listing_id} is not in the top 10 for '{keyword}'.")


def is_proven(row: dict) -> bool:
    """Rule 10 proof: owner-checked sales (a source) with 7-day sales >= 3 or 30-day sales >= 10, or the owner's
    explicit override (the owner verified the model; recorded on the row and shown on the board)."""
    return bool(row.get("sales_source")) and (bool(row.get("owner_override"))
                                              or (row.get("sales_7d") or 0) >= RULE10_7DAY
                                              or (row.get("sales_30d") or 0) >= RULE10_30DAY)


def _download(listing_id: int, client, out: Path, get) -> str:
    images = sorted(client.images(listing_id), key=lambda i: i.get("rank", 99))
    if not images:
        return ""
    response = get(images[0].get("url_fullxfull") or images[0].get("url_570xN"), timeout=30)
    response.raise_for_status()
    (out / f"{listing_id}.jpg").write_bytes(response.content)
    return f"{listing_id}.jpg"


def proven(keyword: str, client, entries: list[dict], today: dt.date | None = None, get=requests.get,
           owner_override: bool = False) -> dict:
    """The Rule 10 proven sellers (entries: listing_id, sales_7d, sales_total, source; from ehunt_data.md or a new
    eHunt check), ranked by 7-day sales, each with its main image from the Etsy Open API by listing ID."""
    today = today or dt.date.today()
    if not entries:
        raise ValueError("No proven sellers given: the model needs listings with Rule 10 sales proof (ask the owner).")
    out = folder(keyword)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for e in entries:
        listing = client.listing(e["listing_id"])
        shop = client.shop(listing["shop_id"]).get("shop_name", "") if listing.get("shop_id") else ""
        row = _row(listing, shop, 0, today)
        row.update(sales_7d=e.get("sales_7d"), sales_30d=e.get("sales_30d"), sales_total=e.get("sales_total"),
                   sales_source=e.get("source", ""), image=_download(listing["listing_id"], client, out, get))
        if owner_override:
            row["owner_override"] = True
        rows.append(row)
    rows.sort(key=lambda r: -(r["sales_7d"] or 0))
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
    data = {"keyword": keyword.strip(), "date": today.isoformat(),
            "sort": "Rule 10 proven sellers, by 7-day sales (eHunt); images by listing ID (Etsy Open API)",
            "listings": rows, "model": None}
    save(keyword, data, PROVEN)
    return data


def parse_entries(raw_entries: list[str], sales30: list[str] = ()) -> list[dict]:
    """CLI proven sellers: '<id>:<7-day>:<total>:<source>' ('-' for unknown), plus optional '<id>=<30-day>'."""
    num = lambda v: None if v.strip() in ("-", "") else int(v)                     # noqa: E731
    by_id = {}
    for item in sales30:
        lid, _, n = item.partition("=")
        if not n:
            raise ValueError(f"--sales30 needs <id>=<30-day sales>, got '{item}'.")
        by_id[int(lid)] = int(n)
    entries = []
    for raw in raw_entries:
        parts = raw.split(":", 3)
        if len(parts) != 4:
            raise ValueError(f"A proven seller is <id>:<7-day>:<total>:<source>, got '{raw}'.")
        lid, s7, total, source = parts
        entries.append({"listing_id": int(lid), "sales_7d": num(s7), "sales_30d": by_id.pop(int(lid), None),
                        "sales_total": num(total), "source": source})
    if by_id:
        raise ValueError(f"--sales30 names listings that are not in the list: {sorted(by_id)}.")
    return entries


def sales_text(row: dict) -> str:
    if not row.get("sales_source"):
        return f"Sales: {UNVERIFIED}"
    parts = []
    if row.get("sales_7d") is not None:
        parts.append(f"{row['sales_7d']} in 7 days")
    if row.get("sales_30d") is not None:
        parts.append(f"{row['sales_30d']} in 30 days")
    if row.get("sales_total") is not None:
        parts.append(f"{row['sales_total']} total")
    if row.get("owner_override"):
        parts.append("owner override")
    return "Sales: " + (", ".join(parts) or UNVERIFIED)


def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _thumb(path: Path, width: int):
    from PIL import Image
    if not path.is_file():
        return Image.new("RGB", (width, round(width * 0.8)), "#DDDDDD")
    img = Image.open(path).convert("RGB")
    return img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)


def board(keyword: str, product: str, model_id: int, reason: str, *, cell: int = 300) -> Path:
    """The proven sellers' thumbnails at buyer size (cell px wide) with their sales, the model framed in gold, the
    reason below. The model must have Rule 10 sales proof (never relevance or views alone)."""
    from PIL import Image, ImageDraw
    if not reason.strip():
        raise ValueError("Write the reason the model was picked.")
    data = load(keyword, PROVEN)
    ids = [r["listing_id"] for r in data["listings"]]
    if model_id not in ids:
        raise KeyError(f"Listing {model_id} is not among the proven sellers for '{keyword}'.")
    chosen_row = next(r for r in data["listings"] if r["listing_id"] == model_id)
    if not is_proven(chosen_row):
        raise ValueError(f"Listing {model_id} has no Rule 10 sales proof: it cannot be the model (Rule 15).")
    data["model"] = {"listing_id": model_id, "reason": reason.strip()}
    save(keyword, data, PROVEN)

    pad, cols, img_h, text_h = 24, min(5, len(ids)), round(cell * 0.8), 96
    rows = -(-len(ids) // cols)
    width = max(cols * cell + (cols + 1) * pad, 1100)
    per_line = (width - 2 * pad) // 11                          # ~11 px per character at 20-24 px bold
    head_lines = textwrap.wrap(f'Rule 15 model board: "{keyword}", {len(ids)} proven sellers (Rule 10, eHunt sales; '
                               f'images: Etsy Open API, {data["date"]})', per_line - 10)
    title_h, reason_lines = 24 + 34 * len(head_lines), textwrap.wrap(f"Why: {reason.strip()}", per_line)
    height = title_h + rows * (img_h + text_h + pad) + pad + 30 * len(reason_lines) + 2 * pad
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)
    for j, line in enumerate(head_lines):
        draw.text((pad, 14 + 34 * j), line, fill="black", font=_font(24, True))
    for i, row in enumerate(data["listings"]):
        x = pad + (i % cols) * (cell + pad)
        y = title_h + (i // cols) * (img_h + text_h + pad)
        img = _thumb(folder(keyword) / row["image"], cell)
        sheet.paste(img.crop((0, 0, cell, min(img.height, img_h))), (x, y))
        chosen = row["listing_id"] == model_id
        if chosen:
            for k in range(6):
                draw.rectangle((x - 3 - k, y - 3 - k, x + cell + 2 + k, y + img_h + 2 + k), outline=GOLD)
            draw.rectangle((x, y + img_h - 34, x + 118, y + img_h), fill=GOLD)       # bottom-left: off its title
            draw.text((x + 10, y + img_h - 29), "MODEL", fill="white", font=_font(22, True))
        lines = [f"#{row['rank']}  {row['shop'] or 'shop ?'}  ${row['price']:.2f}",
                 textwrap.shorten(row["title"], 34, placeholder="..."), sales_text(row)]
        for j, line in enumerate(lines):
            colour = GOLD if chosen else ((170, 40, 40) if UNVERIFIED in line else (40, 40, 40))
            draw.text((x, y + img_h + 10 + 26 * j), line, fill=colour, font=_font(17, j != 1))
    y = height - pad - 30 * len(reason_lines)
    for line in reason_lines:
        draw.text((pad, y), line, fill=(60, 45, 20), font=_font(20, True))
        y += 30
    out = OUTPUT / product / "06 Notes" / "model_board.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def compare(keyword: str, product: str, ours: Path | None = None, size: int = 600) -> Path:
    """The model and our thumbnail side by side (size px wide each), plus both at 300 px."""
    from PIL import Image, ImageDraw
    data = load(keyword, PROVEN)
    model = data.get("model")
    if not model:
        raise ValueError("Pick the model first (`board`).")
    row = next(r for r in data["listings"] if r["listing_id"] == model["listing_id"])
    if ours is None:
        found = sorted((OUTPUT / product / "02 Listing Images").glob("01_*.png"))
        if not found:
            raise FileNotFoundError(f"No image 01 in output/{product}/02 Listing Images.")
        ours = found[0]
    pad, label = 24, 40
    big = [_thumb(folder(keyword) / row["image"], size), _thumb(ours, size)]
    small = [_thumb(folder(keyword) / row["image"], 300), _thumb(ours, 300)]
    width = 2 * size + 3 * pad
    height = label + max(i.height for i in big) + label + max(i.height for i in small) + 3 * pad
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)
    names = (f"MODEL: {row['shop']} #{row['rank']} ({sales_text(row)})", f"MINE: {brand_name()}")
    for i, (img, name) in enumerate(zip(big, names)):
        x = pad + i * (size + pad)
        px = 20
        while px > 11 and draw.textlength(name, font=_font(px, True)) > size:     # each label stays over its image
            px -= 1
        draw.text((x, pad // 2), name, fill="black", font=_font(px, True))
        sheet.paste(img, (x, pad // 2 + label))
    y = pad + label + max(i.height for i in big) + pad
    draw.text((pad, y), "At 300 px (as buyers see search):", fill="black", font=_font(20, True))
    for i, img in enumerate(small):
        sheet.paste(img, (pad + i * (size + pad), y + label))
    out = OUTPUT / product / "06 Notes" / "model_vs_mine.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bot.model_pick", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch"); f.add_argument("keyword")
    s = sub.add_parser("sales"); s.add_argument("keyword"); s.add_argument("listing_id", type=int)
    s.add_argument("sales_7d"); s.add_argument("sales_30d"); s.add_argument("source")
    b = sub.add_parser("board"); b.add_argument("keyword"); b.add_argument("product")
    b.add_argument("listing_id", type=int); b.add_argument("reason")
    c = sub.add_parser("compare"); c.add_argument("keyword"); c.add_argument("product")
    pv = sub.add_parser("proven", help="proven sellers: <id>:<7-day>:<total>:<source> ...")
    pv.add_argument("keyword"); pv.add_argument("entries", nargs="+")
    pv.add_argument("--sales30", action="append", default=[], metavar="ID=N",
                    help="a proven listing's 30-day sales (e.g. <listing_id>=35), when the proof is 30-day")
    pv.add_argument("--owner-override", action="store_true",
                    help="the owner verified these models on eHunt and wrote an override (marked on the board)")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "fetch":
            from dotenv import load_dotenv
            from bot.etsy import EtsyClient
            load_dotenv(PROJECT_ROOT / ".env")
            data = fetch(args.keyword, EtsyClient())
            for r in data["listings"]:
                print(f"#{r['rank']} {r['listing_id']} {r['shop']} ${r['price']} {r['created']} "
                      f"fav {r['favorites']} views {r['views']} | {r['title'][:70]}")
        elif args.cmd == "proven":
            from dotenv import load_dotenv
            from bot.etsy import EtsyClient
            load_dotenv(PROJECT_ROOT / ".env")
            entries = parse_entries(args.entries, args.sales30)
            for r in proven(args.keyword, EtsyClient(), entries, owner_override=args.owner_override)["listings"]:
                print(f"#{r['rank']} {r['listing_id']} {r['shop']} {sales_text(r)} proven={is_proven(r)} | {r['title'][:60]}")
        elif args.cmd == "sales":
            num = lambda v: None if v in ("-", "") else int(v)                       # noqa: E731
            print(set_sales(args.keyword, args.listing_id, num(args.sales_7d), num(args.sales_30d), args.source))
        elif args.cmd == "board":
            print(board(args.keyword, args.product, args.listing_id, args.reason))
        else:
            print(compare(args.keyword, args.product))
    except (FileNotFoundError, KeyError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
