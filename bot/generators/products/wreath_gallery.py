"""Christmas Wreath Craft listing images 02-10 and the listing video, in the approved thumbnail's style.

Same 1500 px design grid (drawn at 3000 px), fonts (Rubik Bold + ListingSerif italic), light wood table with corner
sprigs and the poppy red + gold bands of image 01 (wreath_listing.py). Each image has one message and its own layout,
in the owner's order (Dec 5): all 72 decorations, colored vs black & white (one wreath, split down the middle), the
big door wreath's 4-page split with tape tabs, the small 1-page wreath, both bases, how it works in 4 steps, bows +
name banners, the finished wreath on a front door (code-drawn: no door photo yet), what you get. Every picture of the
product is real: our PDF pages (pymupdf renders) and the wreath_art pieces and renders. Every number comes from
wreath_content / wreath_suite.

    python -m bot.generators.products.wreath_gallery "output/Christmas Wreath Craft" [--only 02 05] [--video]
"""
from __future__ import annotations

from bot.config import brand_name

import logging
import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import wreath_art as wa
from bot.generators.products import wreath_content as wc
from bot.generators.products import wreath_listing as th
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

S, SIZE, MARGIN = th.S, th.SIZE, th.MARGIN
HEAD_H = 250
FOOT_TOP = 1436
RED, RED_DEEP, GOLD, CREAM = th.RED, th.RED_DEEP, th.GOLD, th.CREAM
FOREST = (47, 91, 58)
GOLD_LIGHT = (255, 226, 170)
INK = (52, 40, 36)
WHITE = (255, 255, 255)
BOLD, ITALIC = th.BOLD, th.SERIF_IT
VIDEO_IMAGES = (1, 2, 3, 4, 7, 8, 9)        # 6 x 1.3 s + 1.9 s hold = 9.7 s
VIDEO_BACKGROUND = "B0302A"
# The gingerbread wreath's 24 decorations (image 05 and 06 looks), clockwise from the top: even outer, odd inner.
RING_G = ("gold-star", "red-berries", "mrs-claus", "x-peppermint", "snow-globe", "x-cinnamon-sticks", "angel",
          "sugar-cookie", "x-gingerbread-house", "candy-cane", "nutcracker", "mitten", "x-pinecone", "holly",
          "christmas-tree", "hot-cocoa", "mouse", "x-orange-slice", "stocking", "jingle-bell", "teddy-bear",
          "ornament", "x-robin", "poinsettia")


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
        return tuple(v / S for v in self.draw.textbbox(_xy(x, y), text, font=f, anchor=anchor))

    def width(self, text: str, px: float, font: str = BOLD) -> float:
        return self.draw.textlength(text, font=_font(font, px)) / S

    def paste(self, piece: Image.Image, x: float, y: float, shadow: float = 0, product: bool = True,
              angle: float = 0.0, shadow_alpha: int = 115) -> tuple[float, float, float, float]:
        """Paste an RGBA piece with its top-left at (x, y) (design px); returns its box."""
        piece = piece.convert("RGBA")
        if angle:
            piece = piece.rotate(angle, resample=Image.BICUBIC, expand=True)
        px, py = round(x * S), round(y * S)
        if shadow:
            sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            sh.paste((40, 22, 12, shadow_alpha), (px + round(shadow * S / 2), py + round(shadow * S)),
                     piece.getchannel("A"))
            self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow * S)))
        self.img.alpha_composite(piece, (px, py))
        box = (x, y, x + piece.width / S, y + piece.height / S)
        if product:
            self.boxes.append(box)
        return box

    def center(self, piece: Image.Image, cx: float, cy: float, shadow: float = 8, product: bool = True,
               angle: float = 0.0) -> tuple[float, float, float, float]:
        if angle:
            piece = piece.convert("RGBA").rotate(angle, resample=Image.BICUBIC, expand=True)
        return self.paste(piece, cx - piece.width / S / 2, cy - piece.height / S / 2, shadow, product)

    def card(self, x0: float, y0: float, x1: float, y1: float, fill=CREAM, radius: float = 26, outline=GOLD,
             product: bool = True) -> None:
        sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(_xy(x0 + 4, y0 + 10, x1 + 4, y1 + 10), radius=radius * S,
                                             fill=(40, 22, 12, 100))
        self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
        self.draw.rounded_rectangle(_xy(x0, y0, x1, y1), radius=radius * S, fill=fill, outline=outline,
                                    width=3 * S if outline else 0)
        if product:
            self.boxes.append((x0, y0, x1, y1))

    def pill(self, cx: float, cy: float, text: str, px: float = 32, fill=CREAM, ink=RED_DEEP,
             outline=GOLD) -> tuple[float, float, float, float]:
        w, h = self.width(text, px) + px * 1.6, px * 1.9
        box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(_xy(box[0] + 3, box[1] + 7, box[2] + 3, box[3] + 7), radius=h / 2 * S,
                                             fill=(40, 22, 12, 90))
        self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
        self.draw.rounded_rectangle(_xy(*box), radius=h / 2 * S, fill=fill, outline=outline,
                                    width=3 * S if outline else 0)
        self.text(cx, cy, text, px, ink, "mm")
        self.boxes.append(box)
        return box

    def badge(self, cx: float, cy: float, r: float, text: str, px: float = 40, fill=RED) -> None:
        self.draw.ellipse(_xy(cx - r, cy - r, cx + r, cy + r), fill=fill, outline=GOLD, width=4 * S)
        self.text(cx, cy, text, px, WHITE, "mm")

    def arrow(self, x0: float, y0: float, x1: float, y1: float, color=RED, width: float = 8) -> None:
        d = self.draw
        d.line(_xy(x0, y0, x1, y1), fill=color, width=round(width * S))
        a = math.atan2(y1 - y0, x1 - x0)
        size = width * 3.2
        pts = [(x1, y1), (x1 - size * math.cos(a - .5), y1 - size * math.sin(a - .5)),
               (x1 - size * math.cos(a + .5), y1 - size * math.sin(a + .5))]
        d.polygon([_xy(*p) for p in pts], fill=color)


