"""Christmas Bingo listing images: the draft thumbnail (Rule 13), built on the Rule 15 model's layout.

Model (a top seller for the keyword, with proven sales): one big portrait bingo card on a
top-down Christmas table, a scalloped red "100 CARDS" seal at the top-right and a "2 SIZES" seal at the bottom-left.
Ours follows that composition with only our own art: the owner's m1 table photo, our real card 001 (the print
template, rendered in the browser) large on the left, and a right column with the "100 CARDS" seal, a real
black-and-white card 002 (the coloring version the model does not have) and the "2 SIZES" seal. The seals sit beside
the card, never over its squares. Every number comes from bingo_content. Drawn at 3000 px (2x the 1500 grid).

    python -m bot.generators.products.bingo_listing "output/Christmas Bingo"     # draft thumbnail + Quality Gate
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import bingo_art as ba
from bot.generators.products import bingo_content as bc
from bot.layout import ProductFolder

S = 2                                   # 1500 px design grid -> 3000 px file
SIZE = 1500
MARGIN = 72
CRAN = (163, 32, 46)
CRAN_DEEP = (110, 16, 25)
PINE_DEEP = (18, 50, 34)
GOLD = (214, 172, 92)
CREAM = (251, 246, 234)
THUMB_NAME = "01_Christmas_Bingo.png"
CARD_BOX = (30, 26, 1147)               # main card: left, top, right edge (design px); height from the page ratio
SEAL_X, SEAL_R = 1287, 178              # the seals' center line and radius: over the frame's holly corners
BW_X = (1122, 1450)                     # the black-and-white card, over the main card's plaid band
BOLD = "Figtree-ExtraBold.ttf"


def _font(name: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), round(size * S))


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


def _background() -> Image.Image:
    photo = ba.photo("m1")
    side = min(photo.size)
    photo = photo.crop(((photo.width - side) // 2, (photo.height - side) // 2,
                        (photo.width + side) // 2, (photo.height + side) // 2))
    return photo.resize((SIZE * S, SIZE * S), Image.LANCZOS).convert("RGBA")


def _shadow(canvas: Image.Image, alpha: Image.Image, x: int, y: int, blur: float, dy: float, strength: int) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((30, 18, 10, strength), (x + round(dy * .4 * S), y + round(dy * S)), alpha)
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * S)))


def _page(canvas: Image.Image, png: Path, left: float, top: float, width: float, tilt: float = 0) -> tuple:
    """A real page, width design px wide, with a soft table shadow; returns its box (design px)."""
    src = Image.open(png).convert("RGBA")
    w = round(width * S)
    pg = src.resize((w, round(src.height * w / src.width)), Image.LANCZOS)
    if tilt:
        pg = pg.rotate(tilt, Image.BICUBIC, expand=True)
    x, y = round(left * S), round(top * S)
    _shadow(canvas, pg.getchannel("A"), x, y, 12, 10, 120)
    canvas.alpha_composite(pg, (x, y))
    return (x / S, y / S, (x + pg.width) / S, (y + pg.height) / S)


def _seal(canvas: Image.Image, cx: float, cy: float, r: float, lines: list[tuple[str, float]], keys: list) -> tuple:
    """A scalloped cranberry seal with a white ring and white text (the model's badge style)."""
    pts = []
    for k in range(720):
        a = math.radians(k / 2)
        rr = r * (1 + 0.05 * math.cos(14 * a))
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 5 * S, y + 10 * S) for x, y in pts], fill=(30, 10, 5, 130))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9 * S)))
    d = ImageDraw.Draw(canvas)
    d.polygon(pts, fill=CRAN)
    d.ellipse(_xy(cx - r * .86, cy - r * .86, cx + r * .86, cy + r * .86), outline=(255, 255, 255), width=4 * S)
    d.ellipse(_xy(cx - r * .80, cy - r * .80, cx + r * .80, cy + r * .80), outline=GOLD, width=2 * S)
    heights = [px * (0.92 if i == 0 else 1.12) for i, (_t, px) in enumerate(lines)]
    total = sum(heights)
    y = cy - total / 2
    for (text, px), h in zip(lines, heights):
        d.text(_xy(cx, y + h / 2), text, font=_font(BOLD, px), fill=(255, 255, 255), anchor="mm")
        keys.append({"text": text, "px": px})
        y += h
    return (cx - r * 1.05, cy - r * 1.05, cx + r * 1.05, cy + r * 1.05)


def _chip(canvas: Image.Image, cx: float, cy: float, text: str, px: float, keys: list) -> tuple:
    d = ImageDraw.Draw(canvas)
    f = _font(BOLD, px)
    w = d.textlength(text, font=f) / S + 40
    h = px * 1.75
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(_xy(box[0] + 3, box[1] + 6, box[2] + 3, box[3] + 6), radius=round(h * S / 2),
                                         fill=(30, 10, 5, 110))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
    d.rounded_rectangle(_xy(*box), radius=round(h * S / 2), fill=PINE_DEEP, outline=GOLD, width=2 * S)
    d.text(_xy(cx, cy + 1), text, font=f, fill=(255, 255, 255), anchor="mm")
    keys.append({"text": text, "px": px})
    return box


