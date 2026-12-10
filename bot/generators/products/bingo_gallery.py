"""Christmas Bingo listing images 02-10 and the listing video, in the approved thumbnail's style.

Same 1500 px design grid (drawn at 3000 px) and Figtree type as image 01 (bingo_listing.py): a deep pine title band
with a gold edge, cranberry seals and pills, the shop-name footer. One message per image, each with its own layout:
100 unique cards, the 48 labeled pictures, colored or black & white, 1 or 2 cards per page, calling cards + the
caller's checklist, the cards on the owner's m2 cocoa table (perspective), a close-up of one card, make your own +
markers, what you get. Every picture of the product is a real page of our PDFs (pymupdf renders); every number comes
from bingo_content / bingo_pages. The drawing helpers (Sheet) are shared with the fairy gallery.

    python -m bot.generators.products.bingo_gallery "output/Christmas Bingo" --video
"""
from __future__ import annotations

from bot.config import brand_name

import logging
import math
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from bot.generators.products import bingo_art as ba
from bot.generators.products import bingo_content as bc
from bot.generators.products import bingo_listing as th
from bot.generators.products import bingo_pages as bp
from bot.generators.products import bingo_suite as bs
from bot.generators.products.fairy_gallery import Sheet, _font, _scaled, _xy
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

S, SIZE, MARGIN = th.S, th.SIZE, th.MARGIN
HEAD_H = 250
FOOT_TOP = 1436
PINE = (30, 74, 52)
PINE_DEEP = th.PINE_DEEP
CRAN, CRAN_DEEP, GOLD, CREAM = th.CRAN, th.CRAN_DEEP, th.GOLD, th.CREAM
GOLD_LIGHT = (240, 205, 140)
INK = (31, 42, 36)
WHITE = (255, 255, 255)
BOLD, SEMI, REG = "Figtree-ExtraBold.ttf", "Figtree-SemiBold.ttf", "Figtree-Regular.ttf"
VIDEO_IMAGES = (1, 2, 3, 4, 5, 7, 8)        # 6 x 1.3 s + 1.9 s hold = 9.7 s (config: 8-10 s)
VIDEO_BACKGROUND = "123222"


# --- backgrounds, header, footer ------------------------------------------------------------------------------
def _photo_bg(blur: float = 0.0) -> Image.Image:
    photo = th._background()
    return photo.filter(ImageFilter.GaussianBlur(blur * S)) if blur else photo