# --- frame: background, header, footer ------------------------------------------------------------------------
def _bg() -> Image.Image:
    return th._background()


def _red_bg() -> Image.Image:
    """Deep poppy red with a soft vertical gradient and a faint gold snowflake-dot lattice (never flat)."""
    img = Image.new("RGB", (SIZE * S, SIZE * S))
    d = ImageDraw.Draw(img)
    light, deep = (190, 58, 50), (118, 26, 22)
    for y in range(SIZE * S):
        t = abs(y / (SIZE * S) - 0.45) / 0.55
        d.line((0, y, SIZE * S, y), fill=tuple(round(light[i] + (deep[i] - light[i]) * t) for i in range(3)))
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    step = 92
    for row, y in enumerate(range(20, SIZE, step)):
        for x in range(20 + (step // 2 if row % 2 else 0), SIZE, step):
            r = 9
            od.polygon(_xy(x, y - r, x + r * .3, y, x, y + r, x - r * .3, y), fill=(*GOLD, 80))
            od.polygon(_xy(x - r, y, x, y - r * .3, x + r, y, x, y + r * .3), fill=(*GOLD, 80))
    img = img.convert("RGBA")
    img.alpha_composite(over)
    return img


def _header(sh: Sheet, kicker: str, title: str) -> None:
    d = sh.draw
    d.rectangle(_xy(0, 0, SIZE, HEAD_H), fill=RED)
    d.rectangle(_xy(0, HEAD_H - 8, SIZE, HEAD_H), fill=GOLD)
    sh.text(SIZE / 2, 24, kicker, 52, GOLD_LIGHT, "mt", ITALIC)
    px = 92
    while sh.width(title, px) > SIZE - 2 * MARGIN:
        px -= 2
    sh.text(SIZE / 2, 108, title, px, WHITE, "mt")


def _footer(sh: Sheet) -> None:
    d = sh.draw
    d.rectangle(_xy(0, FOOT_TOP, SIZE, SIZE), fill=RED_DEEP)
    d.rectangle(_xy(0, FOOT_TOP, SIZE, FOOT_TOP + 4), fill=GOLD)
    sh.text(SIZE / 2, (FOOT_TOP + SIZE) / 2 + 2, " ".join(brand_name().upper()), 28, GOLD, "mm")


# --- product pieces -------------------------------------------------------------------------------------------
def _page(pdf: Path, key: str, width: float) -> Image.Image:
    """A whole real PDF page (RGBA) ``width`` design px wide, with a hairline edge."""
    import pymupdf as fitz
    from bot.generators.products.wreath_suite import page_number
    with fitz.open(pdf) as doc:
        page = doc[page_number(key) - 1]
        pix = page.get_pixmap(dpi=round(width * S / (page.rect.width / 72)))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=(205, 195, 182), width=2)
    return img


def _scaled(img: Image.Image, width: float | None = None, height: float | None = None) -> Image.Image:
    k = (width * S / img.width) if width else (height * S / img.height)
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)


