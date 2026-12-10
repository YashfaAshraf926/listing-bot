"""Helpers for AUTO MODE (CLAUDE.md): the daily listing job.

    python -m bot.daily next           # next job: data/next_listing.txt, then the queue, then the next sheet keyword
    python -m bot.daily set-input "<kw>" ["<url>"]  # owner's pick for the next run ("Daily listing: <kw> | <url>")
    python -m bot.daily clear-input    # empty data/next_listing.txt after a successful build
    python -m bot.daily research "<kw>" [--url "<listing url>"]  # benchmark + top 3 by sales, photos, analysis skeleton
    python -m bot.daily shop-study "<shop>" [--top 4]  # a shop's top listings by favorites + all photos (brand study)
    python -m bot.daily etsy-files "<product>" [files...]  # Etsy limits: max 5 files, each under 20 MB
    python -m bot.daily thumb-compare "<product>" "<kw>"   # ours vs benchmark thumbnail at 300 px -> 06 Notes
    python -m bot.daily used "<kw>"     # mark a keyword as used
    python -m bot.daily variants "<kw>" | --queue  # Rule 8 nano keywords: 5-8 variants, main + 2 backups
    python -m bot.daily done "<kw>"     # listing finished: used + queue row done + its plan lock cleared
    python -m bot.daily notify "<msg>"  # Windows notification
    python -m bot.daily remind         # 3 PM task: notification asking for today's keyword, unless built today

Owner input: data/next_listing.txt, line 1 = keyword, line 2 = competitor listing URL (optional).
Keywords: data/Etsy_Keyword_Screening.xlsx, sheet Keywords, batch "1 - KD 1-10 & 1K+ searches"
(the top ~150 with KD 10 or lower), HIGHEST monthly searches first. Risk-flagged keywords,
keywords in logs/used_keywords.txt and products already in output/ are skipped.
Etsy access is the official Open API, read-only; keys come from .env and are never printed.
"""
from __future__ import annotations

import argparse
import os
import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv
from openpyxl import load_workbook

from bot.config import PROJECT_ROOT
from bot.etsy import EtsyClient, EtsyError
from bot.research import REFERENCES, competitor, download_photos, research, shop_top

NEXT_LISTING = PROJECT_ROOT / "data" / "next_listing.txt"     # owner's pick: line 1 keyword, line 2 listing URL
ETSY_MAX_FILES, ETSY_MAX_MB = 5, 20                          # Etsy digital-file limits per listing
THUMB_PX = 300                                               # search-result size buyers judge the thumbnail at
KEYWORD_SHEET = PROJECT_ROOT / "data" / "Etsy_Keyword_Screening.xlsx"
TOP_BATCH = "1 - KD 1-10 & 1K+ searches"
USED = PROJECT_ROOT / "logs" / "used_keywords.txt"
PLAN_JSON = PROJECT_ROOT / "data" / "next_day_plan.json"
QUEUE = PROJECT_ROOT / "auto" / "queue.md"
PENDING_DRIVE = PROJECT_ROOT / "auto" / "pending_drive.txt"     # products built while the Drive sign-in had expired
DRIVE_WARNING = ("Drive login needed: double-click 'Drive Login' on your Desktop "
                 r"(your Desktop, or Drive Login.bat in the project folder)")
CACHE = PROJECT_ROOT / ".cache" / "etsy"
OUTPUT = PROJECT_ROOT / "output"
REMINDER = "Send today's keyword + competitor link in Claude Code"
# Owner's criteria (all must pass; trend and countries only noted when the sheet has no value)
MAX_KD, MAX_COMPETITION, MIN_AVG_VIEWS, MIN_AVG_PRICE, MIN_FAV_RATE, MIN_TOP_SALES = 50, 50_000, 5_000, 2.0, 0.01, 50
TARGET_COUNTRIES = ("USA", "UK", "Canada", "Germany")


