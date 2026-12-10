"""Code-drawn line art for the Thank You Suite (no illustrations needed from the owner).

* swag: a soft botanical branch (style 3): two leafy stems meeting in the middle, blush buds.
* sprig: a small single stem (style 3, small spaces).
* laurel: an open laurel wreath around a monogram (style 2).
* diamond: a gold rule with a small diamond in the middle (style 2).
All art is SVG in a fixed viewBox; the same SVG is printed in the PDFs and turned into PNGs for
Google Slides and Word. Strokes are thick enough to print (>= 0.5 pt at the sizes used).
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ArtSpec:
    name: str
    view_w: float
    view_h: float


ART = {
    "swag": ArtSpec("swag", 400, 110),
    "sprig": ArtSpec("sprig", 220, 70),
    "laurel": ArtSpec("laurel", 240, 200),
    "diamond": ArtSpec("diamond", 300, 24),
}


def _qpoint(p0, p1, p2, t):
    x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
    y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
    dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
    dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
    return x, y, math.degrees(math.atan2(dy, dx))


def _leaf(x: float, y: float, angle: float, length: float, width: float, stroke: str, fill: str, sw: float) -> str:
    """A pointed leaf with a center vein, from (x, y) pointing at `angle` degrees."""
    half = width / 2
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
            f'<path d="M0 0 Q {length * 0.45:.1f} {-half:.1f} {length:.1f} 0 Q {length * 0.45:.1f} {half:.1f} 0 0 Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M{length * 0.08:.1f} 0 L{length * 0.8:.1f} 0" stroke="{stroke}" stroke-width="{sw * 0.6:.2f}" '
            f'stroke-linecap="round"/></g>')


def _branch(p0, p1, p2, leaves: int, length: float, width: float, stroke: str, fill: str, sw: float,
            buds: str | None = None, flip: bool = False) -> str:
    parts = [f'<path d="M{p0[0]} {p0[1]} Q {p1[0]} {p1[1]} {p2[0]} {p2[1]}" fill="none" stroke="{stroke}" '
             f'stroke-width="{sw * 1.1:.2f}" stroke-linecap="round"/>']
    for i in range(leaves):
        t = 0.12 + 0.84 * i / max(1, leaves - 1)
        x, y, a = _qpoint(p0, p1, p2, t)
        side = -1 if i % 2 == 0 else 1
        if flip:
            side = -side
        scale = 0.65 + 0.35 * math.sin(math.pi * min(1.0, t + 0.1))
        parts.append(_leaf(x, y, a + side * 48, length * scale, width * scale, stroke, fill, sw))
    x, y, a = _qpoint(p0, p1, p2, 1.0)
    parts.append(_leaf(x, y, a, length * 0.8, width * 0.8, stroke, fill, sw))
    if buds:
        for t, off in ((0.35, -1), (0.62, 1), (0.85, -1)):
            x, y, a = _qpoint(p0, p1, p2, t)
            r = math.radians(a + off * 90)
            bx, by = x + math.cos(r) * width * 1.15, y + math.sin(r) * width * 1.15
            parts.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{width * 0.32:.1f}" fill="{buds}" '
                         f'stroke="{stroke}" stroke-width="{sw * 0.6:.2f}"/>')
    return "".join(parts)


def svg(name: str, color: str, color2: str | None = None) -> str:
    """The SVG for art `name` in `color` (hex without #); color2 = bud / accent color."""
    spec = ART[name]
    c = f"#{color}"
    c2 = f"#{color2 or color}"
    tint = f"#{color}22"
    if name == "swag":
        body = (_branch((200, 70), (130, 88), (24, 50), 9, 30, 13, c, tint, 1.6, buds=c2)
                + _branch((200, 70), (270, 88), (376, 50), 9, 30, 13, c, tint, 1.6, buds=c2, flip=True)
                + f'<circle cx="200" cy="70" r="6" fill="{c2}" stroke="{c}" stroke-width="1.1"/>')
    elif name == "sprig":
        body = (_branch((110, 52), (70, 60), (14, 36), 5, 22, 10, c, tint, 1.4, buds=c2)
                + _branch((110, 52), (150, 60), (206, 36), 5, 22, 10, c, tint, 1.4, buds=c2, flip=True)
                + f'<circle cx="110" cy="52" r="4.5" fill="{c2}" stroke="{c}" stroke-width="1"/>')
    elif name == "laurel":
        left = _branch((112, 188), (16, 150), (52, 30), 11, 26, 11, c, "none", 1.5, flip=True)
        right = _branch((128, 188), (224, 150), (188, 30), 11, 26, 11, c, "none", 1.5)
        body = left + right + f'<path d="M104 186 Q120 194 136 186" fill="none" stroke="{c}" stroke-width="1.6"/>'
    elif name == "diamond":
        body = (f'<path d="M0 12 H130 M170 12 H300" stroke="{c}" stroke-width="1.4"/>'
                f'<path d="M150 2 L160 12 L150 22 L140 12 Z" fill="none" stroke="{c}" stroke-width="1.4"/>'
                f'<circle cx="150" cy="12" r="2.4" fill="{c}"/>')
    else:
        raise KeyError(name)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {spec.view_w} {spec.view_h}" '
            f'preserveAspectRatio="xMidYMid meet">{body}</svg>')


def aspect(name: str) -> float:
    spec = ART[name]
    return spec.view_w / spec.view_h
