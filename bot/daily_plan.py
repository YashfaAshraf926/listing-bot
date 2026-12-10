"""The daily system: 2 listings a day from references/listing_queue.md.

9 PM  `python -m bot.daily plan-night`: the next 2 queue ideas that pass the keyword check (Rule 7) ->
      references/next_day_plan.md (ready image prompts: file names, aspect ratios, exact folder) and
      data/next_day_plan.json (read by the 3 PM run); notification "Tomorrow's art list is ready".
3 PM  `python -m bot.daily afternoon`: for each planned listing whose art is all in assets/<slug>/, start
      Claude Code headless (the bundled claude.exe, limited to the allow-list in .claude/settings.json) to
      build the product and its preview (thumbnail + 2 images), then stop for the owner's OK. Missing art:
      a notification naming the files, nothing built. Logs to logs/afternoon_YYYY-MM-DD.txt.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from bot.config import PROJECT_ROOT
from bot.etsy import EtsyError
from bot.models_report import read_queue
from bot.models_taxonomy import MODELS, OTHER, Art, photo_art, season, varied

log = logging.getLogger(__name__)

PLAN_MD = PROJECT_ROOT / "references" / "next_day_plan.md"
PLAN_JSON = PROJECT_ROOT / "data" / "next_day_plan.json"
QUEUE_MD = PROJECT_ROOT / "references" / "listing_queue.md"
DONE = "✔ done"                                       # the queue's Status cell of a finished listing
ASSETS = PROJECT_ROOT / "assets"
LOGS = PROJECT_ROOT / "logs"
OUTPUT = PROJECT_ROOT / "output"
PER_DAY = 2
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")
BUILD_TIMEOUT_S = 4 * 3600
LATE_RUN_UNTIL_HOUR = 12               # a night run that starts before noon is a late run for the same day
# Rule 7 keyword check
MAX_COMPETITION, MIN_FAV_RATE, MIN_AVG_PRICE, SEASON_MIN_WEEKS = 50_000, 0.01, 2.0, 6


# ---------------------------------------------------------------- keyword check (Rule 7)
def keyword_check(keyword: str, client, today: dt.date | None = None) -> dict:
    """Etsy API competition, favorites/views and price of the top 25 results, and the season rule."""
    from bot.daily import _cached
    found = _cached(f"search_{keyword}", lambda: client.get("/listings/active", keywords=keyword, limit=25))
    listings = found.get("results", [])
    views = sum(x.get("views") or 0 for x in listings)
    favs = sum(x.get("num_favorers") or 0 for x in listings)
    priced = [x["price"] for x in listings if x.get("price")]
    usd = [p for p in priced if p.get("currency_code") == "USD"] or priced
    prices = [p["amount"] / max(1, p["divisor"]) for p in usd]
    occasion = season(keyword, today)
    numbers = {"competition": found.get("count", 0), "fav_rate": round(favs / views, 4) if views else 0.0,
               "avg_views": round(views / len(listings)) if listings else 0,
               "avg_price": round(sum(prices) / len(prices), 2) if prices else 0.0,
               "season": f"{occasion[0]}, {occasion[1]} weeks away" if occasion else "evergreen"}
    checks = {"competition": numbers["competition"] < MAX_COMPETITION, "fav_rate": numbers["fav_rate"] > MIN_FAV_RATE,
              "avg_price": numbers["avg_price"] > MIN_AVG_PRICE,
              "season": occasion is None or occasion[1] >= SEASON_MIN_WEEKS}
    return {"keyword": keyword, "numbers": numbers, "checks": checks, "ok": all(checks.values())}


def check_lines(result: dict) -> list[str]:
    if result.get("no_variant"):
        return ["✘ no nano variant (Rule 8) passed"]
    if result.get("pending"):
        return [f"– pending: the Etsy API did not answer ({result['pending']}); the 3 PM run checks it first"]
    n, c = result["numbers"], result["checks"]
    if "views" in n:                   # Rule 8 nano check
        from bot import keyword_variants as kv
        labels = {"nano": f"{n['words']} words (4-6)",
                  "competition": f"Etsy competition {n['competition']:,} (< {kv.MAX_COMPETITION:,})",
                  "views": f"avg views {n['views']:,} (≥ {kv.MIN_VIEWS}, first 100 results)",
                  "fav_rate": f"favorites/views {n['fav_rate']:.1%} (> 1%)",
                  "avg_price": f"avg price ${n['avg_price']:.2f} (> $2)",
                  "season": f"season: {n['season']}",
                  "proof": f"proof it sells: {n['proof'] if n['proof'] is not None else '–'}/10 of the top 10 "
                           f"(≥ {kv.PROOF_MIN})"}
        return [f"{'✔' if c.get(k) else '✘'} {labels[k]}" for k in labels]
    labels = {"competition": f"Etsy API competition {n['competition']:,} (< {MAX_COMPETITION:,})",
              "fav_rate": f"Avg favorites/views {n['fav_rate']:.1%} (> {MIN_FAV_RATE:.0%})",
              "avg_price": f"Avg price ${n['avg_price']:.2f} (> ${MIN_AVG_PRICE:g})",
              "season": f"Season: {n['season']} (one-occasion keywords need {SEASON_MIN_WEEKS}+ weeks)"}
    return [f"{'✔' if c[k] else '✘'} {labels[k]}" for k in labels]


# ---------------------------------------------------------------- the plan
@dataclass(frozen=True)
class Planned:
    keyword: str
    url: str
    model: str
    product: str           # output folder name (Title Case)
    slug: str              # assets/<slug>/
    art: tuple[Art, ...]
    check: dict

    @property
    def assets_dir(self) -> Path:
        return ASSETS / self.slug


def product_name(keyword: str) -> str:
    return " ".join(w if w.isupper() else w[:1].upper() + w[1:] for w in keyword.split())


def slug(keyword: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", keyword.lower()).strip("-")


def art_for(keyword: str, model_key: str) -> tuple[Art, ...]:
    model = next((m for m in MODELS if m.key == model_key), OTHER)
    editable = bool(re.search(r"slides|sheets|docs|word|editable", model.product, re.IGNORECASE))
    art = photo_art(keyword, editable, model.photos) + varied(model.art)
    return tuple(Art(a.name, a.ratio, a.prompt.format(theme=keyword)) for a in art)


def built_keywords(output: Path = OUTPUT) -> set[str]:
    return {p.name.lower() for p in output.iterdir() if p.is_dir()} if output.is_dir() else set()


def nano_pick(keyword: str, url: str, client, today: dt.date | None = None) -> tuple[str | None, dict]:
    """The idea's nano keyword (Rule 8, bot/keyword_variants.py): the saved comparison, or a new one."""
    from bot import keyword_variants as kv
    result = kv.for_keyword(keyword)
    if result is None or result.get("pending"):
        result = kv.compare(keyword, url, client, today)
        kv.save(result)
    return result.get("picked"), result


