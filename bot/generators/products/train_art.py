"""Christmas Train Activity Book art: cleaned copies of the owner's art (assets/christmas-train-book/), cached in
_work/art of the product folder. The owner's files are never changed.

- `icons_sheet()`: train-icons.jpg with the conductor hat's plaque painted blank (it carried a trademarked name).
- `icon(key)`: one of the 12 icons (3 x 4 grid), trimmed, white paper made transparent (RGBA PNG).
- `ticket()`: the gold ticket, trimmed, transparent outside.
- `art(name)`: the path of any other owner file (posters, coloring pages, letter frame).
- `ink(name)`: pure black line art (no grey) for the B&W pages; a watercolor (the letter frame) goes through a
  pencil-sketch pass first; the cover sketch loses its drawn border box.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

from bot.config import PROJECT_ROOT
from bot.generators.products import train_content as tc

ASSETS = PROJECT_ROOT / "assets" / tc.ART_DIR_NAME
CACHE = PROJECT_ROOT / "output" / tc.PRODUCT_NAME / "_work" / "art"
# The hat plaque (train-icons.jpg, 2048 px): the lettered area inside its gold rim, painted with the plaque's own blue.
PLAQUE = (937, 768, 1110, 799)


def art(name: str) -> Path:
    path = ASSETS / f"{name}.jpg"
    if not path.exists():
        raise FileNotFoundError(f"Missing owner art: {path} (save it under that exact name).")
    return path


def _fresh(out: Path, *sources: Path) -> bool:
    return out.exists() and all(out.stat().st_mtime >= s.stat().st_mtime for s in sources)


def icons_sheet() -> Path:
    """train-icons with the hat plaque's lettering painted over in the plaque's own color (soft edges)."""
    src = art("train-icons")
    out = CACHE / "train-icons-clean.png"
    if _fresh(out, src, Path(__file__)):
        return out
    im = Image.open(src).convert("RGB")
    a = np.array(im)
    x0, y0, x1, y1 = PLAQUE
    box = a[y0:y1, x0:x1].astype(np.float32)
    lum = box.mean(axis=2)
    navy = (lum < 70) & (box[..., 2] > box[..., 0] + 6)
    fill = np.median(box[navy], axis=0)                         # the plaque's dark navy between the letters
    letters = lum > 70                                          # the pale lettering (and its antialiasing)
    mask = Image.fromarray((letters * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(
        ImageFilter.GaussianBlur(1.2))
    m = np.asarray(mask).astype(np.float32)[..., None] / 255
    a[y0:y1, x0:x1] = np.clip(box * (1 - m) + fill * m, 0, 255).astype(np.uint8)
    CACHE.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a).save(out)
    return out


def _transparent(rgb: np.ndarray, soft: float = 26) -> Image.Image:
    alpha = np.clip((250 - rgb.min(axis=2)) / soft, 0, 1) * 255
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")


def _main_run(profile: np.ndarray, gap: int = 24) -> tuple[int, int]:
    """The longest-mass run of non-empty rows (or columns), bridging gaps up to `gap` px: drops slivers of the
    neighbouring grid cells."""
    on = np.flatnonzero(profile > 0)
    if not on.size:
        raise ValueError("Empty art cell.")
    runs, start, prev = [], on[0], on[0]
    for v in on[1:]:
        if v - prev > gap:
            runs.append((start, prev + 1))
            start = v
        prev = v
    runs.append((start, prev + 1))
    return max(runs, key=lambda r: profile[r[0]:r[1]].sum())


def _trim(img: Image.Image, pad: int = 8, solid: int = 24) -> Image.Image:
    a = (np.asarray(img.getchannel("A")) > solid).astype(np.int64)
    y0, y1 = _main_run(a.sum(axis=1))
    x0, x1 = _main_run(a[y0:y1].sum(axis=0))
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def icon(key: str) -> Path:
    if key not in tc.ICONS:
        raise KeyError(f"Unknown icon '{key}'.")
    out = CACHE / "icons" / f"{key}.png"
    sheet = icons_sheet()
    if _fresh(out, sheet, Path(__file__)):
        return out
    i = tc.ICONS.index(key)
    im = Image.open(sheet).convert("RGB")
    cw, ch = im.width / 3, im.height / 4
    cell = im.crop((round((i % 3) * cw), round((i // 3) * ch), round((i % 3 + 1) * cw), round((i // 3 + 1) * ch)))
    out.parent.mkdir(parents=True, exist_ok=True)
    _trim(_transparent(np.asarray(cell).astype(np.float32))).save(out)
    return out


def ticket() -> Path:
    src = art("golden-ticket")
    out = CACHE / "golden-ticket.png"
    if _fresh(out, src, Path(__file__)):
        return out
    rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    CACHE.mkdir(parents=True, exist_ok=True)
    _trim(_transparent(rgb, 14), 0, solid=200).save(out)                # drop the soft drop shadow
    return out


def _dodge(gray: Image.Image) -> np.ndarray:
    """Pencil-sketch color dodge of a watercolor (gray / blurred inverse): outlines dark, paper white."""
    a = np.asarray(gray).astype(np.float32)
    inv = np.asarray(ImageOps.invert(gray).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
    return np.clip(a * 255 / np.maximum(1, 255 - inv), 0, 255)


def _box_lines(dark: np.ndarray, full: float = 0.9, pad: int = 3, edge: int = 16) -> np.ndarray:
    """Remove a drawn border box: rows and columns that are dark across (almost) the whole sheet, plus an edge strip.
    Shorter lines (the Name line) stay."""
    out = dark.copy()
    for axis in (1, 0):
        for i in np.flatnonzero(dark.mean(axis=axis) > full):
            sl = slice(max(0, i - pad), i + pad + 1)
            if axis == 1:
                out[sl, :] = False
            else:
                out[:, sl] = False
    out[:edge, :] = out[-edge:, :] = False
    out[:, :edge] = out[:, -edge:] = False
    return out


def ink(name: str, *, from_watercolor: bool = False, threshold: int = 170, bold: int = 5,
        strip_box: bool = False, source: Path | None = None) -> Path:
    """Pure black line art (no grey) for the B&W pages: the owner's line art (or a watercolor's pencil sketch)
    thresholded to black/white and thickened by `bold` px, optionally without its drawn border box. `source` reads
    another file (e.g. the trimmed ticket) instead of the owner's original."""
    src = source or art(name)
    out = CACHE / f"{name}-ink.png"
    if _fresh(out, src, Path(__file__)):
        return out
    im = Image.open(src)
    if im.mode == "RGBA":                                       # a cut-out piece: flatten it on white paper
        flat = Image.new("RGB", im.size, "white")
        flat.paste(im, mask=im.getchannel("A"))
        im = flat
    gray = im.convert("L")
    if from_watercolor:                         # pencil texture -> solid lines: close the gaps, then drop specks
        m = Image.fromarray(((_dodge(gray) < threshold) * 255).astype(np.uint8))
        m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MedianFilter(7))
        dark = np.asarray(m) > 127
    else:
        dark = np.asarray(gray) < threshold
    if strip_box:
        dark = _box_lines(dark)
    mask = Image.fromarray((dark * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(bold))
    CACHE.mkdir(parents=True, exist_ok=True)
    ImageOps.invert(mask).convert("1").save(out)
    return out


def _no_specks(dark: np.ndarray, min_area: int) -> np.ndarray:
    """Drop dark specks smaller than `min_area` px (pencil grain), keep every real line."""
    n, labels, stats, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    return keep[labels]


def line_icon(key: str, *, size: int = 520, threshold: int = 200, blur: float = 4, edge: int = 3) -> Path:
    """The B&W page version of an icon (owner, Dec 5): clean black outline line art with white inside, so kids can
    color it and it saves ink (never a solid black fill). The watercolor's pencil sketch gives the inner lines, the
    cut-out's silhouette gives a bold outer edge, grain specks are removed; transparent outside the silhouette."""
    if key == "ticket":
        return _line_ticket()
    src = icon(key)
    out = CACHE / "icons-line" / f"{key}.png"
    if _fresh(out, src, Path(__file__)):
        return out
    im = Image.open(src).convert("RGBA")
    k = size / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    flat = Image.new("RGB", im.size, "white")
    flat.paste(im, mask=im.getchannel("A"))
    gray = flat.convert("L")
    a = np.asarray(im.getchannel("A")) > 110
    inv = np.asarray(ImageOps.invert(gray).filter(ImageFilter.GaussianBlur(blur))).astype(np.float32)
    sketch = np.clip(np.asarray(gray).astype(np.float32) * 255 / np.maximum(1, 255 - inv), 0, 255)
    lines = np.asarray(Image.fromarray(((sketch < threshold) & a).astype(np.uint8) * 255)
                       .filter(ImageFilter.MedianFilter(3))) > 127
    lines = _no_specks(lines, 60)
    sil = Image.fromarray(a.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(5))
    solid = np.asarray(sil) > 127
    inner = np.asarray(sil.filter(ImageFilter.MinFilter(2 * edge + 1))) > 127
    dark = lines | (solid & ~inner)
    dark = np.asarray(Image.fromarray(dark.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 127
    rgba = np.zeros((*solid.shape, 4), np.uint8)
    rgba[solid] = (255, 255, 255, 255)
    rgba[dark & solid] = (0, 0, 0, 255)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(out)
    return out


def _line_ticket(width: int = 620) -> Path:
    """The golden ticket as clean line art for B&W pages: a bold ticket outline with stub notches, an inner border,
    a dashed tear line and a star, white inside (its watercolor gold texture does not turn into clean lines)."""
    from PIL import ImageDraw
    out = CACHE / "icons-line" / "ticket.png"
    with Image.open(ticket()) as t:
        height = round(width * t.height / t.width)
    if _fresh(out, ticket(), Path(__file__)):
        return out
    k = 4                                                             # drawn at 4x, then reduced: smooth edges
    w, h = width * k, height * k
    lw = 9 * k
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = h * 0.12
    d.rounded_rectangle((lw, lw, w - lw, h - lw), radius=r, fill="white", outline="black", width=lw)
    notch = h * 0.13
    for cx in (lw, w - lw):                                           # the stub notches on both short sides
        d.ellipse((cx - notch, h / 2 - notch, cx + notch, h / 2 + notch), fill=(0, 0, 0, 0))
        d.arc((cx - notch, h / 2 - notch, cx + notch, h / 2 + notch), 0, 360, fill="black", width=lw)
    d.rectangle((0, h / 2 - notch + lw, lw * 2 - 1, h / 2 + notch - lw), fill=(0, 0, 0, 0))
    d.rectangle((w - lw * 2, h / 2 - notch + lw, w, h / 2 + notch - lw), fill=(0, 0, 0, 0))
    inset = lw * 3.2
    d.rounded_rectangle((inset + notch * 0.6, inset, w - inset - notch * 0.6, h - inset), radius=r * 0.6,
                        outline="black", width=round(lw * 0.5))
    x = w * 0.72                                                      # the dashed tear line before the stub
    y = inset + lw
    while y < h - inset - lw:
        d.line((x, y, x, min(y + 5 * k * 2, h - inset - lw)), fill="black", width=round(lw * 0.5))
        y += 9 * k * 2
    cx, cy, R = w * 0.86, h / 2, h * 0.17
    import math
    pts = [(cx + (R if i % 2 == 0 else R * 0.45) * math.cos(math.radians(-90 + i * 36)),
            cy + (R if i % 2 == 0 else R * 0.45) * math.sin(math.radians(-90 + i * 36))) for i in range(10)]
    d.polygon(pts, fill="white", outline="black", width=round(lw * 0.6))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.resize((width, height), Image.LANCZOS).save(out)
    return out
