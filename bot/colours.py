"""Colour maths for checking that chart palettes stay distinguishable.

Differences are Euclidean distances in OKLab, scaled by 100 (the same scale
as the data-viz palette validator). Colour-vision deficiency is simulated with
the Machado, Oliveira & Fernandes (2009) matrices at full severity.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

# Linear-RGB transforms for protanopia and deuteranopia (severity 1.0)
_CVD = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
}
VISION_MODES = ("normal", *_CVD)


def _to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _linear_rgb(hex_colour: str) -> tuple[float, float, float]:
    value = hex_colour.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"'{hex_colour}' is not a 6-digit hex colour")
    return tuple(_to_linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))  # type: ignore[return-value]


def _oklab(rgb: Sequence[float]) -> tuple[float, float, float]:
    r, g, b = rgb
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _simulate(rgb: Sequence[float], mode: str) -> tuple[float, float, float]:
    if mode == "normal":
        return tuple(rgb)  # type: ignore[return-value]
    matrix = _CVD[mode]
    return tuple(min(1.0, max(0.0, sum(row[i] * rgb[i] for i in range(3)))) for row in matrix)  # type: ignore[return-value]


def delta_e(colour_a: str, colour_b: str, mode: str = "normal") -> float:
    """OKLab distance x100 between two hex colours as seen in `mode`."""
    if mode not in VISION_MODES:
        raise ValueError(f"Unknown vision mode '{mode}'")
    a = _oklab(_simulate(_linear_rgb(colour_a), mode))
    b = _oklab(_simulate(_linear_rgb(colour_b), mode))
    return 100 * math.dist(a, b)


def adjacent_pairs(colours: Sequence[str], *, cyclic: bool = True) -> Iterable[tuple[str, str]]:
    """Neighbouring pairs (a doughnut's last slice touches its first)."""
    count = len(colours) if cyclic else len(colours) - 1
    return ((colours[i], colours[(i + 1) % len(colours)]) for i in range(count))


def worst_adjacent_separation(colours: Sequence[str], *, cyclic: bool = True) -> float:
    """Smallest neighbour difference across normal, protan and deutan vision."""
    return min(delta_e(a, b, mode) for a, b in adjacent_pairs(colours, cyclic=cyclic) for mode in VISION_MODES)


def relative_luminance(rgb: Sequence[int]) -> float:
    """WCAG relative luminance of an (r, g, b) colour with 0..255 channels."""
    r, g, b = (_to_linear(c / 255) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(rgb_a: Sequence[int], rgb_b: Sequence[int]) -> float:
    """WCAG contrast ratio (1..21); 4.5+ is comfortable for text."""
    la, lb = sorted((relative_luminance(rgb_a), relative_luminance(rgb_b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hex_to_rgb(hex_colour: str) -> tuple[int, int, int]:
    value = hex_colour.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"'{hex_colour}' is not a 6-digit hex colour")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