def _on_white(path: Path) -> Image.Image:
    """A print piece saved on white (its dashed cut line included) as RGBA: the paper outside the cut made clear."""
    from bot.generators.products.fairy_gallery import _white_to_alpha
    return _white_to_alpha(Image.open(path))


def _cut(sticker: Image.Image, long_px: int = 900, line_px: int = 5) -> Image.Image:
    """A sticker as printed (white margin + dashed cut line), transparent outside the line: no paper box."""
    import cv2
    flat = wa.print_sticker(sticker, long_px, False, line_px).convert("RGBA")
    pad = line_px * 2
    k = long_px / max(sticker.size)
    a = sticker.getchannel("A").resize((flat.width - 2 * pad, flat.height - 2 * pad), Image.LANCZOS)
    mask = np.zeros((flat.height, flat.width), np.uint8)
    mask[pad:pad + a.height, pad:pad + a.width] = (np.array(a) > 128) * 255
    mask = cv2.dilate(mask, np.ones((2 * line_px + 3, 2 * line_px + 3), np.uint8))
    flat.putalpha(Image.fromarray(mask))
    return flat


def _deco(key: str, bw: bool = False) -> Image.Image:
    return _cut(wa.piece(key, bw), 700)


def _wreath(base: str, bw: bool = False, name: str | None = "Merry Christmas") -> Image.Image:
    """The finished wreath as on image 01: round base, 24 decorations all around, bow and banner."""
    ring = th.RING if base == "classic" else RING_G
    return wa.finished(base, bw, 1500, name, decorations=ring, full_ring=True,
                       bow="red" if base == "classic" else "plaid")


# --- 02 all 72 decorations ------------------------------------------------------------------------------------
def img_decorations(pdf: Path) -> Sheet:
    sh = Sheet(_bg())
    n = len(wc.DECORATIONS)
    _header(sh, "to color, cut and paste", f"All {n} Decorations")
    cols, rows = 9, 8
    top, bottom = HEAD_H + 92, FOOT_TOP - 24
    sh.card(MARGIN, top, SIZE - MARGIN, bottom, fill=(255, 253, 248))
    cw, ch = (SIZE - 2 * MARGIN - 24) / cols, (bottom - top - 24) / rows
    for i, d in enumerate(wc.DECORATIONS):
        r, c = divmod(i, cols)
        p = _deco(d.key)
        k = min((cw - 8) * S / p.width, (ch - 8) * S / p.height)
        p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS)
        sh.center(p, MARGIN + 12 + (c + .5) * cw, top + 12 + (r + .5) * ch, shadow=0, product=False)
    from bot.generators.products.wreath_suite import GROUPS
    labels = [f"{b - a} {name.lower().replace('christmas ', '')}" for name, a, b in GROUPS]
    px, gap = 30, 12

    def total(px: float) -> float:
        return sum(sh.width(t, px) + px * 1.6 for t in labels) + gap * (len(labels) - 1)
    while total(px) > SIZE - 2 * MARGIN - 8:
        px -= 1
    x = (SIZE - total(px)) / 2
    for t in labels:
        w = sh.width(t, px) + px * 1.6
        sh.pill(x + w / 2, HEAD_H + 46, t, px)
        x += w + gap
    _footer(sh)
    return sh


