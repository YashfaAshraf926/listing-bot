"""Nano keywords for queue ideas (CLAUDE.md Rule 8, PERMANENT).

A nano keyword is a 4-6 word exact buyer phrase: product + style/format + use/size
("watercolor recipe card 4x6 printable"). 1-3 word head terms are never the main keyword.

For each idea, 5-8 nano variants (owner/agent-written seeds in references/nano_seeds.json, keyed by the
competitor URL, otherwise generated from the competitor's title and tags) are checked on the Etsy API:

- competition (Etsy result count) < 5,000, preferably < 2,000;
- views >= 500: the average total views of the first 100 results (relevance order, what buyers see), no
  per-month scaling, each listing counted at most VIEW_CAP views so one viral listing cannot decide alone.
  Calibrated on the owner's RankKW numbers (tests/test_keyword_variants.py: within 25% on all 4 rows);
- favorites/views > 1% and avg price > $2 over the top 25 results;
- season: not a one-occasion keyword unless the occasion is 6+ weeks away (the API has no trend data);
- proof it sells: at least 3 of the top 10 come from a shop <= 7 months old, or from a shop with sales whose
  listing was first published in the last 7 months (the API has no per-listing sale dates; this is the proxy).

Buyer countries are not in the API: the owner's RankKW numbers are noted in the plan when given.
The pick is the best passing variant (competition < 2,000 first, then the most views), plus 2
backups. SEO: the title starts with the full nano keyword, 13 tags of at most 20 characters are built from its
pieces and close variants, and the description's first line repeats the keyword.

    python -m bot.daily variants "<idea keyword>" [--url "<listing url>"]
    python -m bot.daily variants --queue        # every open queue row: rewrites it, removes ideas with no pass
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import re
import time
from pathlib import Path

from bot.config import PROJECT_ROOT
from bot.etsy import EtsyError

log = logging.getLogger(__name__)

RESULTS_JSON = PROJECT_ROOT / "data" / "keyword_variants.json"
RESULTS_MD = PROJECT_ROOT / "references" / "keyword_variants.md"
SEEDS_JSON = PROJECT_ROOT / "references" / "nano_seeds.json"
SHOP_CACHE = PROJECT_ROOT / ".cache" / "etsy" / "shop_listings"
SHOPS = PROJECT_ROOT / ".cache" / "etsy" / "shops"
MIN_WORDS, MAX_WORDS = 4, 6
MIN_VARIANTS, MAX_VARIANTS = 5, 8
MAX_COMPETITION, PREFER_COMPETITION = 5_000, 2_000
MIN_VIEWS, MIN_FAV_RATE, MIN_AVG_PRICE = 500, 0.01, 2.0
TOP, PROOF_MIN, YOUNG_DAYS = 10, 3, 213           # top 10 results; 3 proofs; 7 months
VIEW_RESULTS, VIEW_CAP, PRICE_RESULTS = 100, 15_000, 25   # views: first 100 results, each capped
TAG_MAX_CHARS, TAG_COUNT, TITLE_MAX = 20, 13, 140
SHOP_CACHE_DAYS = 7
DAY = 86_400
STOP = {"a", "an", "and", "the", "for", "of", "with", "to", "in", "on", "or", "by", "your", "my", "&"}
FORMATS = ("printable", "editable", "digital", "pdf", "template", "download")
OTHER_PLATFORMS = {"canva", "etsy", "psd", "photoshop"}   # never claimed: we sell PDF + Google files


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def is_nano(keyword: str) -> bool:
    return MIN_WORDS <= len(words(keyword)) <= MAX_WORDS


# ---------------------------------------------------------------- variants
def seeds(url: str, path: Path | None = None) -> list[str]:
    path = path or SEEDS_JSON
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        return []
    return [s.lower().strip() for s in data.get(url, {}).get("variants", [])]


def owner_notes(url: str, path: Path | None = None) -> str:
    """The owner's standing rules for one idea ("notes" in references/nano_seeds.json), e.g. trademark limits."""
    path = path or SEEDS_JSON
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        return ""
    return str(data.get(url, {}).get("notes", "")).strip()


