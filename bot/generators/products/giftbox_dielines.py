"""Gift box dielines: true-size geometry (inches) for every box style, drawn as SVG.

Each style is one closed cut outline (traced clockwise, curves as fine polylines), its fold (score) lines,
glue areas, the front face (where the gift label goes) and optional inner cuts (the gable handle holes). The
same geometry makes:
* the print pages (pattern clipped to the outline, gift label on the front face, cut = solid, fold = dashed);
* the SVG cut files for Cricut / Silhouette (cut and score layers, real size);
* the face crops used by the listing photos.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from bot.generators.products import giftbox_content as gc

Point = tuple[float, float]

GLUE = 0.5                 # glue flap width
TUCK = 0.45                # tuck flap depth
CLEAR = 0.12               # dust flap side taper


@dataclass(frozen=True)
class Net:
    """One flat piece."""
    outline: tuple[Point, ...]
    scores: tuple[tuple[Point, Point], ...]
    glue: tuple[tuple[Point, ...], ...] = ()
    face: tuple[float, float, float, float] | None = None      # x, y, w, h of the front face (label)
    holes: tuple[tuple[Point, ...], ...] = ()
    name: str = ""


@dataclass(frozen=True)
class Dieline:
    style: str
    nets: tuple[Net, ...]
    width: float
    height: float
    rotate: bool = False   # turned 90 degrees on the page to fit
    layout: tuple[Point, ...] = field(default_factory=tuple)   # offset of each net


def _arc(p0: Point, p1: Point, sag: float, n: int = 28) -> list[Point]:
    """Points of a circular arc from p0 to p1 (p0 itself left out). It bulges `sag` inches to the left of
    the direction of travel as drawn on the page (y down): a left-to-right chord with sag > 0 bulges up."""
    (x0, y0), (x1, y1) = p0, p1
    chord = math.hypot(x1 - x0, y1 - y0)
    nx, ny = (y1 - y0) / chord, -(x1 - x0) / chord           # unit normal, "up" for a left-to-right chord
    h = abs(sag)
    r = (chord ** 2 / 4 + h ** 2) / (2 * h)
    side = 1 if sag > 0 else -1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    cx, cy = mx - side * nx * (r - h), my - side * ny * (r - h)  # centre on the far side of the chord
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    delta = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi      # the short way round (sag < chord / 2)
    return [(cx + r * math.cos(a0 + delta * i / n), cy + r * math.sin(a0 + delta * i / n)) for i in range(1, n + 1)]


def _tuck(x0: float, x1: float, y: float, depth: float, up: bool) -> list[Point]:
    """A tuck flap's edge from near (x0, y) to near (x1, y), `depth` away (up = toward smaller y), with
    rounded corners and a slight taper so it slides in easily."""
    s = -1 if up else 1
    d = 1 if x1 > x0 else -1
    r = min(0.28, depth * 0.7)
    yt = y + s * depth
    out = []
    for i in range(9):                                   # first corner: from the side into the far edge
        a = math.pi / 2 * i / 8
        out.append((x0 + d * (0.05 + r - r * math.cos(a)), yt - s * r + s * r * math.sin(a)))
    for i in range(9):                                   # second corner: from the far edge back to the side
        a = math.pi / 2 * (1 - i / 8)
        out.append((x1 - d * (0.05 + r - r * math.cos(a)), yt - s * r + s * r * math.sin(a)))
    return out


def _stadium(cx: float, cy: float, w: float, h: float, n: int = 12) -> tuple[Point, ...]:
    """A rounded slot (handle hole) w wide and h tall, centered on (cx, cy)."""
    r = h / 2
    right = [(cx + w / 2 - r + r * math.cos(a), cy + r * math.sin(a))
             for a in (-math.pi / 2 + math.pi * i / n for i in range(n + 1))]
    left = [(cx - w / 2 + r + r * math.cos(a), cy + r * math.sin(a))
            for a in (math.pi / 2 + math.pi * i / n for i in range(n + 1))]
    return tuple(right + left)


def tuck_box(w: float, d: float, h: float, tuck: float = TUCK) -> Net:
    """Reverse tuck end box: top lid on the back panel, bottom lid on the front panel."""
    a, b = 0.0, GLUE
    c, e1 = b + w, b + w + d
    e2, f = e1 + w, e1 + w + d
    y0 = d + tuck
    y1 = y0 + h
    fh = min(w * 0.45, d * 0.8)
    pts: list[Point] = [(a, y0 + 0.2), (b, y0), (c, y0),
                        (c + CLEAR, y0 - fh), (e1 - CLEAR, y0 - fh), (e1, y0),
                        (e1, y0 - d), *_tuck(e1, e2, y0 - d, tuck, up=True), (e2, y0 - d), (e2, y0),
                        (e2 + CLEAR, y0 - fh), (f - CLEAR, y0 - fh), (f, y0),
                        (f, y1), (f - CLEAR, y1 + fh), (e2 + CLEAR, y1 + fh), (e2, y1),
                        (e1, y1), (e1 - CLEAR, y1 + fh), (c + CLEAR, y1 + fh), (c, y1),
                        (c, y1 + d), *_tuck(c, b, y1 + d, tuck, up=False), (b, y1 + d), (b, y1), (a, y1 - 0.2)]
    scores = ((b, y0), (b, y1)), ((c, y0), (c, y1)), ((e1, y0), (e1, y1)), ((e2, y0), (e2, y1)), \
        ((c, y0), (f, y0)), ((e1, y0 - d), (e2, y0 - d)), ((b, y1), (e1, y1)), ((e2, y1), (f, y1)), \
        ((b, y1 + d), (c, y1 + d))
    glue = ((a, y0 + 0.2), (b, y0), (b, y1), (a, y1 - 0.2)),
    return Net(tuple(pts), scores, glue, face=(e1, y0, w, h))     # label on the full panel opposite the glue flap


def pillow_box(w: float = 3.25, length: float = 5.0, sag: float = 0.85) -> Net:
    a, b = 0.0, GLUE
    c, e = b + w, b + 2 * w
    y0, y1 = sag, sag + length
    pts: list[Point] = [(a, y0 + 0.3), (b, y0)]
    pts += _arc((b, y0), (c, y0), sag)               # top edges bulge up (left of a left-to-right chord)
    pts += _arc((c, y0), (e, y0), sag)
    pts.append((e, y1))
    pts += _arc((e, y1), (c, y1), sag)               # bottom edges bulge down
    pts += _arc((c, y1), (b, y1), sag)
    pts.append((a, y1 - 0.3))
    scores = [((b, y0), (b, y1)), ((c, y0), (c, y1))]
    for x0, x1 in ((b, c), (c, e)):                  # the folding curves: arcs bowing into the panel
        top = [(x0, y0), *_arc((x0, y0), (x1, y0), -sag)]
        bot = [(x1, y1), *_arc((x1, y1), (x0, y1), -sag)]
        scores += list(zip(top, top[1:])) + list(zip(bot, bot[1:]))
    glue = ((a, y0 + 0.3), (b, y0), (b, y1), (a, y1 - 0.3)),
    return Net(tuple(pts), tuple(scores), glue, face=(c, y0, w, length))   # label on the panel away from the glue flap


def gable_box(w: float = 2.0, d: float = 1.5, h: float = 3.0, gable: float = 1.2, handle: float = 1.0,
              tuck: float = TUCK) -> Net:
    a, b = 0.0, GLUE
    c, e1 = b + w, b + w + d
    e2, f = e1 + w, e1 + w + d
    yg = handle
    y0 = handle + gable
    y1 = y0 + h
    fh = min(w * 0.45, d * 0.8)
    r = 0.25
    def top(x0, x1):                                   # rounded handle top
        return [(x0, r), *[(x0 + r - r * math.cos(t), r - r * math.sin(t)) for t in (math.pi / 8 * i for i in range(1, 4))],
                (x0 + r, 0), (x1 - r, 0),
                *[(x1 - r + r * math.sin(t), r - r * math.cos(t)) for t in (math.pi / 8 * i for i in range(1, 4))], (x1, r)]
    pts: list[Point] = [(a, y0 + 0.2), (b, y0), *top(b, c), (c, yg), (e1, yg), *top(e1, e2), (e2, yg), (f, yg),
                        (f, y1), (f - CLEAR, y1 + fh), (e2 + CLEAR, y1 + fh), (e2, y1),
                        (e1, y1), (e1 - CLEAR, y1 + fh), (c + CLEAR, y1 + fh), (c, y1),
                        (c, y1 + d), *_tuck(c, b, y1 + d, tuck, up=False), (b, y1 + d), (b, y1), (a, y1 - 0.2)]
    mid1, mid2 = (c + e1) / 2, (e2 + f) / 2
    scores = (((b, y0), (b, y1)), ((c, yg), (c, y1)), ((e1, yg), (e1, y1)), ((e2, yg), (e2, y1)),
              ((b, y0), (f, y0)), ((b, yg), (c, yg)), ((e1, yg), (e2, yg)),
              ((c, y0), (mid1, yg)), ((e1, y0), (mid1, yg)), ((e2, y0), (mid2, yg)), ((f, y0), (mid2, yg)),
              ((b, y1), (e1, y1)), ((e2, y1), (f, y1)), ((b, y1 + d), (c, y1 + d)))
    holes = tuple(_stadium(x0 + w / 2, handle * 0.48, w * 0.55, 0.34) for x0 in (b, e1))   # matching handle holes
    glue = ((a, y0 + 0.2), (b, y0), (b, y1), (a, y1 - 0.2)),
    return Net(tuple(pts), scores, glue, face=(e1, y0, w, h), holes=holes)   # the middle W panel


def tray(w: float, d: float, h: float, name: str, tab: float = 0.45) -> Net:
    """An open tray (box base or lid): a cross of walls around the bottom, glue tabs on the top and bottom walls."""
    x0, x1 = h, h + w
    y0, y1 = h, h + d
    W, H = 2 * h + w, 2 * h + d
    t = min(tab, h * 0.6)
    pts: list[Point] = [(x0, 0), (x1, 0), (x1 + t, 0.12), (x1 + t, h - 0.06), (x1, y0),
                        (W, y0), (W, y1),
                        (x1, y1), (x1 + t, y1 + 0.06), (x1 + t, H - 0.12), (x1, H),
                        (x0, H), (x0 - t, H - 0.12), (x0 - t, y1 + 0.06), (x0, y1),
                        (0, y1), (0, y0),
                        (x0, y0), (x0 - t, h - 0.06), (x0 - t, 0.12)]
    scores = (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)),
              ((x1, 0), (x1, y0)), ((x1, y1), (x1, H)), ((x0, y1), (x0, H)), ((x0, 0), (x0, y0)))
    glue = (((x1, 0), (x1 + t, 0.12), (x1 + t, h - 0.06), (x1, y0)),
            ((x1, y1), (x1 + t, y1 + 0.06), (x1 + t, H - 0.12), (x1, H)),
            ((x0, H), (x0 - t, H - 0.12), (x0 - t, y1 + 0.06), (x0, y1)),
            ((x0, y0), (x0 - t, h - 0.06), (x0 - t, 0.12), (x0, 0)))
    return Net(tuple(pts), scores, glue, face=(x0, y0, w, d), name=name)


def _size(net: Net) -> tuple[float, float]:
    xs = [p[0] for p in net.outline]
    ys = [p[1] for p in net.outline]
    return max(xs) - min(xs), max(ys) - min(ys)


LID_GAP = 0.3


def dieline(style: str) -> Dieline:
    if style == "cube":
        net = tuck_box(2.25, 2.25, 2.25)
        w, h = _size(net)
        return Dieline(style, (net,), w, h, rotate=True, layout=((0, 0),))
    if style in ("mini", "tall"):
        net = tuck_box(1.5, 1.5, 1.5, tuck=0.4) if style == "mini" else tuck_box(1.75, 1.75, 3.5)
        w, h = _size(net)
        return Dieline(style, (net,), w, h, layout=((0, 0),))
    if style == "pillow":
        net = pillow_box()
        w, h = _size(net)
        return Dieline(style, (net,), w, h, layout=((0, 0),))
    if style == "gable":
        net = gable_box()
        w, h = _size(net)
        return Dieline(style, (net,), w, h, layout=((0, 0),))
    if style == "lid":
        base = tray(2.25, 2.25, 1.5, "Base")
        lid = tray(2.37, 2.37, 0.75, "Lid")
        (bw, bh), (lw, lh) = _size(base), _size(lid)
        return Dieline(style, (lid, base), max(bw, lw), bh + lh + LID_GAP,
                       layout=(((max(bw, lw) - lw) / 2, 0), ((max(bw, lw) - bw) / 2, lh + LID_GAP)))
    raise KeyError(style)


def fits(d: Dieline, paper: gc.Paper) -> bool:
    w, h = (d.height, d.width) if d.rotate else (d.width, d.height)
    aw, ah = paper.area
    return w <= aw + 1e-6 and h <= ah + 1e-6


# --- patterns (SVG <pattern> in inch units) -----------------------------------------------------------------
def _flake(cx: float, cy: float, r: float, color: str) -> str:
    arms = []
    for i in range(6):
        a = math.pi / 3 * i
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        arms.append(f'<line x1="{cx:.3f}" y1="{cy:.3f}" x2="{x:.3f}" y2="{y:.3f}"/>')
        for s in (-1, 1):
            bx, by = cx + 0.55 * r * math.cos(a), cy + 0.55 * r * math.sin(a)
            arms.append(f'<line x1="{bx:.3f}" y1="{by:.3f}" x2="{bx + 0.3 * r * math.cos(a + s * 0.8):.3f}" '
                        f'y2="{by + 0.3 * r * math.sin(a + s * 0.8):.3f}"/>')
    return f'<g stroke="#{color}" stroke-width="{r * 0.12:.3f}" stroke-linecap="round">{"".join(arms)}</g>'


def _star(cx: float, cy: float, r: float, color: str) -> str:
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = -math.pi / 2 + math.pi / 5 * i
        pts.append(f"{cx + rr * math.cos(a):.3f},{cy + rr * math.sin(a):.3f}")
    return f'<polygon points="{" ".join(pts)}" fill="#{color}"/>'


def _sprig(cx: float, cy: float, angle: float, p: gc.Pattern) -> str:
    out = [f'<g transform="translate({cx} {cy}) rotate({angle})" stroke="#{p.ink}" stroke-linecap="round">',
           '<line x1="0" y1="-0.2" x2="0" y2="0.2" stroke-width="0.018"/>']
    for i in range(7):
        y = -0.18 + i * 0.055
        out.append(f'<line x1="0" y1="{y:.3f}" x2="-0.085" y2="{y - 0.05:.3f}" stroke-width="0.014"/>')
        out.append(f'<line x1="0" y1="{y:.3f}" x2="0.085" y2="{y - 0.05:.3f}" stroke-width="0.014"/>')
    out.append(f'<circle cx="0.03" cy="0.2" r="0.03" fill="#{p.accent}" stroke="none"/>'
               f'<circle cx="-0.025" cy="0.225" r="0.026" fill="#{p.accent}" stroke="none"/></g>')
    return "".join(out)


def pattern_def(p: gc.Pattern, pid: str) -> str:
    """An SVG <pattern> (user space, inches) for pattern `p`."""
    def wrap(size_w: float, size_h: float, body: str, transform: str = "") -> str:
        t = f' patternTransform="{transform}"' if transform else ""
        return (f'<pattern id="{pid}" patternUnits="userSpaceOnUse" width="{size_w}" height="{size_h}"{t}>'
                f'<rect width="{size_w}" height="{size_h}" fill="#{p.base}"/>{body}</pattern>')
    k = p.key
    if k == "tartan":
        body = (f'<rect x="0" y="0.3" width="1.2" height="0.36" fill="#{p.ink}" opacity=".78"/>'
                f'<rect x="0.3" y="0" width="0.36" height="1.2" fill="#{p.ink}" opacity=".62"/>'
                f'<rect x="0" y="0.47" width="1.2" height="0.02" fill="#{p.accent}"/>'
                f'<rect x="0.47" y="0" width="0.02" height="1.2" fill="#{p.accent}"/>'
                f'<rect x="0" y="0.95" width="1.2" height="0.05" fill="#1C1A1A" opacity=".55"/>'
                f'<rect x="0.95" y="0" width="0.05" height="1.2" fill="#1C1A1A" opacity=".45"/>')
        return wrap(1.2, 1.2, body)
    if k == "snow":
        return wrap(0.9, 0.9, _flake(0.22, 0.22, 0.13, p.ink) + _flake(0.67, 0.67, 0.1, p.accent)
                    + f'<circle cx="0.67" cy="0.2" r="0.02" fill="#{p.ink}"/><circle cx="0.2" cy="0.68" r="0.015" fill="#{p.accent}"/>')
    if k == "pine":
        return wrap(1.0, 1.0, _sprig(0.27, 0.28, -30, p) + _sprig(0.76, 0.76, 35, p))
    if k == "stars":
        return wrap(0.6, 0.6, _star(0.15, 0.15, 0.075, p.ink) + _star(0.45, 0.45, 0.05, p.accent)
                    + f'<circle cx="0.45" cy="0.13" r="0.012" fill="#{p.ink}"/><circle cx="0.14" cy="0.46" r="0.012" fill="#{p.ink}"/>')
    if k == "peppermint":
        return wrap(0.5, 0.5, f'<rect x="0" y="0" width="0.18" height="0.5" fill="#{p.ink}"/>'
                              f'<rect x="0.24" y="0" width="0.04" height="0.5" fill="#{p.accent}"/>', "rotate(45)")
    if k == "buffalo":
        return wrap(0.8, 0.8, f'<rect x="0" y="0" width="0.4" height="0.8" fill="#{p.ink}" opacity=".55"/>'
                              f'<rect x="0" y="0" width="0.8" height="0.4" fill="#{p.ink}" opacity=".55"/>')
    if k == "gingham":
        return wrap(0.4, 0.4, f'<rect x="0" y="0" width="0.2" height="0.4" fill="#{p.ink}" opacity=".5"/>'
                              f'<rect x="0" y="0" width="0.4" height="0.2" fill="#{p.ink}" opacity=".5"/>')
    if k == "dots":
        return wrap(0.4, 0.4, f'<circle cx="0.1" cy="0.1" r="0.055" fill="#{p.ink}"/>'
                              f'<circle cx="0.3" cy="0.3" r="0.055" fill="#{p.ink}"/>')
    if k == "stripe":
        return wrap(0.5, 0.5, f'<rect x="0" y="0" width="0.17" height="0.5" fill="#{p.ink}"/>'
                              f'<rect x="0.27" y="0" width="0.03" height="0.5" fill="#{p.accent}"/>')
    if k == "herringbone":
        body = "".join(f'<path d="M0 {y} l0.15 -0.15 l0.15 0.15" fill="none" stroke="#{p.ink}" stroke-width="0.035"/>'
                       for y in (0.15, 0.3, 0.45, 0.6))
        body += "".join(f'<path d="M0.3 {y} l0.15 0.15 l0.15 -0.15" fill="none" stroke="#{p.accent}" stroke-width="0.035"/>'
                        for y in (0.0, 0.15, 0.3, 0.45))
        return wrap(0.6, 0.6, body)
    if k == "kraft":
        rnd = random.Random(7)
        body = "".join(f'<circle cx="{rnd.random():.3f}" cy="{rnd.random():.3f}" r="{0.006 + rnd.random() * 0.012:.3f}" '
                       f'fill="#{p.ink if i % 3 else p.accent}" opacity=".7"/>' for i in range(70))
        return wrap(1.0, 1.0, body)
    if k == "scallop":
        body = (f'<path d="M0 0.3 a0.15 0.15 0 0 1 0.3 0 a0.15 0.15 0 0 1 0.3 0" fill="none" stroke="#{p.ink}" stroke-width="0.03"/>'
                f'<path d="M-0.15 0.6 a0.15 0.15 0 0 1 0.3 0 a0.15 0.15 0 0 1 0.3 0 a0.15 0.15 0 0 1 0.3 0" fill="none" stroke="#{p.ink}" stroke-width="0.03"/>'
                f'<circle cx="0.15" cy="0.22" r="0.025" fill="#{p.accent}"/><circle cx="0.45" cy="0.52" r="0.025" fill="#{p.accent}"/>')
        return wrap(0.6, 0.6, body)
    return wrap(1, 1, "")                                  # plain


# --- SVG drawing ---------------------------------------------------------------------------------------------
CUT_PT = 0.9               # cut line width, points
SCRIPT_EM = 0.42           # average advance of Pinyon Script, in ems
HAND_EM = 0.66             # average advance of the handwriting font, in ems (a generous estimate)
FOLD_PT = 0.7


def _path(points) -> str:
    return "M" + " L".join(f"{x:.4f} {y:.4f}" for x, y in points) + " Z"


def _label(face, p: gc.Pattern, sample_to: str, sample_from: str, sample: bool, uid: str) -> str:
    """The gift label on the front face (cream card, script 'For You', a From line)."""
    x, y, w, h = face
    lw = min(w * 0.8, 2.3)
    lh = min(h * 0.62, lw * 0.62)
    lx, ly = x + (w - lw) / 2, y + (h - lh) / 2
    fs = lh * 0.36
    small = lh * 0.12
    script = f"For {sample_to}" if sample else "For You"
    sfs = min(fs, lw * 0.86 / (SCRIPT_EM * len(script)))
    line_y = ly + lh * 0.8
    out = [f'<g class="label">',
           f'<rect x="{lx:.4f}" y="{ly:.4f}" width="{lw:.4f}" height="{lh:.4f}" rx="{lh * 0.12:.4f}" fill="#FFFDF8"/>',
           f'<rect x="{lx + lh * 0.05:.4f}" y="{ly + lh * 0.05:.4f}" width="{lw - lh * 0.1:.4f}" height="{lh * 0.9:.4f}" '
           f'rx="{lh * 0.09:.4f}" fill="none" stroke="#{p.label_ink}" stroke-width="0.012"/>',
           f'<text x="{lx + lw / 2:.4f}" y="{ly + lh * 0.52:.4f}" font-family="Script" font-size="{sfs:.4f}" '
           f'text-anchor="middle" fill="#{p.label_ink}">{script}</text>',
           f'<text x="{lx + lw * 0.12:.4f}" y="{line_y:.4f}" font-family="Sans" font-weight="600" font-size="{small:.4f}" '
           f'letter-spacing="{small * 0.12:.4f}" fill="#{p.label_ink}">FROM</text>',
           f'<line x1="{lx + lw * 0.12 + small * 3.4:.4f}" y1="{line_y + small * 0.15:.4f}" x2="{lx + lw * 0.88:.4f}" '
           f'y2="{line_y + small * 0.15:.4f}" stroke="#{p.label_ink}" stroke-width="0.008"/>']
    if sample:
        start = lx + lw * 0.12 + small * 3.8
        room = lx + lw * 0.86 - start
        size = min(small * 1.35, room / (HAND_EM * max(1, len(sample_from))))   # long names shrink to fit
        out.append(f'<text x="{start:.4f}" y="{line_y - small * 0.05:.4f}" font-family="Hand" '
                   f'font-size="{size:.4f}" fill="#{gc.HAND}">{sample_from}</text>')
    out.append(f'<text class="zm" x="{x + w - 0.04:.4f}" y="{y + h - 0.04:.4f}" font-size="0.012" fill="#FFFFFF" '
               f'opacity=".01" text-anchor="end">ZVFACE {uid}</text>')
    out.append('</g>')
    return "".join(out)


def svg(d: Dieline, p: gc.Pattern, *, sample: bool = False, uid: str = "x", names: tuple[str, str] = ("", ""),
        scale_in: float | None = None, show_glue_text: bool = True) -> str:
    """The printable dieline: pattern inside the cut outline, folds dashed, glue areas, gift label.
    Width/height are real inches (or `scale_in` wide for previews)."""
    pid, cid = f"pat-{uid}", f"clip-{uid}"
    pw, ph = (d.height, d.width) if d.rotate else (d.width, d.height)
    pad = 0.04
    vb_w, vb_h = pw + 2 * pad, ph + 2 * pad
    width = f"{scale_in:.4f}in" if scale_in else f"{vb_w:.4f}in"
    height = f"{scale_in * vb_h / vb_w:.4f}in" if scale_in else f"{vb_h:.4f}in"
    transform = f"translate({pad + d.height} {pad}) rotate(90)" if d.rotate else f"translate({pad} {pad})"
    plain = p.group == "plain"
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb_w:.4f} {vb_h:.4f}" width="{width}" height="{height}">',
            f'<defs>{pattern_def(p, pid)}</defs>', f'<g transform="{transform}">']
    for i, (net, (ox, oy)) in enumerate(zip(d.nets, d.layout)):
        outline = [(x + ox, y + oy) for x, y in net.outline]
        holes = [[(x + ox, y + oy) for x, y in hole] for hole in net.holes]
        shape = _path(outline) + "".join(" " + _path(h) for h in holes)
        body.append(f'<path d="{shape}" fill="{"#FFFFFF" if plain else f"url(#{pid})"}" fill-rule="evenodd"/>')
        for g in net.glue:
            body.append(f'<path d="{_path([(x + ox, y + oy) for x, y in g])}" fill="#FFFFFF" opacity=".82"/>')
            if show_glue_text:
                gx = sum(x for x, _ in g) / len(g) + ox
                gy = sum(y for _, y in g) / len(g) + oy
                gw = max(x for x, _ in g) - min(x for x, _ in g)
                gh = max(y for _, y in g) - min(y for _, y in g)
                rot = 90 if gh > gw else 0
                body.append(f'<text x="{gx:.4f}" y="{gy:.4f}" font-family="Sans" font-weight="600" font-size="0.1" '
                            f'letter-spacing="0.02" text-anchor="middle" dominant-baseline="middle" fill="#8A8A8A" '
                            f'transform="rotate({rot} {gx:.4f} {gy:.4f})">GLUE</text>')
        if net.face and i == 0:                       # one label per box (a lid box: on the lid)
            fx, fy, fw, fh = net.face
            body.append(_label((fx + ox, fy + oy, fw, fh), p, names[0], names[1], sample, f"{uid}-{i}"))
        fold = "#FFFFFF" if p.base in ("1E3050", "1F4030", "8E2B2B", "A7322E") else "#6F6F6F"
        for (x0, y0), (x1, y1) in net.scores:
            body.append(f'<line x1="{x0 + ox:.4f}" y1="{y0 + oy:.4f}" x2="{x1 + ox:.4f}" y2="{y1 + oy:.4f}" '
                        f'stroke="{fold}" stroke-opacity=".85" stroke-width="{FOLD_PT / 72:.4f}" stroke-dasharray="0.06 0.045"/>')
        body.append(f'<path d="{shape}" fill="none" stroke="#2B2B2B" stroke-width="{CUT_PT / 72:.4f}" stroke-linejoin="round"/>')
    body.append("</g></svg>")
    return "".join(body)


def cut_file(d: Dieline) -> str:
    """The SVG cut file (Cricut / Silhouette): real size, a 'cut' layer and a 'score' layer, no art."""
    pw, ph = (d.height, d.width) if d.rotate else (d.width, d.height)
    transform = f"translate({d.height} 0) rotate(90)" if d.rotate else ""
    cut, score = [], []
    for net, (ox, oy) in zip(d.nets, d.layout):
        cut.append(f'<path d="{_path([(x + ox, y + oy) for x, y in net.outline])}"/>')
        cut += [f'<path d="{_path([(x + ox, y + oy) for x, y in h])}"/>' for h in net.holes]
        score += [f'<line x1="{x0 + ox:.4f}" y1="{y0 + oy:.4f}" x2="{x1 + ox:.4f}" y2="{y1 + oy:.4f}"/>'
                  for (x0, y0), (x1, y1) in net.scores]
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw:.4f}in" height="{ph:.4f}in" viewBox="0 0 {pw:.4f} {ph:.4f}">\n'
            f'<g transform="{transform}">\n'
            f'<g id="cut" fill="none" stroke="#000000" stroke-width="0.01">{"".join(cut)}</g>\n'
            f'<g id="score" fill="none" stroke="#D02020" stroke-width="0.01" stroke-dasharray="0.08 0.05">{"".join(score)}</g>\n'
            f'</g>\n</svg>\n')


def face_box(d: Dieline, offset: tuple[float, float]) -> tuple[float, float, float, float]:
    """The front face of the first net on the page: (x0, y0, x1, y1) in page inches (rotated if the dieline is)."""
    net, (ox, oy) = d.nets[0], d.layout[0]
    fx, fy, fw, fh = net.face
    x, y = fx + ox, fy + oy
    pad = 0.04
    inset = 0.03                       # keep the cut and fold lines out of the crop
    x, y, fw, fh = x + inset, y + inset, fw - 2 * inset, fh - 2 * inset
    if d.rotate:                       # (x, y) -> (height - y, x)
        return (offset[0] + pad + d.height - (y + fh), offset[1] + pad + x,
                offset[0] + pad + d.height - y, offset[1] + pad + x + fw)
    return (offset[0] + pad + x, offset[1] + pad + y, offset[0] + pad + x + fw, offset[1] + pad + y + fh)


TAG_W, TAG_H = 2.3, 1.3


def tag_svg(p: gc.Pattern, uid: str, *, sample: bool = False, to: str = "", from_: str = "",
            w: float = TAG_W, h: float = TAG_H) -> str:
    """A matching gift tag: notched left end with a punch circle, the pattern band, To / From lines."""
    pid = f"tpat-{uid}"
    n = 0.3
    outline = _path([(n, 0), (w, 0), (w, h), (n, h), (0, h - n), (0, n)])
    band = 0.72
    lx = band + 0.14
    ink = p.label_ink
    fill = "#FFFFFF" if p.group == "plain" else f"url(#{pid})"
    heading = "Merry &amp; Bright" if p.group == "christmas" else "Just for You"
    rows = []
    for i, (word, name) in enumerate((("TO", to), ("FROM", from_))):
        y = h * (0.47 + 0.33 * i)
        rows.append(f'<text x="{lx:.3f}" y="{y:.3f}" font-family="Sans" font-weight="600" font-size="0.1" '
                    f'letter-spacing="0.015" fill="#{ink}">{word}</text>'
                    f'<line x1="{lx + 0.42:.3f}" y1="{y + 0.02:.3f}" x2="{w - 0.15:.3f}" y2="{y + 0.02:.3f}" '
                    f'stroke="#{ink}" stroke-width="0.008"/>')
        if sample and name:
            rows.append(f'<text x="{lx + 0.47:.3f}" y="{y - 0.01:.3f}" font-family="Hand" font-size="0.15" '
                        f'fill="#{gc.HAND}">{name}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.02 -0.02 {w + 0.04} {h + 0.04}" '
            f'width="{w + 0.04}in" height="{h + 0.04}in"><defs>{pattern_def(p, pid)}'
            f'<clipPath id="tc-{uid}"><path d="{outline}"/></clipPath></defs>'
            f'<path d="{outline}" fill="#FFFFFF"/>'
            f'<g clip-path="url(#tc-{uid})"><rect x="0" y="0" width="{band}" height="{h}" fill="{fill}"/></g>'
            f'<line x1="{band}" y1="0" x2="{band}" y2="{h}" stroke="#{ink}" stroke-width="0.01"/>'
            f'<circle cx="0.22" cy="{h / 2}" r="0.075" fill="#FFFFFF" stroke="#2B2B2B" stroke-width="0.008" stroke-dasharray="0.03 0.02"/>'
            f'<text x="{lx:.3f}" y="{h * 0.25:.3f}" font-family="Script" font-size="0.2" fill="#{ink}">{heading}</text>'
            f'{"".join(rows)}'
            f'<path d="{outline}" fill="none" stroke="#2B2B2B" stroke-width="{CUT_PT / 72:.4f}"/></svg>')
