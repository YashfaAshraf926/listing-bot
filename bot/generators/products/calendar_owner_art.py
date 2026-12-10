"""The owner's watercolor art for the Printable Calendar (assets/calendar_art/).

Files: 01..12 = month garlands (January..December), "Cover" = a square floral frame. They may
be JPEGs (whatever the extension says) on a white background. Here the white is turned into
transparency with a color-to-alpha step (the same idea as GIMP's "Color to Alpha"): every pixel
keeps its hue, and its alpha is how far it is from white. Soft watercolor edges therefore fade
into any background with no white halo or fringe.

Results are cached in .cache/calendar_art/ (keyed by the source file's size and time), so a
rebuild does not redo the work:
* transparent PNGs, cropped to the art (listing images, previews);
* the same art flattened onto a page tint as a JPEG (the PDFs: a JPEG keeps 5 PDFs far under
  Etsy's 20 MB limit, and on a solid tint it looks the same as the transparent art).
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from bot.colours import hex_to_rgb
from bot.config import PROJECT_ROOT

log = logging.getLogger(__name__)

ART_DIR = PROJECT_ROOT / "assets" / "calendar_art"
CACHE_DIR = PROJECT_ROOT / ".cache" / "calendar_art"
FRAME_DIR = PROJECT_ROOT / "assets" / "frames"     # f01..f12: full-page 4:3 month frames (light center)
FRAME_PAGE_PX = 2600        # frame width in the PDFs: ~230 dpi across an 11.7 in page (soft watercolor)
FRAME_QUALITY = 84
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
WHITE_CUTOFF = 246          # channels at or above this (JPEG noise on the white paper) count as white
ALPHA_CROP = 10             # pixels fainter than this do not widen the crop
CROP_PAD = 0.012            # transparent margin kept around the art (fraction of the larger side)
MAX_SIDE = 3000             # 3000 px across a ~10 in header is 300 dpi
JPEG_QUALITY = 88
STRIP_HEIGHT, STRIP_FADE = 0.36, 0.45   # cover frame -> header strip: top 36%, its lower 45% fades out
CORNER_SIZE, CORNER_FADE = 0.4, 0.4      # cover frame -> corner sprays: 40% square, inner 40% fades out


class ArtError(Exception):
    """The owner's art is missing or unreadable."""


def _source(stem: str, folder: Path = ART_DIR) -> Path:
    """The art file whose name starts with `stem` (e.g. '01' finds '01.png.jpg')."""
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.name.lower().startswith(stem.lower()) and \
                    path.suffix.lower() in EXTENSIONS:
                return path
    raise ArtError(f"Calendar art '{stem}' is missing from {folder} (expected 01..12 and Cover).")


@lru_cache(maxsize=64)
def jpeg_colour(background: str) -> str:
    """The color a flat `background` (hex) decodes to after our JPEG encoding.

    JPEG's color conversion moves a flat color by a level or two; a page filled with the original
    color would then show a faint box around the art. Pages use this color instead, so the art's
    background and the page are the same color.
    """
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), hex_to_rgb(background)).save(buffer, format="JPEG", quality=JPEG_QUALITY,
                                                             subsampling=0)
    buffer.seek(0)
    with Image.open(buffer) as image:
        r, g, b = image.convert("RGB").getpixel((32, 32))
    return f"{r:02X}{g:02X}{b:02X}"


def has_owner_art(folder: Path = ART_DIR) -> bool:
    try:
        for stem in (*(f"{m:02d}" for m in range(1, 13)), "Cover"):
            _source(stem, folder)
    except ArtError:
        return False
    return True


