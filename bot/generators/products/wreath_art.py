"""Christmas Wreath Craft art: cut the owner's sheets into clean pieces with dashed cut lines, split the big wreath
bases into 4 quarters with tape tabs, and render the finished wreaths from the real pieces.

* Bases (wreath-classic / wreath-gingerbread + -bw): the ring is found by its ink (holes filled, the center hole kept),
  centered, given a smooth white die-cut margin and a dashed cut line on its outer edge and around its center hole.
  The big door wreath is split into 4 quarters (one per page), each with a gray tape tab on one joint and match
  letters (A-D) on both sides of every joint.
* Decorations: 48 clean pictures from Christmas Bingo (bingo_art.piece: character heads with a brown reindeer nose,
  Rule 11; motifs; icons), 12 wreath extras cut from wreath-extras.jpg (its line art is traced here: the owner has no
  black-and-white sheet for it) and 12 word tags drawn in code. Every piece becomes a sticker: the art, a white margin
  and a dashed cut line.
* Bows (2 x 2 sheet) and the name banner: cut the same way; the Sample file's banners carry example names.
* The line art of every sheet is pure black on white (no gray paper shading, no tint).
Pieces are cached in assets/christmas-wreath/pieces/ and rebuilt when a source sheet or this module is newer.
"""
from __future__ import annotations

import logging
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from bot.config import PROJECT_ROOT
from bot.generators.products import wreath_content as wc

log = logging.getLogger(__name__)

ART = PROJECT_ROOT / "assets" / wc.ART_DIR_NAME
PIECES = ART / "pieces"
CUT_INK = (60, 60, 60)
PIECE_PX = 460             # a decoration's long side in its print file (2.0 in big: 230 dpi; small: 440 dpi)
BOW_PX = 1000              # 4.2 in big: 240 dpi
BANNER_PX = 1700           # 7.0 in big: 243 dpi
RIM = 0.0026                # the round cut line's width (share of the base's size): about 0.9 mm in print
RIM_INK = (44, 38, 36)
QUARTER_PAD = 8             # px of white around a quarter (BIG_DPI), so its straight cut edges show
SMALL_DPI = 240            # the 7 in small base: sharp in print, light enough for Etsy's 20 MB


class ArtError(RuntimeError):
    """A source sheet is missing or a piece could not be found on it."""