def _pattern_bg(light: tuple[int, int, int], deep: tuple[int, int, int]) -> Image.Image:
    """A rich two-tone gradient with a faint gold snowflake-star lattice (never flat or plain)."""
    img = Image.new("RGB", (SIZE * S, SIZE * S))
    d = ImageDraw.Draw(img)
    for y in range(SIZE * S):
        t = abs(y / (SIZE * S) - 0.45) / 0.55
        d.line((0, y, SIZE * S, y), fill=tuple(round(light[i] + (deep[i] - light[i]) * t) for i in range(3)))
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    step = 92
    for row, y in enumerate(range(20, SIZE, step)):
        for x in range(20 + (step // 2 if row % 2 else 0), SIZE, step):
            r = 9
            od.polygon(_xy(x, y - r, x + r * .3, y, x, y + r, x - r * .3, y), fill=(*GOLD, 70))
            od.polygon(_xy(x - r, y, x, y - r * .3, x + r, y, x, y + r * .3), fill=(*GOLD, 70))
    img = img.convert("RGBA")
    img.alpha_composite(over)
    return img


def _pine_bg() -> Image.Image:
    return _pattern_bg((52, 104, 72), PINE_DEEP)


def _cran_bg() -> Image.Image:
    return _pattern_bg((176, 52, 62), (92, 14, 22))


def _header(sh: Sheet, kicker: str, title: str) -> None:
    d = sh.draw
    d.rectangle(_xy(0, 0, SIZE, HEAD_H), fill=PINE_DEEP)
    d.rectangle(_xy(0, HEAD_H - 8, SIZE, HEAD_H), fill=GOLD)
    sh.text(SIZE / 2, 30, kicker.upper(), 40, GOLD_LIGHT, "mt", SEMI)
    sh.text(SIZE / 2, 98, title, sh.fit(title, SIZE - 2 * MARGIN, 96, 70), WHITE, "mt")


def _footer(sh: Sheet) -> None:
    d = sh.draw
    d.rectangle(_xy(0, FOOT_TOP, SIZE, SIZE), fill=PINE_DEEP)
    d.rectangle(_xy(0, FOOT_TOP, SIZE, FOOT_TOP + 4), fill=GOLD)
    sh.text(SIZE / 2, (FOOT_TOP + SIZE) / 2 + 2, " ".join(brand_name().upper()), 28, GOLD, "mm")


def _pill(sh: Sheet, cx: float, cy: float, text: str, px: float = 34, dark: bool = False) -> tuple:
    return sh.pill(cx, cy, text, px, fill=CRAN if dark else CREAM, ink=WHITE if dark else PINE_DEEP, outline=GOLD)


def _seal(sh: Sheet, cx: float, cy: float, r: float, lines: list[tuple[str, float]]) -> None:
    th._seal(sh.img, cx, cy, r, lines, sh.keys)
    sh.boxes.append((cx - r, cy - r, cx + r, cy + r))


# --- real pages -----------------------------------------------------------------------------------------------
def _pdf(folder: Path, paper: int = 0, bw: bool = False) -> Path:
    return ProductFolder(folder).blank_dir / bs.print_name(bc.PAPERS[paper], bw)


def _page(pdf: Path, number: int, width: float, clip: tuple[float, float, float, float] | None = None) -> Image.Image:
    """A real PDF page (1-based), or a part of it (clip: fractions x0, y0, x1, y1), ``width`` design px wide, RGBA."""
    import pymupdf as fitz
    with fitz.open(pdf) as doc:
        page = doc[number - 1]
        r = page.rect
        rect = fitz.Rect(r.x0 + clip[0] * r.width, r.y0 + clip[1] * r.height, r.x0 + clip[2] * r.width,
                         r.y0 + clip[3] * r.height) if clip else r
        pix = page.get_pixmap(dpi=round(width * S / (rect.width / 72)), clip=rect)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=(205, 195, 182), width=2)
    return img


def _card(pdf: Path, n: int, width: float) -> Image.Image:
    return _page(pdf, bp.page_number("card1", n), width)


# --- 02 100 unique cards --------------------------------------------------------------------------------------
def img_cards(folder: Path) -> Sheet:
    sh = Sheet(_pine_bg())
    _header(sh, "every card is different", f"{bc.CARDS} Unique Bingo Cards")
    pdf = _pdf(folder)
    cols, w = 5, 268
    step_x = (SIZE - 2 * MARGIN - w) / (cols - 1)
    h = w * 11 / 8.5
    rows, top = 3, HEAD_H + 24
    step_y = (FOOT_TOP - 20 - top - h) / (rows - 1)
    n = 1
    for r in range(rows):
        for c in range(cols):
            tilt = (-2, 1.5, -1, 2, -1.5)[(c + r) % 5]
            sh.paste(_card(pdf, n, w), MARGIN + c * step_x - 6, top + r * step_y, shadow=8, angle=tilt)
            n += 1
    _footer(sh)
    return sh


# --- 03 48 labeled pictures -----------------------------------------------------------------------------------
def img_pictures(folder: Path) -> Sheet:
    sh = Sheet(_photo_bg(blur=5))
    _header(sh, f"{len(bc.HEADS)} characters · {len(bc.MOTIFS)} motifs · {len(bc.ICONS)} icons",
            f"{len(bc.PICTURES)} Labeled Pictures")
    cols, rows, gap = 8, 6, 10
    top, bottom = HEAD_H + 22, FOOT_TOP - 20
    cw = (SIZE - 2 * MARGIN - (cols - 1) * gap) / cols
    ch = (bottom - top - (rows - 1) * gap) / rows
    for i, pic in enumerate(bc.PICTURES):
        r, c = divmod(i, cols)
        x0, y0 = MARGIN + c * (cw + gap), top + r * (ch + gap)
        sh.card(x0, y0, x0 + cw, y0 + ch, fill=WHITE, radius=14, outline=PINE)
        art = Image.open(ba.piece(pic)).convert("RGBA")
        art.thumbnail((round((cw - 26) * S), round((ch - 58) * S)), Image.LANCZOS)
        sh.paste(art, x0 + (cw - art.width / S) / 2, y0 + 10 + (ch - 58 - art.height / S) / 2, product=False)
        px = sh.fit(pic.label.upper(), cw - 12, 21, 13)
        sh.text(x0 + cw / 2, y0 + ch - 24, pic.label.upper(), px, (26, 26, 26), "mm", key=False)
    _footer(sh)
    return sh


# --- 04 colored or black & white ------------------------------------------------------------------------------
def img_versions(folder: Path) -> Sheet:
    sh = Sheet(_cran_bg())
    _header(sh, "two PDFs of every page", "Colored or Black & White")
    w = 660
    for pdf, cx, angle, label, caption in ((_pdf(folder), SIZE / 2 - 345, 1.5, "COLORED", "Ready to play"),
                                           (_pdf(folder, bw=True), SIZE / 2 + 345, -1.5, "BLACK & WHITE",
                                            "Color while you play")):
        page = _card(pdf, 7, w)
        sh.paste(page, cx - page.width / S / 2 - 10, 336, shadow=12, angle=angle)
        _pill(sh, cx, 296, label)
        _pill(sh, cx, 1262, caption, 32, dark=True)
    _pill(sh, SIZE / 2, 1368, f"All {bc.CARDS} cards + every extra page in both PDFs", 32)
    d = sh.draw
    d.ellipse(_xy(SIZE / 2 - 54, 712, SIZE / 2 + 54, 820), fill=GOLD, outline=CREAM, width=5 * S)
    sh.text(SIZE / 2, 766, "OR", 42, PINE_DEEP, "mm")
    _footer(sh)
    return sh


# --- 05 1 or 2 cards per page ---------------------------------------------------------------------------------
def img_sizes(folder: Path) -> Sheet:
    sh = Sheet(_photo_bg(blur=4))
    _header(sh, "the same 100 cards, two ways", "1 or 2 Cards per Page")
    pdf = _pdf(folder)
    one = _card(pdf, 12, 590)
    two = _page(pdf, bp.page_number("card2", 11), 744)
    b1 = sh.paste(one, MARGIN, 340, shadow=12, angle=1)
    b2 = sh.paste(two, SIZE - MARGIN - two.width / S, 400, shadow=12, angle=-1)
    _pill(sh, (b1[0] + b1[2]) / 2, 298, "1 PER PAGE · BIG")
    _pill(sh, (b2[0] + b2[2]) / 2, 350, "2 PER PAGE · SAVES PAPER")
    cx2 = (b2[0] + b2[2]) / 2
    _pill(sh, cx2, b2[3] + 56, "Cut on the center line", 32)
    _pill(sh, cx2 - 150, b2[3] + 160, "US Letter", 34, dark=True)
    _pill(sh, cx2 + 150, b2[3] + 160, "A4", 34, dark=True)
    _seal(sh, (b1[0] + b1[2]) / 2, (b1[3] + FOOT_TOP) / 2 + 30, 128,
          [(str(bc.CARDS), 64), ("CARDS", 32), ("both ways", 28)])
    _footer(sh)
    return sh


# --- 06 calling cards + caller's checklist --------------------------------------------------------------------
def img_calling(folder: Path) -> Sheet:
    sh = Sheet(_pine_bg())
    _header(sh, "everything the caller needs", "Calling Cards + Checklist")
    pdf = _pdf(folder)
    w = 652
    calls = _page(pdf, bp.page_number("calls", index=1), w)
    check = _page(pdf, bp.page_number("checklist"), w)
    sh.paste(calls, MARGIN, 330, shadow=12, angle=1.2)
    sh.paste(check, SIZE - MARGIN - w - 18, 330, shadow=12, angle=-1.2)
    _pill(sh, MARGIN + w / 2, 296, f"{len(bc.PICTURES)} CALLING CARDS")
    _pill(sh, SIZE - MARGIN - 18 - w / 2, 296, "CALLER'S CHECKLIST")
    _pill(sh, SIZE / 2, 1300, "Cut, mix in a bowl, draw, call, tick: up to 5 games per checklist", 30, dark=True)
    _footer(sh)
    return sh


# --- 07 the cards on the owner's cocoa table (m2, perspective) ---------------------------------------------------
TABLE_CARDS = (   # card number, its corners on the 1500 canvas (TL, TR, BR, BL): lying flat on the table
    (3, ((150, 400), (735, 380), (780, 1215), (90, 1245))),
    (8, ((775, 410), (1360, 440), (1420, 1270), (745, 1240))),
)


def _table_bg() -> Image.Image:
    photo = ba.photo("m2")
    side = photo.height
    x0 = 0
    photo = photo.crop((x0, 0, x0 + side, side))
    return photo.resize((SIZE * S, SIZE * S), Image.LANCZOS).convert("RGBA")


def _place(sh: Sheet, page: Image.Image, quad) -> None:
    """A real page lying flat on the photo's table: warped onto its 4 corners, with a soft contact shadow."""
    src = np.float32([[0, 0], [page.width, 0], [page.width, page.height], [0, page.height]])
    dst = np.float32([[x * S, y * S] for x, y in quad])
    m = cv2.getPerspectiveTransform(src, dst)
    rgba = np.array(page.convert("RGBA"))
    warped = cv2.warpPerspective(rgba, m, sh.img.size, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
    layer = Image.fromarray(warped, "RGBA")
    shadow = Image.new("RGBA", sh.img.size, (0, 0, 0, 0))
    shadow.paste((25, 15, 5, 140), (6 * S, 12 * S), layer.getchannel("A"))
    sh.img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(9 * S)))
    sh.img.alpha_composite(layer)
    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
    sh.boxes.append((min(xs), min(ys), max(xs), max(ys)))


