"""Fairy House Craft Bundle art: cut the owner's sheets into clean pieces, build the true-size print pieces and
render the finished houses.

The owner's art (assets/fairy-house-craft/) comes as sheets, each with a *-bw.jpg line-art copy:
* walls-N.jpg: 2 framed wall panels (top, bottom); roofs.jpg: a 4 x 4 grid of roof textures (rows 1, 2 and 4 are
  the 12 houses' roofs in house order, row 3 is not used); fairies-N.jpg: 4 fairies (2 x 2); props.jpg: 12 garden
  pieces (4 rows of 3); playmat.jpg: a top-down village mat (colored only: its black-and-white copy is drawn here);
* m1.jpg: the owner's craft-table photo for the listing images.
This module finds every piece (OpenCV), crops it inside its frame, turns the line art into pure black on white
(colored fills in the line-art copies, e.g. a blue door, become white), and builds:
* the wall wrap (art + glue strip), the cone-roof sector (the roof texture + glue tab);
* the fairies and props as die-cut pieces with a dashed cut line and a fold-back tent stand;
* the play mat in 4 pieces with cut lines and join marks;
* renders of the finished house (the real wall on a cylinder, the real roof sector on a cone).
Pieces are cached in assets/<art>/pieces/ and rebuilt when a source sheet is newer.
"""
from __future__ import annotations

import logging
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.config import PROJECT_ROOT
from bot.generators.products import fairy_content as fc

log = logging.getLogger(__name__)

ART = PROJECT_ROOT / "assets" / fc.ART_DIR_NAME
PIECES = ART / "pieces"
CUT_INK = (70, 70, 70)
FOLD_INK = (120, 120, 120)
BW_LO, BW_HI = 80, 200            # line-art levels (on the brightest channel): <= LO black, >= HI white


class ArtError(RuntimeError):
    """A source sheet is missing or a piece could not be found in it."""


def sheet_name(kind: str, n: int | None, bw: bool) -> str:
    return f"{kind}{'' if n is None else f'-{n}'}{'-bw' if bw else ''}.jpg"


@lru_cache(maxsize=40)
def _sheet_cached(name: str, mtime: float) -> np.ndarray:
    return np.array(Image.open(ART / name).convert("RGB"))


def _sheet(name: str) -> np.ndarray:
    path = ART / name
    if not path.is_file():
        raise ArtError(f"Missing art file: {path}. Save it under that exact name.")
    return _sheet_cached(name, path.stat().st_mtime)


def _filled(mask: np.ndarray) -> np.ndarray:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(mask)
    cv2.drawContours(out, contours, -1, 1, thickness=cv2.FILLED)
    return out


def _components(rgb: np.ndarray, level: int, min_frac: float, close: int = 0) -> list[tuple[int, int, int, int]]:
    """Boxes (x, y, w, h) of the filled ink shapes larger than min_frac of the sheet."""
    mask = (rgb.min(axis=2) < level).astype(np.uint8)
    if close:
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
    _n, _l, stats, _c = cv2.connectedComponentsWithStats(_filled(mask))
    return [tuple(int(v) for v in s[:4]) for s in stats[1:] if s[4] > min_frac * mask.size]


def reading_order(boxes: list[tuple[int, int, int, int]], rows: int) -> list[tuple[int, int, int, int]]:
    """Boxes in reading order: grouped into `rows` rows by their centers, then left to right."""
    boxes = sorted(boxes, key=lambda b: b[1] + b[3] / 2)
    per = math.ceil(len(boxes) / rows)
    out = []
    for r in range(rows):
        out += sorted(boxes[r * per:(r + 1) * per], key=lambda b: b[0])
    return out


def to_line_art(rgb: np.ndarray) -> np.ndarray:
    """Pure black lines on white. The brightest channel decides, so colored fills (a pale blue door, purple
    lavender) turn white while the dark lines stay black."""
    v = rgb.astype(np.float32).max(axis=2)
    v = np.clip((v - BW_LO) / (BW_HI - BW_LO), 0, 1) * 255
    return np.repeat(v.astype(np.uint8)[:, :, None], 3, axis=2)


