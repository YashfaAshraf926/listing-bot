"""The owner's kid-friendly art for the Cursive Writing Worksheets (assets/cursive/).

Files (any image type, white background): k1 = girl writing at a desk, k2 = boy with a big pencil,
k3 = cat with a pencil, k4 = rainbow with clouds, k5 = a sheet of loose stickers (stars, hearts,
crayons, a pencil), k6 = a square sticker frame (the cover).

The white background is removed with a flood fill from the image edges: only white that is
connected to the outside becomes transparent. White inside the art (sticker borders, clouds, eyes,
the girl's notebook) stays opaque, so nothing turns see-through on a colored background. Pixels on
the outline get a soft alpha (color-to-alpha against white), so edges have no white halo.
Pixels at or above WHITE_CUTOFF count as background, which also removes the faint near-white
ghosting in the source files.

numpy only (no scipy): connected regions are found by spreading labels along horizontal and
vertical runs until nothing changes, which converges in a few passes for this kind of art.
Results are cached in .cache/cursive_art/ (keyed by the source file's size and time).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from bot.colours import hex_to_rgb
from bot.config import PROJECT_ROOT

log = logging.getLogger(__name__)

ART_DIR = PROJECT_ROOT / "assets" / "cursive"
CACHE_DIR = PROJECT_ROOT / ".cache" / "cursive_art"
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
CHARACTERS = {"girl": "k1", "boy": "k2", "cat": "k3", "rainbow": "k4"}
STICKER_SHEET, FRAME = "k5", "k6"
WHITE_CUTOFF = 240          # min channel at or above this = white paper (the ghosting is >= 248)
EDGE_SOFT = 170             # outline pixels lighter than this fade toward transparent
MIN_PART_PX = 400           # specks smaller than this (at 2048 px) are dropped
CROP_PAD = 6                # px of transparent margin kept around cropped art
STICKER_CORE = 225          # sticker art: pixels darker than this are the sticker itself...
STICKER_BORDER_PX = 26      # ...and its white die-cut border is this wide (at 2048 px)
SHADOW_GRAY = 14           # the paper shadow is gray: channels within this of each other
PALE_COLOR = 12            # pale but colored pixels (cloud fill) still belong to the sticker
MERGE_PX = 5               # core fragments closer than this are one sticker (outline + fill)
MAX_HOLE = 0.01             # holes smaller than this share of the image are inside a sticker
JPEG_QUALITY = 88
VERSION = 6                 # bump when the processing changes (cache key)


class ArtError(Exception):
    """The owner's cursive art is missing or unreadable."""


@dataclass(frozen=True)
class ArtImage:
    path: Path
    width: int
    height: int

    @property
    def aspect(self) -> float:
        return self.width / self.height

    @property
    def uri(self) -> str:
        return self.path.resolve().as_uri()


# --- connected regions (numpy only) --------------------------------------------------------------

def _run_ids(mask: np.ndarray) -> np.ndarray:
    """Id of the horizontal run every True pixel belongs to (row-major, 0 for False pixels)."""
    flat = mask.ravel()
    prev = np.r_[False, flat[:-1]]
    prev[:: mask.shape[1]] = False                   # runs never continue onto the next row
    ids = np.cumsum(flat & ~prev)
    return np.where(flat, ids, 0)


