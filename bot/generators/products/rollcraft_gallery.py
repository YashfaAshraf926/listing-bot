"""Christmas Paper Roll Craft listing images 02-10 and the listing video, in the approved thumbnail's style.

Same 1500 px design grid (drawn at 3000 px), fonts (Rubik + Playwrite US Trad), bright Christmas red title band
with a gold edge, and cream + gold details as image 01 (rollcraft_listing.py). Each image has one message and its
own layout, in the owner's order (Dec 4): the 12-character lineup, colored vs black & white, a close-up of one page,
how it works in 4 steps, design your own, coloring the black & white version, classroom / party use on m3, what
you get and the sizes. Every picture of the product is real: our PDF pages (pymupdf renders) and the
rollcraft_art renders of the real heads and wraps. Every number comes from rollcraft_content / rollcraft_suite.
The owner's photos m1 and m3 are the only photos used (m1's glue-stick label painted plain, Rule 11).
"""
from __future__ import annotations

from bot.config import brand_name

import logging
import math
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import rollcraft_art as ra
from bot.generators.products import rollcraft_content as rc
from bot.generators.products import rollcraft_listing as th
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

S, SIZE, MARGIN = th.S, th.SIZE, th.MARGIN
HEAD_H = 250                        # the title band
FOOT_TOP = 1436                     # the shop-name footer
RED, RED_DEEP, GOLD, CREAM = th.RED, th.RED_DEEP, th.GOLD, th.CREAM
PINE, PINE_DEEP = (36, 92, 62), (16, 52, 34)
INK = (58, 30, 28)
WHITE = (255, 255, 255)
BOLD, REG, SCRIPT = "Rubik-Bold.ttf", "Rubik-Regular.ttf", "PlaywriteUSTrad-Regular.ttf"
PDF_NAME = "Christmas-Paper-Roll-Craft-US-Letter.pdf"
VIDEO_IMAGES = (1, 2, 3, 4, 5, 8, 9)        # 6 x 1.3 s + 1.9 s hold = 9.7 s (config: 8-10 s)
VIDEO_BACKGROUND = "801018"


def _font(name: str, px: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), round(px * S))


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


