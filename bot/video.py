"""Etsy listing video (PRD 9.4) from listing images and real sheet renders.

Frames are composed in Python and piped to ffmpeg (H.264, no audio).

Shots
  * "card": a listing image (square or 4:3) on the brand-colour 4:3 canvas with
    a slow push-in. It keeps its shape and is always fully inside the frame.
  * "pan": a real sheet render (e.g. the Dashboard) filling the frame height,
    slowly panning from its left edge to its right edge.
  * "zoom": a real sheet render, starting fully visible and slowly zooming
    towards a focus point (e.g. the Savings Goals progress bars).
  Renders are only ever scaled down (never upscaled), so text stays sharp.

Transitions
  A short dip through the brand color: the outgoing shot fades out, then the
  next fades in. Two images are never visible at the same time, so headlines
  never overlap. The video opens on the first shot at full opacity and ends
  by holding the last shot, motionless.
"""
from __future__ import annotations

import logging
import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageFilter

from bot.config import VideoConfig

log = logging.getLogger(__name__)

VIDEO_FILE_NAME = "Listing_Video.mp4"     # see bot/layout.py
CARD = "card"
PAN = "pan"
ZOOM = "zoom"
MOTIONS = (CARD, PAN, ZOOM)
_CARD_SCALE = (0.92, 0.96)        # card height as a share of the frame height (start, end)
_DETAIL_MARGIN = 0.04             # frame share kept free around renders at their widest view
_ZOOM_FACTOR = 1.35               # how far a zoom shot pushes in
_SHADOW_PAD = 1 / 18              # drop-shadow blur as a share of the card size
VISIBLE_ALPHA = 0.1               # a layer below this opacity is not really visible


class VideoError(Exception):
    """The listing video could not be built."""


def find_ffmpeg() -> Path:
    """FFMPEG_PATH from .env, else ffmpeg on PATH."""
    configured = os.environ.get("FFMPEG_PATH", "").strip()
    for candidate in ([Path(configured)] if configured else []) + [Path(p) for p in [shutil.which("ffmpeg")] if p]:
        if candidate.is_file():
            return candidate
    raise VideoError("ffmpeg was not found. Install it, or set FFMPEG_PATH in .env to the full path of ffmpeg.exe.")


def find_ffprobe(ffmpeg: Path) -> Path:
    probe = ffmpeg.with_name(ffmpeg.name.replace("ffmpeg", "ffprobe"))
    if not probe.is_file():
        raise VideoError(f"ffprobe was not found next to {ffmpeg}.")
    return probe


@dataclass(frozen=True)
class ShotSource:
    """What a shot shows and how it moves."""

    path: Path
    motion: str = CARD
    focus: tuple[float, float] = (0.5, 0.5)    # zoom target as fractions of the source

    def __post_init__(self) -> None:
        if self.motion not in MOTIONS:
            raise VideoError(f"Unknown shot motion '{self.motion}'")


@dataclass(frozen=True)
class Shot:
    index: int
    start: float
    end: float
    motion: str
    hold: bool                                  # last shot: no movement


@dataclass(frozen=True)
class Placement:
    """Where the source is drawn: its full rectangle in frame pixels (may extend past the frame)."""

    x: float
    y: float
    width: float
    height: float

    def inside(self, frame_w: int, frame_h: int) -> bool:
        return self.x >= -0.5 and self.y >= -0.5 and self.x + self.width <= frame_w + 0.5 \
            and self.y + self.height <= frame_h + 0.5


def plan_shots(sources: Sequence[ShotSource], config: VideoConfig) -> list[Shot]:
    """Back-to-back shots; the last one is longer and holds still."""
    if len(sources) < 2:
        raise VideoError("A listing video needs at least 2 shots.")
    if sources[0].motion != CARD:
        raise VideoError("The video must open on a listing image (the thumbnail).")
    shots, start = [], 0.0
    for i, source in enumerate(sources):
        last = i == len(sources) - 1
        length = config.last_shot_s if last else config.shot_s
        shots.append(Shot(i, start, start + length, source.motion, hold=last))
        start += length
    total = shots[-1].end
    if not config.min_duration_s <= total <= config.max_duration_s:
        raise VideoError(f"Video would be {total:.1f}s; it must be {config.min_duration_s:g}-"
                         f"{config.max_duration_s:g}s. Adjust the shot list or shot lengths.")
    return shots


