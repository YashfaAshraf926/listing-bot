"""Winning-models report: references/winning_models_audit.md + references/listing_queue.md.

Input: the cached active listings of every young shop with 200+ sales (bot.models_audit fetch).
- A listing WINS when it collects favorites fast: favorites per day of listing age >= WIN_RATE (age counted
  from 7 days, so a 2-day-old listing cannot win on 3 favorites), with at least MIN_FAVS favorites.
- Winners of all shops are ranked together and grouped into MODELS (bot.models_taxonomy).
- The queue is the top ideas from buildable models: one keyword per winner (its most common tag within the
  model), never a used keyword, never twice, at most MAX_PER_MODEL per model so the days stay varied.
Favorites are the public signal of demand the API gives per listing (no per-listing sales).
"""
from __future__ import annotations

from bot.config import brand_name

import datetime as dt
import html
import json
import re
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from bot.config import PROJECT_ROOT
from bot.models_taxonomy import MODELS, OTHER, Model, model_of, season

AUDIT = PROJECT_ROOT / "references" / "winning_models_audit.md"
QUEUE = PROJECT_ROOT / "references" / "listing_queue.md"
WIN_RATE = 0.5                 # favorites per day
MIN_FAVS = 20
MIN_AGE_DAYS = 7
QUEUE_SIZE = 30
MAX_PER_MODEL = 5
SEASON_MIN_WEEKS = 6           # Rule 7: the occasion is 6+ weeks away
SEASON_MAX_WEEKS = 16          # ...and close enough that buyers shop for it (the winners list 4-8 weeks ahead)
GENERIC_TAGS = {"digital download", "instant download", "canva template", "editable template", "printable",
                "digital file", "digital product", "printable pdf", "pdf download", "editable canva", "png",
                "sublimation png", "sublimation design", "digital", "download", "template", "commercial use",
                "printable art", "gift for her", "gift for him", "printable template", "canva", "pdf"}
STOP_WORDS = {"with", "for", "and", "the", "of", "a", "an", "to", "in", "on", "by", "from", "&"}
GENERIC_WORDS = {"digital", "printable", "printables", "download", "instant", "editable", "template", "templates",
                 "bundle", "prints", "print", "pdf", "png", "canva", "file", "files", "design", "designs", "set"}
NON_ENGLISH = re.compile(r"[äöüßéèàñ]|\b(und|für|zum|der|die|das|mit|von|weihnacht\w*|geschenk\w*|druckvorlage|"
                         r"basteln|pour|avec|para|navidad)\b", re.IGNORECASE)    # US English shop: English ideas only


@dataclass
class Listing:
    listing_id: int
    shop: str
    shop_sales: int
    shop_age_months: float
    title: str
    url: str
    price: float
    currency: str
    favorites: int
    views: int
    age_days: float
    images: int
    tags: tuple[str, ...]
    model: Model

    @property
    def rate(self) -> float:
        return self.favorites / max(MIN_AGE_DAYS, self.age_days)

    @property
    def wins(self) -> bool:
        return self.rate >= WIN_RATE and self.favorites >= MIN_FAVS


def load(shops: list[dict], cache: Path, now: float | None = None) -> list[Listing]:
    """Every cached active listing of `shops` (latest cache file per shop)."""
    now = now or dt.datetime.now().timestamp()
    out = []
    for shop in shops:
        files = sorted(cache.glob(f"{shop['shop_id']}_*.json"))
        if not files:
            continue
        for x in json.loads(files[-1].read_text(encoding="utf-8")):
            price = x.get("price") or {}
            created = x.get("original_creation_timestamp") or x.get("creation_timestamp") or now
            title = html.unescape(x.get("title") or "")
            out.append(Listing(
                listing_id=x.get("listing_id") or 0, shop=shop["name"], shop_sales=shop.get("sales") or 0, shop_age_months=shop.get("age_months") or 0,
                title=title, url=(x.get("url") or "").split("?")[0], price=price.get("amount", 0) / max(1, price.get("divisor", 1)),
                currency=price.get("currency_code", "USD"), favorites=x.get("num_favorers") or 0,
                views=x.get("views") or 0, age_days=(now - created) / 86400, images=x.get("images") or 0,
                tags=tuple(t.lower() for t in x.get("tags") or ()), model=model_of(title)))
    return out