class Sheet:
    """One listing image being drawn: the canvas, its key texts and its product boxes (1500 grid)."""

    def __init__(self, background: Image.Image):
        self.img = background.convert("RGBA")
        self.keys: list[dict] = []
        self.boxes: list[tuple[float, float, float, float]] = []

    @property
    def draw(self) -> ImageDraw.ImageDraw:
        return ImageDraw.Draw(self.img)

    def text(self, x: float, y: float, text: str, px: float, fill, anchor: str = "la", font: str = BOLD,
             key: bool = True) -> tuple[float, float, float, float]:
        f = _font(font, px)
        self.draw.text(_xy(x, y), text, font=f, fill=fill, anchor=anchor)
        if key:
            self.keys.append({"text": text, "px": px})
        b = self.draw.textbbox(_xy(x, y), text, font=f, anchor=anchor)
        return tuple(v / S for v in b)

    def width(self, text: str, px: float, font: str = BOLD) -> float:
        return self.draw.textlength(text, font=_font(font, px)) / S

    def paste(self, piece: Image.Image, x: float, y: float, shadow: int = 0, product: bool = True,
              angle: float = 0.0) -> tuple[float, float, float, float]:
        """Paste an RGBA piece with its top-left at (x, y) (design px); returns its box."""
        piece = piece.convert("RGBA")
        if angle:
            piece = piece.rotate(angle, resample=Image.BICUBIC, expand=True)
        px, py = round(x * S), round(y * S)
        if shadow:
            sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            sh.paste((25, 10, 5, 120), (px + shadow * S // 2, py + shadow * S), piece.getchannel("A"))
            self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow * S)))
        self.img.alpha_composite(piece, (px, py))
        box = (x, y, x + piece.width / S, y + piece.height / S)
        if product:
            self.boxes.append(box)
        return box

    def card(self, x0: float, y0: float, x1: float, y1: float, fill=CREAM, radius: float = 26,
             outline=GOLD, product: bool = True) -> None:
        sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(_xy(x0 + 4, y0 + 10, x1 + 4, y1 + 10), radius=radius * S,
                                             fill=(20, 8, 4, 110))
        self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
        self.draw.rounded_rectangle(_xy(x0, y0, x1, y1), radius=radius * S, fill=fill,
                                    outline=outline, width=3 * S if outline else 0)
        if product:
            self.boxes.append((x0, y0, x1, y1))

    def pill(self, cx: float, cy: float, text: str, px: float = 30, fill=CREAM, ink=RED_DEEP,
             outline=GOLD) -> tuple[float, float, float, float]:
        w, h = self.width(text, px) + px * 1.6, px * 1.9
        box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        self.draw.rounded_rectangle(_xy(*box), radius=h / 2 * S, fill=fill, outline=outline,
                                    width=3 * S if outline else 0)
        self.text(cx, cy, text, px, ink, "mm")
        self.boxes.append(box)
        return box

    def badge(self, cx: float, cy: float, r: float, text: str, px: float = 40) -> None:
        self.draw.ellipse(_xy(cx - r, cy - r, cx + r, cy + r), fill=RED, outline=GOLD, width=4 * S)
        self.text(cx, cy, text, px, WHITE, "mm")

    def arrow(self, x0: float, y0: float, x1: float, y1: float, color=GOLD, width: float = 6) -> None:
        d = self.draw
        d.line(_xy(x0, y0, x1, y1), fill=color, width=round(width * S))
        a = math.atan2(y1 - y0, x1 - x0)
        size = width * 3.4
        pts = [(x1, y1), (x1 - size * math.cos(a - .5), y1 - size * math.sin(a - .5)),
               (x1 - size * math.cos(a + .5), y1 - size * math.sin(a + .5))]
        d.polygon([_xy(*p) for p in pts], fill=color)

    def leader(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """A gold leader line with a white halo and a dot on the product feature it names."""
        d = self.draw
        d.line(_xy(x0, y0, x1, y1), fill=WHITE, width=9 * S)
        d.line(_xy(x0, y0, x1, y1), fill=GOLD, width=5 * S)
        for r, c in ((15, WHITE), (11, RED)):
            d.ellipse(_xy(x1 - r, y1 - r, x1 + r, y1 + r), fill=c)


# --- backgrounds ----------------------------------------------------------------------------------------------
def _photo_bg(name: str, box: tuple[int, int, int, int] | None = None, blur: float = 0.0) -> Image.Image:
    photo = ra.photo(name)
    if box:
        photo = photo.crop(box)
    else:
        side = min(photo.size)
        photo = photo.crop(((photo.width - side) // 2, photo.height - side, (photo.width + side) // 2, photo.height))
    photo = photo.resize((SIZE * S, SIZE * S), Image.LANCZOS)
    return photo.filter(ImageFilter.GaussianBlur(blur * S)) if blur else photo


def _pattern_bg(light: tuple[int, int, int], deep: tuple[int, int, int]) -> Image.Image:
    """A rich two-tone gradient with a faint gold sparkle lattice (never a flat, plain background)."""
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


def _header(sh: Sheet, kicker: str, title: str) -> None:
    d = sh.draw
    d.rectangle(_xy(0, 0, SIZE, HEAD_H), fill=RED)
    d.rectangle(_xy(0, HEAD_H - 8, SIZE, HEAD_H), fill=GOLD)
    sh.text(SIZE / 2, 30, kicker, 52, (255, 226, 160), "mt", SCRIPT)
    sh.text(SIZE / 2, 120, title, 92, WHITE, "mt")


def _footer(sh: Sheet) -> None:
    d = sh.draw
    d.rectangle(_xy(0, FOOT_TOP, SIZE, SIZE), fill=RED_DEEP)
    d.rectangle(_xy(0, FOOT_TOP, SIZE, FOOT_TOP + 4), fill=GOLD)
    sh.text(SIZE / 2, (FOOT_TOP + SIZE) / 2 + 2, " ".join(brand_name().upper()), 28, GOLD, "mm")


# --- product pieces -------------------------------------------------------------------------------------------
def _page(pdf: Path, key: str, width: float) -> Image.Image:
    """A whole real PDF page (RGBA) ``width`` design px wide, with a hairline edge."""
    from bot.generators.products.rollcraft_suite import page_number
    page = th._page_image(pdf, page_number(key) - 1, round(width * S)).convert("RGBA")
    ImageDraw.Draw(page).rectangle((0, 0, page.width - 1, page.height - 1), outline=(205, 195, 182), width=2)
    return page


def _scaled(img: Image.Image, width: float | None = None, height: float | None = None) -> Image.Image:
    k = (width * S / img.width) if width else (height * S / img.height)
    return img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)


def _roll(key: str, width: float, bw: bool = False) -> Image.Image:
    return th._roll(key, width, bw)


def _bare_roll(key: str, width: float) -> Image.Image:
    """The wrapped roll before the head goes on (cylinder ``width`` design px)."""
    img = ra.roll_render(rc.BY_KEY[key], False, round(width * S), with_head=False)
    return img


# --- 02 the 12-character lineup -------------------------------------------------------------------------------
def img_lineup(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg("m1", blur=2.5))
    _header(sh, "meet the whole crew", f"All {len(rc.CHARACTERS)} Characters")
    rows = (rc.CHARACTERS[:6], rc.CHARACTERS[6:])
    width = 140
    for r, chars in enumerate(rows):
        base = (742, 1300)[r]
        d = sh.draw
        d.rectangle(_xy(48, base - 8, SIZE - 48, base + 8), fill=(246, 238, 224))
        d.rectangle(_xy(48, base + 8, SIZE - 48, base + 66), fill=RED_DEEP)
        d.rectangle(_xy(48, base + 6, SIZE - 48, base + 11), fill=GOLD)
        rolls = [_roll(c.key, width) for c in chars]
        pw = max(i.width for i in rolls) / S
        step = (SIZE - 2 * MARGIN - pw) / 5
        for i, (c, img) in enumerate(zip(chars, rolls)):
            cx = MARGIN + pw / 2 + i * step
            sh.paste(img, cx - img.width / S / 2, base + 10 - img.height / S)
            sh.text(cx, base + 38, c.name, 28, (255, 236, 200), "mm")
        sh.boxes.append((48, base - 10, SIZE - 48, base + 66))
    _footer(sh)
    return sh


# --- 03 colored vs black & white ------------------------------------------------------------------------------
def img_versions(pdf: Path) -> Sheet:
    sh = Sheet(_pattern_bg((214, 40, 52), RED_DEEP))
    _header(sh, "two versions of every character", "Colored or Black & White")
    w = 610
    for key, cx, angle, label, caption in (("reindeer", SIZE / 2 - 345, 1.5, "COLORED", "Ready to print"),
                                           ("reindeer-bw", SIZE / 2 + 345, -1.5, "BLACK & WHITE", "Ready to color")):
        page = _page(pdf, key, w)
        rot_w = page.width / S
        sh.paste(page, cx - rot_w / 2 - 8, 352, shadow=12, angle=angle)
        sh.pill(cx, 300, label, 34)
        sh.pill(cx, 1196, caption, 32, fill=RED_DEEP, ink=WHITE)
    d = sh.draw
    d.ellipse(_xy(SIZE / 2 - 52, 690, SIZE / 2 + 52, 794), fill=GOLD, outline=CREAM, width=5 * S)
    sh.text(SIZE / 2, 742, "OR", 40, RED_DEEP, "mm")
    sh.pill(SIZE / 2, 1320, f"All {len(rc.CHARACTERS)} characters in both versions", 38)
    _footer(sh)
    return sh


# --- 04 close-up of one page ----------------------------------------------------------------------------------
CALLOUTS = (  # (title, detail, marker spot on the page as fractions: on the feature, never on page text)
    ("Head topper", "Cut on the dashed line", (0.075, 0.40)),
    ("Head guide", "Glue the head here", (0.34, 0.55)),
    ("Glue strip", "Marked GLUE HERE", (0.827, 0.845)),
    ("Body wrap", f"{rc.ROLL_AROUND:g} in around the roll", (0.22, 0.62)),
)


def img_closeup(pdf: Path) -> Sheet:
    sh = Sheet(_pattern_bg(PINE, PINE_DEEP))
    _header(sh, "a closer look at one page", "Head, Wrap + Glue Strip")
    pw, px0, py0 = 832, MARGIN + 6, 290
    page = _page(pdf, "gingerbread", pw)
    sh.paste(page, px0, py0, shadow=12)
    ph = page.height / S
    x0, x1 = 958, SIZE - MARGIN
    ch, gap = 236, 20
    for i, (title, detail, (fx, fy)) in enumerate(CALLOUTS):
        y0 = py0 + 14 + i * (ch + gap)
        sh.card(x0, y0, x1, y0 + ch)
        sh.badge(x0 + 58, y0 + 66, 36, str(i + 1))
        sh.text(x0 + 112, y0 + 40, title, 42, RED_DEEP)
        sh.text(x0 + 112, y0 + 108, detail, 29, INK, font=REG)
        mx, my = px0 + fx * pw, py0 + fy * ph
        sh.draw.ellipse(_xy(mx - 31, my - 31, mx + 31, my + 31), fill=WHITE)
        sh.badge(mx, my, 27, str(i + 1), 34)
    _footer(sh)
    return sh


# --- 05 how it works in 4 steps -------------------------------------------------------------------------------
def img_steps(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg("m1", blur=4))
    _header(sh, "easy for little hands", "How It Works")
    cells = ((MARGIN, 272), (SIZE / 2 + 12, 272), (MARGIN, 850), (SIZE / 2 + 12, 850))
    cw, chh = SIZE / 2 - 12 - MARGIN, 556
    steps = (("Print", "US Letter or A4, at 100%"), ("Cut out", "The head and the body wrap"),
             ("Wrap + glue", "Glue the strip marked GLUE HERE"), ("Add the head", "Glue it on the dotted guide"))
    santa = rc.BY_KEY["santa"]
    for i, ((x, y), (title, sub)) in enumerate(zip(cells, steps)):
        sh.card(x, y, x + cw, y + chh)
        sh.badge(x + 62, y + 66, 38, str(i + 1), 42)
        sh.text(x + 118, y + 34, title, 44, RED_DEEP)
        sh.text(x + 118, y + 92, sub, 28, INK, font=REG)
        area = (x + 30, y + 150, x + cw - 30, y + chh - 26)          # picture area
        aw, ah = area[2] - area[0], area[3] - area[1]
        cx = (area[0] + area[2]) / 2
        if i == 0:
            for k, dx, ang in (("santa", -118, 4), ("santa-bw", 118, -4)):
                pg = _page(pdf, k, ah * 0.72)
                sh.paste(pg, cx + dx - pg.width / S / 2 - 8, area[1] + 4, shadow=8, angle=ang, product=False)
        elif i == 1:
            head = _scaled(ra.head_piece(santa, False), height=ah * 0.78)
            wrap = _scaled(ra.wrap_image(santa, False, dpi=150).convert("RGBA"), width=aw * 0.58)
            sh.paste(head, area[0] + 6, area[1] + (ah - head.height / S) / 2, shadow=6, product=False)
            sh.paste(wrap, area[2] - wrap.width / S - 6, area[1] + (ah - wrap.height / S) / 2, shadow=6,
                     product=False)
        elif i == 2:
            wrap = _scaled(ra.wrap_image(santa, False, dpi=150).convert("RGBA"), width=aw * 0.56)
            bare = _bare_roll("santa", 118)
            wy = area[1] + (ah - wrap.height / S) / 2
            sh.paste(wrap, area[0] + 6, wy, shadow=6, product=False)
            bx = area[2] - bare.width / S - 20
            sh.paste(bare, bx, area[3] - bare.height / S, product=False)
            sh.arrow(area[0] + aw * 0.6 + 4, wy + wrap.height / S / 2, bx + 6, wy + wrap.height / S / 2,
                     color=RED)
        else:
            head = _scaled(ra.head_piece(santa, False), height=ah * 0.5)
            done = _roll("santa", 122)
            sh.paste(head, area[0] + 20, area[1] + 14, shadow=6, product=False)
            hx = area[0] + 20 + head.width / S
            dx = area[2] - done.width / S - 30
            sh.arrow(hx + 14, area[1] + 14 + head.height / S / 2, dx + 20, area[1] + 14 + head.height / S / 2,
                     color=RED)
            sh.paste(done, dx, area[3] - done.height / S, product=False)
    _footer(sh)
    return sh


# --- 06 design your own ---------------------------------------------------------------------------------------
def img_diy(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg("m3", (120, 0, 1656, 1536)))
    _header(sh, "a blank page for their own idea", "Design Your Own")
    pw, px0, py0 = 640, SIZE - MARGIN - 650, 300
    page = _page(pdf, "diy", pw)
    sh.paste(page, px0, py0, shadow=14, angle=-1.5)
    ph = page.height / S
    notes = (("Draw your own face", (0.062, 0.30)), ("8 ideas to try", (0.40, 0.425)),
             ("Design the coat", (0.20, 0.70)))
    for text, (fx, fy) in notes:
        y = py0 + fy * ph + (fx - 0.5) * pw * math.sin(math.radians(1.5))   # the page is turned 1.5 degrees
        box = sh.pill(MARGIN + 240, y, text, 34)
        sh.leader(box[2] + 2, y, px0 + fx * pw, y)
    sh.pill(SIZE / 2, 1340, "Blank head + wrap: a pet, a friend or anything they love", 32, fill=RED, ink=WHITE)
    _footer(sh)
    return sh


# --- 07 coloring the black & white version --------------------------------------------------------------------
def img_coloring(pdf: Path) -> Sheet:
    sh = Sheet(_pattern_bg((214, 40, 52), RED_DEEP))
    _header(sh, "print, color, then wrap", "Color Them In")
    fan = ("elf-bw", "snowman-bw", "angel-bw", "penguin-bw", "christmas-tree-bw")
    w = 330
    for i, key in enumerate(fan):
        t = i - 2
        page = _page(pdf, key, w)
        sh.paste(page, SIZE / 2 + t * 222 - w / 2 - 20, 300 + abs(t) * 28, shadow=10, angle=-t * 6)
    sh.pill(SIZE / 2, 862, f"{len(rc.CHARACTERS)} black & white characters to color", 34)
    base = 1330
    d = sh.draw
    d.rectangle(_xy(48, base - 8, SIZE - 48, base + 8), fill=(246, 238, 224))
    d.rectangle(_xy(48, base + 6, SIZE - 48, base + 11), fill=GOLD)
    d.rectangle(_xy(48, base + 11, SIZE - 48, base + 52), fill=RED_DEEP)
    sh.boxes.append((48, base - 8, SIZE - 48, base + 52))
    pairs = ("elf", "snowman", "angel")
    slot = (SIZE - 2 * MARGIN) / 3
    for i, key in enumerate(pairs):
        cx = MARGIN + slot * (i + .5)
        bw, col = _roll(key, 116, True), _roll(key, 116)
        sh.paste(bw, cx - 18 - bw.width / S, base + 8 - bw.height / S)
        sh.paste(col, cx + 18, base + 8 - col.height / S)
        sh.arrow(cx - 26, base - 150, cx + 26, base - 150, color=GOLD, width=7)
    _footer(sh)
    return sh


# --- 08 classroom and party use on m3 -------------------------------------------------------------------------
def img_party(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg("m3", (1110, 0, 2646, 1536)))
    _header(sh, "make a whole Christmas crew", "Class + Party Fun")
    for text, cx in (("Classroom crafts", 300), ("Christmas parties", 750), ("Family craft time", 1200)):
        sh.pill(cx, 322, text, 32, fill=RED, ink=WHITE)
    back = [_roll(c.key, 128) for c in rc.CHARACTERS[:6]]
    front = [_roll(c.key, 140) for c in rc.CHARACTERS[6:]]
    pw = max(i.width for i in front) / S
    step = (SIZE - 2 * MARGIN - pw) / 5.5
    for imgs, off, base in ((back, 0.0, 1090), (front, 0.5, 1372)):
        for i, img in enumerate(imgs):
            cx = MARGIN + pw / 2 + (i + off) * step
            sh.paste(img, cx - img.width / S / 2, base - img.height / S)
    _footer(sh)
    return sh


# --- 09 what you get ------------------------------------------------------------------------------------------
def img_included(pdf: Path) -> Sheet:
    from bot.generators.products import rollcraft_suite as rs
    sh = Sheet(_pattern_bg(PINE, PINE_DEEP))
    _header(sh, "everything in your download", "What You Get")
    stack = ("diy", "santa-bw", "santa", "howto", "contents", "cover")
    w = 380
    for i, key in enumerate(stack):
        sh.paste(_page(pdf, key, w), MARGIN + 8 + (5 - i) * 56, 292 + (5 - i) * 38, shadow=10)
    x0 = 846
    d = sh.draw
    cx, cy, r = x0 + 291, 418, 132
    pts = [((cx + r * (1 + .045 * math.cos(16 * math.radians(k))) * math.cos(math.radians(k))) * S,
            (cy + r * (1 + .045 * math.cos(16 * math.radians(k))) * math.sin(math.radians(k))) * S) for k in range(360)]
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .9, cy - r * .9, cx + r * .9, cy + r * .9), fill=CREAM)
    sh.text(cx, cy - 18, str(rs.page_count()), 120, RED, "mm")
    sh.text(cx, cy + 74, "PAGES", 34, RED_DEEP, "mm")
    sh.boxes.append((cx - r, cy - r, cx + r, cy + r))
    lines = ("Cover + clickable contents", "Illustrated how-to page", f"{len(rc.CHARACTERS)} colored characters",
             f"{len(rc.CHARACTERS)} black & white characters", "1 design-your-own page")
    y0 = 584
    sh.card(x0, y0, SIZE - MARGIN, y0 + 470)
    for i, line in enumerate(lines):
        y = y0 + 62 + i * 86
        d = sh.draw
        d.ellipse(_xy(x0 + 34, y - 20, x0 + 74, y + 20), fill=RED)
        d.line(_xy(x0 + 44, y + 1, x0 + 51, y + 9, x0 + 65, y - 8), fill=WHITE, width=5 * S, joint="curve")
        sh.text(x0 + 94, y, line, 31, INK, "lm")
    fy = 1130
    for i, paper in enumerate(rc.PAPERS):
        fx0 = MARGIN + i * ((SIZE - 2 * MARGIN) / 2 + 10)
        fx1 = fx0 + (SIZE - 2 * MARGIN) / 2 - 10
        sh.card(fx0, fy, fx1, fy + 250, fill=CREAM)
        d = sh.draw
        d.rounded_rectangle(_xy(fx0 + 34, fy + 40, fx0 + 174, fy + 210), radius=14 * S, fill=RED)
        sh.text(fx0 + 104, fy + 125, "PDF", 44, WHITE, "mm")
        size = "8.5 x 11 in" if paper.key == "letter" else "210 x 297 mm"
        sh.text(fx0 + 204, fy + 52, paper.label, 50, RED_DEEP)
        sh.text(fx0 + 204, fy + 126, f"{size} · {rs.page_count()} pages", 30, INK, font=REG)
        sh.text(fx0 + 204, fy + 172, "Instant download", 30, INK, font=REG)
    _footer(sh)
    return sh