def _ease(t: float) -> float:
    """Smooth start and stop (ease-in-out)."""
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def opacity(shot: Shot, t: float, config: VideoConfig, total: float) -> float:
    """Dip transition: fade in over the first half-transition, out over the last."""
    half = config.transition_s / 2
    fade_in = 1.0 if shot.start == 0 else (t - shot.start) / half
    fade_out = 1.0 if shot.end >= total else (shot.end - t) / half
    return max(0.0, min(1.0, fade_in, fade_out))


def place(shot: Shot, source_size: tuple[int, int], focus: tuple[float, float], t: float,
          config: VideoConfig) -> Placement:
    """Camera for one shot at time t."""
    fw, fh = config.width, config.height
    sw, sh = source_size
    p = 1.0 if shot.hold else _ease((t - shot.start) / (shot.end - shot.start))
    if shot.motion == CARD:
        start, end = _CARD_SCALE
        k = (end if shot.hold else start + (end - start) * p) * min(fh / sh, fw / sw)
        width, height = sw * k, sh * k
        return Placement((fw - width) / 2, (fh - height) / 2, width, height)
    margin = fh * _DETAIL_MARGIN
    if shot.motion == PAN:
        height = fh - 2 * margin
        width = height * sw / sh
        if width <= fw - 2 * margin:                 # narrow enough to show whole: no pan needed
            return Placement((fw - width) / 2, margin, width, height)
        x_start, x_end = margin, fw - margin - width   # left edge first, then the right edge
        return Placement(x_start + (x_end - x_start) * p, margin, width, height)
    # ZOOM: start fully visible, push in towards the focus point
    fit = min((fw - 2 * margin) / sw, (fh - 2 * margin) / sh)
    scale = fit * (1 + (_ZOOM_FACTOR - 1) * p)
    width, height = sw * scale, sh * scale
    fx, fy = focus
    centre_x = fw / 2 + (0.5 - fx) * width * p       # bring the focus towards the frame centre
    centre_y = fh / 2 + (0.5 - fy) * height * p
    return Placement(centre_x - width / 2, centre_y - height / 2, width, height)


def visible_layers(shots: Sequence[Shot], t: float, config: VideoConfig) -> list[tuple[Shot, float]]:
    """(shot, opacity) for every shot drawn at time t."""
    total = shots[-1].end
    active = [s for s in shots if s.start <= t < s.end] or [shots[-1]]
    layers = [(s, opacity(s, t, config, total)) for s in active]
    return [(s, a) for s, a in layers if a > 0]