def _hex(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _font(name: str, px: int) -> ImageFont.FreeTypeFont:
    from bot.generators.pdf_gen import FONTS_DIR
    return ImageFont.truetype(str(FONTS_DIR / name), px)


# --- walls -----------------------------------------------------------------------------------------------------
def wall_boxes(sheet: int, bw: bool) -> list[tuple[int, int, int, int]]:
    """The 2 framed panels of walls-N (top first). A line-art copy whose panel has no frame (e.g. dots on white)
    takes that panel's box from the colored sheet (the copies share the layout)."""
    boxes = sorted(_components(_sheet(sheet_name("walls", sheet, bw)), 240, 0.12), key=lambda b: b[1])
    if len(boxes) == 2:
        return boxes
    color = sorted(_components(_sheet(sheet_name("walls", sheet, False)), 240, 0.12), key=lambda b: b[1])
    if not bw or len(color) != 2:
        raise ArtError(f"walls-{sheet}{'-bw' if bw else ''}.jpg: found {len(boxes)} wall panels instead of 2.")
    out = []
    for cb in color:              # keep a found panel, borrow the missing one from the colored sheet
        near = [b for b in boxes if abs(b[1] - cb[1]) < 0.05 * cb[3]]
        out.append(near[0] if near else cb)
    return out


def wall_panel(h: fc.House, bw: bool) -> np.ndarray:
    """The wall art inside its frame, cropped to WALL_ASPECT (a wide panel loses its sides evenly, a tall one its
    top: the door stands on the bottom edge), RGB."""
    rgb = _sheet(sheet_name("walls", h.wall_sheet, bw))
    x, y, w, ht = wall_boxes(h.wall_sheet, bw)[h.wall_slot]
    inset = max(6, int(0.008 * w))
    crop = rgb[y + inset:y + ht - inset, x + inset:x + w - inset]
    ch, cw = crop.shape[:2]
    if cw / ch > fc.WALL_ASPECT:
        nw = round(ch * fc.WALL_ASPECT)
        crop = crop[:, (cw - nw) // 2:(cw - nw) // 2 + nw]
    else:
        nh = round(cw / fc.WALL_ASPECT)
        crop = crop[ch - nh:]
    return to_line_art(crop) if bw else crop


def wall_image(h: fc.House, bw: bool, dpi: int = fc.DPI, glue_tab: bool = True) -> Image.Image:
    """The true-size wall wrap (WALL_AROUND x WALL_H) with its glue strip on the right, RGB."""
    W, H = round(fc.WALL_AROUND * dpi), round(fc.WALL_H * dpi)
    tab = round(fc.GLUE_TAB * dpi) if glue_tab else 0
    panel = cv2.resize(wall_panel(h, bw), (W, H), interpolation=cv2.INTER_AREA if dpi < 250 else cv2.INTER_CUBIC)
    img = Image.new("RGB", (W + tab, H), "white")
    img.paste(Image.fromarray(panel), (0, 0))
    if tab:
        _glue_strip(img, (W, 0, W + tab, H), dpi, vertical=True)
    return img


def _glue_strip(img: Image.Image, box, dpi: int, vertical: bool, label: str = "GLUE HERE") -> None:
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(244, 241, 234))
    step = max(8, dpi // 18)
    if vertical:
        for yy in range(y0, y1, step * 2):
            d.line((x0, yy, x0, min(y1, yy + step)), fill=FOLD_INK, width=max(2, dpi // 150))
        lw, lh = y1 - y0, x1 - x0
    else:
        for xx in range(x0, x1, step * 2):
            d.line((xx, y0, min(x1, xx + step), y0), fill=FOLD_INK, width=max(2, dpi // 150))
        lw, lh = x1 - x0, y1 - y0
    lab = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((lw / 2, lh / 2), label, font=_font("Figtree-ExtraBold.ttf", round(lh * .42)),
                             fill=(125, 120, 110), anchor="mm")
    if vertical:
        lab = lab.rotate(90, expand=True)
    img.paste(lab, (x0, y0), lab)


# --- roofs -----------------------------------------------------------------------------------------------------
ROOF_ROWS = (0, 1, 3)              # rows of the 4 x 4 roofs sheet used for the 12 houses (row 3 is a spare set)


def roof_tile(index: int, bw: bool) -> np.ndarray:
    """Roof texture `index` (0-11), cropped inside its frame, RGB."""
    rgb = _sheet(sheet_name("roofs", None, bw))
    boxes = _components(rgb, 245, 0.02)
    if len(boxes) != 16:
        raise ArtError(f"roofs{'-bw' if bw else ''}.jpg: found {len(boxes)} roof tiles instead of 16 (4 x 4).")
    grid = reading_order(boxes, 4)
    x, y, w, h = grid[ROOF_ROWS[index // 4] * 4 + index % 4]
    inset = max(6, int(0.025 * w))
    crop = rgb[y + inset:y + h - inset, x + inset:x + w - inset]
    return to_line_art(crop) if bw else crop


def _texture(tile: np.ndarray, size: int) -> np.ndarray:
    """A size x size texture from a tile, mirror-tiled 2 x 2 so its pattern keeps a roof-like scale."""
    big = np.vstack([np.hstack([tile, tile[:, ::-1]]), np.hstack([tile[::-1], tile[::-1, ::-1]])])
    big = np.roll(big, tile.shape[1] // 3, axis=1)              # the mirror seam off the roof's front
    return cv2.resize(big, (size, size), interpolation=cv2.INTER_CUBIC)


def roof_geometry(dpi: int) -> dict:
    L = fc.ROOF_SLANT * dpi
    half = fc.ROOF_ANGLE / 2
    pad = round(0.06 * dpi)
    w = round(2 * L) + 2 * pad
    top = max(0.0, -L * math.cos(half + fc.ROOF_TAB))           # how far the sector rises above the apex
    hgt = round(L + top) + 2 * pad
    return dict(L=L, half=half, apex=(w / 2, pad + top), size=(w, hgt))


def roof_image(h: fc.House | None, bw: bool, dpi: int = fc.DPI, glue_tab: bool = True,
               tile: np.ndarray | None = None) -> Image.Image:
    """The printed cone-roof sector, RGBA: the apex at the top, the arc below; the roof texture inside, a solid
    cut line and a glue tab on the left edge (glue_tab=False: the sector only, for the renders)."""
    g = roof_geometry(dpi)
    W, H = g["size"]
    ax, ay = g["apex"]
    L, half = g["L"], g["half"]
    tex = _texture(roof_tile(h.roof_tile, bw) if tile is None else tile, max(W, H))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def arc(a0: float, a1: float, n: int = 240) -> list[tuple[float, float]]:
        return [(ax + L * math.sin(a), ay + L * math.cos(a)) for a in np.linspace(a0, a1, n)]

    sector = [(ax, ay), *arc(-half, half)]
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(sector, fill=255)
    img.paste(Image.fromarray(tex[:H, :W]).convert("RGBA"), (0, 0), mask)
    d = ImageDraw.Draw(img)
    if glue_tab:
        tab = [(ax, ay), *arc(half, half + fc.ROOF_TAB, 40)]
        d.polygon(tab, fill=(244, 241, 234, 255))
        fold = [(ax, ay), (ax + L * math.sin(half), ay + L * math.cos(half))]
        _dashed(d, fold, FOLD_INK, max(2, dpi // 150), dpi // 18)
        mid = half + fc.ROOF_TAB / 2
        lab = Image.new("RGBA", (round(L * .55), round(0.22 * dpi)), (0, 0, 0, 0))
        ImageDraw.Draw(lab).text((lab.width / 2, lab.height / 2), "GLUE", font=_font("Figtree-ExtraBold.ttf", round(.13 * dpi)),
                                 fill=(125, 120, 110), anchor="mm")
        lab = lab.rotate(math.degrees(-mid) - 90 + 180, expand=True)
        cx, cy = ax + L * .62 * math.sin(mid), ay + L * .62 * math.cos(mid)
        img.alpha_composite(lab, (round(cx - lab.width / 2), round(cy - lab.height / 2)))
        outline = [(ax, ay), *arc(-half, half + fc.ROOF_TAB), (ax, ay)]
    else:
        outline = [*sector, (ax, ay)]
    d.line(outline, fill=(58, 58, 58, 255), width=max(2, dpi // 100), joint="curve")
    return img


def _dashed(d: ImageDraw.ImageDraw, pts, fill, width: int, dash: int) -> None:
    acc, on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        t = 0.0
        while t < seg:
            step = min(seg - t, dash - acc)
            if on:
                a, b = t / seg, (t + step) / seg
                d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=fill, width=width)
            t += step
            acc += step
            if acc >= dash - 1e-6:
                acc, on = 0.0, not on


# --- fairies and props: die-cut pieces with a fold-back stand -------------------------------------------------
def fairy_box(h: fc.House, bw: bool) -> tuple[int, int, int, int]:
    rgb = _sheet(sheet_name("fairies", h.fairy_sheet, bw))
    boxes = _components(rgb, 236, 0.02, close=9)
    if len(boxes) < 4:
        raise ArtError(f"fairies-{h.fairy_sheet}{'-bw' if bw else ''}.jpg: found {len(boxes)} fairies instead of 4.")
    big = sorted(boxes, key=lambda b: -b[2] * b[3])[:4]
    return reading_order(big, 2)[h.fairy_slot]


def prop_box(p: fc.Prop, bw: bool) -> tuple[int, int, int, int]:
    boxes = _components(_sheet(sheet_name("props", None, bw)), 240, 0.005, close=9)
    if len(boxes) != 12:
        raise ArtError(f"props{'-bw' if bw else ''}.jpg: found {len(boxes)} pieces instead of 12 (4 rows of 3).")
    return reading_order(boxes, 4)[p.slot]


def cutout(rgb: np.ndarray, box: tuple[int, int, int, int], bw: bool, level: int = 236) -> Image.Image:
    """The piece as RGBA: the art, a clean white die-cut margin, transparent outside (one cut shape)."""
    x, y, w, h = box
    pad = int(0.06 * max(w, h))
    x0, y0 = max(0, x - pad), max(0, y - pad)
    crop = rgb[y0:y + h + pad, x0:x + w + pad]
    if bw:
        crop = to_line_art(crop)
    k = max(5, crop.shape[1] // 90) | 1
    sil = _filled(cv2.morphologyEx((crop.min(axis=2) < level).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(sil)
    if n < 2:
        raise ArtError("A piece has no art inside its box.")
    largest = stats[1:, cv2.CC_STAT_AREA].max()
    sil = np.isin(labels, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 0.004 * largest]).astype(np.uint8)
    margin = max(6, int(0.03 * max(crop.shape[:2]))) | 1
    cut = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (margin * 2 + 1, margin * 2 + 1)))
    bridge = max(9, int(0.06 * crop.shape[1])) | 1
    cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bridge, bridge)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cut)
    cut = _filled((labels == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8))
    out = crop.copy()
    out[(cut == 1) & (sil == 0)] = 255
    alpha = cv2.GaussianBlur(cut.astype(np.float32) * 255, (3, 3), 0).astype(np.uint8)
    img = Image.fromarray(np.dstack([out, alpha]), "RGBA")
    return img.crop(img.getbbox())


def fairy_piece(h: fc.House, bw: bool) -> Image.Image:
    return cutout(_sheet(sheet_name("fairies", h.fairy_sheet, bw)), fairy_box(h, bw), bw)


def prop_piece(p: fc.Prop, bw: bool) -> Image.Image:
    return cutout(_sheet(sheet_name("props", None, bw)), prop_box(p, bw), bw, level=240)


def _cut_line(sheet: Image.Image, alpha: np.ndarray, ox: int, oy: int, width: int) -> None:
    contours, _ = cv2.findContours((alpha > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = [(int(x) + ox, int(y) + oy) for x, y in max(contours, key=cv2.contourArea)[:, 0, :]]
    _dashed(ImageDraw.Draw(sheet), pts + pts[:1], CUT_INK, width, max(18, width * 5))


def stand_piece(piece: Image.Image, height_in: float, stand: tuple[float, float, float], dpi: int = fc.DPI,
                bw: bool = False) -> Image.Image:
    """The print piece: the die-cut art (height_in tall) with its dashed cut line and a fold-back tent stand under
    the feet (fold back, fold up, glue the end to the back), RGB on white."""
    h = round(height_in * dpi)
    w = round(piece.width * h / piece.height)
    art = piece.resize((w, h), Image.LANCZOS)
    a = np.array(art.getchannel("A"))
    rows = np.nonzero(a[-max(4, h // 40):].max(axis=0) > 128)[0]          # the bottom of the cut shape
    foot_w = max(round(0.7 * dpi), (rows.max() - rows.min()) if rows.size else w // 2)
    sw = min(w, max(foot_w, round(w * .55)))
    parts = [round(s * dpi) for s in stand]
    pad = 14
    W, H = w + 2 * pad, h + sum(parts) + 2 * pad
    sheet = Image.new("RGB", (W, H), "white")
    sx0 = (W - sw) // 2
    top = pad + h - max(4, h // 60)                                     # the stand overlaps the cut shape a little
    d = ImageDraw.Draw(sheet)
    tint = (255, 255, 255) if bw else (236, 244, 230)
    y = top
    labels = ("fold back", "fold up", "glue")
    fills = ((255, 255, 255), tint, (244, 241, 234))
    for i, (part, fill) in enumerate(zip(parts, fills)):
        d.rectangle((sx0, y, sx0 + sw, y + part), fill=fill)
        y += part
    sheet.paste(art, (pad, pad), art)
    alpha = np.zeros((H, W), np.uint8)
    alpha[pad:pad + h, pad:pad + w] = a
    alpha[top:top + sum(parts), sx0:sx0 + sw + 1] = 255
    _cut_line(sheet, alpha, 0, 0, max(3, dpi // 90))
    y = top
    lw = max(2, dpi // 150)
    f = _font("Figtree-SemiBold.ttf", round(min(.125 * dpi, min(parts) * .62)))      # about 9 pt
    for i, part in enumerate(parts):
        if i:                                                           # fold lines between the stand parts
            _dashed(d, [(sx0, y), (sx0 + sw, y)], FOLD_INK, lw, dpi // 20)
        d.text((W / 2, y + part / 2), labels[i], font=f, fill=(125, 120, 110), anchor="mm")
        y += part
    _dashed(d, [(sx0, top), (sx0 + sw, top)], FOLD_INK, lw, dpi // 20)   # fold line at the feet
    return sheet


# --- print pieces (cached files) -------------------------------------------------------------------------------
def _fresh(out: Path, *sources: str) -> bool:
    return out.is_file() and all(out.stat().st_mtime >= (ART / s).stat().st_mtime for s in sources) and \
        out.stat().st_mtime >= Path(__file__).stat().st_mtime


def _save(img: Image.Image, out: Path, bw: bool, quality: int = 78, dpi: int = fc.DPI) -> Path:
    """A print piece, small enough to keep each PDF well under Etsy's 20 MB: line art as an 8-level gray PNG
    (crisp lines, no JPEG ringing), colored art as JPEG."""
    PIECES.mkdir(parents=True, exist_ok=True)
    if bw:
        img.convert("L").quantize(8, dither=Image.Dither.NONE).convert("L").save(out, dpi=(dpi, dpi), optimize=True)
    else:
        img.convert("RGB").save(out, quality=quality, dpi=(dpi, dpi), optimize=True)
    return out


def _ext(bw: bool) -> str:
    return "-bw.png" if bw else ".jpg"


PRINT_DPI = 250            # walls and roofs: the owner's wall panels are about 266 dpi at this size


def _sfx(bw: bool) -> str:
    return "-bw" if bw else ""


def wall_print(h: fc.House, bw: bool) -> Path:
    out = PIECES / f"{h.key}-wall{_ext(bw)}"
    if _fresh(out, sheet_name("walls", h.wall_sheet, bw)):
        return out
    return _save(wall_image(h, bw, dpi=PRINT_DPI), out, bw, dpi=PRINT_DPI)


def roof_print(h: fc.House, bw: bool) -> Path:
    out = PIECES / f"{h.key}-roof{_ext(bw)}"
    if _fresh(out, sheet_name("roofs", None, bw)):
        return out
    img = roof_image(h, bw, dpi=PRINT_DPI)
    flat = Image.new("RGB", img.size, "white")
    flat.paste(img, (0, 0), img)
    return _save(flat, out, bw, dpi=PRINT_DPI)


def fairy_print(h: fc.House, bw: bool) -> Path:
    out = PIECES / f"{h.key}-fairy{_ext(bw)}"
    if _fresh(out, sheet_name("fairies", h.fairy_sheet, bw)):
        return out
    return _save(stand_piece(fairy_piece(h, bw), fc.FAIRY_H, fc.STAND, bw=bw), out, bw)


PROP_STAND = tuple(round(s * .7, 2) for s in fc.STAND)


def prop_height(p: fc.Prop) -> float:
    """The prop's printed height (inches): its sheet size at PROP_PX_PER_IN, so props keep their relative sizes."""
    return prop_box(p, False)[3] / fc.PROP_PX_PER_IN


def prop_print(p: fc.Prop, bw: bool) -> Path:
    out = PIECES / f"{p.key}-prop{_ext(bw)}"
    if _fresh(out, sheet_name("props", None, bw)):
        return out
    return _save(stand_piece(prop_piece(p, bw), prop_height(p), PROP_STAND, bw=bw), out, bw)


# --- design your own ------------------------------------------------------------------------------------------
DIY_WASH = (246, 226, 214)     # the sample's example fill (a soft blush wash)


def diy_roof_print(sample: bool) -> Path:
    """A blank roof sector (sample: filled with the honeycomb texture as an example)."""
    out = PIECES / f"diy-roof{'-sample' if sample else ''}.jpg"
    if _fresh(out, "roofs.jpg"):
        return out
    tile = roof_tile(6, False) if sample else np.full((64, 64, 3), 255, np.uint8)
    img = roof_image(None, False, dpi=PRINT_DPI, tile=tile)
    flat = Image.new("RGB", img.size, "white")
    flat.paste(img, (0, 0), img)
    return _save(flat, out, False, dpi=PRINT_DPI)


def diy_fairy_print(sample: bool) -> Path:
    """A blank fairy silhouette (the Daisy fairy's outline) with its fold-back stand: draw your own fairy inside
    (sample: a soft wash and the outline of her wings and dress, as an example)."""
    out = PIECES / f"diy-fairy{'-sample' if sample else ''}.jpg"
    if _fresh(out, "fairies-1-bw.jpg"):
        return out
    ref = fairy_piece(fc.BY_KEY["daisy"], True)
    a = np.array(ref.getchannel("A"))
    if sample:
        rgb = np.array(ref.convert("RGB")).astype(np.float32)
        wash = np.array(DIY_WASH, np.float32)[None, None, :]
        rgb = np.minimum(rgb, wash)                                       # lines stay dark, white turns blush
    else:
        rgb = np.full(a.shape + (3,), 255, np.float32)
    piece = Image.fromarray(np.dstack([rgb.astype(np.uint8), a]), "RGBA")
    img = stand_piece(piece, fc.FAIRY_H, fc.STAND, bw=True)
    if not sample:
        d = ImageDraw.Draw(img)
        f = _font("Figtree-SemiBold.ttf", round(.13 * fc.DPI))
        cx, cy = img.width / 2, round(.14 * fc.DPI) + fc.FAIRY_H * fc.DPI * .45
        for i, line in enumerate(("draw your", "own fairy")):
            d.text((cx, cy + i * .2 * fc.DPI), line, font=f, fill=(190, 184, 172), anchor="mm")
    return _save(img, out, False)


# --- play mat --------------------------------------------------------------------------------------------------
MAT_DPI = 200


def mat_line_art(rgb: np.ndarray) -> np.ndarray:
    """A coloring version of the colored mat (no line-art copy was supplied): its painted outlines as dark lines
    (difference of Gaussians on the luminance), the flat washes white."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    s = max(1.0, rgb.shape[1] / 2752)
    g1 = cv2.GaussianBlur(gray, (0, 0), 1.0 * s)
    g2 = cv2.GaussianBlur(gray, (0, 0), 2.2 * s)
    dog = g2 - g1                                       # > 0 on a dark line
    v = 255 - np.clip((dog - 2.5) * 18, 0, 255)
    ink = (v < 150).astype(np.uint8)                    # drop the grass-texture specks: tiny isolated marks
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    speck = np.isin(labels, np.nonzero(stats[:, cv2.CC_STAT_AREA] < 14 * s * s)[0][1:])
    v[speck | (v >= 150)] = 255
    v = cv2.GaussianBlur(v, (0, 0), 0.6 * s)
    return np.repeat(v.astype(np.uint8)[:, :, None], 3, axis=2)


@lru_cache(maxsize=2)
def mat_full(bw: bool) -> Image.Image:
    """The whole play mat at MAT_DPI (the colored sheet trimmed to its painted edge), RGB."""
    rgb = _sheet("playmat.jpg")
    x, y, w, h = max(_components(rgb, 236, 0.3), key=lambda b: b[2] * b[3])
    rgb = rgb[y:y + h, x:x + w]
    if bw:
        rgb = mat_line_art(rgb)
    W, H = (round(v * MAT_DPI) for v in fc.mat_size())
    return Image.fromarray(rgb).resize((W, H), Image.LANCZOS)


def mat_print(col: int, row: int, bw: bool) -> Path:
    """One play-mat piece (MAT_PIECE inches), turned a quarter turn counterclockwise to fit a portrait page (the
    mat's top edge on the page's left)."""
    out = PIECES / f"mat-{row}{col}{_ext(bw)}"
    if _fresh(out, "playmat.jpg"):
        return out
    pw, ph = (round(v * MAT_DPI) for v in fc.MAT_PIECE)
    piece = mat_full(bw).crop((col * pw, row * ph, (col + 1) * pw, (row + 1) * ph))
    return _save(piece.rotate(90, expand=True), out, bw, dpi=MAT_DPI)


def mat_preview(bw: bool) -> Path:
    """The whole mat, small (the map on every mat page)."""
    out = PIECES / f"mat-preview{_sfx(bw)}.jpg"
    if not _fresh(out, "playmat.jpg"):
        img = mat_full(bw).copy()
        img.thumbnail((900, 900), Image.LANCZOS)
        PIECES.mkdir(parents=True, exist_ok=True)
        img.convert("RGB").save(out, quality=82)
    return out


# --- finished-house render --------------------------------------------------------------------------------------
def _cylinder(wrap: np.ndarray, w: int) -> tuple[Image.Image, int]:
    """The wrap on a cylinder w px wide (front view, the wrap's center facing us), RGBA, and the rim ellipse height."""
    WH, WW = wrap.shape[:2]
    side_h = round(w * fc.WALL_H / (2 * fc.HOUSE_R))
    e = round(w * 0.2)
    H = side_h + e
    xs = (np.arange(w) + .5) / w * 2 - 1
    theta = np.arcsin(np.clip(xs, -1, 1))
    u = WW / 2 + theta / (2 * np.pi) * WW
    top = e / 2 + e / 2 * np.sqrt(1 - xs ** 2)
    yy = np.arange(H)[:, None]
    v = (yy - top[None, :]) / side_h * WH
    side = cv2.remap(wrap.astype(np.float32), np.repeat(u[None, :], H, 0).astype(np.float32), v.astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    shade = 0.62 + 0.38 * np.cos(theta) ** 0.8 + 0.08 * np.exp(-((xs + 0.38) / 0.16) ** 2)
    side = np.clip(side * shade[None, :, None], 0, 255)
    inside = (yy >= top[None, :]) & (yy < top[None, :] + side_h)
    rgba = np.dstack([side, inside * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA"), e


def _cone(sector: Image.Image, w: int) -> Image.Image:
    """The roof sector on a cone w px wide at its eaves (front view), RGBA. Every pixel samples the printed sector,
    so the render shows the real roof piece."""
    R = w / 2
    hc = round(w * fc.ROOF_H / (2 * fc.ROOF_R))
    e = round(w * 0.2)
    H = hc + e
    g = roof_geometry(fc.DPI)
    L, (ax, ay) = g["L"], g["apex"]
    sec = np.array(sector).astype(np.float32)
    ys, xs = np.mgrid[0:H, 0:w].astype(np.float32)
    u = (xs + .5 - R) / R                              # -1..1 across
    lo = np.abs(u)
    hi = np.ones_like(u)
    yp = ys / hc                                       # in cone-height units
    eh = e / 2 / hc
    for _ in range(28):                                # bisection: y' = s + eh * sqrt(s^2 - u^2)
        mid = (lo + hi) / 2
        f = mid + eh * np.sqrt(np.maximum(mid ** 2 - u ** 2, 0)) - yp
        hi = np.where(f > 0, mid, hi)
        lo = np.where(f > 0, lo, mid)
    s = (lo + hi) / 2
    phi = np.arcsin(np.clip(u / np.maximum(s, 1e-6), -1, 1))
    ang = phi * fc.ROOF_R / fc.ROOF_SLANT
    px = ax + s * L * np.sin(ang)
    py = ay + s * L * np.cos(ang)
    col = cv2.remap(sec, px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    shade = 0.6 + 0.4 * np.abs(np.cos(phi)) ** 0.9 + 0.08 * np.exp(-((u + 0.35) / 0.2) ** 2)
    col[..., :3] = np.clip(col[..., :3] * shade[..., None], 0, 255)
    rim = 1 + eh * np.sqrt(np.maximum(1 - u ** 2, 0))          # the eaves' front edge
    inside = (np.abs(u) <= 1) & (yp >= np.abs(u)) & (yp <= rim)  # below the slanted sides, above the eaves
    col[..., 3] = np.where(inside, col[..., 3], 0)
    img = Image.fromarray(col.astype(np.uint8), "RGBA")
    big = img.resize((w * 2, H * 2), Image.LANCZOS)                 # soften the stair-stepped rim
    return big.filter(ImageFilter.GaussianBlur(0.6)).resize((w, H), Image.LANCZOS)


def house_render(h: fc.House, bw: bool = False, width: int = 400, with_roof: bool = True,
                 with_shadow: bool = True) -> Image.Image:
    """A finished house, front view, RGBA: the real wall on a cylinder (`width` px wide) and the real roof sector
    on a cone resting on its rim (with_roof=False: the rolled wall only, for the how-to steps)."""
    wrap = np.array(wall_image(h, bw, dpi=max(150, width), glue_tab=False))
    body, e = _cylinder(wrap, width)
    roof_w = round(width * fc.ROOF_R / fc.HOUSE_R)
    cone = _cone(roof_image(h, bw, glue_tab=False), roof_w) if with_roof else None
    hc = round(roof_w * fc.ROOF_H / (2 * fc.ROOF_R))
    rest = fc.HOUSE_R / fc.ROOF_R                                   # the cone rests where its radius = the wall's
    above = round(hc * rest) if with_roof else 0                     # apex above the wall's rim
    W = max(width, roof_w) + 8
    shadow_h = round(e * .9) if with_shadow else 0
    Htot = above + body.height + shadow_h
    out = Image.new("RGBA", (W, Htot), (0, 0, 0, 0))
    bx = (W - width) // 2
    by = above
    if with_shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((bx - width * .1, by + body.height - e * .7, bx + width * 1.1, by + body.height + e * .5),
                                   fill=(40, 25, 15, 110))
        out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(width * .05)))
    out.alpha_composite(body, (bx, by))
    if cone is None:
        d = ImageDraw.Draw(out)
        d.ellipse((bx, by, bx + width - 1, by + e), fill=(225, 214, 196, 255))
        d.ellipse((bx + width * .05, by + e * .12, bx + width * .95, by + e * .88), fill=(150, 128, 100, 255))
        return out
    cx = (W - roof_w) // 2
    cy = by + e // 2 - above
    cs = Image.new("RGBA", out.size, (0, 0, 0, 0))                   # the eaves' shadow on the wall
    cs.paste((30, 20, 10, 90), (cx, cy + 6), cone.getchannel("A"))
    out = Image.alpha_composite(out, cs.filter(ImageFilter.GaussianBlur(width * .025)))
    out.alpha_composite(cone, (cx, max(0, cy)))
    return out


@lru_cache(maxsize=64)
def house_png(key: str, bw: bool = False, width: int = 420) -> Path:
    """A cached finished-house render (PNG) for the pages and the listing images."""
    out = PIECES / f"{key}-house{_sfx(bw)}-{width}.png"
    h = fc.BY_KEY[key]
    if not _fresh(out, sheet_name("walls", h.wall_sheet, bw), sheet_name("roofs", None, bw)):
        PIECES.mkdir(parents=True, exist_ok=True)
        house_render(h, bw, width).save(out)
    return out


def flat_jpg(src: Path, bg: str, width: int, name: str) -> Path:
    """An RGBA render flattened on a page color (JPEG), small enough to keep each PDF under Etsy's 20 MB."""
    out = PIECES / f"{name}-{bg}-{width}.jpg"
    if not (out.is_file() and out.stat().st_mtime >= src.stat().st_mtime):
        img = Image.open(src)
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
        flat = Image.new("RGB", img.size, _hex(bg))
        flat.paste(img, (0, 0), img)
        flat.save(out, quality=86)
    return out


def house_jpg(key: str, bw: bool = False, bg: str = "FFFFFF", width: int = 360) -> Path:
    return flat_jpg(house_png(key, bw), bg, width, f"{key}-house{_sfx(bw)}")


def fairy_png(key: str, bw: bool = False) -> Path:
    """The fairy cut-out alone (RGBA PNG, no stand), for the finished-look renders and the listing images."""
    out = PIECES / f"{key}-fairy-cut{_sfx(bw)}.png"
    h = fc.BY_KEY[key]
    if not _fresh(out, sheet_name("fairies", h.fairy_sheet, bw)):
        PIECES.mkdir(parents=True, exist_ok=True)
        p = fairy_piece(h, bw)
        p.thumbnail((700, 900), Image.LANCZOS)
        p.save(out)
    return out


def scene_png(key: str, bw: bool = False, height: int = 700) -> Path:
    """A finished house with its fairy standing at the front right (RGBA PNG), true relative sizes."""
    out = PIECES / f"{key}-scene{_sfx(bw)}-{height}.png"
    house, fairy = house_png(key, bw), fairy_png(key, bw)
    if out.is_file() and out.stat().st_mtime >= max(house.stat().st_mtime, fairy.stat().st_mtime):
        return out
    hs = Image.open(house)
    fy = Image.open(fairy)
    px_per_in = 420 / (2 * fc.HOUSE_R)                            # house_png width = the wall's diameter
    fh = round(fc.FAIRY_H * px_per_in)
    fy = fy.resize((round(fy.width * fh / fy.height), fh), Image.LANCZOS)
    base = hs.height - round(hs.height * .06)
    W = hs.width + round(fy.width * .62)
    canvas = Image.new("RGBA", (W, hs.height + 10), (0, 0, 0, 0))
    canvas.alpha_composite(hs, (0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fx, fy0 = W - fy.width, base - fh + 6
    ImageDraw.Draw(sh).ellipse((fx + fy.width * .2, base - 6, fx + fy.width * .8, base + 14), fill=(40, 25, 15, 90))
    canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(6)))
    canvas.alpha_composite(fy, (fx, fy0))
    canvas = canvas.crop(canvas.getbbox())
    canvas = canvas.resize((round(canvas.width * height / canvas.height), height), Image.LANCZOS)
    PIECES.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return out


def build_pieces() -> list[Path]:
    """Every print piece and render (both versions)."""
    out = []
    for h in fc.HOUSES:
        for bw in (False, True):
            out += [wall_print(h, bw), roof_print(h, bw), fairy_print(h, bw), house_png(h.key, bw),
                    fairy_png(h.key, bw), scene_png(h.key, bw)]
    for p in fc.PROPS:
        for bw in (False, True):
            out.append(prop_print(p, bw))
    for bw in (False, True):
        for r in range(fc.MAT_GRID[1]):
            for c in range(fc.MAT_GRID[0]):
                out.append(mat_print(c, r, bw))
    for sample in (False, True):
        out += [diy_roof_print(sample), diy_fairy_print(sample)]
    return out


# --- the owner's photo -----------------------------------------------------------------------------------------
def photo(name: str) -> Image.Image:
    path = ART / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing photo: {path}")
    return Image.open(path).convert("RGB")


@lru_cache(maxsize=1)
def mat_spots() -> tuple[tuple[float, float], ...]:
    """The play mat's 13 round cream spots as (x, y) fractions of the mat, back row first: 12 house spots and the
    glowing fairy ring (the one nearest the mat's centre-left, sitting on the path). Found on the owner's mat art."""
    rgb = np.asarray(mat_full(False).convert("RGB")).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mask = ((r > 225) & (g > 215) & (b > 185) & (r - b < 60)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, _lab, stats, cent = cv2.connectedComponentsWithStats(mask)
    h, w = mask.shape
    spots = [(cent[i][0] / w, cent[i][1] / h) for i in range(1, n)
             if stats[i][4] > .002 * h * w and .75 < stats[i][2] / stats[i][3] < 1.33]
    if len(spots) != 13:
        raise ArtError(f"Play mat: expected 13 round spots, found {len(spots)}")
    return tuple(sorted(spots, key=lambda s: (s[1], s[0])))