def generate(head: str, title: str, tags: list[str]) -> list[str]:
    """5-8 nano phrases (4-6 words) from the competitor's title and tags: the tag or title part that names the
    product, extended by a style word and a format ("printable", "editable", ...)."""
    core = {w for w in words(head) if w not in STOP and w not in FORMATS}
    parts = [" ".join(words(p)) for p in [*tags, *re.split(r"[|,:;/()–—]+", title)]]
    parts = [p for p in parts if p and core & set(p.split()) and not set(p.split()) & OTHER_PLATFORMS]
    styles = [w for p in parts for w in p.split() if w not in core and w not in STOP and w not in FORMATS
              and not w.isdigit()]
    formats = [f for f in FORMATS if f in words(title) + [w for t in tags for w in words(t)]] or ["printable"]
    out: list[str] = []

    def add(phrase: str) -> None:
        phrase = " ".join(phrase.split())
        if is_nano(phrase) and phrase not in out and not set(words(phrase)) & OTHER_PLATFORMS:
            out.append(phrase)

    for p in parts:
        n = len(p.split())
        if MIN_WORDS <= n <= MAX_WORDS:
            add(p)
        elif n in (2, 3):
            add(f"{p} {formats[0]}")
            for s in dict.fromkeys(styles):
                if s not in p.split():
                    add(f"{s} {p} {formats[0]}")
                    break
    return out[:MAX_VARIANTS]


def competitor(url: str, client, cache: Path = SHOP_CACHE) -> dict:
    """Title and tags of the competitor listing: the audit's shop cache first, then the Etsy API."""
    from bot.daily import listing_id
    lid = listing_id(url)
    if cache.is_dir():
        for path in sorted(cache.glob("*.json"), reverse=True):
            try:
                found = next((x for x in json.loads(path.read_text(encoding="utf-8")) if x.get("listing_id") == lid), None)
            except (OSError, json.JSONDecodeError):
                continue
            if found:
                return {"title": found.get("title") or "", "tags": list(found.get("tags") or [])}
    data = client.get(f"/listings/{lid}")
    return {"title": data.get("title") or "", "tags": list(data.get("tags") or [])}


# ---------------------------------------------------------------- the nano check
def _shop(shop_id: int, client, folder: Path | None = None) -> dict:
    folder = folder or SHOPS
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{shop_id}.json"
    if path.is_file() and time.time() - path.stat().st_mtime < SHOP_CACHE_DAYS * DAY:
        return json.loads(path.read_text(encoding="utf-8"))
    data = client.get(f"/shops/{shop_id}")
    slim = {"create_date": data.get("create_date") or data.get("created_timestamp") or 0,
            "sales": data.get("transaction_sold_count") or 0}
    path.write_text(json.dumps(slim), encoding="utf-8")
    return slim


def average_views(listings: list[dict]) -> int:
    """Average total views of the first results (RankKW's "views"), each listing capped at VIEW_CAP."""
    counted = [min(x.get("views") or 0, VIEW_CAP) for x in listings[:VIEW_RESULTS]]
    return round(sum(counted) / len(counted)) if counted else 0


def nano_check(keyword: str, client, today: dt.date | None = None, now: float | None = None) -> dict:
    """Rule 8 numbers and checks for one keyword (the shop lookups run only when everything else passes)."""
    from bot.daily import _cached
    from bot.models_taxonomy import season
    now = now or time.time()
    found = _cached(f"score100_{keyword}", lambda: client.get("/listings/active", keywords=keyword,
                                                             limit=VIEW_RESULTS, sort_on="score"))
    first_page = found.get("results", [])
    results, top = first_page[:PRICE_RESULTS], first_page[:TOP]
    views = sum(x.get("views") or 0 for x in results)
    favs = sum(x.get("num_favorers") or 0 for x in results)
    priced = [x["price"] for x in results if x.get("price")]
    usd = [p for p in priced if p.get("currency_code") == "USD"] or priced
    prices = [p["amount"] / max(1, p["divisor"]) for p in usd]

    occasion = season(keyword, today)
    numbers = {"words": len(words(keyword)), "competition": found.get("count", 0),
               "views": average_views(first_page),
               "fav_rate": round(favs / views, 4) if views else 0.0,
               "avg_price": round(sum(prices) / len(prices), 2) if prices else 0.0,
               "season": f"{occasion[0]}, {occasion[1]} weeks away" if occasion else "evergreen",
               "proof": None}
    checks = {"nano": is_nano(keyword), "competition": numbers["competition"] < MAX_COMPETITION,
              "views": numbers["views"] >= MIN_VIEWS,
              "fav_rate": numbers["fav_rate"] > MIN_FAV_RATE, "avg_price": numbers["avg_price"] > MIN_AVG_PRICE,
              "season": occasion is None or occasion[1] >= 6, "proof": None}
    if all(v for k, v in checks.items() if k != "proof"):
        proof = 0
        for x in top:
            shop = _shop(x["shop_id"], client) if x.get("shop_id") else {}
            young = bool(shop.get("create_date")) and now - shop["create_date"] <= YOUNG_DAYS * DAY
            fresh = shop.get("sales", 0) > 0 and now - (x.get("original_creation_timestamp") or 0) <= YOUNG_DAYS * DAY
            proof += bool(young or fresh)
        numbers["proof"], checks["proof"] = proof, proof >= PROOF_MIN
    return {"keyword": keyword, "numbers": numbers, "checks": checks,
            "ok": all(v is True for v in checks.values())}