def candidates() -> list[dict]:
    ws = load_workbook(KEYWORD_SHEET, read_only=True)["Keywords"]
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[8] != TOP_BATCH or r[7] or not isinstance(r[2], (int, float)) or r[2] > 10:
            continue
        rows.append({"keyword": str(r[1]).strip(), "kd": r[2], "searches": r[3] or 0,
                     "trend": r[16], "countries": r[17]})
    return sorted(rows, key=lambda k: (-k["searches"], k["kd"]))


def used() -> set[str]:
    done = {line.strip().lower() for line in USED.read_text(encoding="utf-8").splitlines() if line.strip()} \
        if USED.is_file() else set()
    out = PROJECT_ROOT / "output"
    done |= {p.name.lower() for p in out.iterdir() if p.is_dir()} if out.is_dir() else set()
    return done


def mark_used(keyword: str) -> None:
    USED.parent.mkdir(parents=True, exist_ok=True)
    with USED.open("a", encoding="utf-8") as f:
        f.write(f"{keyword}\n")


def queued_job() -> str | None:
    """First unchecked line '- [ ] ...' of auto/queue.md (owner-defined jobs come before keywords)."""
    if not QUEUE.is_file():
        return None
    for line in QUEUE.read_text(encoding="utf-8").splitlines():
        if line.startswith("- [ ] "):
            return line[6:].strip()
    return None


def _cached(name: str, fetch):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{dt.date.today()}_{name}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    data = fetch()
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


def validate(row: dict, client: EtsyClient) -> dict:
    """Check every criterion; returns the numbers, a pass/fail per criterion and 'ok' (all hard ones pass)."""
    keyword = row["keyword"]
    found = _cached(f"search_{keyword}", lambda: client.get("/listings/active", keywords=keyword, limit=25))
    listings = [x for x in found.get("results", []) if x.get("listing_type") == "download"] or found.get("results", [])
    shops = [_cached(f"shop_{x['shop_id']}", lambda x=x: client.shop(x["shop_id"])) for x in listings[:5]]
    views = [x.get("views", 0) for x in listings]
    favs = [x.get("num_favorers", 0) for x in listings]
    priced = [x["price"] for x in listings if x.get("price")]
    usd = [pr for pr in priced if pr.get("currency_code") == "USD"] or priced     # listings use their own currency
    prices = [pr["amount"] / max(1, pr["divisor"]) for pr in usd]
    numbers = {
        "kd": row["kd"],
        "competition": found.get("count", 0),
        "avg_views": round(sum(views) / len(views)) if views else 0,
        "avg_price": round(sum(prices) / len(prices), 2) if prices else 0.0,
        "fav_rate": round(sum(favs) / sum(views), 4) if sum(views) else 0.0,
        "top_shop_sales": max((sh.get("transaction_sold_count", 0) for sh in shops), default=0),
        "trend": row.get("trend"),
        "countries": row.get("countries"),
    }
    checks = {
        "kd": numbers["kd"] < MAX_KD,
        "competition": numbers["competition"] < MAX_COMPETITION,
        "avg_views": numbers["avg_views"] > MIN_AVG_VIEWS,
        "avg_price": numbers["avg_price"] > MIN_AVG_PRICE,
        "fav_rate": numbers["fav_rate"] > MIN_FAV_RATE,
        "top_shop_sales": numbers["top_shop_sales"] >= MIN_TOP_SALES,
    }
    missing = []
    trend, countries = numbers["trend"], numbers["countries"]
    if trend:
        checks["trend"] = str(trend).lower() in ("stable", "growing")
    else:
        missing.append("trend")
    if countries:
        checks["countries"] = any(c.lower() in str(countries).lower() for c in TARGET_COUNTRIES)
    else:
        missing.append("countries")
    return {"keyword": keyword, "numbers": numbers, "checks": checks, "missing": missing, "ok": all(checks.values())}