def _hex(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _font(name: str, px: int) -> ImageFont.FreeTypeFont:
    from bot.generators.pdf_gen import FONTS_DIR
    return ImageFont.truetype(str(FONTS_DIR / name), max(1, int(px)))


def sheet_path(name: str) -> Path:
    path = ART / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing art file: {path}. Save it under that exact name.")
    return path


@lru_cache(maxsize=16)
def _sheet(name: str) -> np.ndarray:
    return np.array(Image.open(sheet_path(name)).convert("RGB"))


def line_art(rgb: np.ndarray, lo: int = 80, hi: int = 195) -> np.ndarray:
    """Pure black lines on white: <= lo black, >= hi white (the gray paper shading and any tint go)."""
    g = rgb.astype(np.float32).min(axis=2)
    v = (np.clip((g - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    return np.repeat(v[:, :, None], 3, axis=2)


def whiten(rgb: np.ndarray, paper: float = 243.0) -> np.ndarray:
    """The paper becomes pure white; the art keeps its colors."""
    return np.clip(rgb.astype(np.float32) * 255.0 / paper, 0, 255).astype(np.uint8)


def trace(rgb: np.ndarray) -> np.ndarray:
    """Coloring-book line art traced from a painted sheet: its dark outlines (large dark areas hollowed to their
    edge, so they can be colored) plus the borders between its color areas (mean-shift flattened, Canny edges);
    specks and short scribbles removed. Black on white, RGB."""
    lum = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32), (0, 0), 1.2)
    dark = lum < 70
    dark &= ~cv2.erode(dark.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    flat = cv2.pyrMeanShiftFiltering(cv2.bilateralFilter(rgb, 9, 60, 9), 10, 36)
    edges = cv2.Canny(cv2.cvtColor(flat, cv2.COLOR_RGB2GRAY), 60, 150) > 0
    edges = _drop_small(edges, 40)
    lines = dark | cv2.dilate(edges.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
    lines = _drop_small(lines, 30)
    out = cv2.GaussianBlur(np.where(lines, 0, 255).astype(np.uint8), (3, 3), 0)
    return np.repeat(out[:, :, None], 3, axis=2)


def _drop_small(mask: np.ndarray, min_px: int) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_px
    return keep[labels]


def _ellipse(k: int) -> np.ndarray:
    k = max(3, int(k)) | 1
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def _filled(mask: np.ndarray) -> np.ndarray:
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(mask.shape, np.uint8)
    cv2.drawContours(out, contours, -1, 1, thickness=cv2.FILLED)
    return out


def grid_boxes(rgb: np.ndarray, cols: int, rows: int, level: int = 236) -> list[tuple[int, int, int, int]]:
    """The pictures of a cols x rows sheet (x0, y0, x1, y1) in reading order: ink blobs joined by a closing, each
    given to the grid cell holding its center, so a picture reaching past its cell line stays whole."""
    h, w = rgb.shape[:2]
    ink = cv2.morphologyEx((rgb.min(axis=2) < level).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    joined = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, _ellipse(w // 90))
    n, _labels, stats, cents = cv2.connectedComponentsWithStats(joined)
    boxes: list[list[int] | None] = [None] * (cols * rows)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 0.00004 * w * h:
            continue
        cx, cy = cents[i]
        slot = min(int(cy / h * rows), rows - 1) * cols + min(int(cx / w * cols), cols - 1)
        x, y, bw_, bh = (int(v) for v in stats[i, :4])
        b = boxes[slot]
        boxes[slot] = [x, y, x + bw_, y + bh] if b is None else [min(b[0], x), min(b[1], y),
                                                                 max(b[2], x + bw_), max(b[3], y + bh)]
    if any(b is None for b in boxes):
        raise ArtError(f"Found pictures in only {sum(b is not None for b in boxes)} of the {cols * rows} grid cells.")
    return [tuple(b) for b in boxes]


def _crop(rgb: np.ndarray, box, pad_frac: float = 0.03) -> np.ndarray:
    x0, y0, x1, y1 = box
    pad = round(pad_frac * max(x1 - x0, y1 - y0))
    return rgb[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad].copy()


# --- stickers: art + white margin + one cut shape ---------------------------------------------------------------
def cut_shape(rgb: np.ndarray, margin: float = 0.035, level: int = 236, smooth: float = 0.05) -> np.ndarray:
    """The die-cut shape of a picture on white (uint8 0/1): its silhouette, holes filled, grown by ``margin`` (share
    of the long side) and smoothed, joined into ONE shape (a child cuts one piece)."""
    long_side = max(rgb.shape[:2])
    ink = (rgb.min(axis=2) < level).astype(np.uint8)
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    sil = _filled(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, _ellipse(long_side * 0.02)))
    cut = cv2.dilate(sil, _ellipse(2 * margin * long_side))
    cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, _ellipse(smooth * long_side))
    for grow in (0.08, 0.14, 0.22):                          # parts that float apart (lights, sparkles) are joined
        n, labels, stats, _ = cv2.connectedComponentsWithStats(cut)
        if n <= 2:
            break
        cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, _ellipse(grow * long_side))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cut)
    if n > 2:
        cut = cv2.fillConvexPoly(np.zeros_like(cut), cv2.convexHull(np.argwhere(cut > 0)[:, ::-1]), 1)
    return _filled(cut)


def sticker(rgb: np.ndarray, margin: float = 0.035, level: int = 236) -> Image.Image:
    """RGBA: the picture, a clean white margin inside its cut shape, transparent outside (padded so the shape never
    touches the edge), trimmed to the cut shape."""
    pad = round(margin * max(rgb.shape[:2])) + 6
    rgb = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cut = cut_shape(rgb, margin, level)
    alpha = cv2.GaussianBlur(cut.astype(np.float32) * 255, (3, 3), 0).astype(np.uint8)
    img = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    return img.crop(img.getbbox())


def dashed_outline(img: Image.Image, mask: np.ndarray, ox: int = 0, oy: int = 0, width: int = 4,
                   dash: int = 18, gap: int = 11, color=CUT_INK) -> None:
    """A dashed cut line on every edge of ``mask`` (outer edges and holes), drawn into ``img`` at (ox, oy)."""
    contours, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = ImageDraw.Draw(img)
    for cnt in contours:
        if cv2.contourArea(cnt) < 50:
            continue
        pts = cnt[:, 0, :].astype(float)
        acc, on = 0.0, True
        for (x0, y0), (x1, y1) in zip(pts, np.roll(pts, -1, axis=0)):
            if on:
                d.line((x0 + ox, y0 + oy, x1 + ox, y1 + oy), fill=color, width=width)
            acc += math.hypot(x1 - x0, y1 - y0)
            if acc >= (dash if on else gap):
                acc, on = 0.0, not on


def solid_outline(img: Image.Image, mask: np.ndarray, width: int = 4, color=RIM_INK) -> None:
    """A fine solid cut line on every edge of ``mask``."""
    contours, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    arr = np.array(img.convert("RGB"))
    cv2.drawContours(arr, [c for c in contours if cv2.contourArea(c) >= 50], -1, color, width, lineType=cv2.LINE_AA)
    img.paste(Image.fromarray(arr))


def print_sticker(piece: Image.Image, long_px: int, bw: bool, line_px: int = 4) -> Image.Image:
    """The sticker flattened on white at ``long_px`` with its dashed cut line (RGB, or L for line art)."""
    k = long_px / max(piece.size)
    piece = piece.resize((max(1, round(piece.width * k)), max(1, round(piece.height * k))), Image.LANCZOS)
    pad = line_px * 2
    out = Image.new("RGB", (piece.width + 2 * pad, piece.height + 2 * pad), "white")
    out.paste(piece, (pad, pad), piece)
    mask = np.zeros((out.height, out.width), np.uint8)
    mask[pad:pad + piece.height, pad:pad + piece.width] = np.array(piece.getchannel("A")) > 128
    dashed_outline(out, mask, width=line_px, dash=line_px * 5, gap=line_px * 3)
    return out.convert("L") if bw else out


def _fresh(out: Path, *sources: Path) -> bool:
    if not out.is_file():
        return False
    newest = max([s.stat().st_mtime for s in sources] + [Path(__file__).stat().st_mtime,
                                                         (Path(__file__).parent / "wreath_content.py").stat().st_mtime])
    return out.stat().st_mtime >= newest


def _sfx(bw: bool) -> str:
    return "-bw" if bw else ""


def _save(img: Image.Image, stem: str, bw: bool, quality: int = 84) -> Path:
    PIECES.mkdir(parents=True, exist_ok=True)
    if img.mode == "RGBA":
        out = PIECES / f"{stem}.png"
        img.save(out, optimize=True)
    elif bw:                                   # line art as grayscale JPEG: a fraction of a lossless PNG in the PDF
        out = PIECES / f"{stem}.jpg"
        img.convert("L").save(out, quality=quality, optimize=True)
    else:
        out = PIECES / f"{stem}.jpg"
        img.convert("RGB").save(out, quality=quality, optimize=True)
    return out


# --- decorations ---------------------------------------------------------------------------------------------
@lru_cache(maxsize=2)
def extras_sheet(bw: bool) -> np.ndarray:
    """wreath-extras, colored (paper whitened) or traced to line art."""
    rgb = _sheet("wreath-extras")
    return trace(rgb) if bw else whiten(rgb)


@lru_cache(maxsize=1)
def _extras_boxes() -> list:
    return grid_boxes(_sheet("wreath-extras"), 3, 4)


def _sources(dec: wc.Decoration, bw: bool) -> list[Path]:
    if dec.source == "bingo":
        from bot.generators.products import bingo_art as ba
        from bot.generators.products import bingo_content as bc
        return [ba.piece(bc.BY_KEY[dec.ref], bw)]
    if dec.source == "extras":
        return [sheet_path("wreath-extras")]
    return []


def picture(dec: wc.Decoration, bw: bool = False) -> np.ndarray:
    """The decoration's art on white, RGB (tags: drawn)."""
    if dec.source == "bingo":
        return np.array(Image.open(_sources(dec, bw)[0]).convert("RGB"))
    if dec.source == "extras":
        return _crop(extras_sheet(bw), _extras_boxes()[int(dec.ref)])
    return np.array(tag_image(str(dec.ref), wc.TAGS.index(str(dec.ref)), bw))


TAG_COLORS = (("B0302A", "FBF1DC", "D9B15E"), ("2F5B3A", "FBF1DC", "D9B15E"), ("D9B15E", "7A1D18", "7A1D18"),
              ("FBF1DC", "B0302A", "B0302A"))          # (fill, text, ring)


def _tag_lines(words: str) -> list[str]:
    parts = words.split()
    if len(parts) <= 1:
        return parts
    if len(parts) == 2:
        return parts
    best = min(range(1, len(parts)), key=lambda i: abs(len(" ".join(parts[:i])) - len(" ".join(parts[i:]))))
    return [" ".join(parts[:best]), " ".join(parts[best:])]


def tag_image(words: str, index: int, bw: bool, size: int = 640) -> Image.Image:
    """A word tag: a round badge, scalloped seal, gift tag or rounded label (by index), the words in the serif,
    colored (fill, gold ring) or black-and-white (outline shape, hollow letters to color). RGB on white."""
    fill, text, ring = (_hex(c) for c in TAG_COLORS[index % 4])
    if bw:
        fill, text, ring = (255, 255, 255), (255, 255, 255), (0, 0, 0)
    shape = index % 4
    W = size
    H = size if shape in (0, 1) else round(size * 0.62)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    lw = round(W * 0.018)
    p = round(W * 0.04)
    inset = round(W * 0.035)
    if shape == 0:
        d.ellipse((p, p, W - p, H - p), fill=fill, outline=(0, 0, 0) if bw else ring, width=lw)
        d.ellipse((p + inset, p + inset, W - p - inset, H - p - inset), outline=ring, width=max(2, lw // 2))
        box = (W * .15, H * .2, W * .85, H * .8)
    elif shape == 1:
        cx, cy, r = W / 2, H / 2, W / 2 - p
        pts = [(cx + r * (1 + .06 * math.cos(18 * a)) / 1.06 * math.cos(a), cy + r * (1 + .06 * math.cos(18 * a)) / 1.06
                * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 540)]
        d.polygon(pts, fill=fill, outline=(0, 0, 0) if bw else ring, width=lw)
        rr = r * .8
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=ring, width=max(2, lw // 2))
        box = (W * .19, H * .22, W * .81, H * .78)
    elif shape == 2:                                         # gift tag: notched left end with a string hole
        n = H * .32
        pts = [(p + n, p), (W - p, p), (W - p, H - p), (p + n, H - p), (p, H / 2 + n * .55), (p, H / 2 - n * .55)]
        d.polygon(pts, fill=fill, outline=(0, 0, 0) if bw else ring)
        d.line(pts + [pts[0]], fill=(0, 0, 0) if bw else ring, width=lw, joint="curve")
        hr = H * .06
        d.ellipse((p + n * .55 - hr, H / 2 - hr, p + n * .55 + hr, H / 2 + hr), fill="white", outline=(0, 0, 0) if bw
                  else ring, width=max(2, lw // 2))
        box = (p + n * 1.35, H * .2, W - p * 2.2, H * .8)
    else:
        d.rounded_rectangle((p, p, W - p, H - p), radius=H * .22, fill=fill, outline=(0, 0, 0) if bw else ring, width=lw)
        d.rounded_rectangle((p + inset, p + inset, W - p - inset, H - p - inset), radius=H * .16, outline=ring,
                            width=max(2, lw // 2))
        box = (W * .12, H * .2, W * .88, H * .8)
    lines = _tag_lines(words)
    bx0, by0, bx1, by1 = box
    px = round((by1 - by0) / max(1.6, len(lines) * 1.15))
    while px > 10:
        f = _font(wc.FONTS["serif"]["semibold"], px)
        widths = [d.textlength(line, font=f) for line in lines]
        if max(widths) <= bx1 - bx0 and px * 1.15 * len(lines) <= by1 - by0:
            break
        px -= 2
    f = _font(wc.FONTS["serif"]["semibold"], px)
    lh = px * 1.12
    y = (by0 + by1) / 2 - lh * (len(lines) - 1) / 2
    stroke = max(2, round(px * .05)) if bw else 0
    for line in lines:
        d.text(((bx0 + bx1) / 2, y), line, font=f, fill=text, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += lh
    return img


@lru_cache(maxsize=512)
def piece(key: str, bw: bool = False) -> Image.Image:
    """The decoration as a sticker (RGBA, white margin, transparent outside its cut shape)."""
    dec = wc.DECO_BY_KEY[key]
    if dec.source == "tag":
        return sticker(picture(dec, bw), margin=0.03, level=250)
    return sticker(picture(dec, bw))


def piece_print(key: str, bw: bool = False) -> Path:
    """The decoration as it goes into the PDFs: on white with its dashed cut line (one file per piece and version,
    used at both sizes, so each PDF holds it once)."""
    stem = f"deco-{key}{_sfx(bw)}"
    out = PIECES / f"{stem}.jpg"
    if _fresh(out, *_sources(wc.DECO_BY_KEY[key], bw)):
        return out
    return _save(print_sticker(piece(key, bw), PIECE_PX, bw), stem, bw)


# --- bows and banner -----------------------------------------------------------------------------------------
def _bow_rgb(bow: wc.Bow, bw: bool) -> np.ndarray:
    rgb = _sheet(f"wreath-bows{_sfx(bw)}")
    crop = _crop(rgb, grid_boxes(rgb, 2, 2, level=230)[bow.slot])
    return line_art(crop) if bw else whiten(crop)


@lru_cache(maxsize=16)
def bow_piece(key: str, bw: bool = False) -> Image.Image:
    bow = next(b for b in wc.BOWS if b.key == key)
    return sticker(_bow_rgb(bow, bw), margin=0.03)


def bow_print(key: str, bw: bool = False) -> Path:
    stem = f"bow-{key}{_sfx(bw)}"
    out = PIECES / f"{stem}.jpg"
    if _fresh(out, sheet_path(f"wreath-bows{_sfx(bw)}")):
        return out
    return _save(print_sticker(bow_piece(key, bw), BOW_PX, bw, line_px=6), stem, bw)


def _banner_rgb(bw: bool) -> np.ndarray:
    rgb = _sheet(f"name-banner{_sfx(bw)}")
    ink = (rgb.min(axis=2) < (200 if bw else 222)).astype(np.uint8)
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(ink)
    x0, x1 = np.percentile(xs, (0.05, 99.95)).astype(int)
    y0, y1 = np.percentile(ys, (0.05, 99.95)).astype(int)
    crop = _crop(rgb, (x0, y0, x1, y1), 0.01)
    return line_art(crop) if bw else whiten(crop, 240)


@lru_cache(maxsize=2)
def banner_piece(bw: bool = False) -> Image.Image:
    return sticker(_banner_rgb(bw), margin=0.018, level=226 if not bw else 236)


@lru_cache(maxsize=2)
def banner_box(bw: bool = False) -> tuple[float, float, float, float]:
    """The writing area of the banner (fractions of the banner piece): the flat middle of the ribbon."""
    return (0.27, 0.22, 0.73, 0.48)


def banner_with_name(bw: bool, name: str | None) -> Image.Image:
    """The banner sticker, with an example name written on it (Sample) or blank (the buyer writes it)."""
    img = banner_piece(bw).copy()
    if name:
        bx0, by0, bx1, by1 = banner_box(bw)
        W, H = img.size
        d = ImageDraw.Draw(img)
        px = round((by1 - by0) * H * .72)
        while px > 8 and d.textlength(name, font=_font(wc.FONTS["serif"]["italic"], px)) > (bx1 - bx0) * W:
            px -= 2
        d.text(((bx0 + bx1) / 2 * W, (by0 + by1) / 2 * H), name, font=_font(wc.FONTS["serif"]["italic"], px),
               fill=(40, 40, 40) if bw else _hex(wc.RED_DEEP), anchor="mm")
    return img


def banner_print(bw: bool, name: str | None = None) -> Path:
    tag = "" if not name else "-" + "".join(ch for ch in name.lower() if ch.isalnum())
    stem = f"banner{tag}{_sfx(bw)}"
    out = PIECES / f"{stem}.jpg"
    if _fresh(out, sheet_path(f"name-banner{_sfx(bw)}")):
        return out
    return _save(print_sticker(banner_with_name(bw, name), BANNER_PX, bw, line_px=6), stem, bw)


# --- wreath bases ----------------------------------------------------------------------------------------------
@lru_cache(maxsize=4)
def ring(base_key: str, bw: bool = False) -> tuple[np.ndarray, np.ndarray, tuple[float, float, float, float]]:
    """The base art (RGB, paper white or line art), its ring silhouette (center hole kept open) and its geometry
    (cx, cy, outer radius, hole radius) in sheet pixels."""
    b = wc.BASE_BY_KEY[base_key]
    rgb = _sheet(f"{b.sheet}{_sfx(bw)}")
    art = line_art(rgb) if bw else whiten(rgb)
    h, w = rgb.shape[:2]
    ink = cv2.morphologyEx((rgb.min(axis=2) < 225).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, _ellipse(w * 0.025))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(closed)
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    closed = (labels == big).astype(np.uint8)
    full = _filled(closed)
    holes = (full == 1) & (closed == 0)
    n, labels, stats, cents = cv2.connectedComponentsWithStats(holes.astype(np.uint8))
    if n < 2:
        raise ArtError(f"{b.sheet}: found no center hole in the wreath.")
    ys, xs = np.nonzero(full)
    cx, cy = xs.mean(), ys.mean()
    hole = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    sil = full.copy()
    sil[labels == hole] = 0
    r_out = math.sqrt(full.sum() / math.pi)
    r_in = math.sqrt((labels == hole).sum() / math.pi)
    return art, sil, (cx, cy, r_out, r_in)


def base_image(base_key: str, bw: bool, diameter_in: float, dpi: int,
               round_cut: bool = True) -> tuple[Image.Image, np.ndarray, float, float]:
    """The base at true size: a square RGB image (cut diameter = diameter_in) with the ring centered, white outside
    the art, its cut mask (smooth, a white margin around the art) and the cut radii (outer, hole) in pixels.
    round_cut: the outer edge is an exact circle at the ring's typical radius (leaf tips past it are trimmed), for
    the listing thumbnail's perfectly round wreath."""
    art, sil, (cx, cy, r_out, r_in) = ring(base_key, bw)
    margin = 0.025 * r_out
    half = r_out + margin + 4
    size = round(diameter_in * dpi)
    k = size / (2 * half)
    M = np.float32([[k, 0, size / 2 - cx * k], [0, k, size / 2 - cy * k]])
    img = cv2.warpAffine(art, M, (size, size), flags=cv2.INTER_LANCZOS4, borderValue=(255, 255, 255))
    s = cv2.warpAffine(sil * 255, M, (size, size), flags=cv2.INTER_LINEAR) > 127
    cut = cv2.dilate(s.astype(np.uint8), _ellipse(2 * margin * k))
    cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, _ellipse(0.06 * size))
    cut = cv2.morphologyEx(cut, cv2.MORPH_OPEN, _ellipse(0.02 * size))
    yy, xx = np.mgrid[:size, :size]
    rr = np.hypot(xx - size / 2, yy - size / 2)
    cut &= (rr < size / 2 - 2).astype(np.uint8)
    inner = rr[s > 0].min() - margin * k if (s > 0).any() else r_in * k   # a clean round hole inside every leaf tip
    cut[rr < inner] = 0
    cut[(rr >= inner) & (rr < r_in * k + margin * k)] = 1
    if round_cut:
        ang = np.degrees(np.arctan2(yy - size / 2, xx - size / 2)).astype(int) % 360
        edge = np.zeros(360)
        np.maximum.at(edge, ang[s > 0], rr[s > 0])                  # the silhouette's outer radius at each angle
        outer = float(np.percentile(edge[edge > 0], 10)) + 0.15 * margin * k
        hole = np.full(360, np.inf)
        np.minimum.at(hole, ang[s > 0], rr[s > 0])                   # ... and its inner radius
        inner = float(np.percentile(hole[np.isfinite(hole)], 90))
        cut = ((rr < outer) & (rr >= inner)).astype(np.uint8)
        band = (rr > outer - 0.06 * size) | (rr < inner + 0.06 * size)
        paper = (cut == 1) & band & (img.min(axis=2) > 225)          # paper between the leaf tips at the edges: the
        if not bw and paper.any() and (s > 0).any():                 # wreath's own deep shade, so the ring reads as
            deep = np.percentile(img[(s > 0) & (img.min(axis=2) < 200)], 25, axis=0)     # one piece (line art: the
            img[paper] = deep.astype(np.uint8)                       # paper stays white, to color)
        line = max(3.0, RIM * size)
        rim = (cut == 1) & ((rr > outer - line) | (rr < inner + line))
        img[rim] = RIM_INK                                           # the fine dark cut line on both round edges
    img[cut == 0] = 255
    hole_r = float(np.percentile(rr[(cut == 0) & (rr < size / 4)], 99)) if ((cut == 0) & (rr < size / 4)).any() \
        else r_in * k
    out_r = float(np.percentile(rr[cut == 1], 99.5))
    return Image.fromarray(img), cut, out_r, hole_r


def base_rgba(base_key: str, bw: bool, width: int, round_cut: bool = True) -> Image.Image:
    """The cut-out base (transparent outside the cut shape and in the hole), for the finished-look renders."""
    img, cut, _o, _h = base_image(base_key, bw, width / 300, 300, round_cut)
    alpha = cv2.GaussianBlur(cut.astype(np.float32) * 255, (3, 3), 0).astype(np.uint8)
    return Image.fromarray(np.dstack([np.array(img), alpha]), "RGBA")


def small_print(base_key: str, bw: bool) -> Path:
    """The 1-page small wreath (SMALL_D across): a round outer edge and center hole, each with a fine dark cut line."""
    stem = f"base-{base_key}-small{_sfx(bw)}"
    out = PIECES / f"{stem}.jpg"
    if _fresh(out, sheet_path(f"{wc.BASE_BY_KEY[base_key].sheet}{_sfx(bw)}")):
        return out
    img, cut, _o, _h = base_image(base_key, bw, wc.SMALL_D, SMALL_DPI)       # its round dark line is the cut line
    return _save(img, stem, bw)


# Joints of the big wreath, clockwise from the top: (the two quarters it joins, the axis, the side of the center).
JOINTS = {"A": ("tl", "tr", "v", -1), "B": ("tr", "br", "h", 1), "C": ("br", "bl", "v", 1), "D": ("bl", "tl", "h", -1)}
TAB_OF = {"tl": "A", "tr": "B", "br": "C", "bl": "D"}      # each quarter's tab goes under the next one clockwise
QUARTER_BOX = {"tl": (0, 0), "tr": (1, 0), "br": (1, 1), "bl": (0, 1)}


def quarter_geometry(q: str, size: int, tab: int) -> tuple[int, int, int, int]:
    """The crop box (x0, y0, x1, y1) of a quarter on the full big base: the quarter plus its tab."""
    R = size // 2
    gx, gy = QUARTER_BOX[q]
    x0, y0, x1, y1 = gx * R, gy * R, gx * R + R, gy * R + R
    joint = TAB_OF[q]
    _a, _b, axis, side = JOINTS[joint]
    if axis == "v":                      # the joint lies on the vertical axis: the tab goes left or right
        if gx == 0:
            x1 += tab
        else:
            x0 -= tab
    else:
        if gy == 0:
            y1 += tab
        else:
            y0 -= tab
    return x0, y0, x1, y1


def _joint_tab_polygon(joint: str, size: int, tab: int, r_hole: float, r_out: float) -> list[tuple[float, float]]:
    """The tab of a joint: a trapezoid along the axis across the ring, on the side of the quarter that receives it."""
    c = size / 2
    q_from, q_to, axis, side = JOINTS[joint]
    gx, gy = QUARTER_BOX[q_to]
    a0, a1 = r_hole + 0.03 * size, r_out - 0.03 * size          # along the axis, from the center outwards
    ins = tab * 0.55
    if axis == "v":
        sgn = -1 if side < 0 else 1                               # above (A) or below (C) the center
        into = 1 if gx == 1 else -1                               # the tab reaches into q_to's side
        p0, p1 = c + sgn * a0, c + sgn * a1
        return [(c, p0), (c, p1), (c + into * tab, p1 - sgn * ins), (c + into * tab, p0 + sgn * ins)]
    sgn = 1 if side > 0 else -1                                   # right (B) or left (D) of the center
    into = 1 if gy == 1 else -1
    p0, p1 = c + sgn * a0, c + sgn * a1
    return [(p0, c), (p1, c), (p1 - sgn * ins, c + into * tab), (p0 + sgn * ins, c + into * tab)]


def _letter(d: ImageDraw.ImageDraw, x: float, y: float, r: float, letter: str, bw: bool) -> None:
    d.ellipse((x - r, y - r, x + r, y + r), fill="white", outline=(40, 40, 40), width=max(2, round(r * .12)))
    d.text((x, y), letter, font=_font(wc.FONTS["sans"]["semibold"], r * 1.25), fill=(40, 40, 40) if bw
           else _hex(wc.RED_DEEP), anchor="mm")


@lru_cache(maxsize=4)
def _big(base_key: str, bw: bool):
    return base_image(base_key, bw, wc.BIG_D, wc.BIG_DPI)


def quarter_print(base_key: str, q: str, bw: bool) -> Path:
    """One quarter of the big door wreath (true size, BIG_DPI): its part of the ring with a dashed cut line, the
    gray tape tab on its clockwise joint and a match letter on both of its joints."""
    stem = f"base-{base_key}-big-{q}{_sfx(bw)}"
    out = PIECES / f"{stem}.jpg"
    if _fresh(out, sheet_path(f"{wc.BASE_BY_KEY[base_key].sheet}{_sfx(bw)}")):
        return out
    img, cut, r_out, r_hole = _big(base_key, bw)
    size = img.width
    tab = round(wc.TAB * wc.BIG_DPI)
    full = img.copy()
    gx, gy = QUARTER_BOX[q]
    R = size // 2
    own = np.zeros_like(cut)
    own[gy * R:gy * R + R, gx * R:gx * R + R] = cut[gy * R:gy * R + R, gx * R:gx * R + R]
    arr = np.array(full)
    arr[own == 0] = 255
    full = Image.fromarray(arr)
    d = ImageDraw.Draw(full)
    poly = _joint_tab_polygon(TAB_OF[q], size, tab, r_hole, r_out)
    d.polygon(poly, fill=(232, 232, 232))
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    tab_mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(tab_mask).polygon(poly, fill=1)
    shape = own | np.array(tab_mask, np.uint8)
    label = Image.new("RGBA", (round(max(ys) - min(ys)) if JOINTS[TAB_OF[q]][2] == "v" else round(max(xs) - min(xs)),
                               round(tab * .9)), (0, 0, 0, 0))
    ImageDraw.Draw(label).text((label.width / 2, label.height / 2), "TAPE / GLUE UNDER",
                               font=_font(wc.FONTS["sans"]["semibold"], tab * .3), fill=(120, 120, 120), anchor="mm")
    if JOINTS[TAB_OF[q]][2] == "v":
        label = label.rotate(90 if gx == 0 else -90, expand=True)
    full.paste(label, (round((min(xs) + max(xs)) / 2 - label.width / 2), round((min(ys) + max(ys)) / 2 - label.height / 2)),
               label)
    d = ImageDraw.Draw(full)
    c = size / 2
    mid = (r_out + r_hole) / 2
    lr = 0.022 * size
    for letter, (qa, qb, axis, side) in JOINTS.items():
        if q not in (qa, qb):
            continue
        if letter == TAB_OF[q]:                                   # on the tab
            tx, ty = (sum(xs) / 4, sum(ys) / 4)
            if axis == "v":
                ty = c + side * (mid + (r_out - r_hole) * .28)
            else:
                tx = c + side * (mid + (r_out - r_hole) * .28)
            _letter(d, tx, ty, lr, letter, bw)
        else:                                                    # on the art, next to the joint it receives
            if axis == "v":
                _letter(d, c + (lr * 1.8 if gx == 1 else -lr * 1.8), c + side * mid, lr, letter, bw)
            else:
                _letter(d, c + side * mid, c + (lr * 1.8 if gy == 1 else -lr * 1.8), lr, letter, bw)
    box = quarter_geometry(q, size, tab)
    crop = ImageOps.expand(full.crop(box), QUARTER_PAD, fill="white")      # room for the cut line on the joint edges
    x0, y0, x1, y1 = box
    edge = np.pad(shape[y0:y1, x0:x1], QUARTER_PAD)
    solid_outline(crop, edge, width=5)                          # the straight joint edges and the tab
    return _save(crop, stem, bw, quality=86)


# --- finished-look renders ---------------------------------------------------------------------------------------
def _shadowed(canvas: Image.Image, piece: Image.Image, x: int, y: int, blur: float, offset: tuple[int, int],
              alpha: int = 90) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((30, 20, 12, alpha), (x + offset[0], y + offset[1]), piece.getchannel("A"))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    canvas.alpha_composite(piece, (x, y))


def _fit_piece(piece: Image.Image, box: float) -> Image.Image:
    k = box / max(piece.size)
    return piece.resize((max(1, round(piece.width * k)), max(1, round(piece.height * k))), Image.LANCZOS)


def finished(base_key: str, bw: bool = False, width: int = 1400, name: str | None = None,
             bow: str = "red", decorations: tuple[str, ...] | None = None, piece_scale: float = 0.19,
             with_banner: bool = True, full_ring: bool = False, centered: bool = False):
    """A finished wreath (RGBA, ``width`` px across the base): the real base, the real decorations around the ring
    (clockwise from the top right; the bow covers the top), the bow on top and the name banner at the bottom.
    full_ring: a perfectly round base, the decorations all the way around in two staggered rows that overlap a
    little (the listing thumbnail).
    centered: also return the base's center and outer radius in the returned image, (img, (cx, cy, r_out))."""
    keys = decorations or wc.LOOK[base_key]
    base = base_rgba(base_key, bw, width, round_cut=full_ring)
    _img, _cut, r_out, r_hole = base_image(base_key, bw, width / 300, 300, round_cut=full_ring)
    bow_img = _fit_piece(bow_piece(bow, bw), width * .36)
    pad_top = round(bow_img.height * .25)
    pad = round(width * .06)
    W, H = width + 2 * pad, width + pad_top + pad + round(width * .06)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox, oy = pad, pad_top
    _shadowed(canvas, base, ox, oy, width * .012, (round(width * .006), round(width * .012)), 110)
    cx, cy = ox + width / 2, oy + width / 2
    mid = (r_out + r_hole) / 2
    n = len(keys)
    right = (n + 1) // 2                     # degrees, clockwise from 3 o'clock: the bow covers the top (-90), the
    arcs = [(-62, 50, right), (130, 242, n - right)]              # banner the bottom (90): two side arcs
    angles = [a0 + (a1 - a0) * j / max(1, m - 1) for a0, a1, m in arcs for j in range(m)]
    box = width * piece_scale
    ring_w = r_out - r_hole
    if full_ring:                            # outer row on even indexes, inner row on odd ones, half a step apart
        angles = [-90 + 360 * i / n for i in range(n)]
    order = sorted(range(n), key=lambda i: i % 2) if full_ring else range(n)   # outer row first, inner row on top
    for i in order:
        key = keys[i]
        a = math.radians(angles[i])
        if full_ring:
            r = r_hole + ring_w * (0.69 if i % 2 == 0 else 0.33)
            p = _fit_piece(piece(key, bw), width * (0.225 if i % 2 == 0 else 0.18))
        else:
            r = mid + ring_w * (0.10 if i % 2 else -0.06)
            p = _fit_piece(piece(key, bw), box * (1.0 if i % 3 else 1.08))
        p = p.rotate(((i * 37) % 19) - 9, resample=Image.BICUBIC, expand=True)
        x, y = round(cx + r * math.cos(a) - p.width / 2), round(cy + r * math.sin(a) - p.height / 2)
        _shadowed(canvas, p, x, y, width * .006, (round(width * .003), round(width * .006)))
    if with_banner:
        ban = _fit_piece(banner_with_name(bw, name), width * .62)
        _shadowed(canvas, ban, round(cx - ban.width / 2), round(cy + r_out - ban.height * .62), width * .008,
                  (round(width * .004), round(width * .008)))
    _shadowed(canvas, bow_img, round(cx - bow_img.width / 2), round(cy - r_out - bow_img.height * .22),
              width * .008, (round(width * .004), round(width * .008)))
    box = canvas.getbbox()
    out = canvas.crop(box)
    return (out, (cx - box[0], cy - box[1], r_out)) if centered else out


def finished_png(base_key: str, bw: bool = False, name: str | None = None, width: int = 1400) -> Path:
    tag = "" if not name else "-" + "".join(ch for ch in name.lower() if ch.isalnum())
    out = PIECES / f"finished-{base_key}{tag}{_sfx(bw)}-{width}.png"
    if _fresh(out, sheet_path(f"{wc.BASE_BY_KEY[base_key].sheet}{_sfx(bw)}")):
        return out
    PIECES.mkdir(parents=True, exist_ok=True)
    finished(base_key, bw, width, name).save(out, optimize=True)
    return out


def finished_jpg(base_key: str, bw: bool = False, name: str | None = None, width: int = 900,
                 bg: str = "FFFFFF") -> Path:
    """A finished wreath flattened on a page color (JPEG), small enough for the PDFs."""
    src = finished_png(base_key, bw, name)
    tag = "" if not name else "-" + "".join(ch for ch in name.lower() if ch.isalnum())
    out = PIECES / f"finished-{base_key}{tag}{_sfx(bw)}-{bg}-{width}.jpg"
    if out.is_file() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    img = Image.open(src)
    img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    flat = Image.new("RGB", img.size, _hex(bg))
    flat.paste(img, (0, 0), img)
    flat.save(out, quality=88, optimize=True)
    return out


def build_pieces() -> list[Path]:
    """Every print piece (both versions)."""
    out = []
    for bw in (False, True):
        out += [piece_print(d.key, bw) for d in wc.DECORATIONS]
        out += [bow_print(b.key, bw) for b in wc.BOWS]
        out += [banner_print(bw)] + [banner_print(bw, n) for n in wc.SAMPLE_NAMES]
        for b in wc.BASES:
            out.append(small_print(b.key, bw))
            out += [quarter_print(b.key, q, bw) for q, _ in wc.QUARTERS]
    return out


def photo(name: str) -> Image.Image:
    """The owner's mockup photo (shared from the Christmas Bingo folder)."""
    path = PROJECT_ROOT / "assets" / "christmas-bingo" / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing photo: {path}")
    return Image.open(path).convert("RGB")


def assembly_jpg(base_key: str, bw: bool = False, width: int = 900, gap: float = 0.03) -> Path:
    """The 4 real quarter pieces of the big wreath laid out as they join (a small gap between them, tabs showing):
    the how-to picture for taping the door wreath."""
    srcs = [quarter_print(base_key, q, bw) for q, _ in wc.QUARTERS]
    out = PIECES / f"assembly-{base_key}{_sfx(bw)}-{width}.jpg"
    if out.is_file() and out.stat().st_mtime >= max(s.stat().st_mtime for s in srcs):
        return out
    size = round(wc.BIG_D * wc.BIG_DPI)
    tab = round(wc.TAB * wc.BIG_DPI)
    g = round(gap * size)
    canvas = Image.new("RGB", (size + g + 2 * tab, size + g + 2 * tab), "white")
    for (q, _), src in zip(wc.QUARTERS, srcs):
        x0, y0, _x1, _y1 = quarter_geometry(q, size, tab)
        gx, gy = QUARTER_BOX[q]
        canvas.paste(Image.open(src).convert("RGB"), (x0 + tab + gx * g - QUARTER_PAD, y0 + tab + gy * g - QUARTER_PAD))
    canvas = canvas.crop(_ink_bbox(canvas))
    canvas = canvas.resize((width, round(canvas.height * width / canvas.width)), Image.LANCZOS)
    PIECES.mkdir(parents=True, exist_ok=True)
    canvas.save(out, quality=88, optimize=True)
    return out


def _ink_bbox(img: Image.Image) -> tuple[int, int, int, int]:
    """The box of everything that is not white paper."""
    a = np.array(img.convert("L")) < 250
    ys, xs = np.nonzero(a)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