def _shadow(width: int, height: int) -> Image.Image:
    """Soft drop shadow for a card (blurred once, rescaled per frame)."""
    pad = max(8, round(min(width, height) * _SHADOW_PAD))
    canvas = Image.new("RGBA", (width + 4 * pad, height + 4 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(canvas).rectangle((2 * pad, 2 * pad + pad // 2, 2 * pad + width, 2 * pad + height + pad // 2),
                                     fill=(0, 0, 0, 110))
    return canvas.filter(ImageFilter.GaussianBlur(pad))


def backdrop_frame(image: Image.Image, width: int, height: int) -> Image.Image:
    """A painted backdrop as the video's background. Scaled to the frame height; a portrait painting narrower than
    the frame keeps its left and right borders (the art) at the frame's edges and fills the middle (behind the
    cards) with the painting's own center color. Wider paintings are center-cropped."""
    k = height / image.height
    art = image.convert("RGB").resize((max(1, round(image.width * k)), height), Image.LANCZOS)
    if art.width >= width:
        x = (art.width - width) // 2
        return art.crop((x, 0, x + width, height))
    cx, cy = art.width // 2, height // 2
    centre = art.crop((cx - 20, cy - 20, cx + 20, cy + 20)).resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    frame = Image.new("RGB", (width, height), centre)
    half = art.width // 2
    frame.paste(art.crop((0, 0, half, height)), (0, 0))
    frame.paste(art.crop((art.width - half, 0, art.width, height)), (width - half, 0))
    return frame


class _FramePainter:
    def __init__(self, sources: Sequence[Image.Image], config: VideoConfig, background: str,
                 backdrop: Path | None = None):
        self.sources = sources
        self.config = config
        if backdrop is not None:
            with Image.open(backdrop) as im:
                self.background = backdrop_frame(im, config.width, config.height)
        else:
            self.background = Image.new("RGB", (config.width, config.height), f"#{background}")
        self.shadows: dict[tuple[int, int], Image.Image] = {}

    def draw(self, source_index: int, placement: Placement, card: bool) -> Image.Image:
        frame = self.background.copy()
        source = self.sources[source_index]
        scale = placement.width / source.width
        if card:
            base = self.shadows.setdefault(source.size, _shadow(*source.size))
            shadow = base.resize((round(base.width * scale), round(base.height * scale)))
            off_x, off_y = (shadow.width - placement.width) / 2, (shadow.height - placement.height) / 2
            frame.paste(shadow, (round(placement.x - off_x), round(placement.y - off_y)), shadow)
        # Crop the visible part of the source first, then scale it down once (sharp and fast)
        left = max(0.0, -placement.x) / scale
        top = max(0.0, -placement.y) / scale
        right = min(source.width, (self.config.width - placement.x) / scale)
        bottom = min(source.height, (self.config.height - placement.y) / scale)
        size = (max(1, round((right - left) * scale)), max(1, round((bottom - top) * scale)))
        region = source.resize(size, Image.LANCZOS, box=(left, top, right, bottom))
        frame.paste(region, (round(max(0.0, placement.x)), round(max(0.0, placement.y))))
        return frame

    def frame(self, layers: Sequence[tuple[int, Placement, float, bool]]) -> Image.Image:
        result = self.background
        for source_index, placement, alpha, card in layers:
            drawn = self.draw(source_index, placement, card)
            result = drawn if alpha >= 1 else Image.blend(result, drawn, alpha)
        return result


def load_sources(sources: Sequence[ShotSource], config: VideoConfig) -> list[Image.Image]:
    """Cards are pre-scaled to the frame height, keeping their shape (they never get bigger); renders stay full
    size."""
    images = []
    for source in sources:
        image = Image.open(source.path).convert("RGB")
        if source.motion == CARD:
            image = image.resize((round(config.height * image.width / image.height), config.height), Image.LANCZOS)
        images.append(image)
    return images


def build_video(sources: Sequence[ShotSource], out_path: Path, config: VideoConfig, *, background: str,
                ffmpeg: Path | None = None, backdrop: Path | None = None) -> Path:
    """Render the video; the first source opens it and the last one closes it."""
    ffmpeg = ffmpeg or find_ffmpeg()
    missing = [s.path for s in sources if not s.path.is_file()]
    if missing:
        raise VideoError(f"Video sources missing: {', '.join(p.name for p in missing)}")
    shots = plan_shots(sources, config)
    images = load_sources(sources, config)
    painter = _FramePainter(images, config, background, backdrop)
    total = shots[-1].end
    frame_count = round(total * config.fps)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f".tmp_{out_path.name}")
    command = [str(ffmpeg), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{config.width}x{config.height}", "-r", str(config.fps), "-i", "-",
               "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(tmp_path)]
    log.debug("Running ffmpeg: %s", command)
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for n in range(frame_count):
            t = n / config.fps
            layers = []
            for shot, alpha in visible_layers(shots, t, config):
                placement = place(shot, images[shot.index].size, sources[shot.index].focus, t, config)
                layers.append((shot.index, placement, alpha, shot.motion == CARD))
            process.stdin.write(painter.frame(layers).tobytes())
        process.stdin.close()
        stderr = process.stderr.read().decode(errors="replace")
        if process.wait() != 0:
            raise VideoError(f"ffmpeg failed: {stderr.strip()}")
        os.replace(tmp_path, out_path)
    except BrokenPipeError as exc:
        process.kill()
        raise VideoError(f"ffmpeg stopped unexpectedly: {process.stderr.read().decode(errors='replace')}") from exc
    finally:
        if process.poll() is None:
            process.kill()
        if tmp_path.exists():
            tmp_path.unlink()
    log.info("Listing video %s (%dx%d, %.1fs, %d shots)", out_path, config.width, config.height, total, len(shots))
    return out_path
