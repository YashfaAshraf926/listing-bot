"""Tilted device mockups rendered as crisp sprites.

Chromium rasterises CSS 3D-transformed layers at about 1 px per CSS px, so a
tilted tablet's screen came out soft. Instead, the device is rendered flat
(sharp, at 4x density), then the same perspective tilt is applied here with
an exact projection and a high-quality resample, and the result is placed in
the page as an image. Front-facing devices stay plain HTML (already sharp).
"""
from __future__ import annotations

import hashlib
import logging
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from markupsafe import Markup
from PIL import Image

log = logging.getLogger(__name__)

SPRITE_DPR = 4                 # flat render density (2x the final image density)
FINAL_DPR = 2                  # listing images are 1500 CSS px at 2x = 3000 px
PERSPECTIVE_FACTOR = 3         # CSS perspective distance = 3 x device width
SPRITE_MARGIN_CSS = 2          # transparent margin so anti-aliased device edges are never clipped
# CSS transform functions per variant, in CSS (left-to-right) order: (axis, degrees)
TILTS: dict[str, tuple[tuple[str, float], ...]] = {
    "tilt-left": (("y", 14), ("x", 3)),
    "tilt-right": (("y", -14), ("x", 3)),
    "float": (("x", 12), ("z", -2)),
}

_SPRITE_PAGE_JS = """async () => {
  await Promise.all(Array.from(document.images).map(img => img.decode()));
  const dev = document.querySelector('#stage .dev');
  const img = dev.querySelector('.screen img');
  const r = img.getBoundingClientRect();
  const fit = getComputedStyle(img).objectFit;
  const aspect = img.naturalWidth / img.naturalHeight;
  const drawn = fit === 'cover' ? Math.max(r.width, r.height * aspect) : Math.min(r.width, r.height * aspect);
  const box = dev.getBoundingClientRect();
  return {width: box.width, height: box.height, natural: img.naturalWidth, drawn: drawn};
}"""


def _rotation(axis: str, degrees: float) -> np.ndarray:
    """CSS rotate matrices (x right, y down, z towards the viewer)."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    if axis == "z":
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    raise ValueError(f"Unknown axis '{axis}'")


def project_corners(width: float, height: float, variant: str) -> list[tuple[float, float]]:
    """Screen positions (CSS px, relative to the flat box's top-left) of the
    four corners after `perspective(...) rotate...()` about the box centre."""
    if variant not in TILTS:
        raise ValueError(f"Unknown tilt variant '{variant}'")
    matrix = np.identity(3)
    for axis, degrees in TILTS[variant]:            # CSS order: leftmost applied last
        matrix = matrix @ _rotation(axis, degrees)
    distance = PERSPECTIVE_FACTOR * width
    corners = []
    for x, y in ((0, 0), (width, 0), (width, height), (0, height)):
        px, py, pz = matrix @ np.array([x - width / 2, y - height / 2, 0.0])
        scale = distance / (distance - pz)
        corners.append((px * scale + width / 2, py * scale + height / 2))
    return corners


def perspective_coefficients(dest: list[tuple[float, float]], src: list[tuple[float, float]]) -> list[float]:
    """PIL PERSPECTIVE coefficients mapping each output point to its source point."""
    rows, rhs = [], []
    for (x, y), (u, v) in zip(dest, src):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        rhs.extend([u, v])
    return list(np.linalg.solve(np.array(rows, dtype=float), np.array(rhs, dtype=float)))


def warp(flat: Image.Image, css_width: float, css_height: float, variant: str) -> tuple[Image.Image, float, float]:
    """Tilt a flat device render; returns (image at FINAL_DPR, left, top) in CSS px."""
    corners = project_corners(css_width, css_height, variant)
    left = min(x for x, _ in corners) - SPRITE_MARGIN_CSS
    top = min(y for _, y in corners) - SPRITE_MARGIN_CSS
    out_w = max(x for x, _ in corners) + SPRITE_MARGIN_CSS - left
    out_h = max(y for _, y in corners) + SPRITE_MARGIN_CSS - top
    density = flat.width / css_width                 # source px per CSS px
    dest = [((x - left) * density, (y - top) * density) for x, y in corners]
    src = [(0, 0), (flat.width, 0), (flat.width, flat.height), (0, flat.height)]
    size = (math.ceil(out_w * density), math.ceil(out_h * density))
    tilted = flat.transform(size, Image.PERSPECTIVE, perspective_coefficients(dest, src), Image.BICUBIC)
    final = tilted.resize((round(out_w * FINAL_DPR), round(out_h * FINAL_DPR)), Image.LANCZOS)
    return final, left, top


@dataclass(frozen=True)
class SpriteInfo:
    path: Path
    screen_ratio: float          # screen-image pixels per final on-screen pixel


class DeviceSprites:
    """Jinja global `device_sprite(kind, src, width, variant, **options)` -> markup."""

    def __init__(self, browser, env, out_dir: Path, brand):
        self.browser = browser
        self.env = env
        self.out_dir = out_dir
        self.brand = brand
        self.used: list[SpriteInfo] = []
        self._cache: dict[str, tuple[Markup, SpriteInfo]] = {}

    def __call__(self, kind: str, src: str, width: float, variant: str, **options) -> Markup:
        key = hashlib.sha1(repr((kind, src, width, variant, sorted(options.items()))).encode()).hexdigest()[:16]
        if key not in self._cache:
            self._cache[key] = self._render(key, kind, src, width, variant, options)
        markup, info = self._cache[key]
        self.used.append(info)
        return markup

    def _render(self, key: str, kind: str, src: str, width: float, variant: str, options: dict):
        macros = self.env.get_template("mockups/devices.html").module
        flat_markup = getattr(macros, kind)(src, width, "front", **options)
        html = self.env.get_template("mockups/sprite.html").render(device=flat_markup, brand=self.brand)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        page_path = self.out_dir / f"{key}.html"
        page_path.write_text(html, encoding="utf-8")
        page = self.browser.new_page(viewport={"width": round(width) + 200, "height": round(width * 2.2) + 200},
                                     device_scale_factor=SPRITE_DPR)
        try:
            page.goto(page_path.resolve().as_uri(), wait_until="load")
            box = page.evaluate(_SPRITE_PAGE_JS)
            flat_path = self.out_dir / f"{key}_flat.png"
            page.locator("#stage .dev").screenshot(path=str(flat_path), omit_background=True)
        finally:
            page.close()
        flat = Image.open(flat_path).convert("RGBA")
        sprite, left, top = warp(flat, box["width"], box["height"], variant)
        sprite_path = self.out_dir / f"{key}.png"
        sprite.save(sprite_path, format="PNG", optimize=True)
        info = SpriteInfo(sprite_path, box["natural"] / (box["drawn"] * FINAL_DPR))
        markup = Markup(
            f'<div class="dev-sprite-box" style="--w: {width}px; width: {box["width"]:.2f}px; '
            f'height: {box["height"]:.2f}px"><img class="dev-sprite {variant}" src="{sprite_path.resolve().as_uri()}" '
            f'style="left: {left:.2f}px; top: {top:.2f}px; width: {sprite.width / FINAL_DPR:.2f}px; '
            f'height: {sprite.height / FINAL_DPR:.2f}px"></div>'
        )
        log.debug("Device sprite %s %s %s (%.1fx screen resolution)", kind, variant, sprite_path.name, info.screen_ratio)
        return markup, info