# --- 10 sizes -------------------------------------------------------------------------------------------------
def img_sizes(pdf: Path) -> Sheet:
    sh = Sheet(_pattern_bg((214, 40, 52), RED_DEEP))
    _header(sh, "true-size pieces", "Sizes")
    sh.card(MARGIN, 280, SIZE - MARGIN, 1400)
    santa = rc.BY_KEY["santa"]
    ppi = 118                                                  # design px per inch (true proportions)
    wrap = _scaled(ra.wrap_image(santa, False, dpi=200).convert("RGBA"), width=(rc.ROLL_AROUND + rc.GLUE_TAB) * ppi)
    wx, wy = 120, 420
    sh.paste(wrap, wx, wy, shadow=6)
    ww, wh = wrap.width / S, wrap.height / S
    sh.arrow(wx + ww / 2, 372, wx, 372, RED, 5)
    sh.arrow(wx + ww / 2, 372, wx + ww, 372, RED, 5)
    total = rc.ROLL_AROUND + rc.GLUE_TAB
    sh.text(wx + ww / 2, 340, f"{total:g} in wide ({rc.ROLL_AROUND:g} in around + {rc.GLUE_TAB:g} in glue strip)",
            28, RED_DEEP, "mb")
    ax = wx + ww + 34
    sh.arrow(ax, wy + wh / 2, ax, wy, RED, 5)
    sh.arrow(ax, wy + wh / 2, ax, wy + wh, RED, 5)
    sh.text(ax + 22, wy + wh / 2, f"{rc.ROLL_H:g} in", 40, RED_DEEP, "lm")
    head = _scaled(ra.head_piece(santa, False), width=rc.HEAD_W * ppi)
    hx, hy = 1000, 330
    sh.paste(head, hx, hy, shadow=6)
    hw, hh = head.width / S, head.height / S
    sh.arrow(hx + hw / 2, hy + hh + 34, hx, hy + hh + 34, RED, 5)
    sh.arrow(hx + hw / 2, hy + hh + 34, hx + hw, hy + hh + 34, RED, 5)
    sh.text(hx + hw / 2, hy + hh + 60, f"head {rc.HEAD_W:g} in wide", 30, RED_DEEP, "mt")
    roll = _roll("santa", 100)
    sh.paste(roll, 1358 - roll.width / S / 2, 1052 - roll.height / S)
    sh.text(1284, 900, "finished", 30, RED_DEEP, "rm", font=REG)
    sh.text(1284, 940, "roll", 30, RED_DEEP, "rm", font=REG)
    tiles = (("US Letter", "8.5 x 11 in"), ("A4", "210 x 297 mm"), ("Print at 100%", "Home printer"),
             ("Fits a standard roll", f"About {rc.ROLL_D:g} in across"))
    ty, tw = 1080, (SIZE - 2 * MARGIN - 60 - 3 * 18) / 4
    for i, (t, sub) in enumerate(tiles):
        x0 = MARGIN + 30 + i * (tw + 18)
        sh.draw.rounded_rectangle(_xy(x0, ty, x0 + tw, ty + 280), radius=22 * S, fill=RED)
        sh.text(x0 + tw / 2, ty + 110, t, 34 if len(t) < 14 else 28, WHITE, "mm")
        sh.text(x0 + tw / 2, ty + 180, sub, 28, (255, 226, 160), "mm", font=REG)
    sh.text(SIZE / 2, 1008, "Trim the wrap's bottom edge for a shorter roll", 30, INK, "mm", font=REG)
    _footer(sh)
    return sh