def choose(client, taken: set[str], today: dt.date | None = None, count: int = PER_DAY,
           queue: list[dict] | None = None, on_fail=None, variants: bool = False) -> tuple[list[Planned], list[dict]]:
    """The next `count` queue ideas that pass the keyword check; failures are returned (and passed to on_fail).
    With `variants` (Rule 8, the 9 PM task), each idea is planned under its best nano keyword, checked by the
    nano check; never a 1-3 word head term."""
    picked, failed = [], []
    for idea in queue if queue is not None else read_queue():
        if len(picked) == count:
            break
        keyword = idea["keyword"].strip()
        if idea.get("status", "").startswith(("✔", "✘")) or keyword.lower() in taken or product_name(keyword).lower() in taken:
            continue
        if variants:
            try:
                better, comparison = nano_pick(keyword, idea["url"], client, today)
            except (EtsyError, ValueError) as exc:
                log.warning("Variants not checked for %s: %s", keyword, exc)
                better, comparison = None, {"pending": True}
            if better is None and not comparison.get("pending"):
                failed.append({"keyword": keyword, "pending": None, "ok": False, "no_variant": True})
                continue
            keyword = better or keyword
            if keyword.lower() in taken or product_name(keyword).lower() in taken:
                continue
        try:
            if variants:
                from bot import keyword_variants as kv
                result = kv.nano_check(keyword, client, today)
            else:
                result = keyword_check(keyword, client, today)
        except EtsyError as exc:               # API down or daily limit used: plan it, the 3 PM run checks it
            log.warning("Keyword check pending for %s: %s", keyword, exc)
            result = {"keyword": keyword, "pending": str(exc), "ok": None}
        if result["ok"] is False:
            failed.append(result)
            if on_fail:
                on_fail(keyword)
            continue
        picked.append(Planned(keyword, idea["url"], idea["model"], product_name(keyword), slug(keyword),
                              art_for(keyword, idea["model"]), result))
    return picked, failed