_COUNT = re.compile(r"(\d[\d,]*)\s*\+?\s*(?:[a-z-]+\s){0,2}?(pages?|cards?|designs?|templates?|sheets?|tags?|"
                    r"labels?|games?|worksheets?|posters?|prints?|characters?|papers?|boards?|images?|png|"
                    r"illustrations?|questions?|activities|signs?|stickers?)\b", re.IGNORECASE)


def item_count(title: str) -> int | None:
    found = [int(m.group(1).replace(",", "")) for m in _COUNT.finditer(title)]
    return max(found) if found else None


def keyword_for(listing: Listing, tag_freq: Counter) -> str:
    """The idea's keyword: sellers lead the title with their main keyword, so pick the tag (2+ words, not
    generic) that best matches the title's first phrase; ties go to the tag most common in the model."""
    lead = re.split(r"[,|:(]", listing.title.lower())[0]
    lead_words = set(re.findall(r"[a-z0-9']+", lead))
    tags = [t for t in listing.tags if len(t.split()) >= 2 and t not in GENERIC_TAGS
            and any(w not in GENERIC_WORDS for w in t.split())]

    def score(tag: str) -> tuple:
        words = tag.split()
        place = lead.find(tag) if tag in lead else len(lead)      # sellers put the main keyword first
        names_product = listing.model.matches(tag)               # "junk journal", not "william morris"
        return (tag in lead and names_product, tag in lead, sum(w in lead_words for w in words) / len(words),
                names_product, -place, tag_freq.get(tag, 0),
                -listing.tags.index(tag))
    best = max(tags, key=score) if tags else ""
    words = []
    for w in re.findall(r"[a-z0-9']+", lead):
        if w in STOP_WORDS and words:
            break                                    # "miniature food ideas with polymer clay" -> up to "ideas"
        if not w.isdigit() and w not in STOP_WORDS:
            words.append(w)
    content = [w for w in words if w not in GENERIC_WORDS]
    core = " ".join(content[:4])
    if not best or score(best)[2] < 0.5:
        best = core
    elif best in core and len(content) <= 4:
        best = core                                  # the whole lead is more specific ("library card bookmark")
    if len(best.split()) < 2:                        # one word is never a keyword: take the title's first words
        title_words = [w for w in re.findall(r"[a-z0-9']+", listing.title.lower())
                       if not w.isdigit() and w not in STOP_WORDS]
        best = " ".join(title_words[:3])
    return best


def _median(values, default=0.0):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else default


def model_stats(winners: list[Listing]) -> list[dict]:
    groups: dict[str, list[Listing]] = defaultdict(list)
    for w in winners:
        groups[w.model.key].append(w)
    by_key = {m.key: m for m in (*MODELS, OTHER)}
    rows = []
    for key, items in groups.items():
        items.sort(key=lambda w: -w.rate)
        usd = [w.price for w in items if w.currency == "USD"] or [w.price for w in items]
        counts = [item_count(w.title) for w in items]
        tags = Counter(t for w in items for t in w.tags)
        best, seen = [], set()
        for w in items:
            if w.shop not in seen:
                best.append(w)
                seen.add(w.shop)
            if len(best) == 2:
                break
        rows.append(dict(
            model=by_key[key], winners=items, shops=sorted({w.shop for w in items}),
            rate=_median([w.rate for w in items]), total_rate=sum(w.rate for w in items),
            price=_median(usd), price_low=min(usd), price_high=max(usd),
            under5=sum(p < 5 for p in usd) / len(usd), items=_median(counts, None),
            images=_median([w.images for w in items]),
            title_len=_median([len(w.title) for w in items]),
            pipes=sum("|" in w.title for w in items) / len(items),
            editable=sum(bool(re.search(r"editable|canva|google|template", w.title, re.I)) for w in items) / len(items),
            bundle=sum(bool(re.search(r"bundle|set of|\d+\s*\+", w.title, re.I)) for w in items) / len(items),
            seasonal=sum(season(w.title) is not None for w in items) / len(items),
            fav_view=sum(w.favorites for w in items) / max(1, sum(w.views for w in items)),
            top_tags=[t for t, _ in tags.most_common(8)], best=best))
    return sorted(rows, key=lambda r: -r["total_rate"])


