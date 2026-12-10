"""Christmas Paper Roll Craft art: cut the owner's sheets into clean pieces, build the true-size wraps and
render the finished rolls.

The owner's art (assets/christmas-paper-roll-craft/) comes as sheets: heads-N.jpg (4 head toppers, 2 x 2) and
bodies-N.jpg (2 framed body panels), each with a matching *-bw.jpg line-art sheet. This module
* finds each head by its silhouette and each body panel by its frame (OpenCV), crops and cleans them;
* keys the panel's own background (white, mint or pink) into the character's wrap color, so the wrap is one
  colored sheet;
* turns the line art into pure black on white (no gray, no cream fills);
* recolors the reindeer's nose brown (a red nose would point to a trademarked character, Rule 11);
* draws a dashed cut line around every head (a die-cut margin) and renders the finished roll on a cylinder
  from the real wrap, so every listing image shows the real pieces.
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
from bot.generators.products import rollcraft_content as rc

log = logging.getLogger(__name__)

ART = PROJECT_ROOT / "assets" / rc.ART_DIR_NAME
PIECES = ART / "pieces"
CUT_INK = (70, 70, 70)
BW_LO, BW_HI = 70, 190            # line art levels: <= LO black, >= HI white


class ArtError(RuntimeError):
    """A source sheet is missing or a piece could not be found in it."""


def _sheet(name: str) -> np.ndarray:
    path = ART / name
    if not path.is_file():
        raise ArtError(f"Missing art file: {path}. Save it under that exact name.")
    return np.array(Image.open(path).convert("RGB"))


def _ink_mask(rgb: np.ndarray, level: int = 232) -> np.ndarray:
    return (rgb.min(axis=2) < level).astype(np.uint8)


def _filled(mask: np.ndarray) -> np.ndarray:
    """The mask with every hole filled (the outer contours drawn solid)."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(mask)
    cv2.drawContours(out, contours, -1, 1, thickness=cv2.FILLED)
    return out


def to_line_art(rgb: np.ndarray) -> np.ndarray:
    """Pure black lines on white: no gray shading, no cream fills."""
    gray = rgb.astype(np.float32).min(axis=2)
    v = np.clip((gray - BW_LO) / (BW_HI - BW_LO), 0, 1) * 255
    return np.repeat(v.astype(np.uint8)[:, :, None], 3, axis=2)