def plan_markdown(plan: list[Planned], failed: list[dict], for_day: dt.date) -> str:
    from bot import keyword_variants as kv
    lines = [f"# Plan for {for_day:%A, %B %d, %Y}: {len(plan)} listing(s)", "",
             "Made by the 9 PM task from `references/listing_queue.md`. Make the art below with your image tool, "
             "download each image and save it under the **exact file name** in the **exact folder** shown "
             "(.png or .jpg are both fine). At 3 PM the bot builds every listing whose art is complete.", ""]
    if not plan:
        lines += ["**No idea passed the keyword check tonight.** The queue needs a refresh: "
                  "`python -m bot.models_audit fetch` then `report`.", ""]
    for i, p in enumerate(plan, 1):
        model = next((m for m in MODELS if m.key == p.model), OTHER)
        lines += [f"## {i}. {p.product}", "",
                  f"- **Keyword:** {p.keyword}",
                  f"- **Competitor (benchmark):** {p.url}",
                  f"- **Model:** {model.label}: {model.product or '-'}",
                  *([f"- **Owner's rules:** {kv.owner_notes(p.url)}"] if kv.owner_notes(p.url) else []),
                  f"- **Keyword check (Rule 7):** " + " · ".join(check_lines(p.check)),
                  f"- **Save the art in:** `assets\{p.slug}\`",
                  ""]
        comparison = kv.for_keyword(p.keyword)
        if comparison and comparison.get("rows"):
            lines += ["**Nano keyword variants (Rule 8):**", "", *kv.table(comparison), ""]
            if comparison.get("picked"):
                s = kv.seo(comparison)
                lines += [f"- **Title starts with:** {s['title']}",
                          f"- **13 tags:** " + ", ".join(s["tags"]),
                          f"- **Description first line:** {s['first_line']}", ""]
        lines += ["| File | Aspect ratio | Use |", "|---|---|---|"]
        for a in p.art:
            use = "photo mockup background (our real pages are placed on it)" if a.name.startswith("m") else "product art"
            lines.append(f"| `{a.name}.png` | {a.ratio} | {use} |")
        lines.append("")
        for a in p.art:
            lines += [f"**{a.name}.png** ({a.ratio}), save as `assets\\{p.slug}\\{a.name}.png`", "", "```",
                      f"{a.prompt} Aspect ratio {a.ratio}.", "```", ""]
    if failed:
        lines += ["## Skipped tonight (failed the keyword check)", ""]
        lines += [f"- {f['keyword']}: " + "; ".join(l for l in check_lines(f) if l.startswith("✘")) for f in failed]
        lines.append("")
    return "\n".join(lines)


