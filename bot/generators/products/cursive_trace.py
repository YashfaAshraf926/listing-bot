"""Dotted tracing letters for the cursive worksheets.

Cursive fonts are filled shapes, but tracing worksheets need a single dotted line along the middle
of every stroke (the way a teacher's dotted letters look). For each practice text:

1. Chromium shapes and draws it in the cursive font (so contextual joins between letters are exact)
   in its thin weight, as black on white.
2. The bitmap is thinned to a one-pixel centerline (Zhang-Suen thinning, numpy only).
3. The centerline pixels are walked into ordered paths, short spurs dropped, and the paths
   simplified and stored in em units relative to the baseline.

The worksheet template draws those paths as SVG with a round dash pattern, so the tracing letters
stay vector-sharp in the PDF at any print size. Results are cached on disk by text and font.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from bot.generators.pdf_gen import FONTS_DIR

log = logging.getLogger(__name__)

TRACE_FONT = "PlaywriteUSTrad-Regular.ttf"     # the same weight as the solid model letters (same glyph forms)
EM_PX = 220                                    # render size: font-size in px
PAD_PX = 40
SPUR_EM = 0.035                                # drop branches shorter than this (thinning artifacts)
STEP_EM = 0.012                                # keep one path point per this length
VERSION = 3                                   # bump when the algorithm changes (cache key)


@dataclass(frozen=True)
class Trace:
    """Centerline paths of a text, in em units: x from the text start, y down from the baseline."""

    text: str
    width: float                      # advance width in em
    paths: tuple[tuple[tuple[float, float], ...], ...]

    def svg_d(self) -> str:
        """SVG path data in em units."""
        return " ".join("M" + " L".join(f"{x:.4f} {y:.4f}" for x, y in path) for path in self.paths if len(path) > 1)

    def dots(self) -> tuple[tuple[float, float], ...]:
        """Single-point marks (i and j dots, periods), drawn as round dots."""
        return tuple(path[0] for path in self.paths if len(path) == 1)

    def dot_points(self, spacing: float) -> list[tuple[float, float]]:
        """Evenly spaced dots along every stroke (em units), never two closer than ~0.6 x spacing.

        Dots are computed here instead of with an SVG dash pattern: Chromium's PDF output turns
        every dash into its own path, which makes 100-page PDFs huge.
        """
        kept: list[tuple[float, float]] = []
        grid: dict[tuple[int, int], list[tuple[float, float]]] = {}
        min_d2 = (0.6 * spacing) ** 2

        def add(x: float, y: float) -> None:
            cx, cy = int(x // spacing), int(y // spacing)
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for px, py in grid.get((gx, gy), ()):
                        if (px - x) ** 2 + (py - y) ** 2 < min_d2:
                            return
            kept.append((x, y))
            grid.setdefault((cx, cy), []).append((x, y))

        for path in sorted(self.paths, key=len, reverse=True):     # long strokes first: even spacing
            if len(path) == 1:
                add(*path[0])
                continue
            a = np.asarray(path, dtype=float)
            dist = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
            n = max(1, int(round(dist[-1] / spacing)))
            for t in np.linspace(0, dist[-1], n + 1):
                add(float(np.interp(t, dist, a[:, 0])), float(np.interp(t, dist, a[:, 1])))
        return kept

    def dot_d(self, spacing: float) -> str:
        """SVG path of tiny segments, one per dot: stroked with round caps they print as dots."""
        return "".join(f"M{x:.3f} {y:.3f}h.001" for x, y in self.dot_points(spacing))


# --- thinning ------------------------------------------------------------------------------------

def _neighbours(img: np.ndarray) -> list[np.ndarray]:
    """P2..P9 (clockwise from north) for every pixel of a padded binary image."""
    p = np.pad(img, 1)
    h, w = img.shape
    s = lambda dy, dx: p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]  # noqa: E731
    return [s(-1, 0), s(-1, 1), s(0, 1), s(1, 1), s(1, 0), s(1, -1), s(0, -1), s(-1, -1)]


def thin(binary: np.ndarray) -> np.ndarray:
    """Zhang-Suen thinning of a boolean image to one-pixel-wide lines."""
    img = binary.astype(np.uint8).copy()
    while True:
        changed = False
        for step in (0, 1):
            n = _neighbours(img)
            b = sum(n)
            seq = n + [n[0]]
            a = sum(((seq[i] == 0) & (seq[i + 1] == 1)).astype(np.uint8) for i in range(8))
            p2, p4, p6, p8 = n[0], n[2], n[4], n[6]
            if step == 0:
                c1, c2 = p2 * p4 * p6, p4 * p6 * p8
            else:
                c1, c2 = p2 * p4 * p8, p2 * p6 * p8
            kill = (img == 1) & (b >= 2) & (b <= 6) & (a == 1) & (c1 == 0) & (c2 == 0)
            if kill.any():
                img[kill] = 0
                changed = True
        if not changed:
            return img.astype(bool)


# --- skeleton -> ordered paths -------------------------------------------------------------------

_OFFSETS = [(-1, 0), (0, 1), (1, 0), (0, -1), (-1, 1), (1, 1), (1, -1), (-1, -1)]   # 4-neighbours first


def _adjacency(skel: np.ndarray) -> dict[tuple[int, int], list[tuple[int, int]]]:
    pts = set(zip(*np.nonzero(skel)))
    adj = {}
    for y, x in pts:
        adj[(y, x)] = [(y + dy, x + dx) for dy, dx in _OFFSETS if (y + dy, x + dx) in pts]
    return adj


def skeleton_paths(skel: np.ndarray) -> list[list[tuple[int, int]]]:
    """Walk the skeleton graph edge by edge into pixel paths (each edge used once)."""
    adj = _adjacency(skel)
    used: set[frozenset] = set()
    paths = []

    def walk(start, nxt):
        path = [start, nxt]
        used.add(frozenset((start, nxt)))
        prev, cur = start, nxt
        while True:
            options = [p for p in adj[cur] if frozenset((cur, p)) not in used and p != prev]
            if len(adj[cur]) > 2 and len(path) > 2 or not options:
                return path
            # keep going straight-ish: prefer the neighbor closest to the current direction
            dy, dx = cur[0] - prev[0], cur[1] - prev[1]
            options.sort(key=lambda p: -((p[0] - cur[0]) * dy + (p[1] - cur[1]) * dx))
            prev, cur = cur, options[0]
            used.add(frozenset((prev, cur)))
            path.append(cur)

    # Start at end points, then junctions, then anything left (closed loops)
    order = sorted(adj, key=lambda p: (len(adj[p]) != 1, len(adj[p]) <= 2, p[1], p[0]))
    for start in order:
        for nxt in adj[start]:
            if frozenset((start, nxt)) not in used:
                paths.append(walk(start, nxt))
    return paths


def _length(path) -> float:
    a = np.asarray(path, dtype=float)
    return float(np.hypot(*np.diff(a, axis=0).T).sum()) if len(a) > 1 else 0.0


def _resample(path, step: float) -> list[tuple[float, float]]:
    a = np.asarray(path, dtype=float)
    seg = np.hypot(*np.diff(a, axis=0).T)
    dist = np.concatenate([[0], np.cumsum(seg)])
    total = dist[-1]
    n = max(2, int(round(total / step)) + 1)
    targets = np.linspace(0, total, n)
    ys = np.interp(targets, dist, a[:, 0])
    xs = np.interp(targets, dist, a[:, 1])
    # light smoothing removes the pixel staircase
    if n > 4:
        k = np.array([1, 2, 3, 2, 1], dtype=float) / 9
        ys[2:-2] = np.convolve(ys, k, mode="valid")
        xs[2:-2] = np.convolve(xs, k, mode="valid")
    return list(zip(ys, xs))


def _is_spur(path, adj_deg: dict, limit: float) -> bool:
    """A short branch that ends in a free end (thinning noise at stroke ends and joins)."""
    ends_free = adj_deg.get(path[0], 0) == 1 or adj_deg.get(path[-1], 0) == 1
    ends_junction = adj_deg.get(path[0], 0) > 2 or adj_deg.get(path[-1], 0) > 2
    return ends_free and ends_junction and _length(path) < limit


def trace_from_bitmap(gray: np.ndarray, *, em_px: float, origin: tuple[float, float], text: str,
                      width_em: float) -> Trace:
    """Centerline paths of dark ink in a grayscale bitmap; origin = (x, baseline y) in px."""
    skel = thin(gray < 128)
    adj = _adjacency(skel)
    deg = {p: len(n) for p, n in adj.items()}
    all_paths = skeleton_paths(skel)
    paths = [p for p in all_paths if not _is_spur(p, deg, SPUR_EM * em_px)]
    ox, oy = origin
    to_em = lambda y, x: (round((x - ox) / em_px, 4), round((y - oy) / em_px, 4))  # noqa: E731
    out = []
    for path in paths:
        if _length(path) < 2:                                  # a mark of 2-3 pixels: one dot
            out.append((to_em(*np.mean(path, axis=0)),))
            continue
        out.append(tuple(to_em(y, x) for y, x in _resample(path, STEP_EM * em_px)))
    # Small marks (i and j dots, periods) thin down to a few pixels: keep each as one dot
    covered = np.zeros_like(skel)
    for path in all_paths:
        for y, x in path:
            covered[y, x] = True
    for y, x in _small_marks(skel & ~covered):
        out.append((to_em(y, x),))
    return Trace(text, width_em, tuple(out))


def _small_marks(rest: np.ndarray) -> list[tuple[float, float]]:
    """Centers of the skeleton pieces no path covers (isolated pixels and tiny clusters)."""
    pts = set(zip(*np.nonzero(rest)))
    marks = []
    while pts:
        stack, group = [pts.pop()], []
        while stack:
            y, x = stack.pop()
            group.append((y, x))
            for dy, dx in _OFFSETS:
                if (y + dy, x + dx) in pts:
                    pts.remove((y + dy, x + dx))
                    stack.append((y + dy, x + dx))
        marks.append(tuple(np.mean(group, axis=0)))
    return marks


# --- rendering -----------------------------------------------------------------------------------

_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: "Trace"; src: url("{font}"); }}
html, body {{ margin: 0; background: #fff; }}
</style></head><body><svg id="s" xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg></body></html>"""