def compare(head: str, url: str, client, today: dt.date | None = None, cache: Path = SHOP_CACHE,
            seeds_path: Path | None = None) -> dict:
    """Check 5-8 nano variants of one idea; the pick + 2 backups are the best passing ones."""
    today = today or dt.date.today()
    tested = seeds(url, seeds_path)
    if len(tested) < MIN_VARIANTS:
        source = competitor(url, client, cache)
        tested += [v for v in generate(head, source["title"], source["tags"]) if v not in tested]
    tested = [v for v in dict.fromkeys(tested) if is_nano(v)][:MAX_VARIANTS]
    rows, pending = [], False
    for kw in tested:
        try:
            r = nano_check(kw, client, today)
        except EtsyError as exc:
            rows.append({"keyword": kw, "pending": str(exc), "ok": None})
            pending = True
            continue
        rows.append({"keyword": kw, "ok": r["ok"], **r["numbers"]})
    passing = sorted((r for r in rows if r.get("ok")),
                     key=lambda r: (r["competition"] < PREFER_COMPETITION, r["views"]), reverse=True)
    return {"head": head, "url": url, "date": today.isoformat(), "rows": rows, "pending": pending,
            "picked": passing[0]["keyword"] if passing else None,
            "backups": [r["keyword"] for r in passing[1:3]]}


# ---------------------------------------------------------------- SEO (Rule 8 placement)
def title_case(phrase: str) -> str:
    small = {"and", "for", "of", "with", "to", "in", "on", "or", "a", "the"}
    return " ".join(w if re.fullmatch(r"\d+x\d+|a\d", w) else (w if i and w in small else w[:1].upper() + w[1:])
                    for i, w in enumerate(phrase.split()))


ATOMS = ("google docs", "google slides", "google sheets", "junk journal", "william morris", "us letter",
         "step by step", "cut and glue", "dark academia", "first year down", "rookie of the year", "fine motor",
         "growth mindset", "middle school", "high school", "baby announcement", "pipe cleaner", "desk calendar",
         "memo pad", "water bottle", "chip bag")
LONE = set(FORMATS) | {"kit", "pack", "set", "bundle", "pages", "cards", "card", "pdf", "for", "kids", "2027"}


def _units(phrase: str, atoms: set[str]) -> list[str]:
    """The phrase split into words, with compound phrases ("google docs") kept whole."""
    ws, out, i = phrase.split(), [], 0
    while i < len(ws):
        for n in (4, 3, 2):
            if " ".join(ws[i:i + n]) in atoms:
                out.append(" ".join(ws[i:i + n]))
                i += n
                break
        else:
            out.append(ws[i])
            i += 1
    return out