def _read_plan(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def locked_for(day: dt.date | None = None, plan_path: Path | None = None) -> bool:
    """True while the owner's locked (chat-approved) plan still holds a listing that is not done. `mark_done`
    takes each finished listing out and clears the lock when none is left. The date does not matter: the 9 PM
    task never replaces a locked plan, it only rolls it forward to the next day (`roll_forward`)."""
    saved = _read_plan(plan_path or PLAN_JSON)
    return bool(saved and saved.get("locked") and saved.get("listings"))


def roll_forward(for_day: dt.date, plan_path: Path | None = None, md_path: Path | None = None) -> None:
    """A locked plan from an earlier day becomes the plan for `for_day`, so the 3 PM run still finds it."""
    path = plan_path or PLAN_JSON
    saved = _read_plan(path)
    if not saved or saved.get("for", "") >= for_day.isoformat():
        return
    saved["for"] = for_day.isoformat()
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
    md = md_path or PLAN_MD
    if md.is_file():
        text = md.read_text(encoding="utf-8")
        text = re.sub(r"^# Plan for [^:]+:", f"# Plan for {for_day:%A, %B %d, %Y}:", text, count=1)
        md.write_text(text, encoding="utf-8")


def _mark_queue_row(keyword: str, status: str, path: Path) -> bool:
    """Set the Status cell of `keyword`'s queue row (the column is added to the table when missing)."""
    if not path.is_file():
        return False
    found, out = False, []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) >= 8:
            if cells[0] == "#":
                cells[8:] = ["Status"]
            elif set("".join(cells)) <= set("-: "):
                cells[8:] = ["---"]
            elif cells[0].isdigit():
                cells[8:] = [cells[8] if len(cells) > 8 else "-"]
                if cells[1].lower() == keyword.lower() and not cells[8].startswith(DONE):
                    cells[8], found = status, True
            line = "| " + " | ".join(cells) + " |"
        out.append(line)
    if found:
        path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return found


def mark_done(keyword: str, today: dt.date | None = None, queue_path: Path | None = None,
              plan_path: Path | None = None) -> list[str]:
    """A listing is finished: mark its keyword used, its queue row done, and take it out of the saved plan.
    A locked plan with nothing left loses its lock, so the 9 PM task plans the next ideas."""
    from bot.daily import mark_used, used
    keyword = keyword.strip()
    if not keyword:
        raise ValueError("mark_done needs a keyword")
    today = today or dt.date.today()
    lines = []
    if keyword.lower() not in used():
        mark_used(keyword)
        lines.append(f"marked used: {keyword}")
    if _mark_queue_row(keyword, f"{DONE} {today:%b %d}", queue_path or QUEUE_MD):
        lines.append(f"queue row marked done: {keyword}")
    path = plan_path or PLAN_JSON
    saved = _read_plan(path)
    if saved:
        kept = [l for l in saved.get("listings", []) if l["keyword"].lower() != keyword.lower()]
        changed = len(kept) != len(saved.get("listings", []))
        saved["listings"] = kept
        if saved.get("locked") and not kept:           # nothing left to keep: let the 9 PM task plan again
            del saved["locked"]
            changed = True
            lines.append("plan lock cleared: the 9 PM task plans new ideas")
        if changed:
            path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
            lines.append(f"removed from the plan for {saved.get('for')}: {keyword}")
    return lines or [f"{keyword}: already done"]


def plan_day(now: dt.datetime) -> dt.date:
    """The day a night run plans for: tomorrow, or today when the 9 PM run starts late, after midnight
    (the PC was off or asleep at 9 PM and Windows ran the missed task before noon)."""
    return now.date() if now.hour < LATE_RUN_UNTIL_HOUR else now.date() + dt.timedelta(days=1)