_DRAW = """([text, em, pad]) => {
  const s = document.getElementById('s');
  s.innerHTML = '';
  const t = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  t.setAttribute('font-family', 'Trace'); t.setAttribute('font-size', em);
  t.setAttribute('x', pad); t.setAttribute('y', pad + em * 1.1);
  t.textContent = text; s.appendChild(t);
  const w = t.getComputedTextLength();
  s.setAttribute('width', Math.ceil(w + 2 * pad)); s.setAttribute('height', Math.ceil(em * 1.75 + 2 * pad));
  return w;
}"""


class TraceMaker:
    """Makes (and caches) traces for many texts with one headless browser."""

    def __init__(self, cache_dir: Path, font: str = TRACE_FONT, browser=None):
        """browser: an already running Playwright browser to share (only one sync session may run)."""
        self.font = font
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._shared = browser
        self._pw = self._browser = self._page = None

    def _start(self) -> None:
        if self._shared is None:
            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch()
        self._page = (self._shared or self._browser).new_page(device_scale_factor=1)
        # A file page (not about:blank), so Chromium may load the local font file
        html = self.cache_dir / "_trace_page.html"
        html.write_text(_PAGE.format(font=(FONTS_DIR / self.font).resolve().as_uri()), encoding="utf-8")
        self._page.goto(html.resolve().as_uri(), wait_until="load")
        self._page.evaluate("document.fonts.load('40px Trace')")
        self._page.evaluate("document.fonts.ready")

    def close(self) -> None:
        if self._page and self._shared is not None:
            self._page.close()
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()
        self._pw = self._browser = self._page = None

    def __enter__(self) -> "TraceMaker":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def _key(self, text: str) -> Path:
        digest = hashlib.sha1(f"{VERSION}|{self.font}|{EM_PX}|{text}".encode("utf-8")).hexdigest()[:20]
        return self.cache_dir / f"{digest}.json"

    def trace(self, text: str) -> Trace:
        if not text.strip():
            return Trace(text, 0.0, ())
        cached = self._key(text)
        if cached.exists():
            data = json.loads(cached.read_text(encoding="utf-8"))
            return Trace(text, data["width"], tuple(tuple(map(tuple, p)) for p in data["paths"]))
        if self._page is None:
            self._start()
        width_px = self._page.evaluate(_DRAW, [text, EM_PX, PAD_PX])
        png = self._page.locator("#s").screenshot()
        gray = np.asarray(Image.open(io.BytesIO(png)).convert("L"))
        result = trace_from_bitmap(gray, em_px=EM_PX, origin=(PAD_PX, PAD_PX + EM_PX * 1.1), text=text,
                                   width_em=width_px / EM_PX)
        cached.write_text(json.dumps({"text": text, "width": result.width, "paths": result.paths}), encoding="utf-8")
        return result


def preview_png(trace: Trace, scale: int = 160) -> str:
    """A small data-URI PNG of a trace (debugging aid)."""
    from PIL import ImageDraw
    w, h = int((trace.width + 0.4) * scale), int(1.6 * scale)
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    for path in trace.paths:
        d.line([((x + 0.2) * scale, (y + 1.1) * scale) for x, y in path], fill="black", width=2)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