# --- heads ---------------------------------------------------------------------------------------------------
def head_boxes(rgb: np.ndarray) -> list[tuple[int, int, int, int]]:
    """The 4 heads of a sheet (x, y, w, h), in reading order (top-left, top-right, bottom-left, bottom-right)."""
    k = max(5, rgb.shape[1] // 200) | 1
    mask = cv2.morphologyEx(_ink_mask(rgb), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    mask = _filled(mask)
    n, _labels, stats, cents = cv2.connectedComponentsWithStats(mask)
    big = sorted(range(1, n), key=lambda i: -stats[i, cv2.CC_STAT_AREA])[:4]
    if len(big) < 4 or stats[big[-1], cv2.CC_STAT_AREA] < 0.02 * mask.size:
        raise ArtError("Could not find 4 heads on the sheet.")
    mid_y = rgb.shape[0] / 2
    mid_x = rgb.shape[1] / 2
    order = sorted(big, key=lambda i: (cents[i][1] > mid_y, cents[i][0] > mid_x))
    boxes = {i: list(stats[i, :4]) for i in order}
    for j in range(1, n):                       # small parts (a halo, a bell) join the nearest head
        if j in boxes or stats[j, cv2.CC_STAT_AREA] < 0.0004 * mask.size:
            continue
        near = min(order, key=lambda i: math.dist(cents[i], cents[j]))
        x, y, w, h = boxes[near]
        jx, jy, jw, jh = stats[j, :4]
        x0, y0 = min(x, jx), min(y, jy)
        boxes[near] = [x0, y0, max(x + w, jx + jw) - x0, max(y + h, jy + jh) - y0]
    return [tuple(int(v) for v in boxes[i]) for i in order]


def _recolor_nose(rgb: np.ndarray) -> np.ndarray:
    """The reindeer's nose: the strong red blob in the middle of the face -> warm dark brown."""
    h, w = rgb.shape[:2]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    red = (((hsv[..., 0] < 8) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 110) & (hsv[..., 2] > 90)).astype(np.uint8)
    zone = np.zeros_like(red)
    zone[int(h * .35):int(h * .85), int(w * .3):int(w * .7)] = 1
    red &= zone
    n, labels, stats, _ = cv2.connectedComponentsWithStats(red)
    if n < 2:
        return rgb
    nose = labels == (1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])))
    nose = cv2.dilate(nose.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (hsv[..., 1] > 60)
    out = rgb.copy()
    light = hsv[..., 2][nose].astype(np.float32) / 255.0
    brown = np.array([92, 58, 38], np.float32)
    out[nose] = np.clip(brown[None, :] * (0.55 + 0.9 * light[:, None]), 0, 255).astype(np.uint8)
    return out


def head_piece(c: rc.Character, bw: bool) -> Image.Image:
    """The head topper as RGBA: the art, a clean white die-cut margin, transparent outside."""
    name = f"heads-{c.head_sheet}{'-bw' if bw else ''}.jpg"
    rgb = _sheet(name)
    x, y, w, h = head_boxes(rgb)[c.head_slot]
    pad = int(0.06 * max(w, h))
    x0, y0 = max(0, x - pad), max(0, y - pad)
    crop = rgb[y0:y + h + pad, x0:x + w + pad]
    if bw:
        crop = to_line_art(crop)
    elif c.key == "reindeer":
        crop = _recolor_nose(crop)
    k = max(5, crop.shape[1] // 90) | 1
    sil = _filled(cv2.morphologyEx(_ink_mask(crop, 236), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(sil)
    largest = stats[1:, cv2.CC_STAT_AREA].max()
    sil = np.isin(labels, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 0.004 * largest]).astype(np.uint8)
    margin = max(6, int(0.028 * crop.shape[1])) | 1
    cut = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (margin * 2 + 1, margin * 2 + 1)))
    bridge = max(9, int(0.05 * crop.shape[1])) | 1             # one cut shape: a halo joins the head
    cut = cv2.morphologyEx(cut, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bridge, bridge)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cut)
    cut = _filled((labels == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8))
    sil &= cut
    out = crop.copy()
    out[(cut == 1) & (sil == 0)] = 255                                      # a clean white margin
    alpha = cv2.GaussianBlur(cut.astype(np.float32) * 255, (3, 3), 0).astype(np.uint8)
    img = Image.fromarray(np.dstack([out, alpha]), "RGBA")
    return img.crop(img.getbbox())


# --- bodies --------------------------------------------------------------------------------------------------
def panel_boxes(rgb: np.ndarray) -> list[tuple[int, int, int, int]]:
    """The 2 framed panels of a body sheet (x, y, w, h), top first."""
    mask = _filled(_ink_mask(rgb, 240))
    n, _labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    big = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 0.12 * mask.size]
    if len(big) != 2:
        raise ArtError(f"Found {len(big)} body panels instead of 2.")
    return [tuple(int(v) for v in stats[i, :4]) for i in sorted(big, key=lambda i: stats[i, cv2.CC_STAT_TOP])]


def body_panel(c: rc.Character, bw: bool) -> np.ndarray:
    """The body art inside its frame (the frame line cut off), RGB."""
    rgb = _sheet(f"bodies-{c.body_sheet}{'-bw' if bw else ''}.jpg")
    x, y, w, h = panel_boxes(rgb)[c.body_slot]
    inset = max(12, int(0.012 * w))
    crop = rgb[y + inset:y + h - inset, x + inset:x + w - inset]
    return to_line_art(crop) if bw else crop