IMAGES: tuple[tuple[str, Callable[[Path], Sheet]], ...] = (
    ("02_All_12_Characters", img_lineup),
    ("03_Colored_Or_Black_And_White", img_versions),
    ("04_Head_Wrap_Glue_Strip", img_closeup),
    ("05_How_It_Works", img_steps),
    ("06_Design_Your_Own", img_diy),
    ("07_Color_Them_In", img_coloring),
    ("08_Class_And_Party_Fun", img_party),
    ("09_What_You_Get", img_included),
    ("10_Sizes", img_sizes),
)


def build_gallery(folder: Path, only: tuple[str, ...] = ()) -> dict[str, dict]:
    """Render images 02-10 into 02 Listing Images (3000 px) with a 300 px copy in _work/gallery; every image must
    pass the Quality Gate. Returns {name: gate numbers}."""
    from bot.images.render import gate_measure, quality_gate
    layout = ProductFolder(folder)
    pdf = layout.blank_dir / PDF_NAME
    if not pdf.is_file():
        raise FileNotFoundError(f"Build the PDFs first: {pdf}")
    work = folder / "_work" / "gallery"
    work.mkdir(parents=True, exist_ok=True)
    layout.images_dir.mkdir(parents=True, exist_ok=True)
    results, problems = {}, []
    for name, build in IMAGES:
        if only and not any(name.startswith(o) for o in only):
            continue
        sh = build(pdf)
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
    parser = argparse.ArgumentParser(description="Christmas Paper Roll Craft: listing images 01-10 + video")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--only", nargs="*", default=(), help="image name prefixes, e.g. 02 05")
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name, m in build_gallery(args.folder, tuple(args.only)).items():
        print(name, m)
    if args.video:
        print(build_listing_video(args.folder, load_config()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