def queue(winners: list[Listing], used: set[str], today: dt.date | None = None, size: int = QUEUE_SIZE) -> list[dict]:
    """The top ideas from buildable models, best first."""
    freq: dict[str, Counter] = defaultdict(Counter)
    for w in winners:
        freq[w.model.key].update(w.tags)
    ideas, taken, per_model, shop_model = [], set(used), Counter(), set()
    for w in sorted(winners, key=lambda w: -w.rate):
        if w.model.make == "no" or per_model[w.model.key] >= MAX_PER_MODEL or NON_ENGLISH.search(w.title) \
                or MODELS[0].matches(" ".join(w.tags)):          # resale-rights tags on an unlabeled title
            continue
        keyword = keyword_for(w, freq[w.model.key])
        occasion = season(f"{keyword} {w.title}", today)
        if keyword in taken or (w.shop, w.model.key) in shop_model                 or (occasion and not SEASON_MIN_WEEKS <= occasion[1] <= SEASON_MAX_WEEKS):
            continue                                 # one idea per shop and model: the days stay varied
        taken.add(keyword)
        shop_model.add((w.shop, w.model.key))
        per_model[w.model.key] += 1
        art = "photo mockups (m1-m3)" + ("" if not w.model.art else f" + {len(w.model.art)} illustration file(s)")
        ideas.append(dict(keyword=keyword, url=w.url, model=w.model.key, label=w.model.label, art=art,
                          rate=round(w.rate, 2), shop=w.shop, shop_sales=w.shop_sales,
                          season=f"{occasion[0]} in {occasion[1]} wk" if occasion else ""))
        if len(ideas) == size:
            break
    return ideas


def _pct(x: float) -> str:
    return f"{x:.0%}"