def background_mask(rgb: np.ndarray, tol: float = 38.0, colored_tol: float = 52.0) -> np.ndarray:
    """The panel's own background: every color of its side edges (white paper, and a painted mint or pink wash),
    connected to those edges. The figure's own white parts sit inside its outlines, so they stay."""
    edge = np.concatenate([rgb[:, :4].reshape(-1, 3), rgb[:, -4:].reshape(-1, 3)]).astype(np.float32)
    whiteish = edge.min(axis=1) > 225
    px = rgb.astype(np.float32)
    near = np.zeros(rgb.shape[:2], bool)
    if whiteish.mean() > 0.02:
        near |= np.linalg.norm(px - 250.0, axis=2) < tol
    if (~whiteish).mean() > 0.5:                       # a painted wash covers most of the edge
        near |= np.linalg.norm(px - np.median(edge[~whiteish], axis=0), axis=2) < colored_tol
    k = max(5, rgb.shape[1] // 160) | 1                         # break thin leaks (fuzzy fur edges)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    core = cv2.erode(near.astype(np.uint8), kernel)
    n, labels = cv2.connectedComponents(core, connectivity=4)
    keep = set(np.unique(labels[:, 0])) | set(np.unique(labels[:, -1]))
    keep.discard(0)
    kept = np.isin(labels, list(keep)).astype(np.uint8)
    return (cv2.dilate(kept, kernel, iterations=2) > 0) & near


def _hex(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _paper_texture(w: int, h: int, rgb: tuple[int, int, int], seed: int = 7) -> np.ndarray:
    """A flat color with a soft watercolor-paper grain, so the wrap matches the painted art."""
    rng = np.random.default_rng(seed)
    noise = cv2.GaussianBlur(rng.normal(0, 1, (h // 4 + 1, w // 4 + 1)).astype(np.float32), (0, 0), 2.2)
    noise = cv2.resize(noise, (w, h), interpolation=cv2.INTER_CUBIC)
    noise = noise / (np.abs(noise).max() + 1e-6)
    base = np.array(rgb, np.float32)[None, None, :] * (1 + 0.035 * noise[:, :, None])
    return np.clip(base, 0, 255).astype(np.uint8)


def wrap_image(c: rc.Character, bw: bool, dpi: int = rc.DPI, glue_tab: bool = True) -> Image.Image:
    """The true-size body wrap (art width = ROLL_AROUND, height ROLL_H, plus the glue strip), RGB."""
    W, H = round(rc.ROLL_AROUND * dpi), round(rc.ROLL_H * dpi)
    tab = round(rc.GLUE_TAB * dpi) if glue_tab else 0
    panel = body_panel(c, bw)
    scale = panel_scale(c.key)
    pw = round(W * scale)
    ph = min(H, round(panel.shape[0] * pw / panel.shape[1]))
    panel = cv2.resize(panel, (pw, round(panel.shape[0] * pw / panel.shape[1])), interpolation=cv2.INTER_AREA)
    cut = (pw - W) // 2
    panel = panel[panel.shape[0] - ph:, cut:cut + W]
    if bw:
        canvas = np.full((H, W + tab, 3), 255, np.uint8)
        canvas[H - ph:, :W] = panel
    else:
        base = _hex(c.base)
        canvas = _paper_texture(W + tab, H, base)
        bgm = background_mask(panel)
        alpha = 1 - cv2.GaussianBlur(bgm.astype(np.float32), (5, 5), 0)
        region = canvas[H - ph:, :W].astype(np.float32)
        canvas[H - ph:, :W] = (panel * alpha[:, :, None] + region * (1 - alpha[:, :, None])).astype(np.uint8)
    img = Image.fromarray(canvas)
    if tab:                                  # the print piece: glue strip + head guide (never on the roll renders)
        ink = (165, 165, 165) if bw else _guide_ink(_hex(c.base))
        d = ImageDraw.Draw(img)
        d.rectangle((W, 0, W + tab - 1, H - 1), fill=(255, 255, 255) if bw else _tint(_hex(c.base), .55))
        step = max(8, dpi // 18)
        for yy in range(0, H, step * 2):
            d.line((W, yy, W, min(H, yy + step)), fill=(150, 150, 150), width=max(2, dpi // 150))
        label = Image.new("RGBA", (H, tab), (0, 0, 0, 0))
        ImageDraw.Draw(label).text((H / 2, tab / 2), "GLUE HERE", font=_font("Rubik-Bold.ttf", round(tab * .42)),
                                   fill=(120, 120, 120) if bw else _guide_ink(_tint(_hex(c.base), .55)), anchor="mm")
        img.paste(label.rotate(90, expand=True), (W, 0), label.rotate(90, expand=True))
        _head_guide(img, W, H - ph, dpi, ink)
    return img


MAX_PANEL_SCALE = 1.3


@lru_cache(maxsize=32)
def panel_scale(key: str) -> float:
    """How much the body art is enlarged on the wrap: as far as its empty side margins allow (never cutting the
    drawing), so the figure starts higher and the head covers the rest."""
    panel = body_panel(rc.BY_KEY[key], False)
    empty = background_mask(panel).all(axis=0)
    w = panel.shape[1]
    left = int(np.argmin(empty)) if not empty.all() else 0
    right = int(np.argmin(empty[::-1])) if not empty.all() else 0
    margin = max(0, min(left, right) - 0.012 * w) / w
    return float(min(MAX_PANEL_SCALE, 1 / (1 - 2 * margin)))


def body_top(c: rc.Character, bw: bool = False) -> float:
    """Where the body design starts on the wrap, as a fraction of its height (the head covers the part above)."""
    panel = body_panel(c, bw)
    return max(0.0, 1 - panel.shape[0] / panel.shape[1] * rc.ROLL_AROUND * panel_scale(c.key) / rc.ROLL_H)


def _font(name: str, px: int) -> ImageFont.FreeTypeFont:
    from bot.generators.pdf_gen import FONTS_DIR
    return ImageFont.truetype(str(FONTS_DIR / name), px)


def _guide_ink(base: tuple[int, int, int]) -> tuple[int, int, int]:
    """A faint guide color: lighter on a dark wrap, darker on a light one."""
    lum = 0.3 * base[0] + 0.59 * base[1] + 0.11 * base[2]
    return _tint(base, .38) if lum < 150 else tuple(round(v * .78) for v in base)


def _head_guide(img: Image.Image, W: int, top_of_body: int, dpi: int, ink) -> None:
    """A dashed rounded zone at the top front with "glue the head here": where the head topper goes."""
    gw, pad = round(1.5 * dpi), round(0.16 * dpi)
    x0, x1 = (W - gw) // 2, (W + gw) // 2
    y0, y1 = pad, max(pad + round(0.6 * dpi), top_of_body - round(0.08 * dpi))
    d = ImageDraw.Draw(img)
    r = gw // 2
    width, dash = max(2, dpi // 110), max(10, dpi // 14)
    path = Image.new("L", img.size, 0)
    ImageDraw.Draw(path).rounded_rectangle((x0, y0, x1, y1), radius=r, outline=255, width=width)
    mask = np.array(path) > 0
    ys, xs = np.nonzero(mask)
    keep = ((xs + ys) // dash) % 2 == 0                          # dashes along the outline
    px = img.load()
    for x, y in zip(xs[keep], ys[keep]):
        px[int(x), int(y)] = ink
    f = _font("Rubik-Regular.ttf", round(0.13 * dpi))
    cy = (y0 + y1) / 2
    d.text((W / 2, cy - 0.11 * dpi), "glue the head", font=f, fill=ink, anchor="mm")
    d.text((W / 2, cy + 0.11 * dpi), "here", font=f, fill=ink, anchor="mm")


def _tint(rgb, amount: float) -> tuple[int, int, int]:
    return tuple(round(v + (255 - v) * amount) for v in rgb)


# --- print pieces (cached JPEG/PNG files) ---------------------------------------------------------------------
def _fresh(out: Path, *sources: str) -> bool:
    return out.is_file() and all(out.stat().st_mtime >= (ART / s).stat().st_mtime for s in sources)


def head_print(c: rc.Character, bw: bool) -> Path:
    """The head on white with its dashed cut line, at print resolution (HEAD_W wide), JPEG."""
    suffix = "-bw" if bw else ""
    out = PIECES / f"{c.key}-head{suffix}.jpg"
    if _fresh(out, f"heads-{c.head_sheet}{suffix}.jpg"):
        return out
    piece = head_piece(c, bw)
    w = round(rc.HEAD_W * rc.DPI)
    h = round(piece.height * w / piece.width)
    if h > rc.HEAD_MAX_H * rc.DPI:
        h = round(rc.HEAD_MAX_H * rc.DPI)
        w = round(piece.width * h / piece.height)
    piece = piece.resize((w, h), Image.LANCZOS)
    pad = 12
    sheet = Image.new("RGB", (w + 2 * pad, h + 2 * pad), "white")
    sheet.paste(piece, (pad, pad), piece)
    alpha = np.zeros((h + 2 * pad, w + 2 * pad), np.uint8)
    alpha[pad:pad + h, pad:pad + w] = np.array(piece.getchannel("A"))
    contours, _ = cv2.findContours((alpha > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    pts = max(contours, key=cv2.contourArea)[:, 0, :]
    d = ImageDraw.Draw(sheet)
    dash, gap, acc, on = 22, 14, 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, np.roll(pts, -1, axis=0)):
        seg = math.hypot(x1 - x0, y1 - y0)
        if on:
            d.line((x0, y0, x1, y1), fill=CUT_INK, width=5)
        acc += seg
        if acc >= (dash if on else gap):
            acc, on = 0.0, not on
    PIECES.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90, dpi=(rc.DPI, rc.DPI))
    return out


def wrap_print(c: rc.Character, bw: bool) -> Path:
    suffix = "-bw" if bw else ""
    out = PIECES / f"{c.key}-wrap{suffix}.jpg"
    if _fresh(out, f"bodies-{c.body_sheet}{suffix}.jpg"):
        return out
    PIECES.mkdir(parents=True, exist_ok=True)
    wrap_image(c, bw).save(out, quality=90, dpi=(rc.DPI, rc.DPI))
    return out


# --- finished roll (cylinder render of the real wrap + the real head) -------------------------------------------
def roll_render(c: rc.Character, bw: bool = False, width: int = 400, with_shadow: bool = True,
                with_head: bool = True) -> Image.Image:
    """A finished roll, front view, RGBA: the real wrap mapped on a cylinder, the real head topper on top
    (with_head=False: the wrapped roll before the head goes on, for the how-to steps)."""
    wrap = np.array(wrap_image(c, bw, dpi=max(120, width), glue_tab=False)).astype(np.float32)
    WH, WW = wrap.shape[:2]
    w = width
    side_h = round(w * rc.ROLL_H / rc.ROLL_D)
    e = round(w * 0.2)                                       # rim ellipse height
    H = side_h + e
    xs = (np.arange(w) + .5) / w * 2 - 1
    theta = np.arcsin(np.clip(xs, -1, 1))
    u = (WW / 2 + theta / (2 * np.pi) * WW)
    top = e / 2 + e / 2 * np.sqrt(1 - xs ** 2)
    yy = np.arange(H)[:, None]
    v = (yy - top[None, :]) / side_h * WH
    map_x = np.repeat(u[None, :], H, axis=0).astype(np.float32)
    map_y = v.astype(np.float32)
    side = cv2.remap(wrap, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    shade = 0.58 + 0.42 * np.cos(theta) ** 0.8
    shade = shade + 0.10 * np.exp(-((xs + 0.38) / 0.16) ** 2)           # soft highlight left of center
    side = np.clip(side * shade[None, :, None], 0, 255)
    inside = (yy >= top[None, :]) & (yy < top[None, :] + side_h)
    rgba = np.zeros((H, w, 4), np.float32)
    rgba[..., :3] = side
    rgba[..., 3] = inside * 255
    img = Image.fromarray(rgba.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, w - 1, e), fill=(118, 84, 54, 255))                 # cardboard rim + inside
    d.ellipse((w * .06, e * .14, w * .94, e * .9), fill=(74, 52, 34, 255))
    head = head_piece(c, bw)
    hw = round(w * rc.HEAD_W / rc.ROLL_D)
    hh = round(head.height * hw / head.width)
    head = head.resize((hw, hh), Image.LANCZOS)
    drop = min(round((body_top(c, bw) + 0.035) * side_h), round(hh * 0.97))  # chin over the body design,
    rise = max(0, hh - drop) if with_head else 0                          # some of the head always above the roll
    top_pad = max(0, rise - e // 2)
    canvas_w = max(w, hw) + 8
    total_h = top_pad + H + (round(e * 0.9) if with_shadow else 0)
    out = Image.new("RGBA", (canvas_w, total_h), (0, 0, 0, 0))
    ox = (canvas_w - w) // 2
    if with_shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((ox - w * .08, top_pad + H - e * .7, ox + w * 1.08, top_pad + H + e * .5),
                                   fill=(40, 25, 15, 110))
        out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(w * .05)))
    out.alpha_composite(img, (ox, top_pad))
    hx = (canvas_w - hw) // 2
    hy = top_pad + e // 2 - rise
    if not with_head:
        return out
    hs = Image.new("RGBA", out.size, (0, 0, 0, 0))                          # a soft shadow under the head
    hs.paste((30, 20, 10, 70), (hx + 3, hy + 6), head.getchannel("A"))
    out = Image.alpha_composite(out, hs.filter(ImageFilter.GaussianBlur(w * .02)))
    out.alpha_composite(head, (hx, max(0, hy)))
    return out


@lru_cache(maxsize=64)
def roll_png(key: str, bw: bool = False, width: int = 420) -> Path:
    """A cached finished-roll render (PNG) for the pages and the listing images."""
    out = PIECES / f"{key}-roll{'-bw' if bw else ''}-{width}.png"
    c = rc.BY_KEY[key]
    srcs = (f"heads-{c.head_sheet}{'-bw' if bw else ''}.jpg", f"bodies-{c.body_sheet}{'-bw' if bw else ''}.jpg")
    if not _fresh(out, *srcs):
        PIECES.mkdir(parents=True, exist_ok=True)
        roll_render(c, bw, width).save(out)
    return out


def build_pieces() -> list[Path]:
    """Every print piece and finished-roll render (both versions)."""
    out = []
    for c in rc.CHARACTERS:
        for bw in (False, True):
            out += [head_print(c, bw), wrap_print(c, bw), roll_png(c.key, bw)]
    return out


def roll_jpg(key: str, bw: bool = False, bg: str = rc.CREAM, width: int = 360) -> Path:
    """A finished roll flattened on a page color (JPEG): small enough to keep each PDF under Etsy's 20 MB."""
    out = PIECES / f"{key}-roll{'-bw' if bw else ''}-{bg}-{width}.jpg"
    src = roll_png(key, bw)
    if not (out.is_file() and out.stat().st_mtime >= src.stat().st_mtime):
        img = Image.open(src)
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
        flat = Image.new("RGB", img.size, _hex(bg))
        flat.paste(img, (0, 0), img)
        flat.save(out, quality=88)
    return out


# --- the owner's photo backgrounds ------------------------------------------------------------------------------
M1_LABEL = (1722, 1094, 1832, 1328)     # the glue stick's printed brand label in m1.jpg (x0, y0, x1, y1)


def blank_label(rgb: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    """Paint a printed label plain (Rule 11: no brand names in listing images): every column of the box takes the
    median of its own label color (the cylinder's shading stays), with a soft 4 px blend at the box edges."""
    x0, y0, x1, y1 = box
    out = rgb.astype(np.float32).copy()
    region = out[y0:y1, x0:x1]
    lum = region.mean(axis=2)
    fill = np.empty_like(region)
    for i in range(x1 - x0):
        col = region[:, i]
        keep = lum[:, i] >= np.percentile(lum[:, i], 45)          # the label paper, not its dark print
        fill[:, i] = np.median(col[keep], axis=0)
    fill = cv2.GaussianBlur(fill, (0, 0), 1.2)
    h, w = region.shape[:2]
    xs, ys = np.arange(w)[None, :], np.arange(h)[:, None]
    ramp = np.minimum(np.minimum(xs + 1, w - xs), np.minimum(ys + 1, h - ys)).astype(np.float32)
    alpha = np.clip(ramp / 4.0, 0, 1)[..., None]
    out[y0:y1, x0:x1] = region * (1 - alpha) + fill * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


def photo(name: str) -> Image.Image:
    """The owner's mockup photo (m1 or m3) with any printed brand label painted plain."""
    path = ART / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing photo: {path}")
    out = PIECES / f"{name}-clean.jpg"
    if not _fresh(out, path.name):
        rgb = np.asarray(Image.open(path).convert("RGB"))
        if name == "m1":
            rgb = blank_label(rgb, M1_LABEL)
        PIECES.mkdir(parents=True, exist_ok=True)
        Image.fromarray(rgb).save(out, quality=94)
    return Image.open(out).convert("RGB")
