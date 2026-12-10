"""Debt Payoff Tracker listing image 01 (Rule 13 draft): the owner's layout reference, with our REAL dashboard.

Layout (owner's assets/debt-payoff-tracker/layout-reference.jpg, 2000 x 1500): a gold letter-spaced kicker and a
huge title at the top center, a soft glacier circle behind a front-facing monitor (the owner's monitor.jpg) whose
screen shows the Sample dashboard render (multiply blend over a white screen, so there is no white box),
Snowball / Avalanche / Custom pills on the left, three feature circles on the right and the shop-name seal.
One change from the reference (Rule 1: badges never cover product text): the pills sit just below the screen,
not over the dashboard's chart labels, so the seal moves to the free bottom-right corner.

Every claim is a real feature of the workbook (debt_tracker.py): 30 debts, the three methods, the debt-free date.
No platform names or logos (owner, Dec 4).
"""
from __future__ import annotations

from bot.config import brand_name

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from bot.config import PROJECT_ROOT
from bot.generators.products import debt_tracker_data as dd
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

ART = PROJECT_ROOT / "assets" / "debt-payoff-tracker"
FONTS = PROJECT_ROOT / "assets" / "fonts"
W, H = 2000, 1500                 # CSS px (the reference's canvas)
SCALE = 1.5                       # rendered at 3000 x 2250
MARGIN = 72
MONITOR_SCREEN = (407, 264, 1992, 1143)     # the white screen inside monitor.jpg (2400 x 1792), measured
MONITOR_SCALE = 0.849
MONITOR_POS = (-20.5, 141.0)
MIN_KEY_PX = 28 * W / 1500        # Quality Gate key text minimum (28 px on 1500), on this canvas


@dataclass(frozen=True)
class Key:
    text: str
    px: float


KEYS = (Key("EDITABLE SPREADSHEET", 44), Key("Debt Payoff Tracker", 176), Key("SNOWBALL", 50),
        Key("AVALANCHE", 50), Key("CUSTOM", 50), Key("Up to 30 Debts", 40), Key("Debt-Free Date", 40),
        Key("Instant Download", 40), Key(brand_name().upper(), 40))
PILLS = (("SNOWBALL", dd.BUTTER), ("AVALANCHE", "9DBBDD"), ("CUSTOM", dd.CORAL))
CIRCLES = ((("Up to", "30 Debts"), dd.BUTTER), (("Debt-Free", "Date"), "DCE6F0"), (("Instant", "Download"), "F8D3C6"))
PILL_Y, PILL_H, PILL_W, PILL_GAP = 1124, 82, 390, 16
CIRCLE_D, CIRCLE_X, CIRCLE_Y = 236, W - MARGIN - 236, (392, 624, 856)
SEAL_D = 284


def screen_rect() -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = MONITOR_SCREEN
    s, (ox, oy) = MONITOR_SCALE, MONITOR_POS
    return ox + x0 * s, oy + y0 * s, (x1 - x0) * s, (y1 - y0) * s


def trimmed_dashboard(src: Path, out: Path) -> Path:
    """The Sample dashboard render without its outer canvas margin (a thin even border is kept)."""
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(int)
    canvas = np.array([int(dd.CLOUD[i:i + 2], 16) for i in (0, 2, 4)])
    mask = np.abs(a - canvas).sum(axis=2) > 12
    ys, xs = np.where(mask)
    pad = int(im.width * 0.006)
    box = (max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad), min(im.height, ys.max() + pad))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.crop(box).save(out)
    return out