def white_to_alpha(image: Image.Image) -> Image.Image:
    """Color-to-alpha against white: RGBA whose composite over white is the original."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    rgb = np.where(rgb >= WHITE_CUTOFF, 255.0, rgb)
    # Alpha = the largest distance of any channel from white; then un-mix the white back out.
    alpha = (255.0 - rgb.min(axis=2)) / 255.0
    safe = np.maximum(alpha, 1e-6)[..., None]
    colour = (rgb - 255.0 * (1.0 - alpha[..., None])) / safe
    colour = np.clip(np.where(alpha[..., None] > 0, colour, 0), 0, 255)
    out = np.dstack([colour, alpha * 255.0]).round().astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def crop_to_art(image: Image.Image) -> Image.Image:
    """Crop an RGBA image to its visible art plus a small transparent margin."""
    alpha = np.asarray(image.getchannel("A"))
    rows, cols = np.where(alpha >= ALPHA_CROP)
    if not len(rows):
        raise ArtError("The art is empty after removing the white background.")
    pad = round(max(image.size) * CROP_PAD)
    box = (max(0, cols.min() - pad), max(0, rows.min() - pad),
           min(image.width, cols.max() + 1 + pad), min(image.height, rows.max() + 1 + pad))
    return image.crop(box)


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


class OwnerArt:
    """Transparent and flattened versions of the owner's calendar art (cached)."""

    def __init__(self, folder: Path = ART_DIR, cache: Path = CACHE_DIR):
        self.folder, self.cache = folder, cache

    def _key(self, stem: str) -> tuple[Path, str]:
        src = _source(stem, self.folder)
        stat = src.stat()
        return src, f"{stem.lower()}_{stat.st_size}_{int(stat.st_mtime)}"

    def transparent(self, stem: str) -> ArtImage:
        """The art with its white removed, cropped to the art."""
        src, key = self._key(stem)
        out = self.cache / f"{key}.png"
        if not out.is_file():
            self.cache.mkdir(parents=True, exist_ok=True)
            try:
                with Image.open(src) as raw:
                    image = crop_to_art(white_to_alpha(raw))
            except (OSError, ValueError) as exc:
                raise ArtError(f"Could not read calendar art {src.name}: {exc}") from exc
            image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            tmp = out.with_suffix(".tmp.png")
            image.save(tmp, format="PNG", optimize=True)
            tmp.replace(out)
            log.info("Calendar art %s: white removed, %dx%d", src.name, image.width, image.height)
        with Image.open(out) as image:
            return ArtImage(out, image.width, image.height)

    def strip(self, stem: str = "Cover", height: float = STRIP_HEIGHT, fade: float = STRIP_FADE) -> ArtImage:
        """The top band of a frame as a garland: its lower part fades out (no hard cut through flowers)."""
        art = self.transparent(stem)
        out = art.path.with_name(f"{art.path.stem}_strip{round(height * 100)}_{round(fade * 100)}.png")
        if not out.is_file():
            with Image.open(art.path) as image:
                band = image.crop((0, 0, image.width, round(image.height * height)))
            alpha = np.asarray(band.getchannel("A"), dtype=np.float32)
            start = round(band.height * (1 - fade))
            ramp = np.ones(band.height, dtype=np.float32)
            ramp[start:] = np.linspace(1, 0, band.height - start) ** 1.6
            band.putalpha(Image.fromarray((alpha * ramp[:, None]).round().astype(np.uint8), "L"))
            band = crop_to_art(band)
            tmp = out.with_suffix(".tmp.png")
            band.save(tmp, format="PNG", optimize=True)
            tmp.replace(out)
        with Image.open(out) as image:
            return ArtImage(out, image.width, image.height)

    def corner(self, side: str = "left", stem: str = "Cover", size: float = CORNER_SIZE,
               fade: float = CORNER_FADE) -> ArtImage:
        """A top corner of a frame as a spray (listing-image decoration); its inner edges fade out."""
        if side not in ("left", "right"):
            raise ValueError(f"side must be 'left' or 'right', got {side!r}")
        art = self.transparent(stem)
        out = art.path.with_name(f"{art.path.stem}_corner_{side}{round(size * 100)}_{round(fade * 100)}.png")
        if not out.is_file():
            with Image.open(art.path) as image:
                w, h = round(image.width * size), round(image.height * size)
                box = (0, 0, w, h) if side == "left" else (image.width - w, 0, image.width, h)
                part = image.crop(box)
            alpha = np.asarray(part.getchannel("A"), dtype=np.float32)

            def ramp(n: int) -> np.ndarray:          # 1 at the outer edge, fading to 0 at the inner edge
                r = np.ones(n, dtype=np.float32)
                start = round(n * (1 - fade))
                r[start:] = np.linspace(1, 0, n - start) ** 1.6
                return r

            across = ramp(part.width) if side == "left" else ramp(part.width)[::-1]
            mask = np.minimum(across[None, :], ramp(part.height)[:, None])
            part.putalpha(Image.fromarray((alpha * mask).round().astype(np.uint8), "L"))
            part = crop_to_art(part)
            tmp = out.with_suffix(".tmp.png")
            part.save(tmp, format="PNG", optimize=True)
            tmp.replace(out)
        with Image.open(out) as image:
            return ArtImage(out, image.width, image.height)

    def flattened(self, stem: str, background: str, width_px: int | None = None, *,
                  art: ArtImage | None = None) -> ArtImage:
        """The transparent art (or `art`) on a solid `background` (hex) as a JPEG (small PDFs)."""
        art = art or self.transparent(stem)
        width_px = min(width_px or art.width, art.width)
        out = art.path.with_name(f"{art.path.stem}_{background.lower()}_{width_px}_444.jpg")
        if not out.is_file():
            with Image.open(art.path) as image:
                if width_px < image.width:
                    image = image.resize((width_px, round(image.height * width_px / image.width)), Image.LANCZOS)
                flat = Image.new("RGB", image.size, hex_to_rgb(background))
                flat.paste(image, mask=image.getchannel("A"))
            tmp = out.with_suffix(".tmp.jpg")
            flat.save(tmp, format="JPEG", quality=JPEG_QUALITY, subsampling=0, optimize=True, progressive=False)
            tmp.replace(out)
        with Image.open(out) as image:
            return ArtImage(out, image.width, image.height)

    def frame(self, month: int, width_px: int = FRAME_PAGE_PX, folder: Path = FRAME_DIR) -> ArtImage:
        """The full-page frame for `month` (fMM in assets/frames), resized to a page-sized JPEG (cached)."""
        if not 1 <= month <= 12:
            raise ValueError(f"month must be 1..12, got {month}")
        src = _source(f"f{month:02d}", folder)
        stat = src.stat()
        out = self.cache / f"frame{month:02d}_{stat.st_size}_{int(stat.st_mtime)}_{width_px}.jpg"
        if not out.is_file():
            self.cache.mkdir(parents=True, exist_ok=True)
            try:
                with Image.open(src) as raw:
                    image = raw.convert("RGB")
                    if width_px < image.width:
                        image = image.resize((width_px, round(image.height * width_px / image.width)), Image.LANCZOS)
            except (OSError, ValueError) as exc:
                raise ArtError(f"Could not read calendar frame {src.name}: {exc}") from exc
            tmp = out.with_suffix(".tmp.jpg")
            image.save(tmp, format="JPEG", quality=FRAME_QUALITY, optimize=True)
            tmp.replace(out)
            log.info("Calendar frame %s: %dx%d", src.name, image.width, image.height)
        with Image.open(out) as image:
            return ArtImage(out, image.width, image.height)

    def month(self, month: int) -> ArtImage:
        if not 1 <= month <= 12:
            raise ValueError(f"month must be 1..12, got {month}")
        return self.transparent(f"{month:02d}")

    def cover(self) -> ArtImage:
        return self.transparent("Cover")