def img_table(folder: Path) -> Sheet:
    sh = Sheet(_table_bg())
    _header(sh, "parties, classrooms and family night", "Print and Play Tonight")
    pdf = _pdf(folder)
    for n, quad in TABLE_CARDS:
        _place(sh, _card(pdf, n, 900), quad)
    _pill(sh, SIZE / 2, 1352, "Print at home on paper or cardstock", 34, dark=True)
    _footer(sh)
    return sh


# --- 08 close-up of one card ----------------------------------------------------------------------------------
CALLOUTS = (  # (title, detail, spot on the crop as fractions: on the feature, never on its text)
    ("Big cartoon pictures", "Hand-painted, full color", (0.648, 0.138)),
    ("Bold labels", "Easy to read and call", (0.386, 0.42)),
    ("FREE center", "Counts for everyone", (0.935, 0.55)),
    ("Bold grid lines", "Clear squares to mark", (0.381, 0.257)),
)
CROP = (0.06, 0.228, 0.585, 0.7495)     # 3 whole columns x 4 whole rows of the card, with the FREE square


def img_closeup(folder: Path) -> Sheet:
    sh = Sheet(_cran_bg())
    _header(sh, "a closer look at one card", "Clear, Bold and Easy to Play")
    pdf = _pdf(folder)
    cw = 760
    crop = _page(pdf, bp.page_number("card1", 1), cw, CROP)
    x0, y0 = MARGIN + 4, 290
    sh.paste(crop, x0, y0, shadow=12)
    chh = crop.height / S
    cx0, cx1 = x0 + cw + 36, SIZE - MARGIN
    gap = 18
    ch = (chh - (len(CALLOUTS) - 1) * gap) / len(CALLOUTS)
    for i, (title, detail, (fx, fy)) in enumerate(CALLOUTS):
        yy = y0 + i * (ch + gap)
        sh.card(cx0, yy, cx1, yy + ch)
        sh.badge(cx0 + 52, yy + ch / 2, 32, str(i + 1), 36, fill=CRAN)
        sh.text(cx0 + 100, yy + ch / 2 - 8, title, sh.fit(title, cx1 - cx0 - 116, 38, 30), PINE_DEEP, "ls")
        sh.text(cx0 + 100, yy + ch / 2 + 14, detail, 28, INK, "lt", REG)
        mx, my = x0 + fx * cw, y0 + fy * chh
        sh.draw.ellipse(_xy(mx - 30, my - 30, mx + 30, my + 30), fill=WHITE)
        sh.badge(mx, my, 26, str(i + 1), 32, fill=CRAN)
    _pill(sh, SIZE / 2, y0 + chh + 52, "Card numbers 001-100 for easy checking", 30)
    _footer(sh)
    return sh


