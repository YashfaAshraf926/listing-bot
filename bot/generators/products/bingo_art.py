"""Christmas Bingo art: clean the owner's sheets and cut every picture into its own clean piece.

* `prepare_sheets` names the three black-and-white sheets the owner saved under generated file names (matched to
  their color sheets by the layout of their ink) with a -bw suffix, and removes their leftover color tint.
* `piece(pic, bw)` cuts a picture from its 3 x 4 sheet (the ink inside its grid cell), or takes a character head from
  the paper roll craft sheets (rollcraft_art: brown reindeer nose, Rule 11), and whitens the paper so it sits clean on
  a white square, trimmed to its ink so it fills the square. The black-and-white pieces are pure black lines on white (no gray, no tint).
Pieces are cached in assets/christmas-bingo/pieces/ and rebuilt when a source sheet is newer.
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from bot.config import PROJECT_ROOT
from bot.generators.products import bingo_content as bc

log = logging.getLogger(__name__)

ART = PROJECT_ROOT / "assets" / bc.ART_DIR_NAME
HEAD_ART = PROJECT_ROOT / "assets" / bc.HEADS_DIR_NAME
PIECES = ART / "pieces"
PIECE_MAX = 640                    # px: a square is at most 1.3 in wide, so 640 px is about 490 dpi
COLS, ROWS = 3, 4
BW_SHEETS = ("bingo-icons-1", "bingo-icons-2", "christmas-motifs")


class ArtError(RuntimeError):
    """A source sheet is missing or a picture could not be found on it."""


def sheet_path(name: str) -> Path:
    """bingo-icons-* in the bingo folder; heads-* and christmas-motifs in the paper roll craft folder (the motifs'
    black-and-white sheet is the owner's new one in the bingo folder)."""
    base = HEAD_ART if name.startswith("heads-") or name == "christmas-motifs" else ART
    path = base / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing art file: {path}. Save it under that exact name.")
    return path


def _rgb(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def _ink(rgb: np.ndarray, level: int = 226) -> np.ndarray:
    return rgb.min(axis=2) < level


def _layout(rgb: np.ndarray, n: int = 24) -> np.ndarray:
    """The ink layout of a sheet on an n x n grid (share of ink per block): line art and color art of the same
    sheet have the same layout."""
    ink = cv2.resize(_ink(rgb, 200).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA)
    return ink / (ink.max() + 1e-6)


def match_bw(candidates: list[Path], colors: dict[str, Path]) -> dict[Path, str]:
    """Which color sheet each black-and-white file copies: the best one-to-one match of their ink layouts."""
    layouts = {name: _layout(_rgb(p)) for name, p in colors.items()}
    scores = {(c, name): float(np.corrcoef(_layout(_rgb(c)).ravel(), lay.ravel())[0, 1])
              for c in candidates for name, lay in layouts.items()}
    out: dict[Path, str] = {}
    for (c, name), _s in sorted(scores.items(), key=lambda kv: -kv[1]):
        if c not in out and name not in out.values():
            out[c] = name
    return out


def untint(rgb: np.ndarray) -> np.ndarray:
    """Gray only: the darkest channel of each pixel (a faint colored sprinkle becomes a gray line, never a tint)."""
    g = rgb.min(axis=2)
    return np.repeat(g[:, :, None], 3, axis=2)


def prepare_sheets(backup: Path | None = None) -> dict[str, str]:
    """Rename the owner's generated black-and-white files to <sheet>-bw.jpg and remove their tint.
    Returns {old name: new name}. The originals are kept in `backup` (if given). Safe to run again."""
    found = sorted(ART.glob("Gemini_Generated_Image_*.*"))
    if not found:
        return {}
    colors = {name: sheet_path(name) for name in BW_SHEETS}
    done = {}
    for src, name in match_bw(found, colors).items():
        dst = ART / f"{name}-bw.jpg"
        if dst.exists():
            raise ArtError(f"{dst.name} already exists; remove {src.name} or {dst.name} first.")
        if backup:
            backup.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, backup / src.name)
        Image.fromarray(untint(_rgb(src))).save(dst, quality=95)
        src.unlink()
        done[src.name] = dst.name
        log.info("Art: %s -> %s (tint removed)", src.name, dst.name)
    return done


def to_line_art(rgb: np.ndarray, lo: int = 80, hi: int = 200) -> np.ndarray:
    """Pure black lines on white: <= lo black, >= hi white."""
    g = rgb.astype(np.float32).min(axis=2)
    v = (np.clip((g - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    return np.repeat(v[:, :, None], 3, axis=2)


def whiten(rgb: np.ndarray, paper: float = 243.0) -> np.ndarray:
    """The paper becomes pure white (levels: >= paper -> 255); the art keeps its colors."""
    return np.clip(rgb.astype(np.float32) * 255.0 / paper, 0, 255).astype(np.uint8)


def cell_box(rgb: np.ndarray, slot: int) -> tuple[int, int, int, int]:
    """The ink box (x0, y0, x1, y1) of one picture of a 3 x 4 sheet, found inside its grid cell."""
    return _boxes(rgb.tobytes(), rgb.shape)[slot]


_BOX_CACHE: dict[int, list] = {}


def _boxes(raw: bytes, shape: tuple) -> list[tuple[int, int, int, int]]:
    """The 12 pictures of a 3 x 4 sheet: ink blobs (each picture's parts joined by a closing), each assigned to the
    grid cell holding its center. A sheet is not drawn on an exact grid, so a picture that reaches past its cell's
    line stays whole and never brings a piece of its neighbor."""
    key = hash(raw)
    if key in _BOX_CACHE:
        return _BOX_CACHE[key]
    rgb = np.frombuffer(raw, np.uint8).reshape(shape)
    h, w = shape[:2]
    ink = cv2.morphologyEx(_ink(rgb, 238).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = max(9, w // 90) | 1
    joined = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, labels, stats, cents = cv2.connectedComponentsWithStats(joined)
    boxes: list[list[int] | None] = [None] * (COLS * ROWS)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 0.00004 * w * h:            # paper specks
            continue
        cx, cy = cents[i]
        slot = min(int(cy / h * ROWS), ROWS - 1) * COLS + min(int(cx / w * COLS), COLS - 1)
        x, y, bw_, bh = (int(v) for v in stats[i, :4])
        b = boxes[slot]
        boxes[slot] = [x, y, x + bw_, y + bh] if b is None else [min(b[0], x), min(b[1], y),
                                                                 max(b[2], x + bw_), max(b[3], y + bh)]
    if any(b is None for b in boxes):
        raise ArtError(f"Found pictures in only {sum(b is not None for b in boxes)} of the 12 grid cells.")
    _BOX_CACHE[key] = [tuple(b) for b in boxes]
    return _BOX_CACHE[key]


def _mask_others(rgb: np.ndarray, box: tuple[int, int, int, int], slot: int) -> np.ndarray:
    """The crop of one picture with any neighbor's ink inside its box painted white."""
    boxes = _boxes(rgb.tobytes(), rgb.shape)
    x0, y0, x1, y1 = box
    crop = rgb[y0:y1, x0:x1].copy()
    for j, (a0, b0, a1, b1) in enumerate(boxes):
        if j == slot:
            continue
        ix0, iy0, ix1, iy1 = max(a0, x0), max(b0, y0), min(a1, x1), min(b1, y1)
        if ix0 < ix1 and iy0 < iy1:
            own = _own_mask(rgb, slot)[iy0:iy1, ix0:ix1]
            region = crop[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0]
            region[~own] = 255
    return crop


def _own_mask(rgb: np.ndarray, slot: int) -> np.ndarray:
    """Pixels that belong to this picture's blobs (dilated a little to keep soft edges)."""
    h, w = rgb.shape[:2]
    ink = cv2.morphologyEx(_ink(rgb, 238).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = max(9, w // 90) | 1
    joined = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, labels, stats, cents = cv2.connectedComponentsWithStats(joined)
    keep = [i for i in range(1, n)
            if min(int(cents[i][1] / h * ROWS), ROWS - 1) * COLS + min(int(cents[i][0] / w * COLS), COLS - 1) == slot]
    mine = np.isin(labels, keep).astype(np.uint8)
    return cv2.dilate(mine, np.ones((k, k), np.uint8)) > 0


def _fit(img: Image.Image, pad: float = 0.02) -> Image.Image:
    """The picture trimmed to its ink (no white margin of its own) with a thin white edge, at most PIECE_MAX px on
    its long side. Not padded to a square: a wide picture (a train, lights) fills the width of its square."""
    a = np.array(img.convert("RGB"))
    ys, xs = np.nonzero(a.min(axis=2) < 245)
    if len(xs):
        img = img.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    p = round(max(img.size) * pad)
    out = Image.new("RGB", (img.width + 2 * p, img.height + 2 * p), "white")
    out.paste(img, (p, p))
    if max(out.size) > PIECE_MAX:
        k = PIECE_MAX / max(out.size)
        out = out.resize((round(out.width * k), round(out.height * k)), Image.LANCZOS)
    return out


def _head(pic: bc.Picture, bw: bool) -> Image.Image:
    from bot.generators.products import rollcraft_art as ra
    from bot.generators.products import rollcraft_content as rc
    char = next(c for c in rc.CHARACTERS if (c.head_sheet, c.head_slot) == (int(pic.sheet[-1]), pic.slot))
    rgba = ra.head_piece(char, bw)                        # brown reindeer nose; line art for bw
    flat = Image.new("RGB", rgba.size, "white")
    flat.paste(rgba, (0, 0), rgba)
    rgb = np.array(flat)
    return Image.fromarray(to_line_art(rgb) if bw else whiten(rgb))


def _sources(pic: bc.Picture, bw: bool) -> list[Path]:
    name = f"{pic.sheet}-bw" if bw else pic.sheet
    if bw and pic.sheet == "christmas-motifs":
        return [ART / f"{name}.jpg"]
    return [sheet_path(name)]


def piece(pic: bc.Picture, bw: bool = False) -> Path:
    """The clean picture on white, trimmed to its ink (PNG), cached."""
    out = PIECES / f"{pic.key}{'-bw' if bw else ''}.png"
    srcs = _sources(pic, bw)
    for s in srcs:
        if not s.is_file():
            raise ArtError(f"Missing art file: {s}. Save it under that exact name.")
    if out.is_file() and all(out.stat().st_mtime >= s.stat().st_mtime for s in srcs) \
            and out.stat().st_mtime >= Path(__file__).stat().st_mtime:
        return out
    if pic.group == "heads":
        img = _head(pic, bw)
    else:
        rgb = _rgb(srcs[0])
        x0, y0, x1, y1 = cell_box(rgb, pic.slot)
        pad = round(0.02 * max(x1 - x0, y1 - y0))
        box = (max(0, x0 - pad), max(0, y0 - pad), min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad))
        crop = _mask_others(rgb, box, pic.slot)
        img = Image.fromarray(to_line_art(crop) if bw else whiten(crop))
    PIECES.mkdir(parents=True, exist_ok=True)
    _fit(img).save(out, optimize=True)
    return out


def build_pieces() -> list[Path]:
    """Every picture, colored and black-and-white."""
    return [piece(p, bw) for p in bc.PICTURES for bw in (False, True)]


def photo(name: str) -> Image.Image:
    path = ART / f"{name}.jpg"
    if not path.is_file():
        raise ArtError(f"Missing art file: {path}. Save it under that exact name.")
    return Image.open(path).convert("RGB")


FRAME_MARGIN = 0.03                 # paper kept around the frame's outer line (of the page width): print-safe 0.25 in


def frame() -> Path:
    """The owner's card frame with its extra paper trimmed to a print-safe margin, so the grid inside can be wider."""
    src = ART / "card-frame.jpg"
    out = PIECES / "card-frame-trim.jpg"
    if not src.is_file():
        raise ArtError(f"Missing art file: {src}. Save it under that exact name.")
    if out.is_file() and out.stat().st_mtime >= max(src.stat().st_mtime, Path(__file__).stat().st_mtime):
        return out
    rgb = _rgb(src)
    ys, xs = np.nonzero(rgb.min(axis=2) < 110)              # the dark outline and the plaid
    x0, x1 = np.percentile(xs, (0.02, 99.98)).astype(int)
    y0, y1 = np.percentile(ys, (0.02, 99.98)).astype(int)
    pad = round(FRAME_MARGIN * rgb.shape[1])
    crop = rgb[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
    PIECES.mkdir(parents=True, exist_ok=True)
    Image.fromarray(crop).save(out, quality=93)
    return out


PRINT_PX = 520                      # a square is at most 1.3 in wide: 520 px is 400 dpi


def print_piece(pic: bc.Picture, bw: bool = False) -> Path:
    """The picture as it goes into the PDFs, small and print-sharp: color as JPEG (q 90), line art as 1-channel PNG.
    The same file is used for every square showing the picture, so each PDF holds it once."""
    src = piece(pic, bw)
    out = PIECES / "print" / f"{pic.key}{'-bw.png' if bw else '.jpg'}"
    if out.is_file() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    img = Image.open(src).convert("L" if bw else "RGB")
    if max(img.size) > PRINT_PX:
        k = PRINT_PX / max(img.size)
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    if bw:
        img.save(out, optimize=True)
    else:
        img.save(out, quality=90, optimize=True)
    return out
