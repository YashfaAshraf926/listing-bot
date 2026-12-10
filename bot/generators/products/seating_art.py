"""The owner's watercolor florals for the Seating Chart Suite, cut out to transparent PNGs.

Sources (assets/seating, white backgrounds, JPEG):
* f1: a corner spray (top-left)            -> "corner"
* f2: a corner spray above a bottom swag   -> "swag" (the lower piece only)
* f3: an arch garland                      -> "crown" (the top of the arch only; its side garlands are too
  wide for a full seating grid, and a stray soft-focus cluster sits inside the arch)

White is removed with a color-to-alpha pass (the GIMP method for white): every pixel keeps its exact look
over white, so pale petals fade into the paper and there is never a white halo or fringe on cream paper.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

log = logging.getLogger(__name__)

BG_FLOOR = 246            # near-white JPEG noise above this is paper, made fully transparent
ALPHA_MIN = 0.02


@dataclass(frozen=True)
class Piece:
    name: str
    source: str                                   # file in assets/seating
    box: tuple[int, int, int, int]                # crop in source pixels (x0, y0, x1, y1)
    keep: tuple[tuple[int, int, int, int], ...] = ()   # if set: only painted shapes centered in these boxes
    erase: tuple[tuple[int, int, int, int], ...] = ()  # source boxes painted out (stray elements)
    fade: int = 0                                 # px: soft watercolor fade-out at the bottom of the crop
    drop: tuple[tuple[int, int, int, int], ...] = ()   # painted shapes centered in these boxes are removed
    mirror: bool = False                          # flipped left-right (Slides has no reliable image flip)


PIECES = (
    Piece("corner", "f1.png.jpg", (20, 45, 1600, 1540)),
    Piece("swag", "f2.png.jpg", (20, 900, 2030, 1820),
          keep=((0, 1260, 2048, 1820), (720, 900, 2048, 1260))),
    Piece("crown", "f3.png.jpg", (280, 30, 1780, 760), fade=190),
    Piece("corner_r", "f1.png.jpg", (20, 45, 1600, 1540), mirror=True),
    # the whole arch for the welcome sign, without the stray soft-focus cluster inside it
    Piece("arch", "f3.png.jpg", (230, 20, 1820, 2010), drop=((760, 1450, 1060, 1760),)),
)
PIECE_BY_NAME = {p.name: p for p in PIECES}


class ArtError(Exception):
    """The owner's art is missing or unusable."""


def color_to_alpha(rgb: np.ndarray) -> np.ndarray:
    """RGB uint8 on white -> RGBA uint8 with white removed (no halos)."""
    c = rgb.astype(np.float32)
    c[(c >= BG_FLOOR).all(axis=2)] = 255.0
    alpha = ((255.0 - c) / 255.0).max(axis=2)
    alpha[alpha < ALPHA_MIN] = 0.0
    safe = np.where(alpha > 0, alpha, 1.0)[..., None]
    color = 255.0 - (255.0 - c) / safe
    out = np.dstack([np.clip(color, 0, 255), alpha * 255.0])
    return np.round(out).astype(np.uint8)


def shapes_in(rgb: np.ndarray, boxes) -> np.ndarray:
    """Mask of the painted shapes (connected, slightly grown) whose center lies in one of `boxes`, so
    two pieces painted on one sheet separate along their natural outlines, never along a straight cut."""
    import cv2
    paint = (rgb.min(axis=2) < BG_FLOOR).astype(np.uint8)
    grown = cv2.dilate(paint, np.ones((9, 9), np.uint8))
    n, labels, _stats, centers = cv2.connectedComponentsWithStats(grown, connectivity=8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        cx, cy = centers[i]
        keep[i] = any(x0 <= cx < x1 and y0 <= cy < y1 for x0, y0, x1, y1 in boxes)
    return keep[labels]


def cut(piece: Piece, assets_dir: Path) -> Image.Image:
    path = assets_dir / piece.source
    if not path.is_file():
        raise ArtError(f"Seating chart art missing: {path}. Put the owner's florals in assets/seating.")
    rgb = np.asarray(Image.open(path).convert("RGB")).copy()
    if piece.keep:
        rgb[~shapes_in(rgb, piece.keep)] = 255
    if piece.drop:
        rgb[shapes_in(rgb, piece.drop)] = 255
    for x0, y0, x1, y1 in piece.erase:
        rgb[y0:y1, x0:x1] = 255
    x0, y0, x1, y1 = piece.box
    rgba = color_to_alpha(rgb[y0:y1, x0:x1])
    if piece.fade:
        ramp = np.ones(rgba.shape[0], np.float32)
        t = np.linspace(1.0, 0.0, piece.fade, dtype=np.float32)
        ramp[-piece.fade:] = t * t * (3 - 2 * t)                    # smoothstep: no visible edge
        rgba[..., 3] = np.round(rgba[..., 3] * ramp[:, None]).astype(np.uint8)
    ys, xs = np.nonzero(rgba[..., 3])
    if len(xs) == 0:
        raise ArtError(f"{piece.source}: no artwork found in {piece.box}.")
    out = Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")
    return out.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if piece.mirror else out


def prepare(assets_dir: Path, out_dir: Path) -> dict[str, Path]:
    """Write every piece as a transparent PNG (re-used when newer than its source)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for piece in PIECES:
        out = out_dir / f"{piece.name}.png"
        src = assets_dir / piece.source
        if not out.is_file() or (src.is_file() and src.stat().st_mtime > out.stat().st_mtime):
            cut(piece, assets_dir).save(out, optimize=True)
            log.info("Art %s cut from %s", piece.name, piece.source)
        paths[piece.name] = out
    return paths


def aspect(path: Path) -> float:
    with Image.open(path) as im:
        return im.width / im.height
