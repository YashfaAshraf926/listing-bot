"""Pre-writing warm-up strokes for the Cursive Writing Worksheets: lines, curves, loops, zigzags.

Each pattern is a Trace (the same type as the dotted cursive letters), built from math instead of a
font, so the worksheet draws it with the same light-gray dots on the same 4-line ruling.
Units are em of the row's font size: x from the pattern start, y down from the baseline
(top line = -1, midline = -0.5, descender line = +0.5).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from bot.generators.products.cursive_trace import Trace

SLANT = 0.18                     # cursive lean: x shift per em of height (about 10 degrees)
STEP = 0.01                      # sampling step along curves (em)
LOOP_BACK = 2.3                  # how far a loop swings back (x d sin t over c t): open, rounded loops

Path = tuple[tuple[float, float], ...]


def _lean(x: np.ndarray, y: np.ndarray) -> Path:
    return tuple((round(float(a - SLANT * b), 4), round(float(b), 4)) for a, b in zip(x, y))


def _curve(fn: Callable[[np.ndarray], tuple[np.ndarray, np.ndarray]], t_end: float, length_hint: float) -> Path:
    t = np.linspace(0, t_end, max(8, int(length_hint / STEP)))
    return _lean(*fn(t))


def _strokes(width: float, gap: float, top: float, bottom: float = 0.0) -> tuple[Path, ...]:
    """Separate straight down-strokes from `top` to `bottom`, `gap` apart."""
    xs = np.arange(SLANT, width - 0.05, gap)
    return tuple(_lean(np.array([x, x]), np.array([top, bottom])) for x in xs)


# --- the patterns (each returns paths for a run `width` em long) ---------------------------------

def tall_lines(width: float) -> tuple[Path, ...]:
    return _strokes(width, 0.42, -1.0)


def short_lines(width: float) -> tuple[Path, ...]:
    return _strokes(width, 0.32, -0.5)


def tall_and_short(width: float) -> tuple[Path, ...]:
    paths = []
    for i, x in enumerate(np.arange(SLANT, width - 0.05, 0.36)):
        paths.append(_lean(np.array([x, x]), np.array([-1.0 if i % 2 == 0 else -0.5, 0.0])))
    return tuple(paths)


def swing_ups(width: float) -> tuple[Path, ...]:
    """Entry strokes: a curve swinging up from the baseline to the midline."""
    paths = []
    for x0 in np.arange(0.05, width - 0.45, 0.55):
        t = np.linspace(0, 1, 30)
        paths.append(_lean(x0 + 0.4 * t, -0.5 * t ** 1.6))
    return tuple(paths)


def slides(width: float) -> tuple[Path, ...]:
    """Long slants from the top line down past the baseline to the descender line."""
    return _strokes(width, 0.5, -1.0, 0.5)


def small_waves(width: float) -> tuple[Path, ...]:
    period = 0.6
    return (_curve(lambda t: (t, -0.25 + 0.25 * np.cos(2 * np.pi * t / period)), width - 0.2, width * 2),)


def big_waves(width: float) -> tuple[Path, ...]:
    period = 1.0
    return (_curve(lambda t: (t, -0.5 + 0.5 * np.cos(2 * np.pi * t / period)), width - 0.2, width * 3),)


def c_curves(width: float) -> tuple[Path, ...]:
    """Separate 'c' shapes: round letters start like this (counterclockwise)."""
    paths = []
    for cx in np.arange(0.3, width - 0.25, 0.62):
        t = np.linspace(0.35 * np.pi, 1.75 * np.pi, 40)
        paths.append(_lean(cx + 0.22 * np.cos(t), -0.25 - 0.25 * np.sin(t)))
    return tuple(paths)


def hills(width: float) -> tuple[Path, ...]:
    """Humps over the midline (like m and n), joined along the baseline."""
    period = 0.5
    return (_curve(lambda t: (t, -0.5 * np.abs(np.sin(np.pi * t / period))), width - 0.2, width * 3),)


def cups(width: float) -> tuple[Path, ...]:
    """Cups under the midline (like u and w), joined at the midline."""
    period = 0.5
    return (_curve(lambda t: (t, -0.5 + 0.5 * np.abs(np.sin(np.pi * t / period))), width - 0.2, width * 3),)


def _loops(width: float, height: float, pitch: float, down: bool = False) -> tuple[Path, ...]:
    """A run of joined loops: x = c t + d sin t loops back where the stroke turns."""
    c, d = pitch / (2 * np.pi), pitch / (2 * np.pi) * LOOP_BACK
    sign = 1 if down else -1
    t_end = (width - 0.15 - d - SLANT * height) / c   # the last loop swings forward by d, and leans
    return (_curve(lambda t: (0.1 + c * t + d * np.sin(t), sign * height / 2 * (1 - np.cos(t))), t_end, width * 6),)


def small_loops(width: float) -> tuple[Path, ...]:
    return _loops(width, 0.5, 0.62)


def tall_loops(width: float) -> tuple[Path, ...]:
    return _loops(width, 1.0, 0.72)


def down_loops(width: float) -> tuple[Path, ...]:
    return _loops(width, 0.5, 0.66, down=True)


def _zigzag(width: float, top: float, pitch: float) -> tuple[Path, ...]:
    xs = np.arange(0.1, width - 0.1, pitch / 2)
    ys = np.where(np.arange(len(xs)) % 2 == 0, 0.0, top)
    # straight segments, sampled so the dots stay evenly spaced
    x = np.concatenate([np.linspace(a, b, 20, endpoint=False) for a, b in zip(xs[:-1], xs[1:])] + [xs[-1:]])
    y = np.concatenate([np.linspace(a, b, 20, endpoint=False) for a, b in zip(ys[:-1], ys[1:])] + [ys[-1:]])
    return (_lean(x, y),)


def small_zigzags(width: float) -> tuple[Path, ...]:
    return _zigzag(width, -0.5, 0.5)


def tall_zigzags(width: float) -> tuple[Path, ...]:
    return _zigzag(width, -1.0, 0.7)


@dataclass(frozen=True)
class Pattern:
    name: str
    make: Callable[[float], tuple[Path, ...]]

    def trace(self, width: float) -> Trace:
        paths = self.make(width)
        if not paths:
            raise ValueError(f"Warm-up '{self.name}' is empty at width {width}")
        right = max(x for path in paths for x, _ in path)
        return Trace(self.name, right, paths)


# Warm-up pages: (title, short instruction, patterns)
WARMUPS = (
    ("Lines and Slants", "Pull each line down from top to bottom. Keep them leaning the same way.",
     (Pattern("tall lines", tall_lines), Pattern("short lines", short_lines),
      Pattern("tall and short", tall_and_short), Pattern("swing-ups", swing_ups), Pattern("long slides", slides))),
    ("Curves and Waves", "Move smoothly without lifting your pencil.",
     (Pattern("small waves", small_waves), Pattern("big waves", big_waves), Pattern("c curves", c_curves),
      Pattern("hills", hills), Pattern("cups", cups))),
    ("Loops and Zigzags", "Loops make b, e, f, h, k and l. Zigzags help v, w and z.",
     (Pattern("small loops", small_loops), Pattern("tall loops", tall_loops), Pattern("down loops", down_loops),
      Pattern("small zigzags", small_zigzags), Pattern("tall zigzags", tall_zigzags))),
)