def seo(result: dict) -> dict:
    """Title start, 13 tags (<= 20 characters) and the description's first line for the picked keyword.
    Tags: the nano phrases that fit, then their pieces (compounds kept whole, no piece starting or ending with
    a format or connector word), pieces shared by more of the tested phrases first."""
    main = result["picked"]
    backups = result.get("backups", [])
    tested = [r["keyword"] for r in result["rows"] if r.get("ok") is not None]
    phrases = [main, *backups, *[k for k in tested if k not in (main, *backups)]]
    pairs = [" ".join(p.split()[i:i + 2]) for p in phrases for i in range(len(p.split()) - 1)]
    atoms = set(ATOMS) | {pr for pr in set(pairs) if pairs.count(pr) >= 2 and not set(pr.split()) & LONE}
    title = " | ".join(title_case(k) for k in [main, *backups])[:TITLE_MAX].rstrip(" |")
    tags: list[str] = []

    def add(tag: str) -> None:
        if tag and len(tag) <= TAG_MAX_CHARS and tag not in tags and len(tags) < TAG_COUNT:
            tags.append(tag)

    for kw in phrases:
        add(kw)
    def good(piece: list[str]) -> bool:
        if not piece or piece[0] in LONE | STOP or piece[-1] in STOP:
            return False
        if len(piece) == 1:
            return " " in piece[0]                                  # only a compound stands alone
        content = [u for u in piece if u not in LONE]
        if len(piece) == 2 and piece[-1] == "template":             # "recipe template"
            return bool(content)
        return not (piece[-1] in FORMATS and sum(len(u.split()) for u in content) < 2)

    pieces: dict[str, tuple] = {}
    for rank, kw in enumerate(phrases):
        units = _units(kw, atoms)
        grams = [units[i:i + n] for n in (3, 2, 1) for i in range(len(units) - n + 1)]
        if len(units) >= 3 and " " in units[0]:                     # "william morris ... paper"
            grams += [[units[0], units[-1]], [units[0], units[-2]]]
        for piece in grams:
            text = " ".join(piece)
            if good(piece):
                pieces.setdefault(text, (-sum(text in p for p in phrases), rank, -len(text)))
    for text in sorted(pieces, key=pieces.get):
        add(text)
    for atom in sorted(a for a in atoms if any(a in p for p in phrases) and not a.startswith(("google", "us "))):
        # still short: "junk journal pdf"
        add(f"{atom} pdf")
    used_formats = [f for f in ("printable", "editable", "pdf", "digital") if any(f in p.split() for p in phrases)]
    for tag in list(tags):                                          # still short: "printable recipe card"
        for fmt in used_formats:
            if fmt not in tag.split() and not tag.startswith("google"):
                add(f"{tag} pdf" if fmt == "pdf" else f"{fmt} {tag}")
    return {"title": title, "tags": tags,
            "first_line": f"This {main} is ready to download, print and use today."}


# ---------------------------------------------------------------- storage + reports
def load(path: Path | None = None) -> dict:
    path = path or RESULTS_JSON
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save(result: dict, path: Path | None = None) -> None:
    path = path or RESULTS_JSON
    data = load(path)
    data[result["head"].lower()] = result
    if result.get("picked"):
        data[result["picked"].lower()] = result                  # the plan looks it up by the picked keyword
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def for_keyword(keyword: str, path: Path | None = None) -> dict | None:
    return load(path).get(keyword.lower())


def fails(r: dict) -> list[str]:
    out = []
    if not MIN_WORDS <= r.get("words", 0) <= MAX_WORDS:
        out.append("not 4-6 words")
    if r["competition"] >= MAX_COMPETITION:
        out.append(f"competition ≥ {MAX_COMPETITION:,}")
    if r["views"] < MIN_VIEWS:
        out.append(f"views < {MIN_VIEWS}")
    if r["fav_rate"] <= MIN_FAV_RATE:
        out.append("favs ≤ 1%")
    if r["avg_price"] <= MIN_AVG_PRICE:
        out.append("price ≤ $2")
    weeks = re.search(r"(\d+) weeks", r.get("season", ""))
    if weeks and int(weeks.group(1)) < 6:
        out.append("season")
    if r.get("proof") is not None and r["proof"] < PROOF_MIN:
        out.append(f"proof {r['proof']}/{TOP}")
    return out or ["fail"]


def table(result: dict) -> list[str]:
    """The comparison as a Markdown table."""
    lines = ["| Nano variant | Competition | Avg views (first 100) | Favorites/views | Avg price | Proof (top 10) | Check |",
             "|---|---|---|---|---|---|---|"]
    backups = result.get("backups", [])
    for r in result["rows"]:
        if r.get("pending"):
            lines.append(f"| {r['keyword']} | – | – | – | – | – | pending (API) |")
            continue
        mark = ("✔ **main**" if r["keyword"] == result.get("picked") else
                f"✔ backup {backups.index(r['keyword']) + 1}" if r["keyword"] in backups else
                "✔ pass" if r["ok"] else "✘ " + ", ".join(fails(r)))
        proof = "–" if r.get("proof") is None else f"{r['proof']}/{TOP}"
        lines.append(f"| {r['keyword']} | {r['competition']:,} | {r['views']:,} | {r['fav_rate']:.1%} | "
                     f"${r['avg_price']:.2f} | {proof} | {mark} |")
    return lines


