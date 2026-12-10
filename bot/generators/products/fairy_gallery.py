"""Fairy House Craft Bundle listing images 02-10 and the listing video, in the approved thumbnail's style.

Same 1500 px design grid (drawn at 3000 px), fonts (Figtree + Cormorant Garamond), deep forest title band with a
gold edge, and cream + gold details as image 01 (fairy_listing.py). Each image has one message and its own layout,
in the owner's order (Dec 5): all 12 fairies by name, colored vs black & white, a close-up of one house page, how it
works in 4 steps, the garden props and their fold stands, the 4-piece play mat with the houses on it, coloring the
black & white version, what you get, design your own. Every picture of the product is real: our PDF pages (pymupdf
renders) and the fairy_art renders of the real walls, roofs, fairies, props and mat. Every number comes from
fairy_content / fairy_suite. The owner's m1 photo is the only photo used.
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
from bot.generators.products import fairy_art as fa
from bot.generators.products import fairy_content as fc
from bot.generators.products import fairy_listing as th
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

S, SIZE, MARGIN = th.S, th.SIZE, th.MARGIN
HEAD_H = 250                        # the title band
FOOT_TOP = 1436                     # the shop-name footer
FOREST, FOREST_DEEP, GOLD, CREAM, ROSE = th.FOREST, th.FOREST_DEEP, th.GOLD, th.CREAM, th.ROSE
ROSE_DEEP = (112, 38, 68)
GOLD_LIGHT = (240, 205, 140)
INK = (40, 46, 38)
WHITE = (255, 255, 255)
BOLD, SEMI, REG, ITALIC = ("Figtree-ExtraBold.ttf", "Figtree-SemiBold.ttf", "Figtree-Regular.ttf",
                           "CormorantGaramond-MediumItalic.ttf")
VIDEO_IMAGES = (1, 2, 3, 4, 5, 7, 8)        # 6 x 1.3 s + 1.9 s hold = 9.7 s (config: 8-10 s)
VIDEO_BACKGROUND = "1E3D27"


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

    def fit(self, text: str, max_w: float, px: float, min_px: float, font: str = BOLD) -> float:
        """The largest size from px down to min_px at which text fits max_w (error if it never does)."""
        while self.width(text, px, font) > max_w:
            px -= 1
            if px < min_px:
                raise ValueError(f"'{text}' does not fit {max_w:.0f} px at {min_px} px")
        return px

    def paste(self, piece: Image.Image, x: float, y: float, shadow: int = 0, product: bool = True,
              angle: float = 0.0) -> tuple[float, float, float, float]:
        """Paste an RGBA piece with its top-left at (x, y) (design px); returns its box."""
        piece = piece.convert("RGBA")
        if angle:
            piece = piece.rotate(angle, resample=Image.BICUBIC, expand=True)
        px, py = round(x * S), round(y * S)
        if shadow:
            sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            sh.paste((20, 25, 15, 120), (px + shadow * S // 2, py + shadow * S), piece.getchannel("A"))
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
                                             fill=(15, 25, 15, 110))
        self.img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
        self.draw.rounded_rectangle(_xy(x0, y0, x1, y1), radius=radius * S, fill=fill,
                                    outline=outline, width=3 * S if outline else 0)
        if product:
            self.boxes.append((x0, y0, x1, y1))

    def pill(self, cx: float, cy: float, text: str, px: float = 30, fill=CREAM, ink=FOREST_DEEP,
             outline=GOLD) -> tuple[float, float, float, float]:
        w, h = self.width(text, px) + px * 1.6, px * 1.9
        box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        self.draw.rounded_rectangle(_xy(*box), radius=h / 2 * S, fill=fill, outline=outline,
                                    width=3 * S if outline else 0)
        self.text(cx, cy, text, px, ink, "mm")
        self.boxes.append(box)
        return box

    def badge(self, cx: float, cy: float, r: float, text: str, px: float = 40, fill=FOREST) -> None:
        self.draw.ellipse(_xy(cx - r, cy - r, cx + r, cy + r), fill=fill, outline=GOLD, width=4 * S)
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
        for r, c in ((15, WHITE), (11, ROSE)):
            d.ellipse(_xy(x1 - r, y1 - r, x1 + r, y1 + r), fill=c)


# --- backgrounds ----------------------------------------------------------------------------------------------
def _photo_bg(blur: float = 0.0) -> Image.Image:
    photo = th._background()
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


def _forest_bg() -> Image.Image:
    return _pattern_bg((58, 110, 72), FOREST_DEEP)


def _rose_bg() -> Image.Image:
    return _pattern_bg((176, 76, 112), ROSE_DEEP)


def _header(sh: Sheet, kicker: str, title: str) -> None:
    d = sh.draw
    d.rectangle(_xy(0, 0, SIZE, HEAD_H), fill=FOREST)
    d.rectangle(_xy(0, HEAD_H - 8, SIZE, HEAD_H), fill=GOLD)
    sh.text(SIZE / 2, 22, kicker, 56, GOLD_LIGHT, "mt", ITALIC)
    sh.text(SIZE / 2, 112, title, 92, WHITE, "mt")


def _footer(sh: Sheet) -> None:
    d = sh.draw
    d.rectangle(_xy(0, FOOT_TOP, SIZE, SIZE), fill=FOREST_DEEP)
    d.rectangle(_xy(0, FOOT_TOP, SIZE, FOOT_TOP + 4), fill=GOLD)
    sh.text(SIZE / 2, (FOOT_TOP + SIZE) / 2 + 2, " ".join(brand_name().upper()), 28, GOLD, "mm")


# --- product pieces -------------------------------------------------------------------------------------------
def _page(pdf: Path, key: str, width: float) -> Image.Image:
    """A whole real PDF page (RGBA) ``width`` design px wide, with a hairline edge."""
    import pymupdf as fitz
    from bot.generators.products.fairy_suite import page_number
    with fitz.open(pdf) as doc:
        page = doc[page_number(key) - 1]
        pix = page.get_pixmap(dpi=round(width * S / (page.rect.width / 72)))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=(205, 195, 182), width=2)
    return img


def _scaled(img: Image.Image, width: float | None = None, height: float | None = None) -> Image.Image:
    k = (width * S / img.width) if width else (height * S / img.height)
    return img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)


def _scene(key: str, height: float, bw: bool = False) -> Image.Image:
    return _scaled(Image.open(fa.scene_png(key, bw, height=900)), height=height)


def _white_to_alpha(img: Image.Image) -> Image.Image:
    """A print piece saved on white (JPEG / gray PNG) as RGBA with the paper made transparent."""
    rgb = np.asarray(img.convert("RGB")).astype(int)
    alpha = np.clip((765 - rgb.sum(axis=2)) * 8, 0, 255).astype(np.uint8)
    out = img.convert("RGBA")
    out.putalpha(Image.fromarray(np.maximum(alpha, _solid(alpha))))
    return out


def _solid(alpha: np.ndarray) -> np.ndarray:
    """Fill the inside of a piece (its holes) so pale areas inside the cut line stay opaque."""
    import cv2
    mask = (alpha > 30).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    filled = mask.copy()
    h, w = mask.shape
    flood = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(filled, flood, (0, 0), 1)
    return ((mask | (1 - filled)) * 255).astype(np.uint8)


# --- 02 all 12 fairies by name --------------------------------------------------------------------------------
def img_fairies(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg(blur=4))
    _header(sh, "each with her own cottage", f"Meet All {len(fc.HOUSES)} Fairies")
    cols, gap = 4, 18
    cw = (SIZE - 2 * MARGIN - (cols - 1) * gap) / cols
    top, bottom = HEAD_H + 26, FOOT_TOP - 22
    ch = (bottom - top - 2 * gap) / 3
    for n, h in enumerate(fc.HOUSES):
        r, c = divmod(n, cols)
        x0, y0 = MARGIN + c * (cw + gap), top + r * (ch + gap)
        sh.card(x0, y0, x0 + cw, y0 + ch)
        scene = _scene(h.key, ch - 118)
        sh.paste(scene, x0 + (cw - scene.width / S) / 2, y0 + 12, product=False)
        px = sh.fit(h.name, cw - 30, 40, 32)
        sh.text(x0 + cw / 2, y0 + ch - 78, h.name, px, FOREST_DEEP, "mm")
        sh.text(x0 + cw / 2, y0 + ch - 34, "Fairy", 28, ROSE, "mm", SEMI)
        sh.badge(x0 + 34, y0 + 34, 24, str(n + 1), 28, fill=ROSE)
    _footer(sh)
    return sh


# --- 03 colored vs black & white ------------------------------------------------------------------------------
def img_versions(pdf: Path) -> Sheet:
    sh = Sheet(_forest_bg())
    _header(sh, "two versions of every house", "Colored or Black & White")
    w = 600
    for key, cx, angle, label, caption in (("rose", SIZE / 2 - 345, 1.5, "COLORED", "Ready to print"),
                                           ("rose-bw", SIZE / 2 + 345, -1.5, "BLACK & WHITE", "Ready to color")):
        page = _page(pdf, key, w)
        sh.paste(page, cx - page.width / S / 2 - 10, 352, shadow=12, angle=angle)
        sh.pill(cx, 300, label, 34)
        sh.pill(cx, 1196, caption, 32, fill=ROSE, ink=WHITE)
    d = sh.draw
    d.ellipse(_xy(SIZE / 2 - 52, 690, SIZE / 2 + 52, 794), fill=GOLD, outline=CREAM, width=5 * S)
    sh.text(SIZE / 2, 742, "OR", 40, FOREST_DEEP, "mm")
    sh.pill(SIZE / 2, 1330, f"All {len(fc.HOUSES)} houses, fairies, props + the play mat in both", 34)
    _footer(sh)
    return sh


# --- 04 close-up of one house page ----------------------------------------------------------------------------
CALLOUTS = (  # (title, detail, marker spot on the page as fractions: on the feature, never on page text)
    ("Wall wrap", "Rolls into a tube", (0.17, 0.33)),
    ("GLUE HERE strip", "Marked on every wall", (0.866, 0.36)),
    ("Cone roof", "Matching roof pattern", (0.20, 0.64)),
    ("Glue edge", "Marked on every roof", (0.385, 0.503)),
    ("Fairy + stand", "Fold back, fold up, glue", (0.875, 0.55)),
)


def img_closeup(pdf: Path) -> Sheet:
    sh = Sheet(_rose_bg())
    _header(sh, "a closer look at one house page", "Wall, Roof + Glue Edges")
    pw, px0, py0 = 832, MARGIN + 6, 286
    page = _page(pdf, "honeybee", pw)
    sh.paste(page, px0, py0, shadow=12)
    ph = page.height / S
    x0, x1 = 948, SIZE - MARGIN
    gap = 16
    ch = (ph - 8 - (len(CALLOUTS) - 1) * gap) / len(CALLOUTS)
    for i, (title, detail, (fx, fy)) in enumerate(CALLOUTS):
        y0 = py0 + 4 + i * (ch + gap)
        sh.card(x0, y0, x1, y0 + ch)
        sh.badge(x0 + 54, y0 + ch / 2, 34, str(i + 1), 38)
        sh.text(x0 + 104, y0 + ch / 2 - 8, title, sh.fit(title, x1 - x0 - 124, 40, 34), ROSE_DEEP, "ls")
        sh.text(x0 + 104, y0 + ch / 2 + 16, detail, 29, INK, "lt", REG)
        mx, my = px0 + fx * pw, py0 + fy * ph
        sh.draw.ellipse(_xy(mx - 30, my - 30, mx + 30, my + 30), fill=WHITE)
        sh.badge(mx, my, 26, str(i + 1), 32)
    _footer(sh)
    return sh


# --- 05 how it works in 4 steps -------------------------------------------------------------------------------
def img_steps(pdf: Path) -> Sheet:
    sh = Sheet(_photo_bg(blur=4))
    _header(sh, "easy for little hands", "How It Works")
    cw, chh = SIZE / 2 - 12 - MARGIN, 556
    cells = ((MARGIN, 272), (SIZE / 2 + 12, 272), (MARGIN, 850), (SIZE / 2 + 12, 850))
    steps = (("Print", "US Letter or A4, at 100%"), ("Cut out", "The wall, the roof + the fairy"),
             ("Roll + glue", "GLUE HERE strip + glue edge"), ("Set it up", "Roof on, fairy at her door"))
    h = fc.BY_KEY["tulip"]
    for i, ((x, y), (title, sub)) in enumerate(zip(cells, steps)):
        sh.card(x, y, x + cw, y + chh)
        sh.badge(x + 62, y + 66, 38, str(i + 1), 42)
        sh.text(x + 118, y + 34, title, 44, ROSE_DEEP)
        sh.text(x + 118, y + 92, sub, 28, INK, font=REG)
        area = (x + 30, y + 150, x + cw - 30, y + chh - 26)          # picture area
        aw, ah = area[2] - area[0], area[3] - area[1]
        cx = (area[0] + area[2]) / 2
        if i == 0:
            for k, dx, ang in (("tulip", -118, 4), ("tulip-bw", 118, -4)):
                pg = _page(pdf, k, ah * 0.72)
                sh.paste(pg, cx + dx - pg.width / S / 2 - 8, area[1] + 4, shadow=8, angle=ang, product=False)
        elif i == 1:
            wall = _scaled(fa.wall_image(h, False, dpi=150).convert("RGBA"), width=aw * 0.66)
            roof = _scaled(fa.roof_image(h, False, dpi=150), width=aw * 0.5)
            fairy = _scaled(Image.open(fa.fairy_png(h.key)), height=ah * 0.62)
            sh.paste(wall, area[0] + 4, area[1] + 4, shadow=6, product=False)
            sh.paste(roof, area[0] + 10, area[3] - roof.height / S - 4, shadow=6, product=False)
            sh.paste(fairy, area[2] - fairy.width / S - 6, area[3] - fairy.height / S, shadow=6, product=False)
        elif i == 2:
            wall = _scaled(fa.wall_image(h, False, dpi=150).convert("RGBA"), width=aw * 0.56)
            tube = _scaled(fa.house_render(h, False, 300, with_roof=False), width=aw * 0.26)
            wy = area[1] + (ah - wall.height / S) / 2
            sh.paste(wall, area[0] + 6, wy, shadow=6, product=False)
            bx = area[2] - tube.width / S - 16
            sh.paste(tube, bx, area[3] - tube.height / S, product=False)
            sh.arrow(area[0] + aw * 0.56 + 18, wy + wall.height / S / 2, bx - 6, wy + wall.height / S / 2,
                     color=ROSE)
        else:
            done = _scene(h.key, ah * 0.98)
            sh.paste(done, cx - done.width / S / 2, area[3] - done.height / S, product=False)
    _footer(sh)
    return sh


# --- 06 garden props and fold stands --------------------------------------------------------------------------
def img_props(pdf: Path) -> Sheet:
    sh = Sheet(_forest_bg())
    _header(sh, "each with a fold-back stand", f"{len(fc.PROPS)} Garden Props")
    cols, gap = 4, 18
    cw = (SIZE - 2 * MARGIN - (cols - 1) * gap) / cols
    top, bottom = HEAD_H + 26, FOOT_TOP - 96
    ch = (bottom - top - 2 * gap) / 3
    for n, p in enumerate(fc.PROPS):
        r, c = divmod(n, cols)
        x0, y0 = MARGIN + c * (cw + gap), top + r * (ch + gap)
        sh.card(x0, y0, x0 + cw, y0 + ch, fill=WHITE)
        piece = _white_to_alpha(Image.open(fa.prop_print(p, False)))
        box = (cw - 40, ch - 74)
        k = min(box[0] * S / piece.width, box[1] * S / piece.height)
        piece = piece.resize((round(piece.width * k), round(piece.height * k)), Image.LANCZOS)
        sh.paste(piece, x0 + (cw - piece.width / S) / 2, y0 + 14 + (box[1] - piece.height / S) / 2, product=False)
        sh.text(x0 + cw / 2, y0 + ch - 32, p.name, sh.fit(p.name, cw - 30, 30, 28, SEMI), FOREST_DEEP, "mm", SEMI)
    sh.pill(SIZE / 2, FOOT_TOP - 46, "Fold back, fold up, glue: every prop stands on its own", 32, fill=ROSE, ink=WHITE)
    _footer(sh)
    return sh


# --- 07 the 4-piece play mat with the houses on it ------------------------------------------------------------
MAT_QUAD = ((230, 560), (1270, 560), (1440, 1290), (60, 1290))     # the mat's corners on the table (TL TR BR BL)


def _homography(src, dst) -> np.ndarray:
    import cv2
    return cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))


def img_mat(pdf: Path) -> Sheet:
    import cv2
    sh = Sheet(_photo_bg(blur=2))
    _header(sh, f"{fc.MAT_GRID[0] * fc.MAT_GRID[1]} pieces tape into one big mat", "Village Play Mat")
    w_in, h_in = fc.mat_size()
    mat = np.asarray(fa.mat_full(False).convert("RGB"))
    mh, mw = mat.shape[:2]
    # the seams between the 4 pieces, dashed in cream so the buyer sees how it goes together
    seam = mat.copy()
    for (x0, y0, x1, y1) in ((mw // 2, 0, mw // 2, mh), (0, mh // 2, mw, mh // 2)):
        length = max(abs(x1 - x0), abs(y1 - y0))
        for t in range(0, length, 60):
            a = (x0 + (x1 - x0) * t // length, y0 + (y1 - y0) * t // length)
            b = (x0 + (x1 - x0) * min(t + 34, length) // length, y0 + (y1 - y0) * min(t + 34, length) // length)
            cv2.line(seam, a, b, (255, 250, 236), 9)
    quad = [(x * S, y * S) for x, y in MAT_QUAD]
    H = _homography(((0, 0), (mw, 0), (mw, mh), (0, mh)), quad)
    warped = cv2.warpPerspective(seam, H, (SIZE * S, SIZE * S), flags=cv2.INTER_AREA)
    mask = cv2.warpPerspective(np.full((mh, mw), 255, np.uint8), H, (SIZE * S, SIZE * S))
    layer = Image.fromarray(warped).convert("RGBA")
    layer.putalpha(Image.fromarray(mask))
    shadow = Image.new("RGBA", sh.img.size, (0, 0, 0, 0))
    shadow.paste((30, 20, 10, 130), (6 * S, 14 * S), Image.fromarray(mask))
    sh.img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12 * S)))
    sh.img.alpha_composite(layer)
    sh.boxes.append((min(x for x, _ in MAT_QUAD), MAT_QUAD[0][1], max(x for x, _ in MAT_QUAD), MAT_QUAD[2][1]))

    def to_screen(fx: float, fy: float) -> tuple[float, float]:
        v = H @ np.array([fx * mw, fy * mh, 1.0])
        return v[0] / v[2] / S, v[1] / v[2] / S

    for letter, (fx, fy) in zip("ABCD", ((.22, 0), (.8, 0), (.25, 1), (.79, 1))):    # each piece's outer edge
        x, y = to_screen(fx, fy)
        sh.badge(x, y, 26, letter, 30, fill=ROSE)
    spots = fa.mat_spots()
    ring = min(spots, key=lambda s: (s[0] - .4) ** 2 + (s[1] - .55) ** 2)
    houses = [s for s in spots if s != ring]
    for h, (fx, fy) in sorted(zip(fc.HOUSES, houses), key=lambda t: t[1][1]):
        x, y = to_screen(fx, fy)
        spot_w = to_screen(fx + .5 * 2 * fc.HOUSE_R / w_in, fy)[0] - to_screen(fx - .5 * 2 * fc.HOUSE_R / w_in, fy)[0]
        house = _scaled(Image.open(fa.house_png(h.key)), width=spot_w)      # true size: the tube's diameter
        sh.paste(house, x - house.width / S / 2, y + spot_w * .12 - house.height / S, product=False)
    x, y = to_screen(*ring)
    ring_w = to_screen(ring[0] + .5, ring[1])[0] - to_screen(ring[0] - .5, ring[1])[0]
    fairy = _scaled(Image.open(fa.fairy_png("rose")), height=ring_w * fc.FAIRY_H / w_in)
    sh.paste(fairy, x - fairy.width / S / 2, y + 8 - fairy.height / S, product=False)
    for text, cx in ((f"{w_in:g} x {h_in:g} in", 330), ("12 house spots + a fairy ring", 870)):
        sh.pill(cx, 312, text, 32)
    sh.pill(1270, 312, "Colored + B&W", 32, fill=ROSE, ink=WHITE)
    _footer(sh)
    return sh


# --- 08 coloring the black & white version --------------------------------------------------------------------
def img_coloring(pdf: Path) -> Sheet:
    sh = Sheet(_rose_bg())
    _header(sh, "print, color, then build", "Color Them In")
    fan = ("lavender-bw", "daisy-bw", "honeybee-bw", "acorn-bw", "dewdrop-bw")
    w = 330
    for i, key in enumerate(fan):
        t = i - 2
        page = _page(pdf, key, w)
        sh.paste(page, SIZE / 2 + t * 222 - w / 2 - 20, 298 + abs(t) * 28, shadow=10, angle=-t * 6)
    sh.pill(SIZE / 2, 862, f"{len(fc.HOUSES)} houses + {len(fc.HOUSES)} fairies to color", 36)
    base = 1340
    d = sh.draw
    d.rectangle(_xy(48, base - 8, SIZE - 48, base + 8), fill=(246, 238, 224))
    d.rectangle(_xy(48, base + 6, SIZE - 48, base + 11), fill=GOLD)
    d.rectangle(_xy(48, base + 11, SIZE - 48, base + 56), fill=FOREST_DEEP)
    sh.boxes.append((48, base - 8, SIZE - 48, base + 56))
    slot = (SIZE - 2 * MARGIN) / 2
    for i, key in enumerate(("lavender", "acorn")):
        cx = MARGIN + slot * (i + .5)
        bw, col = _scene(key, 350, True), _scene(key, 350)
        if bw.width / S + col.width / S + 90 > slot:
            raise ValueError("Color Them In: a before/after pair is wider than its slot")
        sh.paste(bw, cx - 45 - bw.width / S, base + 8 - bw.height / S)
        sh.paste(col, cx + 45, base + 8 - col.height / S)
        sh.arrow(cx - 30, base - 190, cx + 32, base - 190, color=GOLD, width=8)
    _footer(sh)
    return sh


# --- 09 what you get ------------------------------------------------------------------------------------------
def img_included(pdf: Path) -> Sheet:
    from bot.generators.products import fairy_suite as fs
    sh = Sheet(_forest_bg())
    _header(sh, "everything in your download", "What You Get")
    stack = ("diy", "mat-a", "props-1", "rose-bw", "rose", "howto", "contents", "cover")
    w = 360
    for i, key in enumerate(stack):
        k = len(stack) - 1 - i
        sh.paste(_page(pdf, key, w), MARGIN + 8 + k * 50, 290 + k * 30, shadow=10)
    x0 = 846
    d = sh.draw
    cx, cy, r = x0 + 291, 418, 132
    pts = [((cx + r * (1 + .045 * math.cos(16 * math.radians(k))) * math.cos(math.radians(k))) * S,
            (cy + r * (1 + .045 * math.cos(16 * math.radians(k))) * math.sin(math.radians(k))) * S) for k in range(360)]
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .9, cy - r * .9, cx + r * .9, cy + r * .9), fill=CREAM)
    sh.text(cx, cy - 18, str(fs.page_count()), 120, ROSE, "mm")
    sh.text(cx, cy + 74, "PAGES", 34, FOREST_DEEP, "mm")
    sh.boxes.append((cx - r, cy - r, cx + r, cy + r))
    n = len(fc.HOUSES)
    lines = ("Cover + clickable contents", "Illustrated how-to page", f"{n} houses + {n} fairies, colored",
             f"The same {n} in black & white", f"{len(fc.PROPS)} props + {fc.MAT_GRID[0] * fc.MAT_GRID[1]}-piece play mat",
             "Design-your-own page")
    y0 = 584
    sh.card(x0, y0, SIZE - MARGIN, y0 + 500)
    for i, line in enumerate(lines):
        y = y0 + 56 + i * 78
        d = sh.draw
        d.ellipse(_xy(x0 + 30, y - 20, x0 + 70, y + 20), fill=ROSE)
        d.line(_xy(x0 + 40, y + 1, x0 + 47, y + 9, x0 + 61, y - 8), fill=WHITE, width=5 * S, joint="curve")
        sh.text(x0 + 88, y, line, sh.fit(line, SIZE - MARGIN - x0 - 108, 30, 28, SEMI), INK, "lm", SEMI)
    fy = 1150
    for i, paper in enumerate(fc.PAPERS):
        fx0 = MARGIN + i * ((SIZE - 2 * MARGIN) / 2 + 10)
        fx1 = fx0 + (SIZE - 2 * MARGIN) / 2 - 10
        sh.card(fx0, fy, fx1, fy + 250, fill=CREAM)
        d = sh.draw
        d.rounded_rectangle(_xy(fx0 + 34, fy + 40, fx0 + 174, fy + 210), radius=14 * S, fill=ROSE)
        sh.text(fx0 + 104, fy + 125, "PDF", 44, WHITE, "mm")
        size = "8.5 x 11 in" if paper.key == "letter" else "210 x 297 mm"
        sh.text(fx0 + 204, fy + 52, paper.label, 50, FOREST_DEEP)
        sh.text(fx0 + 204, fy + 126, f"{size} · {fs.page_count()} pages", 30, INK, font=REG)
        sh.text(fx0 + 204, fy + 172, "Instant download", 30, INK, font=REG)
    _footer(sh)
    return sh


# --- 10 design your own house ---------------------------------------------------------------------------------
def img_diy(pdf: Path) -> Sheet:
    sample = pdf.parent.parent / "Sample" / pdf.name.replace("Fairy-House-Craft-", "Fairy-House-Craft-Sample-")
    sh = Sheet(_photo_bg(blur=3))
    _header(sh, "a blank house, roof + fairy for their own idea", "Design Your Own")
    blank = _page(pdf, "diy", 600)
    sh.paste(blank, 80, 330, shadow=12, angle=3)
    example = _page(sample, "diy", 660)
    sh.paste(example, SIZE - MARGIN - 690, 360, shadow=14, angle=-2.5)
    sh.pill(390, 300, "The blank page", 34)
    sh.pill(1080, 318, "An example idea", 34, fill=ROSE, ink=WHITE)
    sh.arrow(680, 760, 770, 760, color=GOLD, width=9)
    sh.pill(SIZE / 2, 1352, "Draw the walls + door, pattern the roof, design the fairy", 32, fill=FOREST, ink=WHITE)
    _footer(sh)
    return sh


IMAGES: tuple[tuple[str, Callable[[Path], Sheet]], ...] = (
    ("02_All_12_Fairies", img_fairies),
    ("03_Colored_Or_Black_And_White", img_versions),
    ("04_Wall_Roof_Glue_Edges", img_closeup),
    ("05_How_It_Works", img_steps),
    ("06_Garden_Props_And_Stands", img_props),
    ("07_Village_Play_Mat", img_mat),
    ("08_Color_Them_In", img_coloring),
    ("09_What_You_Get", img_included),
    ("10_Design_Your_Own", img_diy),
)


def build_gallery(folder: Path, only: tuple[str, ...] = ()) -> dict[str, dict]:
    """Render images 02-10 into 02 Listing Images (3000 px) with a 300 px copy in _work/gallery; every image must
    pass the Quality Gate. Returns {name: gate numbers}."""
    from bot.generators.products import fairy_suite as fs
    from bot.images.render import gate_measure, quality_gate
    layout = ProductFolder(folder)
    pdf = layout.blank_dir / fs.print_name(fc.PAPERS[0])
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
    parser = argparse.ArgumentParser(description="Fairy House Craft Bundle: listing images 02-10 + video")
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