def plan_night(client, today: dt.date | None = None, send=None, mark_failed=None, variants: bool = False,
               now: dt.datetime | None = None) -> Path:
    """`today` (tests) means an evening run on that day; otherwise the clock decides (`plan_day`)."""
    from bot.daily import mark_used, notify, used
    if today is not None:
        for_day = today + dt.timedelta(days=1)
    else:
        now = now or dt.datetime.now()
        today, for_day = now.date(), plan_day(now)
    saved = _read_plan(PLAN_JSON)
    if for_day == today and saved and saved.get("for") == today.isoformat() and saved.get("listings"):
        log.info("Late night run: today's plan (%s) is kept, not replaced", today)   # it has not been built yet
        (send or notify)("Today's art list is kept (the night plan ran late)")
        return PLAN_MD
    if locked_for(for_day):                    # the owner's chat-approved plan: kept until its listings are done
        roll_forward(for_day)
        log.info("Plan locked by the owner; kept for %s, not replaced", for_day)
        (send or notify)("Tomorrow's art list is ready (your plan is kept)")
        return PLAN_MD
    plan, failed = choose(client, used() | built_keywords(), today, on_fail=mark_failed or mark_used,
                          variants=variants)
    for p in plan:                             # the exact folders the owner saves the art in
        p.assets_dir.mkdir(parents=True, exist_ok=True)
    PLAN_MD.write_text(plan_markdown(plan, failed, for_day), encoding="utf-8")
    PLAN_JSON.parent.mkdir(parents=True, exist_ok=True)
    from bot.keyword_variants import owner_notes
    listings = []
    for p in plan:
        listing = {"keyword": p.keyword, "url": p.url, "model": p.model, "product": p.product, "slug": p.slug,
                   "art": [a.name for a in p.art], "check": p.check}
        if owner_notes(p.url):                 # the owner's standing rules for this idea reach the 3 PM build
            listing["owner_spec"] = owner_notes(p.url)
        listings.append(listing)
    PLAN_JSON.write_text(json.dumps({"for": for_day.isoformat(), "listings": listings}, indent=2), encoding="utf-8")
    (send or notify)("Tomorrow's art list is ready" if plan else "No idea passed the keyword check: refresh the queue")
    return PLAN_MD


# ---------------------------------------------------------------- 3 PM
def art_present(folder: Path, name: str) -> bool:
    """`name` saved with any image extension (also 'm1.png.jpg', as image tools download it)."""
    if not folder.is_dir():
        return False
    stem = name.lower()
    return any(f.is_file() and f.suffix.lower() in IMAGE_EXT and
               (f.stem.lower() == stem or f.name.lower().startswith(stem + ".")) for f in folder.iterdir())


def missing_art(listing: dict, assets: Path = ASSETS) -> list[str]:
    return [n for n in listing["art"] if not art_present(assets / listing["slug"], n)]


def build_prompt(listing: dict) -> str:
    return (f"Daily listing: {listing['keyword']} | {listing['url']}\n"
            f"This is a planned idea from references/next_day_plan.md (model: {listing['model']}). The owner's art "
            f"and photo mockup backgrounds are in assets/{listing['slug']}/ ({', '.join(listing['art'])}). "
            "Follow CLAUDE.md exactly (DAILY SYSTEM, Rules 1-7, build rules R1-R6). Product folder name: "
            f"\"{listing['product']}\". R6 preview first: build the source files and listing images 01-03 only "
            "(thumbnail + 2 images), write DAILY_REPORT.md, commit, then STOP. Never ask the owner anything."
            + (f"\nOwner's product spec (build exactly this): {listing['owner_spec']}" if listing.get("owner_spec") else ""))


def claude_exe() -> Path | None:
    """The Claude Code binary bundled with the editor extension (newest), or LISTING_BOT_CLAUDE_EXE."""
    override = os.environ.get("LISTING_BOT_CLAUDE_EXE", "").strip()
    if override:
        return Path(override) if Path(override).is_file() else None
    home = Path.home()
    found = [p for base in (".cursor", ".vscode") for p in
             (home / base / "extensions").glob("anthropic.claude-code-*/resources/native-binary/claude.exe")]
    return max(found, key=lambda p: p.stat().st_mtime) if found else None