def criteria_lines(result: dict) -> list[str]:
    """Report lines: each criterion with its number and pass/fail; missing values are noted."""
    n, c = result["numbers"], result["checks"]
    labels = {"kd": f"KD {n['kd']} (< {MAX_KD})", "competition": f"Etsy competition {n['competition']:,} (< {MAX_COMPETITION:,})",
              "avg_views": f"Avg views {n['avg_views']:,} (> {MIN_AVG_VIEWS:,})", "avg_price": f"Avg price ${n['avg_price']} (> ${MIN_AVG_PRICE:g})",
              "fav_rate": f"Favs/views {n['fav_rate']:.1%} (> {MIN_FAV_RATE:.0%})",
              "top_shop_sales": f"Top shop sales {n['top_shop_sales']:,} (>= {MIN_TOP_SALES})",
              "trend": f"Trend {n['trend']}", "countries": f"Countries {n['countries']}"}
    lines = [f"{'✔' if ok else '✘'} {labels[k]}" for k, ok in c.items()]
    lines += [f"– {m}: missing in the sheet (not blocking)" for m in result["missing"]]
    return lines


def ranked(client: EtsyClient, count: int = 1, *, mark_weak: bool = True) -> list[dict]:
    """The next `count` keywords that pass every criterion, highest searches first."""
    taken = used()
    from bot.catalog import group_key
    from bot.config import load_config
    from bot.pipeline import open_db
    db = open_db(load_config())
    picked = []
    for row in candidates():
        if len(picked) == count:
            break
        if row["keyword"].lower() in taken or db.is_finished(group_key(row["keyword"])):  # used, or already built
            continue
        result = validate(row, client)
        if result["ok"]:
            picked.append({"type": "keyword", "searches": row["searches"], **result})
        elif mark_weak:
            mark_used(row["keyword"])                # failed a criterion: skip it for good
    return picked


def listing_id(url: str) -> int:
    """The listing ID in an Etsy listing URL (etsy.com/listing/<id>/...)."""
    match = re.search(r"etsy\.com/(?:[a-z-]+/)?listing/(\d+)", url or "", re.IGNORECASE)
    if not match:
        raise ValueError(f"Not an Etsy listing URL: {url!r} (expected https://www.etsy.com/listing/<id>/...)")
    return int(match.group(1))