def _spread(mask: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """Every run of `mask` takes the smallest label found in it (labels: big value = none)."""
    ids = _run_ids(mask)
    idx = np.flatnonzero(mask.ravel())
    if not len(idx):
        return labels
    run = ids[idx]
    starts = np.flatnonzero(np.r_[True, run[1:] != run[:-1]])
    smallest = np.minimum.reduceat(labels.ravel()[idx], starts)
    out = labels.ravel().copy()
    out[idx] = np.repeat(smallest, np.diff(np.r_[starts, len(idx)]))
    return out.reshape(mask.shape)


def label_regions(mask: np.ndarray) -> np.ndarray:
    """4-connected regions of `mask`: label per pixel (0 = background, else a region id)."""
    none = np.iinfo(np.int64).max
    labels = np.where(mask, np.arange(1, mask.size + 1, dtype=np.int64).reshape(mask.shape), none)
    while True:
        new = _spread(mask, labels)
        new = _spread(mask.T.copy(), new.T.copy()).T
        if np.array_equal(new, labels):
            break
        labels = new
    return np.where(mask, labels, 0)


def outside_white(white: np.ndarray) -> np.ndarray:
    """White pixels connected to the image border."""
    labels = label_regions(white)
    edge = np.unique(np.r_[labels[0], labels[-1], labels[:, 0], labels[:, -1]])
    edge = edge[edge > 0]
    return np.isin(labels, edge)


# --- background removal --------------------------------------------------------------------------

def _dilate(mask: np.ndarray, steps: int) -> np.ndarray:
    """Grow a mask by `steps` px (alternating 4- and 8-neighbor steps: a near-round outline)."""
    out = mask.copy()
    for i in range(steps):
        grown = out.copy()
        grown[1:] |= out[:-1]
        grown[:-1] |= out[1:]
        grown[:, 1:] |= out[:, :-1]
        grown[:, :-1] |= out[:, 1:]
        if i % 2:
            grown[1:, 1:] |= out[:-1, :-1]
            grown[:-1, :-1] |= out[1:, 1:]
            grown[1:, :-1] |= out[:-1, 1:]
            grown[:-1, 1:] |= out[1:, :-1]
        out = grown
    return out


def cut_out_stickers(image: Image.Image) -> Image.Image:
    """RGBA sticker art: each sticker plus its white die-cut border; the gray paper shadow is dropped.

    The die-cut border is nearly white, so a flood fill leaks into it. Instead the colored sticker
    is grown by the border's width and any holes are filled (white inside a sticker stays white).
    """
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    core = sticker_core(rgb)
    labels = label_regions(core)
    ids, counts = np.unique(labels[core], return_counts=True)
    core &= np.isin(labels, ids[counts >= MIN_PART_PX // 4])
    shape = _sticker_shape(core)                    # never fills the frame's big empty middle
    alpha = np.where(shape, 255, 0).astype(np.uint8)
    # 1 px anti-aliased rim
    rim = shape & _dilate(~shape, 1)
    alpha[rim] = 140
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA")


def cut_out(image: Image.Image) -> Image.Image:
    """RGBA art: outside white removed, soft outline, specks dropped (see the module docstring)."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    lightest = rgb.min(axis=2)
    background = outside_white(lightest >= WHITE_CUTOFF)
    art = ~background
    # Drop tiny specks (JPEG noise, ghosting) that are not connected to real art
    labels = label_regions(art)
    ids, counts = np.unique(labels[art], return_counts=True)
    art &= np.isin(labels, ids[counts >= MIN_PART_PX])
    alpha = art.astype(np.float32)
    # Soft outline: art pixels touching the background fade by how light they are
    rim = art & _dilate(~art, 2)
    soft = np.clip((255.0 - lightest) / (255.0 - EDGE_SOFT), 0.0, 1.0)
    alpha = np.where(rim, soft, alpha)
    safe = np.maximum(alpha, 1e-6)[..., None]
    colour = np.where(rim[..., None], (rgb - 255.0 * (1.0 - alpha[..., None])) / safe, rgb)
    colour = np.clip(np.where(alpha[..., None] > 0, colour, 0), 0, 255)
    return Image.fromarray(np.dstack([colour, alpha * 255.0]).round().astype(np.uint8), "RGBA")


def crop_box(alpha: np.ndarray, pad: int = CROP_PAD) -> tuple[int, int, int, int]:
    rows, cols = np.nonzero(alpha >= 8)
    if not len(rows):
        raise ArtError("The art is empty after removing the white background.")
    h, w = alpha.shape
    return (max(0, cols.min() - pad), max(0, rows.min() - pad), min(w, cols.max() + 1 + pad),
            min(h, rows.max() + 1 + pad))


def parts(image: Image.Image, min_px: int = 2500) -> list[tuple[int, int, int, int]]:
    """Boxes of the separate pieces of a cut-out (e.g. stickers), top-to-bottom, left-to-right."""
    alpha = np.asarray(image.getchannel("A")) >= 8
    labels = label_regions(alpha)
    boxes = []
    for region in np.unique(labels[alpha]):
        rows, cols = np.nonzero(labels == region)
        if len(rows) >= min_px:
            boxes.append((int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1))
    return sorted(boxes, key=lambda b: (round(b[1] / 150), b[0]))


FRAME_TOP, FRAME_BOTTOM = 0.3, 0.7     # stickers above / below these stay with their edge


def frame_y(center: float, height: float, extra: float) -> float:
    """Where a sticker centered at `center` (px) moves when the frame grows `extra` px taller."""
    top, bottom = FRAME_TOP * height, FRAME_BOTTOM * height
    if center <= top:
        return center
    if center >= bottom:
        return center + extra
    return center + extra * (center - top) / (bottom - top)


def sticker_core(rgb: np.ndarray) -> np.ndarray:
    """Pixels of the stickers themselves: dark or colored, never the neutral gray paper shadow."""
    lightest, darkest = rgb.min(axis=2).astype(np.int16), rgb.max(axis=2).astype(np.int16)
    return (lightest < STICKER_CORE) & ((darkest - lightest > SHADOW_GRAY) | (lightest < 200)) |         ((lightest < 247) & (darkest - lightest > PALE_COLOR))


def _sticker_shape(core: np.ndarray) -> np.ndarray:
    """A sticker's die-cut outline: its colored core grown by the border width, small holes filled."""
    shape = _dilate(core, STICKER_BORDER_PX)
    holes = ~shape & ~outside_white(~shape)
    labels = label_regions(holes)
    ids, counts = np.unique(labels[holes], return_counts=True)
    return shape | np.isin(labels, ids[counts < MAX_HOLE * shape.size])


def extend_frame(rgb: np.ndarray, aspect: float) -> Image.Image:
    """Make a square sticker frame (RGB on white) `aspect` (height / width) tall, as RGBA.

    The white die-cut borders join all stickers into one shape, so pieces are found from their
    colored cores. Each piece keeps its own border and moves as a whole: the top row stays, the
    bottom row moves down by the extra height and the stickers on the sides spread out in between.
    No sticker is stretched or cut.
    """
    h, w = rgb.shape[:2]
    target = round(w * aspect)
    extra = target - h
    core = sticker_core(rgb)
    labels = label_regions(_dilate(core, MERGE_PX)) * core
    out = Image.new("RGBA", (w, target), (0, 0, 0, 0))
    m = STICKER_BORDER_PX + 4
    for region, count in zip(*np.unique(labels[core], return_counts=True)):
        if count < MIN_PART_PX // 4:
            continue
        ys, xs = np.nonzero(labels == region)
        y0, y1 = max(0, ys.min() - m), min(h, ys.max() + 1 + m)
        x0, x1 = max(0, xs.min() - m), min(w, xs.max() + 1 + m)
        shape = _sticker_shape(labels[y0:y1, x0:x1] == region)
        piece = np.dstack([rgb[y0:y1, x0:x1], np.where(shape, 255, 0).astype(np.uint8)])
        dy = round(frame_y((y0 + y1) / 2, h, extra) - (y0 + y1) / 2)
        out.alpha_composite(Image.fromarray(piece, "RGBA"), (int(x0), int(y0 + dy)))
    return out


# --- cache ---------------------------------------------------------------------------------------

def _source(stem: str, folder: Path) -> Path:
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.name.lower().split(".")[0] == stem.lower() and \
                    path.suffix.lower() in EXTENSIONS:
                return path
    raise ArtError(f"Cursive art '{stem}' is missing from {folder} (expected k1..k6, see cursive_art.py).")


def has_owner_art(folder: Path = ART_DIR) -> bool:
    try:
        for stem in (*CHARACTERS.values(), STICKER_SHEET, FRAME):
            _source(stem, folder)
    except ArtError:
        return False
    return True


def _info(path: Path) -> ArtImage:
    with Image.open(path) as image:
        return ArtImage(path, image.width, image.height)


def _save(image: Image.Image, out: Path) -> None:
    tmp = out.with_name(out.stem + ".tmp" + out.suffix)
    if out.suffix == ".jpg":
        image.save(tmp, format="JPEG", quality=JPEG_QUALITY, subsampling=0, optimize=True)
    else:
        image.save(tmp, format="PNG", optimize=True)
    tmp.replace(out)


class CursiveArt:
    """Cut-out characters, stickers and the cover frame, at any width (cached)."""

    def __init__(self, folder: Path = ART_DIR, cache: Path = CACHE_DIR):
        self.folder, self.cache = folder, cache

    def _key(self, stem: str) -> tuple[Path, str]:
        src = _source(stem, self.folder)
        stat = src.stat()
        return src, f"{stem.lower()}_{stat.st_size}_{int(stat.st_mtime)}_v{VERSION}"

    def _cutout(self, stem: str) -> Path:
        src, key = self._key(stem)
        out = self.cache / f"{key}.png"
        if not out.is_file():
            self.cache.mkdir(parents=True, exist_ok=True)
            try:
                with Image.open(src) as raw:
                    image = cut_out_stickers(raw) if stem in (STICKER_SHEET, FRAME) else cut_out(raw)
            except (OSError, ValueError) as exc:
                raise ArtError(f"Could not read cursive art {src.name}: {exc}") from exc
            _save(image, out)
            log.info("Cursive art %s: background removed", src.name)
        return out

    def _sized(self, base: Path, name: str, box: tuple[int, int, int, int] | None, width_px: int | None,
               flatten: str | None = None) -> ArtImage:
        suffix = ".jpg" if flatten else ".png"
        out = base.with_name(f"{base.stem}_{name}_{width_px or 'full'}{'_' + flatten.lower() if flatten else ''}{suffix}")
        if not out.is_file():
            with Image.open(base) as image:
                image = image.crop(box) if box else image.crop(crop_box(np.asarray(image.getchannel("A"))))
                if width_px and width_px < image.width:
                    image = image.resize((width_px, round(image.height * width_px / image.width)), Image.LANCZOS)
                if flatten:
                    flat = Image.new("RGB", image.size, hex_to_rgb(flatten))
                    flat.paste(image, mask=image.getchannel("A"))
                    image = flat
                _save(image, out)
        return _info(out)

    def character(self, name: str, width_px: int | None = None) -> ArtImage:
        """'girl', 'boy', 'cat' or 'rainbow', cropped to the art."""
        if name not in CHARACTERS:
            raise ValueError(f"Unknown character {name!r} (expected one of {sorted(CHARACTERS)})")
        return self._sized(self._cutout(CHARACTERS[name]), name, None, width_px)

    def sticker_boxes(self) -> list[tuple[int, int, int, int]]:
        with Image.open(self._cutout(STICKER_SHEET)) as image:
            return parts(image)

    def stickers(self, width_px: int | None = None) -> list[ArtImage]:
        """Every loose sticker of the sticker sheet, in reading order."""
        base = self._cutout(STICKER_SHEET)
        boxes = self.sticker_boxes()
        if len(boxes) < 6:
            raise ArtError(f"Expected a sheet of stickers in {STICKER_SHEET}, found {len(boxes)} pieces.")
        return [self._sized(base, f"s{i:02d}", b, width_px) for i, b in enumerate(boxes)]

    def round_stickers(self, width_px: int | None = None) -> list[ArtImage]:
        """Stars and hearts (not the tall crayons and pencils): for letter tiles and stars."""
        return [s for s in self.stickers(width_px) if 0.7 <= s.aspect <= 1.45]

    def frame(self, aspect: float, width_px: int | None = None, flatten: str | None = None) -> ArtImage:
        """The cover frame extended to a page of `aspect` (height / width)."""
        base = self._cutout(FRAME)
        out = base.with_name(f"{base.stem}_page{round(aspect * 1000)}.png")
        if not out.is_file():
            src, _ = self._key(FRAME)
            with Image.open(base) as cut, Image.open(src) as raw:
                box = crop_box(np.asarray(cut.getchannel("A")), pad=0)
                square = np.asarray(raw.convert("RGB").crop(box))
            _save(extend_frame(square, aspect), out)
        info = _info(out)
        return self._sized(out, "fit", (0, 0, info.width, info.height), width_px, flatten)