def audit_markdown(listings: list[Listing], winners: list[Listing], stats: list[dict], ideas: list[dict],
                   shops: list[dict], ours: dict | None, today: dt.date) -> str:
    makeable = [r for r in stats if r["model"].make != "no"]
    win_shops = {w.shop for w in winners}
    per_shop = Counter(w.shop for w in winners)
    lines = [
        "# Winning models audit: young Etsy shops that sell",
        "",
        f"{today:%B %d, %Y}. Official Etsy API, read-only, cached. {len(shops)} young shops with 200+ sales "
        f"(`references/young_shops_data.json`), {len(listings):,} active listings.",
        f"A listing **wins** at {WIN_RATE} favorites a day or more (age counted from {MIN_AGE_DAYS} days) and "
        f"{MIN_FAVS}+ favorites: **{len(winners):,} winners** in **{len(win_shops)} shops**.",
        "The API gives no per-listing sales, so favorites per day stand in for demand; shop sales show it converts.",
        "",
        "## Why these shops sell (the numbers)",
        "",
        f"- **Volume:** median {int(_median([s.get('active_listings') or 0 for s in shops]))} active listings per shop "
        f"(mean {statistics.mean([s.get('active_listings') or 0 for s in shops]):.0f}); "
        f"median shop age {_median([s.get('age_months') or 0 for s in shops]):.1f} months; median "
        f"{int(_median([s.get('sales_per_month') or 0 for s in shops]))} sales a month.",
        f"- **Hits are rare and concentrated:** {len(winners) / max(1, len(listings)):.1%} of listings win; the "
        f"median winning shop has {int(_median(list(per_shop.values())))} winners, the top 10 shops hold "
        f"{sum(c for _, c in per_shop.most_common(10)) / max(1, len(winners)):.0%} of all winners. Shops win by "
        "listing many variations of one proven model, then repeating the winner.",
        f"- **Cheap entry price:** median winning price ${_median([w.price for w in winners if w.currency == 'USD']):.2f}; "
        f"{sum(w.price < 5 for w in winners if w.currency == 'USD') / max(1, sum(w.currency == 'USD' for w in winners)):.0%} "
        "of USD winners are under $5.",
        f"- **Timing:** {sum(season(w.title) is not None for w in winners) / max(1, len(winners)):.0%} of winners are "
        "tied to one occasion (Thanksgiving, Christmas…), listed 4-8 weeks before it.",
        f"- **Big counts in the title:** {sum(item_count(w.title) is not None for w in winners) / max(1, len(winners)):.0%} "
        "of winners put a number in the title (\"30 Characters\", \"10 Bingo Cards\", \"65 PNG\").",
        f"- **Full image sets:** median {_median([w.images for w in winners]):.0f} images per winning listing.",
        "",
    ]
    if ours:
        lines += [
            f"## Why {brand_name()} does not sell yet",
            "",
            f"- {brand_name()} ({ours.get('date', 'today')}): **{ours['active']} active listings, {ours['sales']} sales, "
            f"{ours['favorers']} shop favorites**"
            + (f", {ours['favorites']} listing favorites in total" if ours.get("favorites") is not None else "")
            + (f", median price ${ours['price']:.2f}" if ours.get("price") else "") + ".",
            f"- Young shops that sell list a median of {int(_median([s.get('active_listings') or 0 for s in shops]))} "
            f"products; we have {ours['active']}. Etsy search shows new shops through volume: at 2 listings a day we "
            "reach 100 in about 7 weeks.",
            "- Model mix: our products (budget, Gantt, resume, calendar) are evergreen office models, where "
            "established shops hold the top results (our reading, not measured here). The young shops win with "
            "occasion-timed and gift-adjacent models (decor, classroom, crafts, cards, tags), where each season "
            "starts a new race.",
            "- Thumbnails: their winners show the finished product in a styled, saturated scene with a huge count "
            "(\"30 Christmas Paper Trees\", \"60 coloring designs\"); ours so far were calm cream layouts. The "
            "photo mockups and pastel pages (Savings Challenge redo) move us toward their look.",
            f"- Our prices ($7.99-$9.99) sit above the winners' median "
            f"(${_median([w.price for w in winners if w.currency == 'USD']):.2f}); a launch sale closes the gap "
            "while we have no reviews.",
            "- No favorites yet means no social proof: the first sales come from launch sales and seasonal timing.",
            "",
        ]
    lines += [
        "## Models ranked (all winners together)",
        "",
        "| # | Model | Winners | Shops | Median fav/day | Median price | Can our bot make it |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(stats, 1):
        m = r["model"]
        make = {"yes": "✔ yes", "art": "✔ with your art", "no": f"✘ {m.skip}"}[m.make]
        lines.append(f"| {i} | {m.label} | {len(r['winners'])} | {len(r['shops'])} | {r['rate']:.2f} | "
                     f"${r['price']:.2f} | {make} |")
    lines += ["", "## Buildable models in detail", ""]
    for r in makeable:
        m = r["model"]
        lines += [
            f"### {m.label}",
            "",
            f"- **Winning:** {len(r['winners'])} winners in {len(r['shops'])} shops "
            f"({', '.join(r['shops'][:6])}{'…' if len(r['shops']) > 6 else ''}); median {r['rate']:.2f} fav/day, "
            f"favorites/views {r['fav_view']:.1%}.",
            f"- **Price:** median ${r['price']:.2f} (${r['price_low']:.2f}-${r['price_high']:.2f}); "
            f"{_pct(r['under5'])} under $5. Sale %: not in the API (Etsy returns the list price only).",
            f"- **Count:** " + (f"median {r['items']:,.0f} items named in the title" if r["items"] else
                               "no count in most titles") + f"; {_pct(r['bundle'])} sold as a bundle or set.",
            f"- **Thumbnail / images:** median {r['images']:.0f} listing images; {OBSERVED.get(m.key, 'see the best 2 below')}",
            f"- **Title formula:** median {r['title_len']:.0f} characters, {_pct(r['pipes'])} use \"|\" "
            f"separators, {_pct(r['editable'])} say editable / template, {_pct(r['seasonal'])} name an occasion.",
            f"- **Top tags:** {', '.join(r['top_tags'])}",
            f"- **Best 2:** " + "; ".join(f"[{w.shop}, {w.rate:.1f}/day, ${w.price:.2f}]({w.url})" for w in r["best"]),
            f"- **Our bot:** {'yes' if m.make == 'yes' else 'yes, after you make the art'}: {m.product}.",
            "",
        ]
    lines += ["## Skipped models", ""]
    lines += [f"- {r['model'].label}: {len(r['winners'])} winners. {r['model'].skip}." for r in stats
              if r["model"].make == "no"]
    lines += ["", f"The idea queue (top {len(ideas)}) is in `references/listing_queue.md`.", ""]
    return "\n".join(lines)


def queue_markdown(ideas: list[dict], today: dt.date) -> str:
    lines = [
        "# Listing queue",
        "",
        f"Built {today:%B %d, %Y} by `python -m bot.models_audit report` from `winning_models_audit.md`. The 9 PM "
        "task takes the next 2 unused ideas that pass the keyword check (Rule 7). Never copy their art, titles "
        "or text; build bigger and better in your own brand style.",
        "",
        "| # | Keyword | Competitor URL | Model | Art needed | Fav/day | Shop (sales) | Season | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, d in enumerate(ideas, 1):
        lines.append(f"| {i} | {d['keyword']} | {d['url']} | {d['model']} | {d['art']} | {d['rate']} | "
                     f"{d['shop']} ({d['shop_sales']:,}) | {d['season'] or '-'} | - |")
    return "\n".join(lines) + "\n"


def read_queue(path: Path = QUEUE) -> list[dict]:
    """The queue rows: keyword, url, model (in order)."""
    rows = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].isdigit():
            rows.append({"keyword": cells[1], "url": cells[2], "model": cells[3], "art": cells[4],
                         "status": cells[8] if len(cells) > 8 and cells[8] != "-" else ""})
    return rows


# What the thumbnails of each model's top winners show (looked at on the contact sheets in _work/models/).
OBSERVED: dict[str, str] = {
    "game": "one game card large (flat or held), a huge title (BINGO, Which Came First?), a count badge (5 boards, "
            "24 matchups), warm seasonal background.",
    "decor": "the finished decor in a real party scene (banner on a wall, tablescape), print-size badges "
             "(2 x 6 ft, printable at Walgreens).",
    "card": "lifestyle photo: the card held in a hand or on a cozy seasonal table; photo cards show a family photo.",
    "tag": "the tag tied on a wrapped gift (kraft paper, velvet ribbon), close-up, big script message.",
    "craft": "the finished 3D craft photographed, a huge count headline (30 Christmas Paper Trees), Color + B&W badge.",
    "kids": "bold rounded headline with a count (30 Paper Ball Crafts), cute characters, 'Color + B&W included'.",
    "coloring": "fanned line-art sheets with a big round count badge (60 coloring designs).",
    "invitation": "the invitation held in hands or on a styled table, 'Edit in Canva' corner badge.",
    "planner": "many pages fanned or stacked, a page-count banner (20 pages, 340 printable pages).",
    "bookmark": "a hand holding one bookmark over a grid of every design, a count banner (50 Christmas Bookmarks).",
    "business": "a bold flyer filled with real people photos, 'Editable in Canva' badge.",
    "png": "the design printed on a sweatshirt or tee (model or flat lay).",
    "classroom": "the posters as a gallery wall in a classroom.",
    "wallart": "the framed print in a bright room or held in hands.",
    "box": "assembled boxes styled with ribbons, a huge count (375 templates).",
    "paper": "papers stacked with a dark banner (100 PAGES, 300 DPI, commercial use).",
    "wrap": "wrapped treats in a styled seasonal scene.",
    "social": "a grid of filled posts on phone screens.",
}


OUR_SHOP_CACHE = PROJECT_ROOT / ".cache" / "etsy" / "our_shop.json"


def our_shop(client=None) -> dict | None:
    """Our shop's own public numbers (read-only); the last good answer is kept for days the API is unavailable."""
    try:
        from bot.etsy import EtsyClient
        client = client or EtsyClient()
        shop = client.shop_by_name(brand_name())
        listings = client.get(f"/shops/{shop['shop_id']}/listings/active", limit=100).get("results", [])
    except Exception:                                   # the report still works without it
        return json.loads(OUR_SHOP_CACHE.read_text(encoding="utf-8")) if OUR_SHOP_CACHE.is_file() else None
    prices = [x["price"]["amount"] / x["price"]["divisor"] for x in listings if x.get("price")]
    ours = dict(active=shop.get("listing_active_count", len(listings)), sales=shop.get("transaction_sold_count", 0),
                favorers=shop.get("num_favorers", 0), favorites=sum(x.get("num_favorers", 0) for x in listings),
                price=_median(prices, None), date=dt.date.today().isoformat())
    OUR_SHOP_CACHE.parent.mkdir(parents=True, exist_ok=True)
    OUR_SHOP_CACHE.write_text(json.dumps(ours), encoding="utf-8")
    return ours


def write_reports(today: dt.date | None = None) -> list[Path]:
    from bot.daily import used
    from bot.models_audit import CACHE, young_shops
    today = today or dt.date.today()
    shops = young_shops()
    listings = load(shops, CACHE)
    if not listings:
        raise FileNotFoundError("No cached shop listings: run `python -m bot.models_audit fetch` first.")
    from bot.models_audit import cached_images
    winners = sorted((x for x in listings if x.wins), key=lambda x: -x.rate)
    for w in winners:
        w.images = cached_images(w.listing_id).get("images", w.images)
    stats = model_stats(winners)
    ideas = queue(winners, used(), today)
    AUDIT.write_text(audit_markdown(listings, winners, stats, ideas, shops, our_shop(), today), encoding="utf-8")
    QUEUE.write_text(queue_markdown(ideas, today), encoding="utf-8")
    return [AUDIT, QUEUE]