def html(dashboard: Path) -> str:
    sx, sy, sw, sh = screen_rect()
    mw, mh = 2400 * MONITOR_SCALE, 1792 * MONITOR_SCALE
    pills = "".join(
        f'<div class="pill" style="top:{PILL_Y + i * (PILL_H + PILL_GAP)}px;background:#{c}">{t}</div>'
        for i, (t, c) in enumerate(PILLS))
    circles = "".join(
        f'<div class="circ" style="top:{y}px;background:#{c}"><span>{a}</span><b>{b}</b></div>'
        for ((a, b), c), y in zip(CIRCLES, CIRCLE_Y))
    font = lambda name: (FONTS / name).resolve().as_uri()
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Fig; src: url("{font('Figtree-ExtraBold.ttf')}"); font-weight: 800; }}
@font-face {{ font-family: Fig; src: url("{font('Figtree-Regular.ttf')}"); font-weight: 400; }}
@font-face {{ font-family: Jost; src: url("{font('Jost-Medium.ttf')}"); font-weight: 500; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ width: {W}px; height: {H}px; position: relative; overflow: hidden; background: #F7F6F2; font-family: Fig; color: #1F2532; }}
.kicker {{ position: absolute; top: 48px; width: 100%; text-align: center; font-family: Jost; font-weight: 500;
  font-size: 44px; letter-spacing: .3em; color: #B8934F; padding-left: .3em; }}
h1 {{ position: absolute; top: 96px; width: 100%; text-align: center; font-weight: 800; font-size: 176px;
  line-height: 1.08; letter-spacing: -.01em; }}
.glow {{ position: absolute; left: 230px; top: 300px; width: 1540px; height: 1540px; border-radius: 50%; background: #DCE6F0; }}
.screen {{ position: absolute; left: {sx}px; top: {sy}px; width: {sw}px; height: {sh}px; background: #fff; }}
.monitor {{ position: absolute; left: {MONITOR_POS[0]}px; top: {MONITOR_POS[1]}px; width: {mw}px; height: {mh}px;
  mix-blend-mode: multiply; }}
.dash {{ position: absolute; left: {sx}px; top: {sy}px; width: {sw}px; height: {sh}px; object-fit: contain;
  background: #{dd.CLOUD}; mix-blend-mode: multiply; }}
.pill {{ position: absolute; left: {MARGIN}px; width: {PILL_W}px; height: {PILL_H}px; border-radius: {PILL_H / 2}px;
  border: 5px solid #fff; box-shadow: 0 6px 18px rgba(31,37,50,.14); display: flex; align-items: center;
  justify-content: center; font-weight: 800; font-size: 50px; letter-spacing: .02em; }}
.circ {{ position: absolute; left: {CIRCLE_X}px; width: {CIRCLE_D}px; height: {CIRCLE_D}px; border-radius: 50%;
  border: 6px solid #fff; box-shadow: 0 6px 18px rgba(31,37,50,.12); display: flex; flex-direction: column;
  align-items: center; justify-content: center; line-height: 1.12; }}
.circ span {{ font-weight: 400; font-size: 40px; }}
.circ b {{ font-weight: 800; font-size: 40px; }}
.seal {{ position: absolute; left: {W - MARGIN - SEAL_D}px; top: {H - MARGIN - SEAL_D}px; width: {SEAL_D}px;
  height: {SEAL_D}px; border-radius: 50%; background: #fff; border: 7px solid #C9A55C;
  box-shadow: 0 6px 18px rgba(31,37,50,.12); display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 40px; letter-spacing: 0; }}
.seal:before {{ content: ""; position: absolute; inset: 9px; border-radius: 50%; border: 1.5px solid #C9A55C; }}
</style></head><body>
<div class="glow"></div>
<div class="kicker">EDITABLE SPREADSHEET</div>
<h1>Debt Payoff Tracker</h1>
<div class="screen"></div>
<img class="monitor" src="{(ART / 'monitor.jpg').resolve().as_uri()}">
<img class="dash" src="{dashboard.resolve().as_uri()}">
{pills}{circles}
<div class="seal">{brand_name().upper()}</div>
</body></html>"""


def product_boxes() -> list[tuple[float, float, float, float]]:
    """The product on the canvas: monitor (screen to stand), pills, feature circles and seal."""
    sx, sy, sw, sh = screen_rect()
    oy, s = MONITOR_POS[1], MONITOR_SCALE
    boxes = [(sx - 13, oy + 255 * s, sx + sw + 13, oy + 1420 * s)]
    boxes += [(MARGIN, PILL_Y + i * (PILL_H + PILL_GAP), MARGIN + PILL_W, PILL_Y + i * (PILL_H + PILL_GAP) + PILL_H)
              for i in range(len(PILLS))]
    boxes += [(CIRCLE_X, y, CIRCLE_X + CIRCLE_D, y + CIRCLE_D) for y in CIRCLE_Y]
    boxes.append((W - MARGIN - SEAL_D, H - MARGIN - SEAL_D, W - MARGIN, H - MARGIN))
    return boxes


def gate(png: Path, title_bottom: float = 300, boxes: list[tuple[float, float, float, float]] | None = None,
         keys: tuple[Key, ...] = KEYS) -> dict:
    """Quality Gate on a 400 x 300 copy (4:3 version of bot.images.render.gate_measure). `boxes` (the product on
    the canvas) default to the thumbnail's; `keys` are the key texts with their sizes."""
    gw, cell = 400, 5
    k = gw / W
    lum = np.asarray(Image.open(png).convert("L").resize((gw, int(H * k)), Image.LANCZOS), np.float32)
    boxes = boxes or product_boxes()
    top, bottom = title_bottom, H - MARGIN
    ux0, uy0 = min(b[0] for b in boxes), max(top, min(b[1] for b in boxes))
    ux1, uy1 = max(b[2] for b in boxes), min(bottom, max(b[3] for b in boxes))
    share = (ux1 - ux0) * (uy1 - uy0) / ((W - 2 * MARGIN) * (bottom - top))
    rows, cols = lum.shape[0] // cell, lum.shape[1] // cell
    cells = lum[:rows * cell, :cols * cell].reshape(rows, cell, cols, cell).transpose(0, 2, 1, 3).reshape(rows, cols, -1)
    flat = (cells.std(axis=2) < 1.6) & (np.ptp(cells, axis=2) < 8)
    inside = np.zeros((rows, cols), bool)
    for x0, y0, x1, y1 in boxes:
        inside[int(y0 * k // cell):int(np.ceil(y1 * k / cell)), int(x0 * k // cell):int(np.ceil(x1 * k / cell))] = True
    r_top = np.arange(rows)[:, None] * cell / k
    empty = flat & ~inside & (r_top >= top) & (r_top + cell / k <= bottom)
    largest, seen = 0, np.zeros_like(empty)
    for r in range(rows):
        for c in range(cols):
            if empty[r, c] and not seen[r, c]:
                stack, size = [(r, c)], 0
                seen[r, c] = True
                while stack:
                    y, x = stack.pop()
                    size += 1
                    for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= yy < rows and 0 <= xx < cols and empty[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = True
                            stack.append((yy, xx))
                largest = max(largest, size)
    smallest = min(keys, key=lambda key: key.px)
    problems = []
    if share < 0.75:
        problems.append(f"product covers {share:.0%} of the frame (min 75%)")
    if largest / (rows * cols) > 0.15:
        problems.append(f"empty area {largest / (rows * cols):.0%} (max 15%)")
    if smallest.px < MIN_KEY_PX:
        problems.append(f"'{smallest.text}' is {smallest.px} px (min {MIN_KEY_PX:.0f})")
    return {"product_share": round(share, 3), "largest_empty": round(largest / (rows * cols), 3),
            "smallest_key": f"{smallest.text} {smallest.px} px (min {MIN_KEY_PX:.1f})", "problems": problems}


def build_thumbnail(folder: Path) -> Path:
    layout = ProductFolder(folder)
    dash = trimmed_dashboard(layout.sample_dir / "Debt Payoff Tracker - Sample Dashboard.png",
                             folder / "_work" / "thumb" / "dashboard_trimmed.png")
    out = layout.images_dir / "01_Main_Thumbnail.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    page_file = folder / "_work" / "thumb" / "thumbnail.html"
    page_file.write_text(html(dash), encoding="utf-8")
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")            # PLAYWRIGHT_BROWSERS_PATH (the browser lives on F:)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
        page.goto(page_file.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(out), full_page=False)
        browser.close()
    result = gate(out)
    log.info("Thumbnail Quality Gate: %s", result)
    if result["problems"]:
        raise ValueError("Thumbnail Quality Gate: " + "; ".join(result["problems"]))
    small = out.parent.parent / "_work" / "thumb" / "thumbnail_300.png"
    Image.open(out).resize((300, 225), Image.LANCZOS).save(small)
    return out