# --- 09 make your own + markers -------------------------------------------------------------------------------
def img_extras(folder: Path) -> Sheet:
    sh = Sheet(_photo_bg(blur=4))
    _header(sh, "bonus pages in every PDF", "Make Your Own + Markers")
    pdf = _pdf(folder)
    w = 590
    blank = _page(pdf, bp.page_number("blank1"), w)
    marks = _page(pdf, bp.page_number("markers"), w)
    sh.paste(blank, MARGIN + 10, 336, shadow=12, angle=1.5)
    sh.paste(marks, SIZE - MARGIN - w - 20, 336, shadow=12, angle=-1.5)
    _pill(sh, MARGIN + 10 + w / 2, 298, "BLANK CARD TO DRAW")
    _pill(sh, SIZE - MARGIN - 20 - w / 2, 298, "48 BINGO MARKERS")
    _pill(sh, SIZE / 2, 1376, "Draw and name 24 pictures · cut out round markers", 30, dark=True)
    _footer(sh)
    return sh


# --- 10 what you get ------------------------------------------------------------------------------------------
def img_included(folder: Path) -> Sheet:
    sh = Sheet(_pine_bg())
    _header(sh, "everything in your download", "What You Get")
    pdf = _pdf(folder)
    stack = [bp.page_number(k) for k in ("markers", "blank1", "checklist", "calls", "howto", "start")]
    stack = [bp.page_number("card1", 1)] + stack
    w = 330
    for i, number in enumerate(stack):
        k = len(stack) - 1 - i
        sh.paste(_page(pdf, number, w), MARGIN + 8 + k * 54, 290 + k * 28, shadow=10)
    x0 = 846
    _seal(sh, x0 + 291, 420, 132, [(str(bp.page_count()), 110), ("PAGES", 34), ("per PDF", 28)])
    lines = (f"{bc.CARDS} cards, 1 per page", f"The same {bc.CARDS} cards, 2 per page",
             f"{len(bc.PICTURES)} calling cards + checklist", "How to play + 5 patterns",
             "Blank cards + 48 markers", "Every page colored + B&W")
    y0 = 586
    sh.card(x0, y0, SIZE - MARGIN, y0 + 500)
    for i, line in enumerate(lines):
        y = y0 + 56 + i * 78
        d = sh.draw
        d.ellipse(_xy(x0 + 30, y - 20, x0 + 70, y + 20), fill=CRAN)
        d.line(_xy(x0 + 40, y + 1, x0 + 47, y + 9, x0 + 61, y - 8), fill=WHITE, width=5 * S, joint="curve")
        sh.text(x0 + 88, y, line, sh.fit(line, SIZE - MARGIN - x0 - 108, 31, 28, SEMI), INK, "lm", SEMI)
    fy = 1150
    for i, paper in enumerate(bc.PAPERS):
        fx0 = MARGIN + i * ((SIZE - 2 * MARGIN) / 2 + 10)
        fx1 = fx0 + (SIZE - 2 * MARGIN) / 2 - 10
        sh.card(fx0, fy, fx1, fy + 250, fill=CREAM)
        d = sh.draw
        d.rounded_rectangle(_xy(fx0 + 34, fy + 40, fx0 + 174, fy + 210), radius=14 * S, fill=CRAN)
        sh.text(fx0 + 104, fy + 125, "ZIP", 44, WHITE, "mm")
        sh.text(fx0 + 204, fy + 50, paper.label, 50, PINE_DEEP)
        sh.text(fx0 + 204, fy + 124, "Colored PDF + B&W PDF", 30, INK, font=REG)
        sh.text(fx0 + 204, fy + 170, "Instant download", 30, INK, font=REG)
    _footer(sh)
    return sh


