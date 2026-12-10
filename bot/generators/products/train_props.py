"""Code-drawn table props for the Christmas Train Activity Book listing images: colored pencils, crayons, a gold
jingle bell, pine sprigs, pinecones and warm string lights. Each function returns an RGBA sprite at pixel size (the
caller scales from the 1500 design grid); nothing here is owner art or stock art.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _shade(rgb: tuple[int, int, int], k: float) -> tuple[int, int, int]:
    """Lighter (k > 1) or darker (k < 1) shade of a color."""
    if k >= 1:
        return tuple(round(c + (255 - c) * (k - 1)) for c in rgb)
    return tuple(round(c * k) for c in rgb)


def pencil(color: tuple[int, int, int], length: int, width: int) -> Image.Image:
    """A colored pencil lying flat, pointing right: a faceted painted body, a sharpened wood cone and a colored lead."""
    im = Image.new("RGBA", (length, width), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body = round(length * 0.8)
    facets = ((0.0, 0.3, 1.32), (0.3, 0.62, 1.0), (0.62, 1.0, 0.72))     # light top facet, mid, shaded bottom
    for a, b, k in facets:
        d.rectangle((0, round(width * a), body, round(width * b)), fill=_shade(color, k))
    d.rectangle((0, 0, round(width * 0.18), width), fill=_shade(color, 0.6))     # the painted end
    tip = length - 1
    lead = round(length * 0.95)
    d.polygon([(body, 0), (body, width), (lead, round(width * 0.62)), (lead, round(width * 0.38))], fill=(236, 204, 160))
    d.polygon([(body, round(width * 0.55)), (body, width), (lead, round(width * 0.62))], fill=(206, 168, 122))
    d.polygon([(lead, round(width * 0.38)), (lead, round(width * 0.62)), (tip, round(width * 0.5))],
              fill=_shade(color, 0.85))
    return im


def crayon(color: tuple[int, int, int], length: int, width: int) -> Image.Image:
    """A wax crayon pointing right: a rounded body, a paper wrapper with two lines, and a conical tip."""
    im = Image.new("RGBA", (length, width), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body = round(length * 0.82)
    d.rounded_rectangle((0, 0, body, width - 1), radius=width // 5, fill=color)
    d.polygon([(body - 2, round(width * 0.08)), (body - 2, round(width * 0.92)), (round(length * 0.93), round(width * 0.7)),
               (round(length * 0.93), round(width * 0.3))], fill=color)
    d.ellipse((round(length * 0.9), round(width * 0.3), length - 1, round(width * 0.7)), fill=_shade(color, 0.9))
    x0, x1 = round(length * 0.12), round(length * 0.72)
    d.rectangle((x0, 0, x1, width - 1), fill=_shade(color, 0.78))                           # the paper wrapper
    lw = max(2, width // 14)
    for x in (x0 + width // 3, x1 - width // 3):
        d.rectangle((x - lw, 0, x + lw, width - 1), fill=(30, 24, 22))
    d.rectangle((0, round(width * 0.14), body, round(width * 0.3)), fill=_shade(color, 1.3))   # the wax shine
    return im


def jingle_bell(radius: int) -> Image.Image:
    """A gold jingle bell with a red bow: a shaded sphere, a middle rim, the slot with its two round ends."""
    n = radius * 2 + radius // 2
    im = Image.new("RGBA", (n, n + radius // 2), (0, 0, 0, 0))
    cx, cy = n / 2, n / 2 + radius / 2
    y, x = np.mgrid[0:im.height, 0:im.width].astype(np.float32)
    dx, dy = (x - cx) / radius, (y - cy) / radius
    rr = dx * dx + dy * dy
    light = np.clip(1.15 - 0.55 * np.hypot(dx + 0.38, dy + 0.42), 0, 1)
    gold = np.array([188, 140, 52], np.float32)
    rgb = gold[None, None, :] * (0.55 + 0.75 * light[..., None])
    spec = np.clip(1 - np.hypot(dx + 0.36, dy + 0.42) / 0.26, 0, 1)[..., None] * 160
    rgb = np.clip(rgb + spec, 0, 255)
    alpha = np.clip((1 - np.sqrt(rr)) * radius, 0, 1) * 255
    ball = Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")
    im.alpha_composite(ball)
    d = ImageDraw.Draw(im)
    w = max(2, radius // 18)
    d.arc((cx - radius, cy - radius * 0.32, cx + radius, cy + radius * 0.32), 0, 180, fill=(120, 84, 26), width=w)
    sy = cy + radius * 0.45
    hole = radius * 0.14
    d.line((cx - radius * 0.5, sy, cx + radius * 0.5, sy), fill=(48, 30, 12), width=round(hole * 0.7))
    for sx in (cx - radius * 0.5, cx + radius * 0.5):
        d.ellipse((sx - hole, sy - hole, sx + hole, sy + hole), fill=(48, 30, 12))
    ring = radius * 0.2
    d.ellipse((cx - ring, cy - radius - ring * 1.6, cx + ring, cy - radius + ring * 0.4), outline=(150, 108, 38),
              width=w * 2)
    red, deep = (176, 32, 38), (120, 18, 26)                                          # the bow on the loop
    by = cy - radius - ring * 0.6
    for s in (-1, 1):
        d.polygon([(cx, by), (cx + s * radius * 0.62, by - radius * 0.3), (cx + s * radius * 0.62, by + radius * 0.3)],
                  fill=red)
        d.polygon([(cx, by), (cx + s * radius * 0.3, by + radius * 0.55), (cx + s * radius * 0.12, by + radius * 0.6)],
                  fill=deep)
    d.ellipse((cx - radius * 0.13, by - radius * 0.13, cx + radius * 0.13, by + radius * 0.13), fill=deep)
    return im


def _branch(d: ImageDraw.ImageDraw, rng, x0: float, y0: float, ang: float, length: float, needle: float,
            w: int) -> None:
    """One fir twig: a thin stem with paired needles in three greens, shorter towards the tip."""
    greens = ((26, 66, 44), (40, 94, 60), (58, 122, 74), (84, 146, 92))
    steps = max(8, int(length / (w * 1.6)))
    for i in range(steps):
        t = i / steps
        x, y = x0 + math.cos(ang) * length * t, y0 + math.sin(ang) * length * t
        for side in (-1, 1):
            a = ang + side * math.radians(rng.uniform(38, 58))
            ln = needle * (1.0 - 0.45 * t) * rng.uniform(0.8, 1.05)
            d.line((x, y, x + ln * math.cos(a), y + ln * math.sin(a)), fill=greens[int(rng.integers(len(greens)))],
                   width=w)
    d.line((x0, y0, x0 + math.cos(ang) * length, y0 + math.sin(ang) * length), fill=(86, 54, 32), width=w)


def pine_sprig(length: int, seed: int = 3) -> Image.Image:
    """A full fir sprig pointing right: a main twig with four side twigs, dense needles in four greens."""
    rng = np.random.default_rng(seed)
    h = round(length * 0.62)
    im = Image.new("RGBA", (length, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = max(2, length // 170)
    needle = length * 0.075
    y = h / 2
    for t, side in ((0.18, -1), (0.32, 1), (0.48, -1), (0.62, 1)):
        _branch(d, rng, length * t, y, math.radians(side * 34), length * (0.42 - 0.25 * t), needle * 0.85, w)
    _branch(d, rng, 0, y, 0.0, length * 0.95, needle, w)
    return im


def pinecone(height: int, seed: int = 9) -> Image.Image:
    """A pinecone standing upright: an egg shape of overlapping rounded scales in staggered rows, each with a
    lit rim and a dark gap under it, shaded darker towards the sides so it reads round."""
    rng = np.random.default_rng(seed)
    wd = round(height * 0.66)
    im = Image.new("RGBA", (wd, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((wd * 0.06, height * 0.04, wd * 0.94, height * 0.97), fill=(52, 30, 16))
    rows = 11
    for r in range(rows):
        t = r / (rows - 1)
        yc = height * (0.1 + 0.8 * t)
        half = wd / 2 * 0.86 * math.sin(math.pi * (0.1 + 0.85 * t)) ** 0.6
        n = max(2, round(half / (wd * 0.085)))
        sw, sh = half * 2 / n * 1.12, height / rows * 1.45
        for k in range(n):
            xn = ((k + 0.5) / n - 0.5) * 2 + ((r % 2) - 0.5) / n
            xc = wd / 2 + xn * half
            shade = (1 - 0.42 * xn * xn) * rng.uniform(0.94, 1.06)
            base = tuple(round(c * shade) for c in (140, 90, 50))
            d.ellipse((xc - sw / 2, yc - sh / 2 + sh * 0.12, xc + sw / 2, yc + sh / 2 + sh * 0.12), fill=(46, 26, 14))
            d.ellipse((xc - sw / 2, yc - sh / 2, xc + sw / 2, yc + sh / 2), fill=base)
            d.arc((xc - sw * 0.42, yc - sh * 0.1, xc + sw * 0.42, yc + sh * 0.46), 20, 160, fill=_shade(base, 1.5),
                  width=max(2, height // 70))
    d.rectangle((wd / 2 - height * 0.025, 0, wd / 2 + height * 0.025, height * 0.08), fill=(86, 54, 32))
    return im


def string_lights(width: int, height: int, sag: float, step: float, bulb: float, seed: int = 4) -> Image.Image:
    """A drooping string of warm glowing bulbs across `width` (a dark wire, a soft glow and a bright core each)."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d, g = ImageDraw.Draw(im), ImageDraw.Draw(glow)
    top = bulb * 2

    def y_at(x: float) -> float:
        return top + sag * (1 - (2 * x / width - 1) ** 2)

    d.line([(x, y_at(x)) for x in np.linspace(0, width, 80)], fill=(22, 26, 30, 230), width=max(2, round(bulb / 5)))
    colors = ((255, 196, 110), (255, 160, 90), (255, 222, 150), (250, 120, 90))
    x = step / 2
    while x < width:
        y = y_at(x) + bulb * 1.1
        c = colors[int(rng.integers(len(colors)))]
        g.ellipse((x - bulb * 3, y - bulb * 3, x + bulb * 3, y + bulb * 3), fill=(*c, 150))
        d.ellipse((x - bulb * 0.55, y - bulb * 0.95, x + bulb * 0.55, y + bulb * 0.95), fill=(*c, 255))
        d.ellipse((x - bulb * 0.25, y - bulb * 0.5, x + bulb * 0.25, y + bulb * 0.2), fill=(255, 250, 230, 255))
        d.rectangle((x - bulb * 0.35, y - bulb * 1.35, x + bulb * 0.35, y - bulb * 0.85), fill=(40, 44, 40, 255))
        x += step
    out = glow.filter(ImageFilter.GaussianBlur(bulb * 1.4))
    out.alpha_composite(im)
    return out


def bokeh(width: int, height: int, count: int, rmin: float, rmax: float, seed: int = 21) -> Image.Image:
    """Soft out-of-focus warm light circles (gold, amber, rose) for a festive night background."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    colors = ((255, 206, 120), (255, 170, 90), (255, 228, 170), (240, 120, 100))
    for _ in range(count):
        r = rng.uniform(rmin, rmax)
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        c = colors[int(rng.integers(len(colors)))]
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*c, int(rng.integers(50, 120))))
    return im.filter(ImageFilter.GaussianBlur(rmin * 0.35))
