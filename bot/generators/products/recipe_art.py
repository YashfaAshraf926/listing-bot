"""Recipe Binder Kit: the owner's art (assets/recipe-template), prepared for the pages.

* a1: watercolor kitchen still life (pot, bread, tomatoes, herbs, lemons) on cream: the binder cover.
* a2: watercolor herb, garlic and lemon frame on a sheet of paper: the recipe-card frame (cropped inside the
  sheet, so no page edge or shadow shows).
* a3: 10 kitchen motifs on textured paper: each one cut out with a soft alpha edge (the paper tone is removed,
  so no halo shows on the pastel dividers).

Prepared files are cached by the source files' size and date.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from bot.config import PROJECT_ROOT
from bot.generators.products import recipe_content as rc

ASSETS = PROJECT_ROOT / "assets" / rc.ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "recipe"
FRAME_CROP = (0.045, 0.035, 0.965, 0.955)    # a2: inside the painted sheet (fractions)
MOTIF_MIN_AREA = 0.004                       # of the a3 image: smaller blobs are paint specks
MOTIF_PAD = 14


class ArtError(RuntimeError):
    pass


def source(key: str) -> Path:
    for f in sorted(ASSETS.glob(f"{key}.*")):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return f
    raise ArtError(f"Missing art {key} in {ASSETS} (save it as {key}.png or {key}.jpg).")


def _fingerprint() -> str:
    h = hashlib.sha1()
    for key in ("a1", "a2", "a3"):
        f = source(key)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    h.update(f"{FRAME_CROP}{MOTIF_MIN_AREA}v1".encode())
    return h.hexdigest()[:12]


def paper_tone(arr: np.ndarray) -> np.ndarray:
    """The paper color: the median of a thin border around the image."""
    b = max(8, arr.shape[0] // 60)
    edge = np.concatenate([arr[:b].reshape(-1, 3), arr[-b:].reshape(-1, 3), arr[:, :b].reshape(-1, 3),
                           arr[:, -b:].reshape(-1, 3)])
    return np.median(edge, axis=0)


def cut_motifs(im: Image.Image) -> list[Image.Image]:
    """Every painted motif on a plain paper background, as RGBA with a feathered edge, in reading order."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    dist = np.sqrt(((arr - paper_tone(arr)) ** 2).sum(axis=2))
    ink = (dist > 24).astype(np.uint8) * 255
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    contours, _ = cv2.findContours(ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = ink.shape
    blobs = []
    for c in contours:
        if cv2.contourArea(c) < MOTIF_MIN_AREA * h * w:
            continue
        mask = np.zeros_like(ink)
        cv2.drawContours(mask, [c], -1, 255, thickness=cv2.FILLED)      # filled: no holes inside a motif
        x, y, bw, bh = cv2.boundingRect(c)
        blobs.append((x, y, bw, bh, mask))
    # reading order: rows (centers closer than 8 % of the height belong together), then left to right
    blobs.sort(key=lambda b: b[1] + b[3] / 2)
    rows: list[list] = []
    for b in blobs:
        cy = b[1] + b[3] / 2
        if rows and abs(cy - rows[-1][0]) < h * 0.08:
            rows[-1][1].append(b)
        else:
            rows.append([cy, [b]])
    ordered = [b for _cy, row in rows for b in sorted(row, key=lambda b: b[0])]
    alpha_full = np.clip((dist - 10) / 26, 0, 1)
    out = []
    for x, y, bw, bh, mask in ordered:
        y0, y1 = max(0, y - MOTIF_PAD), min(h, y + bh + MOTIF_PAD)
        x0, x1 = max(0, x - MOTIF_PAD), min(w, x + bw + MOTIF_PAD)
        grown = cv2.dilate(mask[y0:y1, x0:x1], np.ones((9, 9), np.uint8)) > 0
        alpha = alpha_full[y0:y1, x0:x1] * grown
        alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)))
        out.append(Image.fromarray(np.dstack([arr[y0:y1, x0:x1], alpha]).astype(np.uint8), "RGBA"))
    return out


def prepare(cache: Path = CACHE) -> dict[str, Path]:
    """{"cover": a1, "frame": cropped a2, "m01".."m10": the a3 motifs} (cached files)."""
    folder = cache / _fingerprint()
    cover, frame = folder / "cover.jpg", folder / "frame.jpg"
    motifs = [folder / f"{m}.png" for m in rc.MOTIFS]
    if not (cover.is_file() and frame.is_file() and all(m.is_file() for m in motifs)):
        folder.mkdir(parents=True, exist_ok=True)
        with Image.open(source("a1")) as im:
            im.convert("RGB").save(cover, "JPEG", quality=88)
        with Image.open(source("a2")) as im:
            w, h = im.size
            box = tuple(round(v) for v in (FRAME_CROP[0] * w, FRAME_CROP[1] * h, FRAME_CROP[2] * w, FRAME_CROP[3] * h))
            im.convert("RGB").crop(box).save(frame, "JPEG", quality=88)
        with Image.open(source("a3")) as im:
            cut = cut_motifs(im)
        if len(cut) != len(rc.MOTIFS):
            raise ArtError(f"a3 should hold {len(rc.MOTIFS)} separate motifs; found {len(cut)}.")
        for img, path in zip(cut, motifs):
            img.save(path)
    return {"cover": cover, "frame": frame, **{m: p for m, p in zip(rc.MOTIFS, motifs)}}