def _grid_box(card: tuple) -> tuple:
    """The 5 x 5 grid of the main card on the canvas (design px), from the page template's geometry."""
    from bot.generators.products import bingo_pages as bp
    g = bp.geometry(bc.PAPERS[0])["one"]
    x0, y0, x1, y1 = card
    w, h = x1 - x0, y1 - y0
    return (x0 + w * g["grid_left"] / 100, y0 + h * g["grid_top"] / 100, x1 - w * g["grid_left"] / 100,
            y0 + h * (g["grid_top"] + g["grid_h"]) / 100)


def _circle_hits(cx: float, cy: float, r: float, box: tuple) -> bool:
    nx, ny = min(max(cx, box[0]), box[2]), min(max(cy, box[1]), box[3])
    return (nx - cx) ** 2 + (ny - cy) ** 2 < r * r


def render_pages(folder: Path) -> dict[str, Path]:
    """The real pages the thumbnail shows (card 001 in color, card 002 black and white), from the print template."""
    from playwright.sync_api import sync_playwright

    from bot.generators.products import bingo_pages as bp
    pages = ProductFolder(folder).work / "pages"
    out = {"color": pages / "card001.png", "bw": pages / "card002-bw.png"}
    ba.build_pieces()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            bp.render_png(browser, bp.Page("card1", (1,)), out["color"], 2400)
            bp.render_png(browser, bp.Page("card1", (2,), bw=True), out["bw"], 1200)
        finally:
            browser.close()
    return out


def draft_thumbnail(folder: Path, pages: dict[str, Path]) -> tuple[Path, dict]:
    """Image 01 (draft for the owner's OK, Rule 13): 3000 x 3000 PNG in 02 Listing Images, plus its Quality Gate
    layout (title block, product boxes, key texts) on the 1500 grid."""
    canvas = _background()
    keys: list = []
    left, top, right = CARD_BOX
    card = _page(canvas, pages["color"], left, top, right - left)
    if card[3] > SIZE - 16:
        raise ValueError("Thumbnail: the card runs off the bottom edge")
    grid = _grid_box(card)
    r = SEAL_R
    seal1 = _seal(canvas, SEAL_X, card[1] + r * 1.05, r,
                  [(str(bc.CARDS), 118), ("CARDS", 50), (f"{len(bc.PICTURES)} PICTURES", 29)], keys)
    seal2_c = card[3] - r * 1.05
    bw = _page(canvas, pages["bw"], BW_X[0], seal1[3] + 26, BW_X[1] - BW_X[0], tilt=3)
    chip = _chip(canvas, (BW_X[0] + BW_X[1]) / 2, bw[3] + 10, "+ B&W COLORING", 30, keys)
    if chip[3] + 20 > seal2_c - r * 1.05:
        raise ValueError("Thumbnail: the B&W card runs into the bottom seal")
    seal2 = _seal(canvas, SEAL_X, seal2_c, r, [("2 SIZES", 60), ("1 or 2 cards", 32), ("per page", 32)], keys)
    for cx, cy in ((SEAL_X, card[1] + r * 1.05), (SEAL_X, seal2_c)):
        if _circle_hits(cx, cy, r * 1.06, grid):
            raise ValueError("Thumbnail: a seal covers a square of the card")
    for b in (bw, chip):
        if b[0] < grid[2] + 8:
            raise ValueError("Thumbnail: the B&W card or its chip covers a square of the card")
    if max(seal1[2], seal2[2], bw[2], chip[2]) > SIZE - 16 or card[3] > SIZE - 16:
        raise ValueError("Thumbnail: an element touches the right or bottom edge")
    out = folder / "02 Listing Images" / THUMB_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    gate = {"top": MARGIN, "bottom": SIZE - MARGIN, "keys": keys, "product": [card, seal1, bw, chip, seal2]}
    return out, gate


def main(argv: list[str] | None = None) -> int:
    from bot.config import load_config
    from bot.images.render import gate_measure, quality_gate
    parser = argparse.ArgumentParser(description="Christmas Bingo draft thumbnail (Rule 13) + Quality Gate")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    load_config()
    pages = render_pages(args.folder)
    out, gate = draft_thumbnail(args.folder, pages)
    problems = quality_gate(out, gate)
    m = gate_measure(out, gate)
    work = ProductFolder(args.folder).work
    (work / "gate_01.json").write_text(json.dumps({"measure": m, "problems": problems}, indent=2, default=str),
                                       encoding="utf-8")
    thumb = Image.open(out).convert("RGB").resize((300, 300), Image.LANCZOS)
    thumb.save(work / "01_at_300px.png")
    print(f"{out}\nQuality Gate: product {m['product_share']:.0%}, largest empty {m['largest_empty']:.0%}, smallest key "
          f"text {m['smallest_key_text']['px']:.0f} px -> {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
