"""Baby Shower Games Bundle: the owner's art (assets/baby-shower-games), prepared for the pages.

* <theme>-motifs: 12 watercolor motifs in a grid on white: each cut out (white removed, soft alpha edge).
* <theme>-spray: a painted spray along the top of a white sheet: the top strip becomes the header art and the
  whole sheet the cover background (5 x 7 sign cards), both blended onto the theme's page color.
* <theme>-frame (3:4): a full watercolor floral frame: the background of every page (owner, Dec 2).
* <theme>-cover (3:4): the lavish cover with an empty oval: the cover page's background (owner, Dec 2).
* baby-icons-1 / baby-icons-2: 24 baby items in two 4 x 3 grids: cut out for picture bingo, the emoji quiz, the
  seek and find, and (filled flat) the silhouettes.

Motif sheets are split by their white gutters (the widest gaps between rows, then between columns), so a motif
made of separate strokes (a star cluster, a moon with its star) stays one motif. Prepared files are cached by
the source files' size and date.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from bot.config import PROJECT_ROOT
from bot.generators.products import babyshower_content as bc

ASSETS = PROJECT_ROOT / "assets" / bc.ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "babyshower"
INK = 22                     # color distance from the paper that counts as paint
PAD = 12
HEADER_STRIP = 0.33          # top part of a spray sheet used as the page header
VERSION = "v9"
PAGE_ART_PX = 1600                      # longest side of a prepared frame or cover (sharp at 300 dpi Letter)


class ArtError(RuntimeError):
    pass


def source(key: str, folder: Path = ASSETS) -> Path:
    for f in sorted(folder.glob(f"{key}.*")):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return f
    raise ArtError(f"Missing art {key} in {folder} (save it as {key}.png or {key}.jpg).")


def paper_tone(arr: np.ndarray) -> np.ndarray:
    b = max(8, arr.shape[0] // 60)
    edge = np.concatenate([arr[:b].reshape(-1, 3), arr[-b:].reshape(-1, 3), arr[:, :b].reshape(-1, 3),
                           arr[:, -b:].reshape(-1, 3)])
    return np.median(edge, axis=0)


def _runs(blank: np.ndarray) -> list[tuple[int, int]]:
    """(start, end) of every run of True."""
    runs, start = [], None
    for i, v in enumerate(blank):
        if v and start is None:
            start = i
        elif not v and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(blank)))
    return runs


def _split(ink: np.ndarray, parts: int, axis: int) -> list[tuple[int, int]]:
    """Split along `axis` into `parts` segments at the widest blank gutters (inside the painted extent)."""
    profile = ink.any(axis=axis)
    idx = np.flatnonzero(profile)
    if idx.size == 0:
        raise ArtError("The sheet is blank")
    lo, hi = int(idx[0]), int(idx[-1]) + 1
    gaps = [(s, e) for s, e in _runs(~profile[lo:hi])]
    gaps = sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:parts - 1]
    if len(gaps) < parts - 1:
        raise ArtError(f"Expected {parts} rows/columns of motifs, found {len(gaps) + 1}")
    cuts = sorted(lo + (s + e) // 2 for s, e in gaps)
    edges = [lo, *cuts, hi]
    return [(edges[i], edges[i + 1]) for i in range(parts)]


def grid_cut(im: Image.Image, rows: int, cols: int) -> list[Image.Image]:
    """Every motif of a rows x cols grid sheet, reading order, as RGBA with a feathered alpha edge."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    dist = np.sqrt(((arr - paper_tone(arr)) ** 2).sum(axis=2))
    ink = dist > INK
    alpha_full = np.clip((dist - 8) / 26, 0, 1)
    out = []
    for y0, y1 in _split(ink, rows, axis=1):
        band = ink[y0:y1]
        for x0, x1 in _split(band, cols, axis=0):
            cell = ink[y0:y1, x0:x1]
            ys, xs = np.nonzero(cell)
            if ys.size == 0:
                raise ArtError("An empty cell in the motif grid")
            cy0, cy1 = max(0, y0 + ys.min() - PAD), min(arr.shape[0], y0 + ys.max() + 1 + PAD)
            cx0, cx1 = max(0, x0 + xs.min() - PAD), min(arr.shape[1], x0 + xs.max() + 1 + PAD)
            a = alpha_full[cy0:cy1, cx0:cx1]
            a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)))
            rgb = arr[cy0:cy1, cx0:cx1]
            out.append(Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA"))
    return out


RING_ICONS = frozenset({"rattle", "pacifier", "teether"})   # their hole is part of the shape


def silhouette(icon: Image.Image, hex_color: str, keep_holes: bool = False) -> Image.Image:
    """The icon as one flat color (its filled outline), for the silhouette game. A ring keeps its hole."""
    a = np.asarray(icon.split()[-1], np.float32) / 255
    shape = (a > 0.05).astype(np.uint8) * 255        # pale paint (glass, lotion) counts as the shape
    contours, hierarchy = cv2.findContours(shape, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(shape)                     # outlines filled: a true silhouette...
    big_hole = 0.04 * shape.size                      # ...but a ring keeps its hole
    for i, c in enumerate(contours):
        if hierarchy[0][i][3] < 0:
            cv2.drawContours(filled, contours, i, 255, thickness=cv2.FILLED)
    for i, c in enumerate(contours):
        if keep_holes and hierarchy[0][i][3] >= 0 and cv2.contourArea(c) > big_hole:
            cv2.drawContours(filled, contours, i, 0, thickness=cv2.FILLED)
    mask = Image.fromarray(filled).filter(ImageFilter.GaussianBlur(0.8))
    rgb = tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    out = Image.new("RGBA", icon.size, (*rgb, 0))
    out.putalpha(mask)
    return out


SHEETS = {"sage-motifs": (3, 4), "blush-motifs": (4, 3), "blue-motifs": (4, 3),
          "baby-icons-1": (3, 4), "baby-icons-2": (3, 4)}


def _fingerprint(folder: Path) -> str:
    h = hashlib.sha1(VERSION.encode())
    for key in (*SHEETS, *(f"{t.key}-{kind}" for t in bc.THEMES for kind in ("spray", "frame", "cover"))):
        f = source(key, folder)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    return h.hexdigest()[:12]


def prepare(folder: Path = ASSETS, cache: Path = CACHE) -> dict[str, Path]:
    """Every prepared art file by name:
    "<theme>:<motif>" (12 per theme), "<theme>:header", "<theme>:cover", "icon:<key>" and "sil:<theme>:<key>"."""
    out_dir = cache / _fingerprint(folder)
    names: dict[str, Path] = {}
    for t in bc.THEMES:
        names.update({f"{t.key}:{m}": out_dir / f"{t.key}_{m}.png" for m in t.motifs})
        names[f"{t.key}:header"] = out_dir / f"{t.key}_header.jpg"
        names[f"{t.key}:cover"] = out_dir / f"{t.key}_cover.jpg"
        names[f"{t.key}:frame"] = out_dir / f"{t.key}_frame.jpg"
        names[f"{t.key}:coverart"] = out_dir / f"{t.key}_coverart.jpg"
        names.update({f"sil:{t.key}:{k}": out_dir / f"sil_{t.key}_{k}.png" for k, _ in bc.ICONS})
    names.update({f"icon:{k}": out_dir / f"icon_{k}.png" for k, _ in bc.ICONS})
    if all(p.is_file() for p in names.values()):
        return names
    out_dir.mkdir(parents=True, exist_ok=True)
    for t in bc.THEMES:
        with Image.open(source(f"{t.key}-motifs", folder)) as im:
            rows, cols = SHEETS[f"{t.key}-motifs"]
            cut = grid_cut(im, rows, cols)
        if len(cut) != len(t.motifs):
            raise ArtError(f"{t.key}-motifs should hold {len(t.motifs)} motifs; found {len(cut)}.")
        for img, m in zip(cut, t.motifs):
            _save_png(img, names[f"{t.key}:{m}"])
        for kind, name in (("frame", "frame"), ("cover", "coverart")):
            with Image.open(source(f"{t.key}-{kind}", folder)) as im:
                art = im.convert("RGB")
                art.thumbnail((PAGE_ART_PX, PAGE_ART_PX), Image.Resampling.LANCZOS)
                art.save(names[f"{t.key}:{name}"], "JPEG", quality=90, subsampling=0)
        with Image.open(source(f"{t.key}-spray", folder)) as im:
            sheet = _on_paper(im, t.bg)
            w, h = sheet.size
            sheet.crop((0, 0, w, round(h * HEADER_STRIP))).save(names[f"{t.key}:header"], "JPEG", quality=92, subsampling=0)
            sheet.save(names[f"{t.key}:cover"], "JPEG", quality=92, subsampling=0)
    icons = []
    for sheet in ("baby-icons-1", "baby-icons-2"):
        with Image.open(source(sheet, folder)) as im:
            icons += grid_cut(im, *SHEETS[sheet])
    if len(icons) != len(bc.ICONS):
        raise ArtError(f"The icon sheets should hold {len(bc.ICONS)} items; found {len(icons)}.")
    for img, (k, _) in zip(icons, bc.ICONS):
        _save_png(img, names[f"icon:{k}"])
        for t in bc.THEMES:
            _save_png(silhouette(img, t.accent, k in RING_ICONS), names[f"sil:{t.key}:{k}"])
    return names


def _on_paper(im: Image.Image, bg: str) -> Image.Image:
    """A painted sheet with its paper tone replaced by the theme's page color, so the spray sits on the page
    without a box. It is saved as a JPEG: the header and cover only ever sit on that color."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    dist = np.sqrt(((arr - paper_tone(arr)) ** 2).sum(axis=2))
    a = np.clip((dist - 8) / 26, 0, 1)[..., None]
    paper = np.array([int(bg[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    return Image.fromarray((arr * a + paper * (1 - a)).round().astype(np.uint8), "RGB")


def _save_png(img: Image.Image, path: Path) -> None:
    """A cut-out as a 256-color PNG with its alpha (about 4 times smaller; the watercolor shading survives)."""
    img.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)
