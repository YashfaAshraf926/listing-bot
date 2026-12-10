"""Debt Payoff Tracker listing images 02-10, in the approved thumbnail's Clean Slate style.

Same canvas (2000 x 1500 CSS px at 1.5x), fonts (Figtree + Jost), warm off-white background, gold kicker,
big centered title and the shop-name footer as image 01 (debt_tracker_listing.py). Each image has one message
and its own layout. Every picture of the product is a real render (debt_tracker_renders.py); every number on
an image comes from the Sample workbook or from dd.simulate, which the integration tests prove equal to it.
No platform names or logos (owner, Dec 4).
"""
from __future__ import annotations

from bot.config import brand_name

import dataclasses
import datetime as dt
import logging
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from bot.config import PROJECT_ROOT
from bot.generators.products import debt_tracker_data as dd
from bot.generators.products import debt_tracker_listing as thumb
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

W, H, MARGIN = thumb.W, thumb.H, thumb.MARGIN
TOP = 300                          # content starts below the title block
BOTTOM = 1356                      # content ends above the footer
INNER = W - 2 * MARGIN
BORDER = 4                         # the white frame around every render
GOLD, INK, MUTED = "B8934F", dd.INK, "5A6273"
FOOTER = brand_name().upper()
NAMES = ("02_Dashboard_Close_Up", "03_Payoff_Methods", "04_Debt_Free_Date", "05_Schedule_And_Log",
         "06_Color_Themes", "07_Thirty_Debts", "08_Coloring_Trackers", "09_How_It_Works", "10_What_You_Get")


# --- the numbers shown on the images ------------------------------------------------------------------------
def _month(start: dt.date, months: int) -> str:
    y, m = divmod(start.month - 1 + months, 12)
    return dt.date(start.year + y, m + 1, 1).strftime("%b %Y")


@dataclass(frozen=True)
class MethodResult:
    first: tuple[str, ...]
    debt_free: str
    interest: int


CUSTOM_EXAMPLE = {"Family Loan": 1, "Car Loan": 2}     # "pay back family first, then the car"


def method_results() -> dict[str, MethodResult]:
    """Snowball / Avalanche / Custom on the Sample's current balances with its $300 extra, as the workbook plans."""
    s = dd.build_sample()
    balances = dd.current_balances(s)
    first_month = dt.date(s.start.year, s.start.month + dd.SAMPLE_MONTHS_LOGGED, 1)   # the month after the log
    out = {}
    for method in (dd.SNOWBALL, dd.AVALANCHE, dd.CUSTOM):
        debts = [dataclasses.replace(d, custom_order=CUSTOM_EXAMPLE.get(d.name)) if method == dd.CUSTOM else d
                 for d in s.debts]
        sim = dd.simulate(debts, balances, method, s.extra)
        out[method] = MethodResult(tuple(s.debts[i].name for i in sim["order"][:3]),
                                   _month(first_month, sim["months_with_balance"]),
                                   round(sim["interest"]))
    return out


# --- page shell ------------------------------------------------------------------------------------------------
def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def crop(src: Path, box: tuple[float, float, float, float] | None, left: float, top: float, width: float,
         height: float | None = None, cls: str = "shot", style: str = "") -> str:
    """A real render (or the `box` part of it, in source pixels) placed at (left, top), `width` wide (the frame's
    border included, so the whole box shows)."""
    with Image.open(src) as im:
        sw, sh = im.size
    x0, y0, x1, y1 = box or (0, 0, sw, sh)
    k = (width - 2 * BORDER) / (x1 - x0)
    height = height if height is not None else (y1 - y0) * k + 2 * BORDER
    return (f'<div class="{cls} prod" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px;{style}">'
            f'<img src="{_uri(src)}" style="left:{-x0 * k}px;top:{-y0 * k}px;width:{sw * k}px"></div>')


def box(left: float, top: float, width: float, height: float, inner: str, cls: str = "card", style: str = "") -> str:
    return (f'<div class="{cls} prod" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px;{style}">'
            f'{inner}</div>')


def page(kicker: str, title: str, body: str) -> str:
    font = lambda name: _uri(thumb.FONTS / name)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Fig; src: url("{font('Figtree-ExtraBold.ttf')}"); font-weight: 800; }}