# --- 03 colored vs black & white: one wreath split down the middle --------------------------------------------
def img_versions(pdf: Path) -> Sheet:
    sh = Sheet(_red_bg())
    _header(sh, "every piece in two versions", "Colored or Black & White")
    color, bw = _wreath("classic", False), _wreath("classic", True)
    h = FOOT_TOP - HEAD_H - 60
    color, bw = _scaled(color, height=h), _scaled(bw, height=h)
    half = color.width // 2
    split = color.copy()
    split.paste(bw.crop((half, 0, bw.width, bw.height)), (half, 0))
    x = SIZE / 2 - split.width / S / 2
    y = HEAD_H + 30
    sh.paste(split, x, y, shadow=10)
    d = sh.draw
    d.line(_xy(SIZE / 2, y - 6, SIZE / 2, y + split.height / S + 6), fill=GOLD, width=6 * S)
    for i, key in enumerate(("reindeer", "x-cardinal", "gingerbread-man")):     # the same pieces, both versions
        cy = HEAD_H + 330 + i * 330
        for bw_side, cx in ((False, 178), (True, SIZE - 178)):
            p = _scaled(_deco(key, bw_side), width=200)
            sh.center(p, cx, cy, shadow=6)
    sh.pill(190, HEAD_H + 74, "COLORED", 34, fill=CREAM, ink=RED_DEEP)
    sh.pill(SIZE - 222, HEAD_H + 74, "BLACK & WHITE", 34, fill=WHITE, ink=INK)
    _footer(sh)
    return sh


# --- 04 the big door wreath: 4 pages, tape tabs -----------------------------------------------------------------
def img_big(pdf: Path) -> Sheet:
    sh = Sheet(_bg())
    _header(sh, "4 pages tape into one big wreath", f"{wc.BIG_D:g} in Door Wreath")
    pw, gap = 300, 26
    x0 = (SIZE - 4 * pw - 3 * gap) / 2
    top = HEAD_H + 50
    for i, (q, _name) in enumerate(wc.QUARTERS):
        pg = _page(pdf, f"big-classic-{q}", pw)
        sh.paste(pg, x0 + i * (pw + gap), top, shadow=6, angle=0)
        sh.badge(x0 + i * (pw + gap) + pw * 0.66, top - 2, 26, str(i + 1), 30)   # in the header's free gap
    page_h = pw * 11 / 8.5
    asm = Image.open(wa.assembly_jpg("classic", False, width=1400)).convert("RGBA")
    asm = _on_white_img(asm)
    ah = FOOT_TOP - (top + page_h) - 70
    asm = _scaled(asm, height=ah)
    ay = top + page_h + 44
    sh.paste(asm, SIZE / 2 - asm.width / S / 2, ay, shadow=8)
    sh.arrow(SIZE / 2, top + page_h + 4, SIZE / 2, ay + 18, width=7)
    sh.pill(250, ay + ah * .32, "Tape tabs A-D", 34)
    sh.pill(250, ay + ah * .52, "Match the letters", 30, fill=RED, ink=WHITE)
    sh.pill(1250, ay + ah * .32, f"{wc.BIG_D:g} in across", 34)
    sh.pill(1250, ay + ah * .52, "US Letter or A4", 30, fill=RED, ink=WHITE)
    _footer(sh)
    return sh