def owner_input() -> dict | None:
    """The owner's pick in data/next_listing.txt (line 1 keyword, line 2 URL; 'keyword | URL' also works)."""
    if not NEXT_LISTING.is_file():
        return None
    lines = [line.strip() for line in NEXT_LISTING.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if not lines:
        return None
    keyword, _, url = lines[0].partition("|")
    keyword, url = keyword.strip(), (url.strip() or (lines[1] if len(lines) > 1 else ""))
    if keyword.lower().startswith("daily listing:"):
        keyword = keyword.split(":", 1)[1].strip()
    if not keyword:
        return None
    job = {"type": "owner", "keyword": keyword, "source": "owner file data/next_listing.txt"}
    if url:
        job["url"] = url
        try:
            job["listing_id"] = listing_id(url)
        except ValueError as exc:
            job["warning"] = f"{exc}; using the top 3 by sales only"
    return job


def set_input(keyword: str, url: str = "") -> None:
    """Write the owner's pick (from chat: 'Daily listing: <keyword> | <URL>') for the next run."""
    keyword = keyword.strip()
    if keyword.lower().startswith("daily listing:"):
        keyword = keyword.split(":", 1)[1].strip()
    if "|" in keyword and not url:
        keyword, url = (part.strip() for part in keyword.split("|", 1))
    if not keyword:
        raise ValueError("The keyword is empty.")
    if url:
        listing_id(url)                                   # reject a wrong URL now, not at 3 PM
    NEXT_LISTING.parent.mkdir(parents=True, exist_ok=True)
    NEXT_LISTING.write_text(f"{keyword}\n{url.strip()}\n" if url else f"{keyword}\n", encoding="utf-8")


def clear_input() -> None:
    """Empty the owner's file after a successful build (the file stays, ready for the next pick)."""
    NEXT_LISTING.parent.mkdir(parents=True, exist_ok=True)
    NEXT_LISTING.write_text("", encoding="utf-8")


def next_job(client: EtsyClient | None) -> dict:
    mine = owner_input()
    if mine:
        return mine
    job = queued_job()
    if job:
        return {"type": "queue", "job": job}
    if client is None:
        return {"type": "none", "reason": "Etsy API unavailable: keyword criteria cannot be checked"}
    found = ranked(client, 1)
    if found:
        found[0]["source"] = f"keyword sheet ({TOP_BATCH})"
    return found[0] if found else {"type": "none"}


def by_sales(c) -> tuple:
    """Etsy's API has no per-listing sales: the shop's sales count, then favorites, then views."""
    return (c.shop_sales, c.favorites, c.views)


def run_research(keyword: str, client: EtsyClient, url: str = "") -> Path:
    """Benchmark (the owner's URL, else the best seller) + top 3 by sales, with photos and an analysis skeleton."""
    folder = REFERENCES / keyword
    folder.mkdir(parents=True, exist_ok=True)
    competitors = research([keyword], client, top=25)
    best = sorted(competitors, key=by_sales, reverse=True)[:3]
    benchmark = None
    if url:
        benchmark = competitor(client.listing(listing_id(url)), client)
        best = [c for c in best if c.listing_id != benchmark.listing_id][:3]
    for c in ([benchmark] if benchmark else []) + best:
        download_photos(c, folder / str(c.listing_id))
    lead = benchmark or (best[0] if best else None)
    (folder / "competitors.json").write_text(json.dumps(
        {"top": [asdict(c) for c in competitors], "picked": [c.listing_id for c in best],
         "benchmark": asdict(benchmark) if benchmark else None,
         "benchmark_id": lead.listing_id if lead else None,
         "benchmark_source": "owner URL" if benchmark else "best seller for the keyword"}, indent=2), encoding="utf-8")
    analysis = folder / "analysis.md"
    if not analysis.is_file():
        analysis.write_text("\n".join(analysis_skeleton(keyword, benchmark, best)), encoding="utf-8")
    return analysis


def run_shop_study(shop_name: str, client: EtsyClient, top: int = 4) -> Path:
    """references/_shops/<shop>/: the shop's top listings by favorites, every photo, shop.json."""
    folder = REFERENCES / "_shops" / shop_name
    best = shop_top(shop_name, client, top=top)
    for i, c in enumerate(best, 1):
        download_photos(c, folder / f"{i}_{c.listing_id}")
    (folder / "shop.json").write_text(json.dumps([asdict(c) for c in best], indent=2), encoding="utf-8")
    return folder


def analysis_skeleton(keyword: str, benchmark, best: list) -> list[str]:
    rows = ([(benchmark, "**benchmark (owner URL)**")] if benchmark else []) + \
           [(c, "**benchmark (best seller)**" if not benchmark and i == 0 else f"top {i + 1} by sales")
            for i, c in enumerate(best)]
    lines = [f"# Competitors: {keyword}", "",
             "| Role | Listing | Shop | Price | Shop sales | Shop age | Listing age | Favorites | Photos |",
             "|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {role} | [{c.listing_id}]({c.url.split('?')[0]}) | {c.shop_name} | {c.price} {c.currency} | "
              f"{c.shop_sales} | {c.shop_age_days} d | {c.listing_age_days} d | {c.favorites} | "
              f"`{c.listing_id}/` |" for c, role in rows]
    lines += ["", "## Benchmark thumbnail (photo 01) at 300 px",
              "", "Style, colors, art, title text and size, badges, how large the product is shown:", "", "(fill in)",
              "", "## What their images and files show",
              "", "Page count, features, extras, price, image order (fill in after looking at every photo):", "",
              "## BEAT LIST: features", "", "| Feature / count | Benchmark | Best of the top 3 | Ours | ✔/✘ |",
              "|---|---|---|---|---|", "| (fill in) | | | | |", "",
              "## BEAT LIST: visual appeal (judged at 300 px)", "",
              "| Point | Benchmark | Ours | ✔/✘ |", "|---|---|---|---|",
              "| Title size and boldness | | | |", "| Product shown large | | | |", "| Color strength and contrast | | | |",
              "| Art / illustration | | | |", "| Badges (1-2) | | | |", "| Professional (not childish, not copied) | | | |",
              "", "Extras none of them have:", "1. ", "2. "]
    return lines


def etsy_files(paths: list[Path]) -> tuple[bool, list[str]]:
    """Etsy limits for the buyer's digital files: at most 5 files, each under 20 MB."""
    lines, ok = [], len(paths) <= ETSY_MAX_FILES
    for p in paths:
        mb = p.stat().st_size / 1_048_576
        ok &= mb < ETSY_MAX_MB
        lines.append(f"{'✔' if mb < ETSY_MAX_MB else '✘'} {p.name}: {mb:.2f} MB")
    lines.insert(0, f"{'✔' if len(paths) <= ETSY_MAX_FILES else '✘'} {len(paths)} file(s) (max {ETSY_MAX_FILES}, "
                    f"each under {ETSY_MAX_MB} MB)")
    return ok, lines


def default_etsy_files(product: str) -> list[Path]:
    """The files a buyer downloads from Etsy: everything in '05 Buyer Download'."""
    folder = PROJECT_ROOT / "output" / product / "05 Buyer Download"
    return sorted(p for p in folder.iterdir() if p.is_file()) if folder.is_dir() else []


def benchmark_thumb(keyword: str) -> Path:
    folder = REFERENCES / keyword
    data = json.loads((folder / "competitors.json").read_text(encoding="utf-8"))
    bid = data.get("benchmark_id") or (data.get("picked") or [None])[0]
    photo = folder / str(bid) / "01.jpg"
    if not bid or not photo.is_file():
        raise FileNotFoundError(f"No benchmark thumbnail in {folder} (run research first).")
    return photo


def thumb_compare(ours: Path, theirs: Path, out: Path, size: int = THUMB_PX) -> Path:
    """Ours and the benchmark thumbnail side by side, as buyers see them in search (size px wide)."""
    from PIL import Image, ImageDraw, ImageFont

    def fit(path: Path) -> Image.Image:
        img = Image.open(path).convert("RGB")
        return img.resize((size, round(img.height * size / img.width)), Image.LANCZOS)

    a, b = fit(ours), fit(theirs)
    pad, label = 20, 34
    sheet = Image.new("RGB", (2 * size + 3 * pad, max(a.height, b.height) + label + 2 * pad), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arialbd.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, (img, text) in enumerate(((a, "OURS"), (b, "BENCHMARK"))):
        x = pad + i * (size + pad)
        draw.text((x, pad), f"{text} ({size} px)", fill="black", font=font)
        sheet.paste(img, (x, pad + label))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def drive_check(today: dt.date | None = None) -> str | None:
    """On day 6 after the last sign-in (or with no token): the warning line, plus a Windows notification."""
    from bot.auth_google import login_due
    if not login_due(today):
        return None
    notify(DRIVE_WARNING)
    return DRIVE_WARNING


def pending_add(keyword: str) -> None:
    PENDING_DRIVE.parent.mkdir(parents=True, exist_ok=True)
    have = pending_list()
    if keyword not in have:
        with PENDING_DRIVE.open("a", encoding="utf-8") as f:
            f.write(f"{keyword}\n")


def pending_list() -> list[str]:
    if not PENDING_DRIVE.is_file():
        return []
    return [line.strip() for line in PENDING_DRIVE.read_text(encoding="utf-8").splitlines() if line.strip()]


def pending_upload(run=None) -> dict[str, str]:
    """Upload every product whose Drive step failed earlier; uploaded ones leave the list."""
    if run is None:
        from bot.config import load_config
        from bot.pipeline import build_product, open_db
        config, db = load_config(), open_db(load_config())

        def run(keyword: str) -> None:
            build_product(keyword, config, stage="drive", db=db)
    results, left = {}, []
    for keyword in pending_list():
        try:
            run(keyword)
            results[keyword] = "uploaded"
        except Exception as exc:                     # noqa: BLE001 - keep it for the next run, report why
            results[keyword] = f"still pending: {str(exc)[:160]}"
            left.append(keyword)
    if PENDING_DRIVE.exists():
        PENDING_DRIVE.write_text("".join(f"{k}\n" for k in left), encoding="utf-8")
    return results


def notify(message: str) -> None:
    """A Windows toast (no extra modules)."""
    safe = message.replace("'", "")
    script = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
        "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        f"$x = $t.GetElementsByTagName('text'); $x.Item(0).AppendChild($t.CreateTextNode('Listing Bot')) | Out-Null;"
        f"$x.Item(1).AppendChild($t.CreateTextNode('{safe}')) | Out-Null;"
        "$n = [Windows.UI.Notifications.ToastNotification]::new($t);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Listing Bot').Show($n)")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=False, timeout=60)