IMAGES: tuple[tuple[str, Callable[[Path], Sheet]], ...] = (
    ("02_100_Unique_Cards", img_cards),
    ("03_48_Labeled_Pictures", img_pictures),
    ("04_Colored_Or_Black_And_White", img_versions),
    ("05_1_Or_2_Cards_Per_Page", img_sizes),
    ("06_Calling_Cards_And_Checklist", img_calling),
    ("07_Print_And_Play", img_table),
    ("08_Close_Up", img_closeup),
    ("09_Make_Your_Own_And_Markers", img_extras),
    ("10_What_You_Get", img_included),
)


def build_gallery(folder: Path, only: tuple[str, ...] = ()) -> dict[str, dict]:
    """Render images 02-10 into 02 Listing Images (3000 px) with a 300 px copy in _work/gallery; every image must
    pass the Quality Gate. Returns {name: gate numbers}."""
    from bot.images.render import gate_measure, quality_gate
    layout = ProductFolder(folder)
    if not _pdf(folder).is_file():
        raise FileNotFoundError(f"Build the PDFs first: {_pdf(folder)}")
    work = layout.work / "gallery"
    work.mkdir(parents=True, exist_ok=True)
    layout.images_dir.mkdir(parents=True, exist_ok=True)
    results, problems = {}, []
    for name, build in IMAGES:
        if only and not any(name.startswith(o) for o in only):
            continue
        sh = build(folder)
        out = layout.images_dir / f"{name}.png"
        sh.img.convert("RGB").save(out)
        gate = {"top": HEAD_H, "bottom": FOOT_TOP, "keys": sh.keys,
                "product": [(max(MARGIN, b[0]), b[1], min(SIZE - MARGIN, b[2]), b[3]) for b in sh.boxes]}
        results[name] = gate_measure(out, gate)
        problems += [f"{name}: {p}" for p in quality_gate(out, gate)]
        Image.open(out).resize((300, 300), Image.LANCZOS).save(work / f"{name}_300.png")
        log.info("%s %s", name, results[name])
    if problems:
        raise ValueError("Listing images Quality Gate:\n" + "\n".join(problems))
    return results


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
    parser = argparse.ArgumentParser(description="Christmas Bingo: listing images 02-10 + video")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--only", nargs="*", default=(), help="image name prefixes, e.g. 02 05")
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name, m in build_gallery(args.folder, tuple(args.only)).items():
        print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()})
    if args.video:
        print(build_listing_video(args.folder, load_config()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