def _on_white_img(img: Image.Image) -> Image.Image:
    """A render on white paper as RGBA: the paper reached from the border (and the center hole) made clear, the white
    inside the pieces kept."""
    import cv2
    rgb = np.asarray(img.convert("RGB"))
    paper = (rgb.min(axis=2) > 232).astype(np.uint8)
    n, labels = cv2.connectedComponents(paper, connectivity=4)
    h, w = paper.shape
    edge = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])))
    edge |= {labels[h // 2, w // 2]} if paper[h // 2, w // 2] else set()                 # the ring's center hole
    clear = np.isin(labels, [l for l in edge if l != 0]) & (paper > 0)
    alpha = np.where(clear, 0, 255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    out = img.convert("RGBA")
    out.putalpha(Image.fromarray(alpha))
    return out


# --- 05 the small 1-page wreath --------------------------------------------------------------------------------
def img_small(pdf: Path) -> Sheet:
    sh = Sheet(_bg())
    _header(sh, "a whole wreath on one page", f"{wc.SMALL_D:g} in Mini Wreath")
    top = HEAD_H + 34
    pw = 690
    x0 = MARGIN
    pg = _page(pdf, "small-gingerbread", pw)
    sh.paste(pg, x0, top, shadow=8)
    page_h = pg.height / S
    look = _scaled(_wreath("gingerbread", False, "Emma"), width=630)
    cx, cy = SIZE - MARGIN - 315, (HEAD_H + FOOT_TOP) / 2
    sh.center(look, cx, cy, shadow=10)
    left = x0 + pw / 2
    sh.pill(left - 170, top + page_h + 66, "1 page per wreath", 32)
    sh.pill(left + 180, top + page_h + 66, "Great for classes", 32, fill=RED, ink=WHITE)
    _footer(sh)
    return sh


# --- 06 both bases -----------------------------------------------------------------------------------------------
def img_bases(pdf: Path) -> Sheet:
    sh = Sheet(_red_bg())
    _header(sh, "pick your favorite, or make both", "Two Wreath Bases")
    size = 610
    y = HEAD_H + 40
    for base, cx, name in (("classic", SIZE / 2 - 335, "The Carter Family"), ("gingerbread", SIZE / 2 + 335, "Emma")):
        b = wa.base_rgba(base, False, size * S)
        sh.paste(b, cx - size / 2, y, shadow=10)
        pill = sh.pill(cx, y + size + 52, wc.BASE_BY_KEY[base].name, 38)
        small = _scaled(_wreath(base, False, name), width=340)
        sh.paste(small, cx - small.width / S / 2, pill[3] + 18, shadow=6)
    _footer(sh)
    return sh


# --- 07 how it works -----------------------------------------------------------------------------------------------
def img_steps(pdf: Path) -> Sheet:
    sh = Sheet(_bg())
    _header(sh, "easy for little hands", "How It Works")
    steps = (("Print + color", "colored or B&W"), ("Cut out", "on the lines"), ("Tape the base", "big wreath"),
             ("Decorate!", "glue + hang"))
    gap = 26
    cw, chh = (SIZE - 2 * MARGIN - gap) / 2, (FOOT_TOP - HEAD_H - 40 - gap) / 2
    pics = (
        lambda: [_deco("snowman", True), _deco("snowman", False)],
        lambda: [_on_white_img(Image.open(wa.small_print("classic", False)))],
        lambda: [_on_white_img(Image.open(wa.assembly_jpg("classic", False, width=1000)).convert("RGBA"))],
        lambda: [_wreath("classic", False, "The Carter Family")],
    )
    for i, ((title, sub), pic) in enumerate(zip(steps, pics)):
        r, c = divmod(i, 2)
        x0, y0 = MARGIN + c * (cw + gap), HEAD_H + 22 + r * (chh + gap)
        sh.card(x0, y0, x0 + cw, y0 + chh, fill=(255, 253, 248))
        imgs = pic()
        ph = chh - 140
        imgs = [_scaled(im, height=ph) for im in imgs]
        total = sum(im.width for im in imgs) / S + 20 * (len(imgs) - 1)
        x = x0 + (cw - total) / 2
        for im in imgs:
            sh.paste(im, x, y0 + 18, shadow=4, product=False)
            x += im.width / S + 20
        sh.badge(x0 + 52, y0 + chh - 62, 36, str(i + 1), 44)
        sh.text(x0 + 104, y0 + chh - 82, title, 44, RED_DEEP, "lm")
        sh.text(x0 + 104, y0 + chh - 38, sub, 32, INK, "lm", ITALIC)
    _footer(sh)
    return sh


# --- 08 bows + name banners ----------------------------------------------------------------------------------------
def img_bows(pdf: Path) -> Sheet:
    sh = Sheet(_red_bg())
    _header(sh, "write a name, pick a bow", "Name Banners + 4 Bows")
    top = HEAD_H + 34
    bh = 410
    xs = [SIZE / 2 + (i - 1.5) * 338 for i in range(4)]
    for b, cx in zip(wc.BOWS, xs):
        bow = _scaled(_cut(wa.bow_piece(b.key, False), 1000, 7), height=bh)
        sh.center(bow, cx, top + bh / 2, shadow=8)
    # 2 x 2 banners: two sample names, the B&W banner to color, and a third name
    banners = [(False, wc.SAMPLE_NAMES[0]), (False, wc.SAMPLE_NAMES[1]), (True, None), (False, wc.SAMPLE_NAMES[2])]
    bw_w = (SIZE - 2 * MARGIN - 30) / 2
    y = top + bh + 34
    row_h = 0.0
    for i, (bw, name) in enumerate(banners):
        ban = _scaled(_cut(wa.banner_with_name(bw, name), 1700, 7), width=bw_w)
        c = i % 2
        sh.paste(ban, MARGIN + c * (bw_w + 30), y, shadow=8)
        row_h = max(row_h, ban.height / S)
        if c == 1:
            y += row_h + 30
    sh.pill(SIZE / 2, (y + FOOT_TOP) / 2, "Big + small sizes  ·  colored + B&W", 34)
    _footer(sh)
    return sh


# --- 09 on the front door (code-drawn door) ---------------------------------------------------------------------
DOOR_X0, DOOR_X1 = 190, 1310


def _door() -> Image.Image:
    """A painted front door on a cream wall (code-drawn, 1500 grid): raised panels, white trim, brass knob."""
    W = SIZE * S
    img = Image.new("RGB", (W, W), (238, 230, 214))
    d = ImageDraw.Draw(img)
    for x in range(0, SIZE, 60):                                     # shiplap wall
        d.line(_xy(x, 0, x, SIZE), fill=(222, 212, 194), width=3 * S)
    dx0, dx1, dy0 = DOOR_X0, DOOR_X1, 170
    d.rectangle(_xy(dx0 - 54, dy0 - 54, dx1 + 54, SIZE), fill=(250, 248, 242))           # trim
    d.rectangle(_xy(dx0 - 54, dy0 - 54, dx1 + 54, SIZE), outline=(214, 206, 192), width=4 * S)
    door = (34, 78, 54)
    d.rectangle(_xy(dx0, dy0, dx1, SIZE), fill=door)
    rng = np.random.default_rng(3)
    arr = np.array(img).astype(np.int16)
    region = arr[dy0 * S:, dx0 * S:dx1 * S]
    region += rng.normal(0, 2.2, region.shape[:2])[..., None].astype(np.int16)           # paint grain
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    mid = (dx0 + dx1) / 2
    cols = ((dx0 + 50, mid - 20), (mid + 20, dx1 - 50))
    rows = ((230, 700), (760, 1240), (1300, 1500))
    for (px0, px1), (py0, py1) in ((c, r) for c in cols for r in rows):
        d.rectangle(_xy(px0, py0, px1, py1), fill=(29, 68, 47))
        d.rectangle(_xy(px0 + 26, py0 + 26, px1 - 26, py1 - 26), fill=(40, 88, 61))
        d.line(_xy(px0, py0, px0 + 26, py0 + 26), fill=(22, 52, 36), width=3 * S)
        d.line(_xy(px1, py1, px1 - 26, py1 - 26), fill=(52, 104, 74), width=3 * S)
    kx = dx1 - 110
    d.ellipse(_xy(kx, 900, kx + 52, 952), fill=(196, 156, 74), outline=(150, 112, 46), width=3 * S)    # knob
    d.ellipse(_xy(kx + 12, 912, kx + 32, 932), fill=(232, 200, 128))
    return img.convert("RGBA")


DOOR_PHOTO = wa.ART / "door.jpg"          # the owner's door photo (1:1); without it the door is code-drawn
# The blank round plaque on the owner's door (photo px, measured by a circle fit on its thin gold rim, Dec 5) and the
# porch it sits in (door frame + garland, lanterns, trees: the product scene for the Quality Gate).
DOOR_CIRCLE = (1023.5, 659.9, 240.0)      # center x, center y, outer rim radius
DOOR_KEEP = (100, 1700)                   # photo y: the top of the garland, the bottom of the lanterns (both stay visible)
DOOR_PORCH = (100, 90, 1950, 1720)        # x0, y0, x1, y1: the door, garland, lanterns and trees (the product scene)
DOOR_COVER = 1.08                         # the wreath base is 8% wider than the plaque, so its gold rim is hidden
WARM = (1.0, 0.965, 0.9)                  # the photo's warm evening light, applied lightly to the wreath


def _warm(img: Image.Image, light: float = 0.97) -> Image.Image:
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    arr[..., :3] *= np.array(WARM, np.float32) * light
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _photo_door() -> Sheet:
    """Image 09 on the owner's photo: the whole photo at full width, moved down so the garland clears the title band
    and the lanterns clear the footer; the finished wreath centered on the plaque, its base 8% wider than the plaque.
    Returns the sheet and where the photo sits: (design px per photo px, photo top in design px)."""
    photo = Image.open(DOOR_PHOTO).convert("RGB")
    side = min(photo.size)
    photo = photo.crop(((photo.width - side) // 2, (photo.height - side) // 2,
                        (photo.width + side) // 2, (photo.height + side) // 2))
    k = SIZE / side
    lo, hi = HEAD_H + 2 - DOOR_KEEP[0] * k, FOOT_TOP - 2 - DOOR_KEEP[1] * k
    if lo > hi:
        raise ValueError("door.jpg: the garland and the lanterns don't both fit between the title band and footer")
    dy = (lo + hi) / 2
    canvas = Image.new("RGB", (SIZE * S, SIZE * S), RED)
    canvas.paste(photo.resize((SIZE * S, SIZE * S), Image.LANCZOS), (0, round(dy * S)))
    sh = Sheet(canvas)
    cx0, cy0, rim = DOOR_CIRCLE
    xc, yc, r_base = cx0 * k, cy0 * k + dy, rim * DOOR_COVER * k
    _probe, (_x, _y, pr) = wa.finished("classic", False, 1500, "The Carter Family", decorations=th.RING,
                                       full_ring=True, centered=True)
    width = round(1500 * r_base * S / pr)
    wreath, (wx, wy, wr) = wa.finished("classic", False, width, "The Carter Family", decorations=th.RING,
                                       full_ring=True, centered=True)
    sh.paste(_warm(wreath), xc - wx / S, yc - wy / S, shadow=16, shadow_alpha=235)       # soft shadow on the door
    x0, y0, x1, y1 = DOOR_PORCH
    sh.boxes.append((x0 * k, max(HEAD_H, y0 * k + dy), x1 * k, min(FOOT_TOP, y1 * k + dy)))
    sh.door = {"k": k, "dy": dy, "center": (xc, yc), "plaque_r": rim * k, "base_r": wr / S}
    return sh


def img_door(pdf: Path) -> Sheet:
    if DOOR_PHOTO.is_file():
        sh = _photo_door()
        _header(sh, "hang it on your front door", "Ready for the Holidays")
        d = sh.door
        # on the door's bottom panel, between the two lanterns (never over the garland, lanterns or trees)
        sh.pill(d["center"][0], 1500 * d["k"] + d["dy"], f"{wc.BIG_D:g} in door wreath", 32)
        _footer(sh)
        return sh
    sh = Sheet(_door())
    _header(sh, "hang it on your front door", "Ready for the Holidays")
    wreath = _scaled(_wreath("classic", False, "The Carter Family"), width=860)
    cx = SIZE / 2
    top = HEAD_H + 50
    d = sh.draw
    d.rectangle(_xy(cx - 14, HEAD_H, cx + 14, top + 150), fill=RED)                       # ribbon hanger
    d.rectangle(_xy(cx - 14, HEAD_H, cx - 6, top + 150), fill=(200, 70, 60))
    sh.paste(wreath, cx - wreath.width / S / 2, top, shadow=12)
    sh.boxes.append((DOOR_X0 - 54, HEAD_H, DOOR_X1 + 54, FOOT_TOP))                       # the door and its trim
    sh.pill(cx, FOOT_TOP - 62, f"{wc.BIG_D:g} in door wreath  ·  your name on the banner", 32)
    _footer(sh)
    return sh


# --- 10 what you get ------------------------------------------------------------------------------------------------
def img_files(pdf: Path) -> Sheet:
    from bot.generators.products import wreath_suite as ws
    sh = Sheet(_red_bg())
    n = ws.page_count()
    _header(sh, "instant download, print at home", "What You Get")
    keys = ("cover", "contents", "big-classic-tl", "big-deco-1", "small-gingerbread", "big-deco-6-bw")
    pw = 370
    for i, k in enumerate(keys):
        r, c = divmod(i, 3)
        pg = _page(pdf, k, pw)
        x = 530 + c * 255 + (20 if r else 0)
        y = HEAD_H + 40 + r * 540
        sh.paste(pg, x, y, shadow=8, angle=(-4, 3, -2)[c] if r == 0 else (3, -3, 4)[c])
    x0, x1 = MARGIN, 500
    y = HEAD_H + 60
    for paper in wc.PAPERS:
        sh.card(x0, y, x1, y + 220)
        sh.draw.rounded_rectangle(_xy(x0 + 24, y + 30, x0 + 116, y + 150), radius=10 * S, fill=RED)
        sh.text(x0 + 70, y + 90, "PDF", 30, WHITE, "mm")
        sh.text(x0 + 140, y + 58, paper.label, 40, RED_DEEP, "lm")
        sh.text(x0 + 140, y + 108, f"{n} pages", 32, INK, "lm")
        sh.text(x0 + 140, y + 152, "colored + B&W", 30, INK, "lm", ITALIC)
        y += 260
    for i, t in enumerate((f"{len(wc.DECORATIONS)} decorations", "2 sizes · 2 bases", "4 bows · name banners",
                           "Print at home")):
        sh.pill((x0 + x1) / 2, y + 50 + i * 112, t, 34, fill=CREAM)
    _footer(sh)
    return sh


IMAGES: tuple[tuple[str, Callable[[Path], Sheet]], ...] = (
    ("02_All_72_Decorations", img_decorations),
    ("03_Colored_Or_Black_And_White", img_versions),
    ("04_Big_Door_Wreath", img_big),
    ("05_Small_Wreath", img_small),
    ("06_Two_Wreath_Bases", img_bases),
    ("07_How_It_Works", img_steps),
    ("08_Name_Banners_And_Bows", img_bows),
    ("09_On_Your_Door", img_door),
    ("10_What_You_Get", img_files),
)


def build_gallery(folder: Path, only: tuple[str, ...] = ()) -> dict[str, dict]:
    """Render images 02-10 into 02 Listing Images (3000 px) with a 300 px copy in _work/gallery; every image must
    pass the Quality Gate. Returns {name: gate numbers}."""
    from bot.generators.products import wreath_suite as ws
    from bot.images.render import gate_measure, quality_gate
    layout = ProductFolder(folder)
    pdf = layout.sample_dir / ws.print_name(wc.PAPERS[0], sample=True)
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
    parser = argparse.ArgumentParser(description="Christmas Wreath Craft: listing images 02-10 + video")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--only", nargs="*", default=(), help="image name prefixes, e.g. 02 05")
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    load_config()
    for name, m in build_gallery(args.folder, tuple(args.only)).items():
        print(name, round(m["product_share"], 2), round(m["largest_empty"], 2), m["smallest_key_text"])
    if args.video:
        print(build_listing_video(args.folder, load_config()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
