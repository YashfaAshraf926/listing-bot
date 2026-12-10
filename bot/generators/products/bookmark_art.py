"""The owner's art for the Library Card Bookmarks (assets/library-card-bookmark/).

* a1: 12 vintage library motifs in a 4 x 3 grid on white (bookmark_content.MOTIFS, read left to right, top to
  bottom). Each motif is found as one connected blob of ink, cut out and turned transparent.
* a2: one tall book-stack illustration for the bookmark backs.

The white becomes transparency with the calendar's color-to-alpha step (no white halo on the colored card
stock). Results are cached in .cache/bookmark_art/ (keyed by the source file's size and time).
"""
from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from bot.config import PROJECT_ROOT
from bot.generators.products import bookmark_content as bc
from bot.generators.products.calendar_owner_art import EXTENSIONS, ArtError, crop_to_art, white_to_alpha

log = logging.getLogger(__name__)

ART_DIR = PROJECT_ROOT / "assets" / bc.ART_FOLDER
CACHE_DIR = PROJECT_ROOT / ".cache" / "bookmark_art"
INK_MIN = 28                 # a pixel this far from white is ink (finds the motifs)
MIN_BLOB = 2000              # px: smaller blobs are specks, not motifs
MOTIF_PX = 900               # longest side of a cut motif (about 1.4 in at 600 dpi on the card)
BACK_PX = 1500


def source(stem: str, folder: Path = ART_DIR) -> Path:
    """The art file whose name starts with `stem` ('a1' finds 'a1.png.jpg')."""
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.name.lower().startswith(stem.lower() + ".") and \
                    path.suffix.lower() in EXTENSIONS:
                return path
    raise ArtError(f"Bookmark art '{stem}' is missing from {folder} (expected a1 and a2).")


def motif_boxes(rgb: np.ndarray) -> list[tuple[int, int, int, int]]:
    """The 12 motif boxes (x, y, w, h) in reading order."""
    ink = ((255 - rgb.min(axis=2)) > INK_MIN).astype(np.uint8)
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    _n, _labels, stats, _c = cv2.connectedComponentsWithStats(ink)
    boxes = [tuple(int(v) for v in s[:4]) for s in stats[1:] if s[4] >= MIN_BLOB]
    if len(boxes) != len(bc.MOTIFS):
        raise ArtError(f"a1 should hold {len(bc.MOTIFS)} separate motifs; found {len(boxes)}.")
    row_h = rgb.shape[0] / 3
    return sorted(boxes, key=lambda b: (int((b[1] + b[3] / 2) // row_h), b[0]))


def _fit(image: Image.Image, longest: int) -> Image.Image:
    scale = longest / max(image.size)
    return image if scale >= 1 else image.resize((round(image.width * scale), round(image.height * scale)),
                                                 Image.LANCZOS)


def prepare(folder: Path = ART_DIR, cache: Path = CACHE_DIR) -> dict[str, Path]:
    """{motif name or 'back': transparent PNG}, made once per version of the owner's files."""
    a1, a2 = source("a1", folder), source("a2", folder)
    stamp = f"{a1.stat().st_size}-{int(a1.stat().st_mtime)}-{a2.stat().st_size}-{int(a2.stat().st_mtime)}"
    out_dir = cache / stamp
    want = {m: out_dir / f"{m}.png" for m in bc.MOTIFS} | {"back": out_dir / "back.png"}
    if all(p.is_file() for p in want.values()):
        return want
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = Image.open(a1).convert("RGB")
    rgb = np.asarray(sheet)
    pad = 12
    for motif, (x, y, w, h) in zip(bc.MOTIFS, motif_boxes(rgb)):
        box = (max(0, x - pad), max(0, y - pad), min(sheet.width, x + w + pad), min(sheet.height, y + h + pad))
        _fit(crop_to_art(white_to_alpha(sheet.crop(box))), MOTIF_PX).save(want[motif], optimize=True)
    _fit(crop_to_art(white_to_alpha(Image.open(a2))), BACK_PX).save(want["back"], optimize=True)
    log.info("Prepared the bookmark art in %s", out_dir)
    return want


def aspects(paths: dict[str, Path]) -> dict[str, float]:
    """width / height of each prepared image."""
    out = {}
    for name, path in paths.items():
        with Image.open(path) as im:
            out[name] = im.width / im.height
    return out
