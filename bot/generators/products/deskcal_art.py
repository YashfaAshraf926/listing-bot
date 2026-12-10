"""Cute Desk Calendar 2027: the owner's 13 watercolors (assets/cute-desk-calendar-2027-printable), prepared.

Each painting sits on textured watercolor paper. The paper tone is removed (a soft alpha from the color distance
to the paper, so light washes stay translucent like real watercolor), the painting is cropped to its content and
then flattened onto the exact page colors it is printed on: the month's pastel (Full Illustrated, Floral Border)
and the white paper (Minimal Line, year pages). Flattened JPEGs keep the PDFs small (Chromium embeds a JPEG as-is
and once per document) and leave no halo or box on the page. Cached by the source files' size and date.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from bot.config import PROJECT_ROOT
from bot.generators.products import deskcal_content as dc

ASSETS = PROJECT_ROOT / "assets" / dc.ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "deskcal"
MAX_SIDE = 1700                  # px: 300 dpi at the largest printed size (5.7 in on US Letter)
QUALITY = 86
ALPHA_FROM, ALPHA_SPAN = 9.0, 24.0
CONTENT_DIST = 16.0
PAD = 0.03


class ArtError(RuntimeError):
    pass


def source(key: str) -> Path:
    for f in sorted(ASSETS.glob(f"{key}.*")):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return f
    raise ArtError(f"Missing art {key} in {ASSETS} (save it as {key}.png or {key}.jpg).")


def _fingerprint() -> str:
    h = hashlib.sha1()
    for key in dc.ART_KEYS:
        f = source(key)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    h.update(f"{MAX_SIDE}{QUALITY}{ALPHA_FROM}{ALPHA_SPAN}{PAD}{[t.tint for t in dc.TONES]}{dc.PAPER_WHITE}{CONTENT_DIST}v5".encode())
    return h.hexdigest()[:12]


def paper_tone(arr: np.ndarray) -> np.ndarray:
    b = max(8, arr.shape[0] // 60)
    edge = np.concatenate([arr[:b].reshape(-1, 3), arr[-b:].reshape(-1, 3), arr[:, :b].reshape(-1, 3),
                           arr[:, -b:].reshape(-1, 3)])
    return np.median(edge, axis=0)


def local_paper(arr: np.ndarray) -> np.ndarray:
    """The paper's own tone at every pixel (the paper is lighter than the paint and has a soft light gradient):
    the brightest tone nearby (a large max filter on a small copy), smoothed and scaled back up."""
    import cv2
    h, w = arr.shape[:2]
    small = cv2.resize(arr, (max(8, w // 8), max(8, h // 8)), interpolation=cv2.INTER_AREA)
    kernel = np.ones((31, 31), np.uint8)
    paper = np.dstack([cv2.dilate(small[..., c], kernel) for c in range(3)])
    paper = cv2.GaussianBlur(paper, (0, 0), 6)
    return cv2.resize(paper, (w, h), interpolation=cv2.INTER_LINEAR)


def cut_out(im: Image.Image) -> tuple[np.ndarray, np.ndarray]:
    """(RGB, alpha 0..1) of the painting without its paper, cropped to the painting plus a small margin."""
    arr = np.asarray(im.convert("RGB"), np.float32)
    import cv2
    paper = local_paper(arr)
    dist = np.sqrt(((arr - paper) ** 2).sum(axis=2))
    dist = cv2.GaussianBlur(dist, (0, 0), 1.6)
    arr = np.clip(arr / np.maximum(paper, 1) * 255, 0, 255)      # the bare paper becomes exactly white                   # the paper's grain is noise, not paint
    alpha = np.clip((dist - ALPHA_FROM) / ALPHA_SPAN, 0, 1)
    content = (cv2.GaussianBlur(dist, (0, 0), 6) > CONTENT_DIST).astype(np.uint8)
    content = cv2.morphologyEx(content, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    ys, xs = np.where(content > 0)
    if len(xs) < 100:
        raise ArtError("The painting could not be told apart from its paper.")
    h, w = alpha.shape
    pad = round(PAD * max(h, w))
    y0, y1 = max(0, ys.min() - pad), min(h, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(w, xs.max() + pad)
    return arr[y0:y1, x0:x1], alpha[y0:y1, x0:x1]


def flatten(rgb: np.ndarray, alpha: np.ndarray, ground: str) -> Image.Image:
    g = np.array([int(ground[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    # the paint is multiplied into the ground (watercolor is transparent): white paper keeps the paint as painted
    paint = rgb / 255.0 * g
    out = paint * alpha[..., None] + g * (1 - alpha[..., None])
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    return im


def prepare(cache: Path = CACHE) -> dict[str, Path]:
    """{"<key>-tint", "<key>-white"} for cover, jan ... dec: one file per painting, flattened onto pure white.
    The pages blend it into their own color (mix-blend-mode: multiply), so white becomes exactly the page color:
    no box shows around the painting, whatever color profile the PDF viewer applies."""
    folder = cache / _fingerprint()
    files = {t.key: folder / f"{t.key}.jpg" for t in dc.TONES}
    if not all(p.is_file() for p in files.values()):
        folder.mkdir(parents=True, exist_ok=True)
        for t in dc.TONES:
            with Image.open(source(t.key)) as im:
                rgb, alpha = cut_out(im)
            flatten(rgb, alpha, "FFFFFF").save(files[t.key], "JPEG", quality=QUALITY, subsampling=0)
    return {f"{k}-{g}": path for k, path in files.items() for g in ("tint", "white")}


def ratios(art: dict[str, Path]) -> dict[str, float]:
    """width / height of each prepared painting (the template sizes the art boxes to it)."""
    out = {}
    for t in dc.TONES:
        with Image.open(art[f"{t.key}-white"]) as im:
            out[t.key] = im.width / im.height
    return out


# ---------------------------------------------------------------- the thumbnail scene (owner's m1 photo)
# m1 (2048 px): the blank card and its oak stand, measured: the card is painted out of the background, the stand
# is cut out and reused under every calendar of the thumbnail.
M1_CARD = (440, 420, 1295, 1560)          # x0, y0, x1, y1: the blank card (with a small margin)
M1_STAND = (360, 1546, 1372, 1752)        # the oak stand: below the slot (no card) to the bottom edge
SCENE_BLUR = 7.0                          # px on the 2048 photo: a soft, out-of-focus home background


def scene_files(cache: Path = CACHE) -> dict[str, Path]:
    """{"bg": the desk photo without its card, softly blurred; "stand": the stand on a square canvas}, cached."""
    import cv2
    src = source("m1")
    h = hashlib.sha1(f"{src.stat().st_size}:{src.stat().st_mtime_ns}:{M1_CARD}{M1_STAND}{SCENE_BLUR}v1".encode())
    folder = cache / f"scene-{h.hexdigest()[:10]}"
    bg, stand = folder / "scene_bg.jpg", folder / "stand_sq.jpg"
    if bg.is_file() and stand.is_file():
        return {"bg": bg, "stand": stand}
    folder.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(src))
    H, W = img.shape[:2]
    x0, y0, x1, y1 = M1_STAND
    cut = img[y0:y1, x0:x1]
    sq = np.full((x1 - x0, x1 - x0, 3), 255, np.uint8)
    sq[:y1 - y0] = cut
    cv2.imwrite(str(stand), sq, [cv2.IMWRITE_JPEG_QUALITY, 92])
    mask = np.zeros((H, W), np.uint8)
    cx0, cy0, cx1, cy1 = M1_CARD
    mask[cy0:cy1, cx0:cx1] = 255
    mask[y0 - 10:y1 + 12, x0 - 12:x1 + 12] = 255
    small, msmall = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.resize(mask, (W // 4, H // 4))
    filled = cv2.resize(cv2.inpaint(small, msmall, 12, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC)
    m = cv2.GaussianBlur(mask, (0, 0), 6)[..., None] / 255.0
    out = (img * (1 - m) + filled * m).astype(np.uint8)
    out = cv2.GaussianBlur(out, (0, 0), SCENE_BLUR)
    cv2.imwrite(str(bg), out, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return {"bg": bg, "stand": stand}