def run_claude(prompt: str, log_file: Path) -> int:
    exe = claude_exe()
    if not exe:
        raise FileNotFoundError("Claude Code (claude.exe) not found: set LISTING_BOT_CLAUDE_EXE in .env.")
    with log_file.open("a", encoding="utf-8") as out:
        out.write(f"\n=== {dt.datetime.now():%H:%M:%S} claude -p ===\n{prompt}\n")
        out.flush()
        done = subprocess.run([str(exe), "-p", prompt, "--output-format", "text"], cwd=PROJECT_ROOT, stdout=out,
                              stderr=subprocess.STDOUT, timeout=BUILD_TIMEOUT_S, check=False)
    return done.returncode


def afternoon(today: dt.date | None = None, dry_run: bool = False, run=None, send=None,
              plan_path: Path = PLAN_JSON, assets: Path = ASSETS, logs: Path = LOGS, client=None) -> list[str]:
    """The 3 PM run. Returns one status line per planned listing."""
    from bot.daily import notify
    send = send or notify
    run = run or run_claude
    today = today or dt.date.today()
    logs.mkdir(parents=True, exist_ok=True)
    log_file = logs / f"afternoon_{today}.txt"
    if not plan_path.is_file():
        send("No plan for today: the 9 PM task did not run")
        return ["No plan file."]
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("for") != today.isoformat():
        send(f"No plan for today (the plan is for {plan.get('for')})")
        return [f"The plan is for {plan.get('for')}, not {today}."]
    lines, built, waiting = [], 0, []
    from bot.daily import used
    started = used()
    for listing in plan["listings"]:
        if listing["keyword"].lower() in started:          # marked used: built (or being built) in chat already
            lines.append(f"✔ {listing['keyword']}: already built or in progress (marked used); skipped")
            continue
        if listing.get("rule8_exception") and not listing.get("owner_ok"):   # Rule 8: the owner decides first
            lines.append(f"✘ {listing['keyword']}: Rule 8 exception waiting for the owner's OK "
                         f"({listing['rule8_exception']}); not built")
            waiting.append(f"{listing['keyword']}: your OK for the keyword (Rule 8 exception)")
            continue
        missing = missing_art(listing, assets)
        if missing:
            waiting.append(f"{listing['keyword']}: {', '.join(m + '.png' for m in missing)}")
            lines.append(f"✘ {listing['keyword']}: art missing in assets\\{listing['slug']}: {', '.join(missing)}")
            continue
        if listing["check"].get("pending"):            # 9 PM could not reach the API: check before building
            try:
                from bot.etsy import EtsyClient
                from bot import keyword_variants as kv
                check = kv.nano_check if kv.is_nano(listing["keyword"]) else keyword_check
                listing["check"] = check(listing["keyword"], client or EtsyClient(), today)
            except EtsyError as exc:
                lines.append(f"✘ {listing['keyword']}: keyword check still not possible ({exc}); not built")
                waiting.append(f"{listing['keyword']}: keyword check (Etsy API)")
                continue
            if not listing["check"]["ok"]:
                lines.append(f"✘ {listing['keyword']}: failed the keyword check: "
                             + "; ".join(l for l in check_lines(listing["check"]) if l.startswith("✘")))
                continue
        if dry_run:
            lines.append(f"✔ {listing['keyword']}: art complete, would build now")
            continue
        try:
            code = run(build_prompt(listing), log_file)
        except (OSError, subprocess.TimeoutExpired) as exc:
            lines.append(f"✘ {listing['keyword']}: build did not run: {exc}")
            continue
        built += code == 0
        lines.append(f"{'✔' if code == 0 else '✘'} {listing['keyword']}: build finished (exit {code})")
    with log_file.open("a", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")
    if waiting:
        send("Not built, missing: " + " | ".join(waiting))
    if built:
        send(f"{built} preview{'s' if built != 1 else ''} ready")
    return lines