def built_today(today: dt.date | None = None, output: Path = OUTPUT) -> list[str]:
    """Products whose DAILY_REPORT.md was written today (every build ends with one)."""
    today = today or dt.date.today()
    return sorted(report.parent.name for report in output.glob("*/DAILY_REPORT.md")
                  if dt.date.fromtimestamp(report.stat().st_mtime) == today)


def remind(today: dt.date | None = None, output: Path = OUTPUT, send=None) -> str:
    """The 3 PM scheduled task (owner rule: it never builds). Nothing built today: one notification."""
    done = built_today(today, output)
    if done:
        return f"Built today: {', '.join(done)}. No reminder."
    (send or notify)(REMINDER)
    return f"Nothing built today. Notification sent: {REMINDER}"


def _utf8_output() -> None:
    """Print ✔/✘ safely: a Windows console or log file otherwise uses a code page without them."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and (stream.encoding or "").lower().replace("-", "") != "utf8":
            stream.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    _utf8_output()
    parser = argparse.ArgumentParser(description="AUTO MODE helpers")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    pv = sub.add_parser("preview"); pv.add_argument("count", type=int, nargs="?", default=5)
    r = sub.add_parser("research"); r.add_argument("keyword"); r.add_argument("--url", default="")
    ss = sub.add_parser("shop-study"); ss.add_argument("shop"); ss.add_argument("--top", type=int, default=4)
    si = sub.add_parser("set-input"); si.add_argument("keyword"); si.add_argument("url", nargs="?", default="")
    sub.add_parser("clear-input")
    ef = sub.add_parser("etsy-files"); ef.add_argument("product"); ef.add_argument("files", nargs="*")
    tc = sub.add_parser("thumb-compare"); tc.add_argument("product"); tc.add_argument("keyword")
    tc.add_argument("--ours", default="")
    u = sub.add_parser("used"); u.add_argument("keyword")
    dn = sub.add_parser("done", help="a listing is finished: mark it used + done in the queue, clear its plan lock")
    dn.add_argument("keyword")
    n = sub.add_parser("notify"); n.add_argument("message")
    sub.add_parser("drive-check")
    pa = sub.add_parser("pending-add"); pa.add_argument("keyword")
    sub.add_parser("pending-upload")
    sub.add_parser("remind")
    kc = sub.add_parser("keyword-check"); kc.add_argument("keyword")
    sub.add_parser("plan-night")
    kv = sub.add_parser("variants", help="Rule 8 nano keyword variants (4-6 word buyer phrases), Etsy API check")
    kv.add_argument("keyword", nargs="?", default=""); kv.add_argument("--url", default="")
    kv.add_argument("--queue", action="store_true", help="re-check every open queue row and rewrite it")
    af = sub.add_parser("afternoon"); af.add_argument("--dry-run", action="store_true")
    af.add_argument("--date", default="", help="run for this plan date (YYYY-MM-DD), e.g. to test tomorrow's plan")
    args = parser.parse_args(argv)
    load_dotenv(PROJECT_ROOT / ".env")
    try:
        if args.cmd == "next":
            try:
                client = EtsyClient()
            except EtsyError as exc:
                print(json.dumps({"warning": str(exc)}))
                client = None
            print(json.dumps(next_job(client), ensure_ascii=False))
        elif args.cmd == "preview":
            for i, k in enumerate(ranked(EtsyClient(), args.count, mark_weak=False), 1):
                print(f"{i}. {k['keyword']}  |  {k['searches']:,} searches  |  KD {k['numbers']['kd']}")
                print("   " + "  ".join(criteria_lines(k)))
        elif args.cmd == "research":
            print(run_research(args.keyword, EtsyClient(), args.url))
        elif args.cmd == "shop-study":
            print(run_shop_study(args.shop, EtsyClient(), args.top))
        elif args.cmd == "set-input":
            set_input(args.keyword, args.url)
            print(f"Next run: {owner_input()}")
        elif args.cmd == "clear-input":
            clear_input()
        elif args.cmd == "etsy-files":
            files = [Path(f) for f in args.files] or default_etsy_files(args.product)
            ok, lines = etsy_files(files)
            print("\n".join(lines))
            return 0 if ok and files else 1
        elif args.cmd == "thumb-compare":
            product = PROJECT_ROOT / "output" / args.product
            ours = Path(args.ours) if args.ours else sorted((product / "02 Listing Images").glob("01_*.png"))[0]
            print(thumb_compare(ours, benchmark_thumb(args.keyword), product / "06 Notes" / "thumbnail_vs_benchmark.png"))
        elif args.cmd == "used":
            mark_used(args.keyword)
        elif args.cmd == "done":
            from bot.daily_plan import mark_done
            print("\n".join(mark_done(args.keyword)))
        elif args.cmd == "notify":
            notify(args.message)
        elif args.cmd == "drive-check":
            print(drive_check() or "Drive login OK")
        elif args.cmd == "pending-add":
            pending_add(args.keyword)
        elif args.cmd == "remind":
            print(remind())
        elif args.cmd == "keyword-check":
            from bot.daily_plan import check_lines, keyword_check
            result = keyword_check(args.keyword, EtsyClient())
            print("\n".join([f"{args.keyword}: {'PASS' if result['ok'] else 'FAIL'}", *check_lines(result)]))
            return 0 if result["ok"] else 1
        elif args.cmd == "plan-night":
            from bot.daily_plan import plan_night
            print(plan_night(EtsyClient(), variants=True))
        elif args.cmd == "variants":
            from bot import keyword_variants as kv
            client = EtsyClient()
            if args.queue:
                plan = json.loads(PLAN_JSON.read_text(encoding="utf-8")) if PLAN_JSON.is_file() else {}
                results, removed = kv.recheck_queue(client, keep={l["url"]: l["keyword"]
                                                                  for l in plan.get("listings", [])})
                print(kv.write_report(results, removed))
                for r in results:
                    print(f"{r['head']} -> {r.get('picked') or ('pending' if r.get('pending') else 'REMOVED')}")
            else:
                if not args.keyword:
                    raise ValueError("variants needs a keyword (or --queue)")
                from bot.models_report import read_queue
                url = args.url or next((r["url"] for r in read_queue() if r["keyword"].lower() == args.keyword.lower()), "")
                result = kv.compare(args.keyword, url, client)
                kv.save(result)
                print("\n".join(kv.table(result)))
        elif args.cmd == "afternoon":
            from bot.daily_plan import afternoon
            day = dt.date.fromisoformat(args.date) if args.date else None
            print("\n".join(afternoon(day, dry_run=args.dry_run)))
        elif args.cmd == "pending-upload":
            os.environ["LISTING_BOT_UNATTENDED"] = "1"
            print(json.dumps(pending_upload(), ensure_ascii=False))
    except (EtsyError, ValueError, FileNotFoundError) as exc:
        print(f"Stopped: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