@font-face {{ font-family: Fig; src: url("{font('Figtree-Regular.ttf')}"); font-weight: 400; }}
@font-face {{ font-family: Jost; src: url("{font('Jost-Medium.ttf')}"); font-weight: 500; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ width: {W}px; height: {H}px; position: relative; overflow: hidden; background: #F7F6F2; font-family: Fig;
  color: #{INK}; }}
.kicker {{ position: absolute; top: 52px; left: {MARGIN}px; right: {MARGIN}px; white-space: nowrap; text-align: center; font-family: Jost; font-weight: 500;
  font-size: 42px; letter-spacing: .28em; padding-left: .28em; color: #{GOLD}; }}
h1 {{ position: absolute; top: 106px; left: {MARGIN}px; right: {MARGIN}px; white-space: nowrap; text-align: center; font-weight: 800; font-size: 128px;
  line-height: 1.08; letter-spacing: -.01em; }}
.footer {{ position: absolute; bottom: 72px; line-height: 1; left: {MARGIN}px; right: {MARGIN}px; text-align: center; font-family: Jost; font-weight: 500;
  font-size: 38px; letter-spacing: .4em; padding-left: .4em; color: #{GOLD}; }}
.shot, .card, .plain {{ position: absolute; overflow: hidden; }}
.shot {{ border-radius: 18px; background: #fff; border: {BORDER}px solid #fff; box-shadow: 0 10px 30px rgba(31,37,50,.14); }}
.shot img {{ position: absolute; }}
.card {{ border-radius: 24px; background: #fff; box-shadow: 0 8px 24px rgba(31,37,50,.10); padding: 30px 34px; }}
.plain {{ overflow: visible; }}
.k {{ font-weight: 800; font-size: 50px; line-height: 1.1; }}
.big {{ font-weight: 800; font-size: 88px; line-height: 1; }}
.s {{ font-weight: 400; font-size: 38px; line-height: 1.25; color: #{MUTED}; }}
.lab {{ font-family: Jost; font-weight: 500; font-size: 38px; letter-spacing: .12em; color: #{GOLD}; }}
.bar {{ height: 14px; border-radius: 7px; margin-bottom: 22px; }}
.num {{ width: 96px; height: 96px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 56px; border: 6px solid #fff; box-shadow: 0 6px 18px rgba(31,37,50,.14); }}
.chip {{ display: inline-flex; align-items: center; gap: 18px; height: 84px; padding: 0 36px; border-radius: 42px;
  background: #fff; box-shadow: 0 6px 18px rgba(31,37,50,.12); font-weight: 800; font-size: 46px; }}
.dot {{ width: 40px; height: 40px; border-radius: 50%; }}
.tick {{ display: flex; gap: 26px; align-items: flex-start; margin-bottom: 30px; }}
.tick i {{ flex: none; width: 56px; height: 56px; border-radius: 50%; background: #{dd.GOLD}; color: #fff;
  font-style: normal; font-weight: 800; font-size: 38px; display: flex; align-items: center; justify-content: center;
  margin-top: 2px; }}
</style></head><body>
<div class="kicker">{kicker}</div>
<h1>{title}</h1>
{body}
<div class="footer">{FOOTER}</div>
</body></html>"""


def callout(title: str, sub: str, colour: str, big: bool = False) -> str:
    size = ' style="font-size:58px"' if big else ""
    sub_size = ' style="font-size:44px;margin-top:8px"' if big else ""
    return (f'<div class="bar" style="background:#{colour}"></div><div class="k"{size}>{title}</div>'
            f'<div class="s"{sub_size}>{sub}</div>')


# --- the nine images ----------------------------------------------------------------------------------------------
def img_dashboard(r: dict[str, Path]) -> str:
    # the top of the Sample dashboard (title band, the five totals, progress bar, donuts), shown large
    x0, y0, x1, y1 = 100, 130, 3460, 1125
    shot = crop(r["dash_glacier"], (x0, y0, x1, y1), MARGIN, TOP, INNER)
    shot_h = (y1 - y0) * INNER / (x1 - x0)
    top = TOP + shot_h + 40
    cards = (("5 Live Totals", "Start + interest − paid = what is left", dd.GLACIER),
             ("Progress Bar", "See how far you have come", dd.BUTTER),
             ("Donut per Debt", "One chart for each of 30", dd.CORAL),
             ("Debt-Free Date", "Updates with every payment", dd.GOLD))
    gap = 32
    cw = (INNER - gap * 3) / 4
    body = shot + "".join(box(MARGIN + i * (cw + gap), top, cw, BOTTOM - top, callout(t, s, c, big=True),
                              style="padding-top:56px")
                          for i, (t, s, c) in enumerate(cards))
    return page("LIVE DASHBOARD", "See Your Progress at a Glance", body)


def img_methods(r: dict[str, Path]) -> str:
    res = method_results()
    cols = ((dd.SNOWBALL, "Snowball", "Smallest balance first", "Quick wins keep you going", dd.BUTTER),
            (dd.AVALANCHE, "Avalanche", "Highest interest first", "The least interest overall", "9DBBDD"),
            (dd.CUSTOM, "Custom", "Your own order", "Your priorities, like family first", dd.CORAL))
    gap = 40
    cw = (INNER - 2 * gap) / 3
    src = r["plan_inputs"]
    with Image.open(src) as im:
        sw, sh = im.size
    bx = (0, 340, sw, sh)                                  # the method dropdown and the extra payment
    strip_h = (bx[3] - bx[1]) * (INNER - 2 * BORDER) / sw + 2 * BORDER
    label_h = 64
    card_h = BOTTOM - TOP - strip_h - label_h - 30
    body = ""
    for i, (key, name, rule, best, colour) in enumerate(cols):
        m = res[key]
        first = "".join(f'<div class="s" style="color:#{INK};font-size:42px">{n + 1}. {d}</div>' for n, d in enumerate(m.first))
        inner = (f'<div style="margin:-30px -34px 0;padding:18px 34px;background:#{colour}">'
                 f'<div class="k" style="font-size:62px">{name}</div></div>'
                 f'<div><div class="k" style="font-size:48px">{rule}</div><div class="s" style="margin-top:4px">{best}</div></div>'
                 f'<div><div class="lab">PAYS FIRST</div><div style="margin-top:6px">{first}</div></div>'
                 f'<div style="display:flex;gap:30px"><div><div class="lab">DEBT-FREE</div>'
                 f'<div class="k" style="margin-top:4px;font-size:56px">{m.debt_free}</div></div>'
                 f'<div><div class="lab">INTEREST</div><div class="k" style="margin-top:4px;font-size:56px">${m.interest:,}</div></div></div>')
        body += box(MARGIN + i * (cw + gap), TOP, cw, card_h, inner,
                    style="display:flex;flex-direction:column;justify-content:space-between;padding-bottom:40px")
    strip_top = BOTTOM - strip_h
    body += (f'<div class="plain" style="left:{MARGIN}px;top:{strip_top - label_h}px;width:{INNER}px">'
             '<span class="lab">SWITCH WITH ONE DROPDOWN · SAMPLE: SAME 12 DEBTS, $300 EXTRA</span></div>')
    body += crop(src, bx, MARGIN, strip_top, INNER)
    return page("SNOWBALL · AVALANCHE · CUSTOM", "Pick Your Payoff Method", body)


def img_plan(r: dict[str, Path]) -> str:
    src = r["plan"]
    with Image.open(src) as im:
        sw, sh = im.size
    shot_h = BOTTOM - TOP
    shot_w = min(1400, shot_h * sw / sh)
    shot_h = shot_w * sh / sw
    y = TOP + (BOTTOM - TOP - shot_h) / 2
    body = crop(src, None, MARGIN, y, shot_w)
    stats = (("June 2029", "your debt-free date", dd.BUTTER), ("7 months", "sooner with $300 extra", "9DBBDD"),
             ("$1,715", "less interest with the extra", dd.CORAL), ("$8,911", "saved vs paying minimums", dd.GOLD))
    left = MARGIN + shot_w + 40
    cw = W - MARGIN - left
    gap = 26
    ch = (BOTTOM - TOP - 3 * gap) / 4
    for i, (big, sub, colour) in enumerate(stats):
        inner = (f'<div style="position:absolute;left:0;top:0;bottom:0;width:16px;background:#{colour}"></div>'
                 f'<div class="big" style="font-size:68px">{big}</div><div class="s" style="margin-top:8px">{sub}</div>')
        body += box(left, TOP + i * (ch + gap), cw, ch, inner,
                    style="padding:0 26px 0 46px;display:flex;flex-direction:column;justify-content:center")
    return page("EXTRA PAYMENT CALCULATOR", "Know Your Debt-Free Date", body)


def img_schedule(r: dict[str, Path]) -> str:
    body = crop(r["schedule"], None, MARGIN, TOP, INNER)
    with Image.open(r["schedule"]) as im:
        top = TOP + im.height * (INNER - 2 * BORDER) / im.width + 2 * BORDER + 34
    with Image.open(r["log"]) as im:
        lw, lh = im.size
    log_h = BOTTOM - top
    log_w = min(1180, (log_h - 2 * BORDER) * lw / lh + 2 * BORDER)
    body += crop(r["log"], None, MARGIN, top, log_w)
    left = MARGIN + log_w + 36
    cw = W - MARGIN - left
    gap = 28
    ch = (BOTTOM - top - gap) / 2
    body += box(left, top, cw, ch, callout("Schedule", "What to pay on each debt, month by month", dd.GLACIER))
    body += box(left, top + ch + gap, cw, ch, callout("Payment Log", "Log a payment: balances update", dd.CORAL))
    return page("PLAN EVERY MONTH", "Your Schedule &amp; Payment Log", body)


def img_themes(r: dict[str, Path]) -> str:
    # one row per theme: its name, then the top of its real dashboard (title band, the five totals, progress bar)
    bx = (100, 130, 3460, 690)
    label_w = 400
    shot_w = INNER - label_w - 30
    row_h = (bx[3] - bx[1]) * (shot_w - 2 * BORDER) / (bx[2] - bx[0]) + 2 * BORDER
    gap = 26
    note_top = TOP + 3 * row_h + 3 * gap
    note_h = BOTTOM - note_top
    page_w = 440
    body = box(MARGIN, note_top, INNER - 3 * page_w - 3 * 26, note_h,
               '<div class="k" style="font-size:50px">Same 3 colors in the bonus PDF</div>'
               '<div class="s">Every color: blank, sample, all features</div>',
               style="display:flex;flex-direction:column;justify-content:center;padding:0 40px")
    for i, t in enumerate(dd.THEMES):
        src = r[f"pdf_{t.key}_1"]
        bh = 430                                            # the page top: flowers and title, above the first line
        bw = bh * (page_w - 2 * BORDER) / (note_h - 2 * BORDER)
        body += crop(src, (722 - bw / 2, 10, 722 + bw / 2, 10 + bh), W - MARGIN - (3 - i) * page_w - (2 - i) * 26,
                     note_top, page_w)
    for i, t in enumerate(dd.THEMES):
        top = TOP + i * (row_h + gap)
        first, second = t.name.split()
        body += box(MARGIN, top, label_w, row_h,
                    f'<div class="dot" style="width:56px;height:56px;background:#{t.band};margin-bottom:14px"></div>'
                    f'<div class="k" style="font-size:58px">{first}<br>{second}</div>',
                    style="display:flex;flex-direction:column;justify-content:center;padding:0 40px")
        body += crop(r[f"dash_{t.key}"], bx, W - MARGIN - shot_w, top, shot_w)
    return page("3 COLOR THEMES INCLUDED", "Choose Your Color", body)


def img_debts(r: dict[str, Path]) -> str:
    src = r["debts"]
    with Image.open(src) as im:
        sw, sh = im.size
    shot_h = BOTTOM - TOP
    shot_w = shot_h * sw / sh
    body = crop(src, None, MARGIN, TOP, shot_w)
    left = MARGIN + shot_w + 36
    cw = W - MARGIN - left
    items = (("30 Rows", "Cards, loans, medical, family", dd.BUTTER),
             ("Payoff Month", "Shown for each debt", "9DBBDD"),
             ("Any Currency", "Type your symbol once", dd.CORAL))
    gap = 28
    ch = (BOTTOM - TOP - 2 * gap) / 3
    for i, (t, s, c) in enumerate(items):
        body += box(left, TOP + i * (ch + gap), cw, ch, callout(t, s, c))
    return page("ONE LIST FOR EVERYTHING YOU OWE", "Track Up to 30 Debts", body)


def img_printables(r: dict[str, Path]) -> str:
    picks = (("glacier", 1), ("butter", 3), ("coral", 2), ("butter", 4), ("coral", 5), ("glacier", 6))
    gap = 26
    ph = (BOTTOM - TOP - gap) / 2
    pw = ph * 1445 / 1870
    body = ""
    for i, (theme, n) in enumerate(picks):
        row, col = divmod(i, 3)
        body += crop(r[f"pdf_{theme}_{n}"], None, MARGIN + col * (pw + gap), TOP + row * (ph + gap), pw)
    left = MARGIN + 3 * pw + 2 * gap + 40
    cw = W - MARGIN - left
    items = (("Thermometers", "Color a section per payment", dd.CORAL),
             ("50 &amp; 100 Circles", "Watch every step add up", "9DBBDD"),
             ("Checklists", "Monthly and yearly bill lists", dd.BUTTER),
             ("Letter + A4", "6 pages in all 3 colors", dd.GOLD))
    gap2 = 24
    ch = (BOTTOM - TOP - 3 * gap2) / 4
    for i, (t, s, c) in enumerate(items):
        body += box(left, TOP + i * (ch + gap2), cw, ch, callout(t, s, c), style="padding:24px 30px")
    return page("BONUS PRINTABLE PDF", "Color Your Way Debt-Free", body)


def img_steps(r: dict[str, Path]) -> str:
    # one row per step: a number and what to do, then the real tab where you do it
    with Image.open(r["debts"]) as im:
        dw = im.width
    # source boxes end on a row line (measured on the renders: Debts rows 55.7 px, Log rows 45 px)
    steps = (("Add your debts", "Name, balance, APR, minimum", r["debts"], (0, 288, 1313, 663), dd.BUTTER),
             ("Pick a method", "Snowball, Avalanche or Custom", r["plan"], (0, 345, 2600, None), "9DBBDD"),
             ("Log payments", "Balances and dates update", r["log"], (0, None, 2000, 855.5), dd.CORAL))
    gap = 34
    row_h = (BOTTOM - TOP - 2 * gap) / 3
    ratio = (1313 - 0) / (663 - 288)                         # every frame has the Debts crop's shape
    shot_w = (row_h - 2 * BORDER) * ratio + 2 * BORDER
    body = ""
    for i, (title, sub, src, (x0, y0, x1, y1), colour) in enumerate(steps):
        top = TOP + i * (row_h + gap)
        height = (x1 - x0) / ratio
        y0, y1 = (y0, y0 + height) if y1 is None else (y1 - height, y1)
        body += box(MARGIN, top, INNER - shot_w - 30, row_h,
                    f'<div style="display:flex;gap:30px;align-items:center"><div class="num" style="background:#{colour}">'
                    f'{i + 1}</div><div><div class="k" style="font-size:54px">{title}</div>'
                    f'<div class="s">{sub}</div></div></div>',
                    style="display:flex;align-items:center;padding:0 34px")
        body += crop(src, (x0, y0, x1, y1), W - MARGIN - shot_w, top, shot_w)
    return page("EASY TO START", "How It Works in 3 Steps", body)


def img_contents(r: dict[str, Path]) -> str:
    # left: the three workbooks fanned, and three printable pages; right: the checklist
    lw = 1060
    dash_w = 820
    step = 70
    bx = (60, 80, 3540, 1960)
    body = ""
    for i, t in enumerate(dd.THEMES):
        body += crop(r[f"dash_{t.key}"], bx, MARGIN + i * (lw - dash_w) / 2, TOP + i * step, dash_w)
    dash_bottom = TOP + 2 * step + (bx[3] - bx[1]) * (dash_w - 2 * BORDER) / (bx[2] - bx[0]) + 2 * BORDER
    gap = 16
    ph = BOTTOM - dash_bottom - 30
    pw = (ph - 2 * BORDER) * 1445 / 1870 + 2 * BORDER
    picks = (("glacier", 1), ("butter", 3), ("coral", 5))
    x0 = MARGIN + (lw - (3 * pw + 2 * gap)) / 2
    for i, (theme, n) in enumerate(picks):
        body += crop(r[f"pdf_{theme}_{n}"], None, x0 + i * (pw + gap), dash_bottom + 30, pw)
    items = ("3 spreadsheets: Glacier Blue, Butter Yellow, Soft Coral",
             "Blank + filled sample of each",
             "7 tabs with a Start Here guide",
             "Online copy links for each color",
             "Bonus coloring tracker PDF: Letter + A4",
             "Hi-res sample dashboard image")
    left = MARGIN + lw + 50
    ticks = "".join(f'<div class="tick"><i>✓</i><div class="k" style="font-size:46px">{t}</div></div>' for t in items)
    body += box(left, TOP, W - MARGIN - left, BOTTOM - TOP, ticks,
                style="padding:0 40px;display:flex;flex-direction:column;justify-content:center")
    return page("INSTANT DOWNLOAD", "Everything You Get", body)


BUILDERS = (img_dashboard, img_methods, img_plan, img_schedule, img_themes, img_debts, img_printables, img_steps,
            img_contents)


# --- render + Quality Gate --------------------------------------------------------------------------------------
GATE_JS = """() => {
  const boxes = [...document.querySelectorAll('.prod')].map(e => { const r = e.getBoundingClientRect();
    return [r.left, r.top, r.right, r.bottom]; });
  const sizes = [...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(
    n => n.nodeType === 3 && n.textContent.trim())).map(e => [e.textContent.trim().slice(0, 40),
    parseFloat(getComputedStyle(e).fontSize)]);
  const over = [...document.querySelectorAll('.card, .plain')].filter(
    e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).concat(
    [...document.querySelectorAll('h1, .kicker')].filter(e => e.scrollWidth > e.clientWidth + 1)).map(
    e => e.textContent.slice(0, 40));
  const out = [...document.querySelectorAll('.prod, h1, .kicker, .footer')].filter(e => { const r = e.getBoundingClientRect();
    return r.left < 71.5 || r.right > %d.5 || r.bottom > %d.5 || r.top < 0; }).map(e => e.className);
  return {boxes, sizes, over, out};
}""" % (W - MARGIN, H - MARGIN + 2)


def build_gallery(folder: Path, renders: dict[str, Path]) -> list[Path]:
    layout = ProductFolder(folder)
    work = folder / "_work" / "gallery"
    work.mkdir(parents=True, exist_ok=True)
    layout.images_dir.mkdir(parents=True, exist_ok=True)
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")            # PLAYWRIGHT_BROWSERS_PATH (the browser lives on F:)
    outputs, problems = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page_ = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=thumb.SCALE)
        for name, build in zip(NAMES, BUILDERS):
            html_file = work / f"{name}.html"
            html_file.write_text(build(renders), encoding="utf-8")
            page_.goto(html_file.resolve().as_uri(), wait_until="load")
            page_.evaluate("document.fonts.ready")
            info = page_.evaluate(GATE_JS)
            out = layout.images_dir / f"{name}.png"
            page_.screenshot(path=str(out), full_page=False)
            keys = [thumb.Key(t, px) for t, px in info["sizes"]]
            result = thumb.gate(out, TOP - 20, [tuple(b) for b in info["boxes"]], tuple(keys))
            for text in info["over"]:
                result["problems"].append(f"text overflows its box: '{text}'")
            if info["out"]:
                result["problems"].append(f"elements outside the 72 px margins: {info['out']}")
            log.info("%s Quality Gate: %s", name, {k: v for k, v in result.items() if k != "problems"})
            problems += [f"{name}: {p}" for p in result["problems"]]
            Image.open(out).resize((300, 225), Image.LANCZOS).save(work / f"{name}_300.png")
            outputs.append(out)
        browser.close()
    if problems:
        raise ValueError("Listing images Quality Gate:\n" + "\n".join(problems))
    return outputs


# --- video + command line -------------------------------------------------------------------------------------
VIDEO_IMAGES = (1, 2, 3, 4, 6, 8, 10)          # 7 cards: 6 x 1.3 s + 1.9 s hold = 9.7 s (Etsy: 5-15 s, config 8-10)
VIDEO_BACKGROUND = "F7F6F2"                    # the listing images' own background


def build_listing_video(folder: Path, config) -> Path:
    from bot.video import ShotSource, build_video
    layout = ProductFolder(folder)
    by_number = {int(p.name[:2]): p for p in layout.listing_images()}
    missing = [n for n in VIDEO_IMAGES if n not in by_number]
    if missing:
        raise ValueError(f"Listing images missing for the video: {missing}")
    return build_video([ShotSource(by_number[n]) for n in VIDEO_IMAGES], layout.video, config.video,
                       background=VIDEO_BACKGROUND)


def main(argv: list[str] | None = None) -> int:
    import argparse
    from bot.config import load_config
    from bot.generators.products.debt_tracker_renders import build_renders
    from bot.libreoffice import LibreOffice
    parser = argparse.ArgumentParser(description="Debt Payoff Tracker listing images 02-10 and the video")
    parser.add_argument("stage", choices=("images", "video", "all"))
    parser.add_argument("--folder", default=str(PROJECT_ROOT / "output" / "Debt Payoff Tracker"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = load_config()
    folder = Path(args.folder)
    if args.stage in ("images", "all"):
        renders = build_renders(folder, LibreOffice.from_config(config))
        for path in build_gallery(folder, renders):
            print(path)
    if args.stage in ("video", "all"):
        print(build_listing_video(folder, config))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