def write_report(results: list[dict], removed: list[str] | None = None, path: Path | None = None) -> Path:
    path = path or RESULTS_MD
    lines = ["# Nano keywords for the queue ideas (Rule 8)", "",
             f"Checked {dt.date.today():%B %d, %Y} on the Etsy API (`python -m bot.daily variants --queue`). "
             "Each idea gets 5-8 nano variants (4-6 word buyer phrases). Pass = competition < 5,000, average "
             "views of the first 100 results ≥ 500 (each capped at 15,000), favorites/views > 1%, avg price > $2, season OK, and at least 3 of the top "
             "10 from young shops (≤ 7 months) or from selling shops with a listing under 7 months old. Main = the "
             "best passing variant (competition < 2,000 first, then views); 2 backups.", ""]
    for r in results:
        pick = r.get("picked") or ("pending: the Etsy API did not answer" if r.get("pending") else
                                   "none passed: the idea is removed from the queue")
        lines += [f"## {r['head']}", "", f"- Competitor: {r['url']}", f"- **Main:** {pick}"]
        if r.get("backups"):
            lines.append(f"- Backups: {', '.join(r['backups'])}")
        lines += ["", *table(r), ""]
    if removed:
        lines += ["## Removed from the queue", "", *[f"- {x}" for x in removed], ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _rows_rewritten(path: Path, rewrite) -> None:
    """Apply `rewrite(cells) -> cells | None` (None drops the row) to every queue row, then renumber."""
    out, n = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) >= 9 and cells[0].isdigit():
            cells = rewrite(cells)
            if cells is None:
                continue
            n += 1
            line = "| " + " | ".join([str(n), *cells[1:]]) + " |"
        out.append(line)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def remove_ideas(keywords: list[str], path: Path | None = None) -> list[str]:
    """Remove queue rows for good: the row goes and its keyword is marked used (the audit never re-adds it)."""
    from bot.daily import mark_used
    from bot.daily_plan import QUEUE_MD
    wanted = {k.lower() for k in keywords}
    gone = []

    def rewrite(cells):
        if cells[1].lower() in wanted:
            gone.append(cells[1])
            mark_used(cells[1])
            return None
        return cells
    _rows_rewritten(path or QUEUE_MD, rewrite)
    return gone


def recheck_queue(client, queue_path: Path | None = None, keep: dict[str, str] | None = None,
                  today: dt.date | None = None) -> tuple[list[dict], list[str]]:
    """Compare every open queue row and rewrite the queue: each keyword becomes its nano pick; rows where no
    variant passes are removed (and marked used). `keep` maps a planned listing's competitor URL to its planned
    keyword: that row always keeps its planned keyword and is never removed."""
    from bot.daily import mark_used
    from bot.daily_plan import QUEUE_MD
    from bot.models_report import read_queue
    path = queue_path or QUEUE_MD
    keep = keep or {}
    results = []
    for row in read_queue(path):
        if row.get("status", "").startswith("✔"):
            continue
        try:
            result = compare(row["keyword"], row["url"], client, today)
        except (EtsyError, ValueError) as exc:
            log.warning("Nano variants not checked for %s: %s", row["keyword"], exc)
            continue
        save(result)
        results.append(result)
    by_url = {r["url"]: r for r in results}
    removed = []

    def rewrite(cells):
        r = by_url.get(cells[2])
        if r is None or cells[8].startswith("✔"):
            return cells
        if cells[2] in keep:                       # planned: never removed or renamed, keeps its planned keyword
            cells[1] = keep[cells[2]]
        elif r.get("picked"):
            cells[1] = r["picked"]
        elif not r.get("pending"):
            removed.append(cells[1])
            mark_used(cells[1])
            mark_used(r["head"])
            return None
        return cells
    _rows_rewritten(path, rewrite)
    return results, removed
