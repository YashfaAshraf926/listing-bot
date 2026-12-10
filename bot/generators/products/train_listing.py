"""Christmas Train Activity Book listing images: the draft thumbnail (Rule 13), built on the Rule 15 model's layout.

Model (a top seller for the keyword, with proven sales): a night scene, a big 2-line title on
top, pages fanned on a wood table, a round "16 PAGES" seal and a count bar.
v2 (owner, Dec 5): a storybook title (cream serif, gold outline, soft shadow) on a deep red ribbon banner with a script
line under it; 4 large tilted real pages so buyers see coloring + activities at once (back to front: the B&W Letter
to Santa, the colored Night Train poster, a B&W coloring page, the B&W color-your-own cover); code-drawn props on the
table (colored pencils and crayons by the coloring page, a gold jingle bell, pine sprigs and pinecones), warm bokeh
string lights behind; a bigger red-and-gold "48 PAGES" seal; the bar "48 pages · coloring + activities · K-3".
Every number comes from train_content. Drawn at 3000 px (2x the 1500 grid).

    python -m bot.generators.products.train_listing "output/Christmas Train Activity Book"   # draft + Quality Gate
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import train_art as ta
from bot.generators.products import train_content as tc
from bot.generators.products import train_props as tpr
from bot.layout import ProductFolder

S = 2
SIZE = 1500
MARGIN = 72
NAVY = (31, 42, 74)
NAVY_DEEP = (20, 27, 51)
RED = (178, 58, 50)
GOLD = (222, 184, 96)
GOLD_DEEP = (170, 128, 52)
CREAM = (252, 246, 234)
WHITE = (255, 255, 255)
RED_DEEP = (128, 22, 30)
RED_DARK = (86, 12, 20)
GOLD_LINE = (214, 168, 78)
TITLE_CREAM = (253, 243, 222)
BOLD = tc.FONTS["title"]
SERIF = "ListingSerif-SemiBold.ttf"                  # Playfair Display (renamed, OFL): the storybook title
SCRIPT = tc.FONTS["hand"]
THUMB_NAME = "01_Christmas_Train_Activity_Book.png"
TABLE_TOP = 1120                         # the wood table's back edge (design px)
BAR_TOP = 1340                           # the count bar (88 px tall, ends at the 1428 margin)
BANNER = (196, MARGIN, 1304)             # the red ribbon banner: left, top, right (its tails end inside the margins)
# The fanned pages, back to front: (page key, B&W?, center x, top y, height, angle, 3D tilt). The tilt turns a page
# away from the viewer: > 0 the right edge recedes (the left edge is near), < 0 the left edge recedes. The cover and
# the colored poster are the big front pages and spill a little past the frame (owner, Dec 5).
FAN = (("letter-k1", True, 772, 528, 720, -2.0, 0.0),
       ("poster-1", False, 1176, 470, 880, 5.0, -0.09),
       ("cover-color-me", True, 318, 456, 900, -4.0, 0.09))
PAGE_KEYS = [k for k, *_ in FAN]


def _font(name: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), round(size * S))


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


def _shadow_paste(canvas: Image.Image, img: Image.Image, x: int, y: int, blur: float, off: tuple[float, float],
                  alpha: int = 130) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((8, 10, 20, alpha), (x + round(off[0] * S), y + round(off[1] * S)), img.getchannel("A"))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * S)))
    canvas.alpha_composite(img, (x, y))


def _table(width: int, height: int, seed: int = 5) -> Image.Image:
    """A dark warm wood table (code-drawn): horizontal planks with a soft grain and a lit back edge."""
    rng = np.random.default_rng(seed)
    y = np.arange(height, dtype=np.float32)[:, None]
    x = np.arange(width, dtype=np.float32)[None, :]
    plank = 118 * S
    rows = (y // plank).astype(int)
    shift = rng.uniform(0, 1000, 32)[rows]
    grain = (np.sin((y + 7 * np.sin(x / (160 * S) + shift)) / (2.6 * S) + shift) * 0.5
             + np.sin((y + 19 * np.sin(x / (380 * S) + shift * 2)) / (9 * S)) * 0.8)
    tone = rng.uniform(-6, 6, 32)[rows]
    lum = 6 * grain + tone
    seam = np.abs((y % plank) - plank / 2) > plank / 2 - 1.6 * S
    base = np.array([112, 70, 42], np.float32)
    rgb = base[None, None, :] + lum[..., None] * np.array([1.0, 0.7, 0.45])
    rgb = np.where(seam[..., None], rgb * 0.7, rgb)
    light = 1.0 - 0.35 * (y / height)                                   # brighter at the back edge
    rgb = rgb * light[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")


def _background() -> Image.Image:
    """A dark festive night (the owner's train-poster-2 sky, strongly blurred and darkened), warm bokeh and a string
    of glowing lights, over the wood table."""
    n = SIZE * S
    with Image.open(ta.art("train-poster-2")) as im:
        sky = im.convert("RGB").crop((0, 0, im.width, im.width))
    sky = sky.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(9 * S))
    sky = ImageEnhance.Brightness(sky).enhance(0.5)
    sky = ImageEnhance.Color(sky).enhance(1.25).convert("RGBA")
    sky.alpha_composite(tpr.bokeh(n, round(TABLE_TOP * S), 70, 9 * S, 34 * S))
    sky.alpha_composite(tpr.string_lights(n, round(150 * S), 46 * S, 120 * S, 11 * S), (0, round(392 * S)))
    top = round(TABLE_TOP * S)
    table = _table(n, n - top)
    sky.alpha_composite(table, (0, top))
    edge = Image.new("RGBA", (n, round(14 * S)), (0, 0, 0, 0))            # a soft shadow line at the table edge
    ImageDraw.Draw(edge).rectangle((0, 0, n, round(5 * S)), fill=(20, 10, 5, 140))
    sky.alpha_composite(edge.filter(ImageFilter.GaussianBlur(3 * S)), (0, top - round(2 * S)))
    return sky


def _tilt(img: Image.Image, k: float) -> Image.Image:
    """Turn a flat page in 3D: the receding edge gets shorter by k of the height (centered) and the page a little
    narrower, by a perspective warp."""
    if not k:
        return img
    w, h = img.size
    far, nw = h * abs(k) / 2, round(w * (1 - abs(k) * 0.35))
    # the output corners (tl, tr, br, bl) and the source corners they show
    if k > 0:
        dst = [(0, 0), (nw, far), (nw, h - far), (0, h)]
    else:
        dst = [(0, far), (nw, 0), (nw, h), (0, h - far)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    rows, rhs = [], []
    for (x, y), (u, v) in zip(dst, src):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        rhs += [u, v]
    coeffs = np.linalg.solve(np.array(rows, float), np.array(rhs, float))
    return img.transform((nw, h), Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC)


def _page(path: Path, height: float, angle: float, tilt: float) -> Image.Image:
    with Image.open(path) as im:
        page = im.convert("RGBA")
    k = height * S / page.height
    page = page.resize((round(page.width * k), round(page.height * k)), Image.LANCZOS)
    return _tilt(page, tilt).rotate(-angle, Image.BICUBIC, expand=True)


def _pages(canvas: Image.Image, renders: dict[tuple[str, bool], Path]) -> list[tuple[float, float, float, float]]:
    boxes = []
    for key, bw, cx, top, height, angle, tilt in FAN:
        img = _page(renders[(key, bw)], height, angle, tilt)
        x, y = round(cx * S - img.width / 2), round(top * S - (img.height - height * S) / 2)
        big = tilt != 0                                                      # the front pages cast a stronger shadow
        _shadow_paste(canvas, img, x, y, 20 if big else 12, (16, 30) if big else (8, 16), 215 if big else 160)
        boxes.append((x / S, y / S, (x + img.width) / S, (y + img.height) / S))
    return boxes


def _sprite(canvas: Image.Image, img: Image.Image, cx: float, cy: float, angle: float,
            shadow: tuple[float, float] = (5, 9)) -> tuple[float, float, float, float]:
    """Paste a prop centered at (cx, cy) on the design grid, turned by `angle` degrees, with a soft contact shadow."""
    img = img.rotate(angle, Image.BICUBIC, expand=True)
    x, y = round(cx * S - img.width / 2), round(cy * S - img.height / 2)
    _shadow_paste(canvas, img, x, y, 5, shadow, 150)
    return x / S, y / S, (x + img.width) / S, (y + img.height) / S


def _props_back(canvas: Image.Image) -> list[tuple[float, float, float, float]]:
    """Pine sprigs tucked under the pages in the gap between the two big front pages (drawn before the pages)."""
    return [_sprite(canvas, tpr.pine_sprig(round(330 * S), seed=3), 690, 1300, 14),
            _sprite(canvas, tpr.pine_sprig(round(300 * S), seed=8).transpose(Image.FLIP_LEFT_RIGHT), 840, 1290, -10)]


def _props_front(canvas: Image.Image) -> list[tuple[float, float, float, float]]:
    """Colored pencils and crayons on the table below the coloring page, a gold jingle bell and pinecones."""
    boxes = [_sprite(canvas, tpr.jingle_bell(round(58 * S)), 706, 1196, -10)]
    for i, color in enumerate(((196, 40, 44), (36, 112, 64), (36, 76, 168), (232, 168, 40))):
        pen = tpr.pencil(color, round(270 * S), round(21 * S))
        boxes.append(_sprite(canvas, pen, 772 + i * 4, 1236 + i * 22, 12 - i * 5))
    for i, color in enumerate(((214, 52, 52), (246, 190, 52))):
        boxes.append(_sprite(canvas, tpr.crayon(color, round(140 * S), round(30 * S)), 806 + i * 20, 1310 + i * 10,
                             -28 + i * 12))
    boxes.append(_sprite(canvas, tpr.pinecone(round(96 * S), seed=9), 640, 1296, 64))
    return boxes


def _fit(text: str, name: str, px: float, max_w: float) -> float:
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    while d.textlength(text, font=_font(name, px)) / S > max_w:
        px -= 2
    return px


def _star(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill) -> None:
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    d.polygon(pts, fill=fill)


def _banner(canvas: Image.Image, x0: float, y0: float, x1: float, y1: float) -> None:
    """A deep red ribbon banner: folded tails at both ends, a gold double line inside, a soft drop shadow."""
    tail, drop = 60, 30
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle(_xy(x0 - tail + 6, y0 + 12, x1 + tail + 6, y1 + drop + 12), fill=(0, 0, 0, 150))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
    d = ImageDraw.Draw(canvas)
    for s_ in (-1, 1):                                                                  # the tails behind the body
        e = x0 if s_ < 0 else x1
        out = e + s_ * (tail + 24)
        d.polygon([_xy(e - s_ * 30, y0 + drop), _xy(out, y0 + drop), _xy(out - s_ * 34, (y0 + y1) / 2 + drop),
                   _xy(out, y1 + drop), _xy(e - s_ * 30, y1 + drop)], fill=RED_DARK)
        d.polygon([_xy(e, y1), _xy(e - s_ * 30, y1 + drop), _xy(e - s_ * 30, y1)], fill=(60, 8, 14))
    d.rectangle(_xy(x0, y0, x1, y1), fill=RED_DEEP)
    shade = Image.new("RGBA", canvas.size, (0, 0, 0, 0))                                # a soft top highlight
    ImageDraw.Draw(shade).rectangle(_xy(x0, y0, x1, y0 + (y1 - y0) * 0.45), fill=(255, 255, 255, 22))
    canvas.alpha_composite(shade)
    d = ImageDraw.Draw(canvas)
    for inset, w in ((10, 4), (18, 2)):
        d.rectangle(_xy(x0 + inset, y0 + inset, x1 - inset, y1 - inset), outline=GOLD_LINE, width=w * S)


def _title_line(canvas: Image.Image, cx: float, cy: float, text: str, font: ImageFont.FreeTypeFont,
                gold: float) -> None:
    """Bright white serif letters with a thick gold outline, a thin dark edge and a strong dark shadow."""
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(_xy(cx + 5, cy + 10), text, font=font, fill=(16, 2, 4, 235), anchor="mm",
                            stroke_width=round((gold + 4) * S), stroke_fill=(16, 2, 4, 235))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7 * S)))
    d = ImageDraw.Draw(canvas)
    d.text(_xy(cx, cy), text, font=font, fill=(70, 40, 8), anchor="mm", stroke_width=round((gold + 2.5) * S),
           stroke_fill=(70, 40, 8))
    d.text(_xy(cx, cy), text, font=font, fill=WHITE, anchor="mm", stroke_width=round(gold * S), stroke_fill=GOLD)
    d.text(_xy(cx, cy), text, font=font, fill=WHITE, anchor="mm")


def _title(canvas: Image.Image, keys: list) -> float:
    """CHRISTMAS TRAIN (big) and Adventure Book on the red banner, fully inside the frame, and the script line under
    it; returns the bottom of the title block."""
    x0, y0, x1 = BANNER
    big, small = "CHRISTMAS TRAIN", "Adventure Book"
    px1 = _fit(big, SERIF, 150, x1 - x0 - 90)
    px2 = _fit(small, SERIF, round(px1 * 1.02), x1 - x0 - 200)
    c1 = y0 + 22 + px1 * 0.52
    c2 = c1 + px1 * 0.5 + 12 + px2 * 0.5
    y1 = c2 + px2 * 0.5 + 24
    _banner(canvas, x0, y0, x1, y1)
    _title_line(canvas, SIZE / 2, c1, big, _font(SERIF, px1), 6)
    _title_line(canvas, SIZE / 2, c2, small, _font(SERIF, px2), 5)
    d = ImageDraw.Draw(canvas)
    for sx in (x0 + 46, x1 - 46):
        _star(d, sx, c2, 20, GOLD)
    keys += [{"text": big, "px": px1}, {"text": small, "px": px2}]
    script, spx = "Write · Solve · Color · Play", 44
    cy = y1 + 46
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(_xy(SIZE / 2 + 3, cy + 5), script, font=_font(SCRIPT, spx), fill=(0, 0, 0, 230),
                            anchor="mm", stroke_width=5 * S, stroke_fill=(0, 0, 0, 230))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
    ImageDraw.Draw(canvas).text(_xy(SIZE / 2, cy), script, font=_font(SCRIPT, spx), fill=(250, 222, 150), anchor="mm",
                                stroke_width=1 * S, stroke_fill=(120, 80, 20))
    keys.append({"text": script, "px": spx})
    return cy + spx * 0.7


def _seal(canvas: Image.Image, cx: float, cy: float, r: float, keys: list) -> tuple[float, float, float, float]:
    """A big scalloped red-and-gold seal with the true page count (len(train_content.PAGES))."""
    d = ImageDraw.Draw(canvas)
    pts = [((cx + r * (1 + .05 * math.cos(20 * a)) * math.cos(a)) * S, (cy + r * (1 + .05 * math.cos(20 * a))
            * math.sin(a)) * S) for a in (math.radians(k / 2) for k in range(720))]
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 6 * S, y + 12 * S) for x, y in pts], fill=(0, 0, 0, 160))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8 * S)))
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .86, cy - r * .86, cx + r * .86, cy + r * .86), fill=GOLD_DEEP)
    d.ellipse(_xy(cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8), fill=RED, outline=CREAM, width=3 * S)
    d.ellipse(_xy(cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), outline=GOLD, width=2 * S)
    n = str(tc.PAGE_COUNT)
    d.text(_xy(cx, cy - 16), n, font=_font(SERIF, 104), fill=TITLE_CREAM, anchor="mm", stroke_width=2 * S,
           stroke_fill=GOLD_LINE)
    d.text(_xy(cx, cy + 50), "PAGES", font=_font(BOLD, 34), fill=GOLD, anchor="mm")
    for sx in (cx - 74, cx + 74):
        _star(d, sx, cy + 50, 9, GOLD)
    keys += [{"text": n, "px": 104}, {"text": "PAGES", "px": 34}]
    return cx - r, cy - r, cx + r, cy + r


def _bottom(canvas: Image.Image, keys: list) -> tuple[float, float, float, float]:
    d = ImageDraw.Draw(canvas)
    bar = f"{tc.PAGE_COUNT} pages  ·  coloring + activities  ·  K-3"
    px = 46
    f = _font(BOLD, px)
    w = d.textlength(bar, font=f) / S + 130
    x0, y0, h = SIZE / 2 - w / 2, BAR_TOP, 88
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(_xy(x0 + 4, y0 + 8, x0 + w + 4, y0 + h + 8), radius=44 * S, fill=(0, 0, 0, 160))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * S)))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(_xy(x0, y0, x0 + w, y0 + h), radius=44 * S, fill=RED_DEEP, outline=GOLD, width=4 * S)
    for sx in (x0 + 40, x0 + w - 40):
        _star(d, sx, y0 + h / 2, 17, GOLD)
    d.text(_xy(SIZE / 2, y0 + h / 2 + 1), bar, font=f, fill=TITLE_CREAM, anchor="mm")
    keys.append({"text": bar, "px": px})
    return x0, y0, x0 + w, y0 + h


def draft_thumbnail(folder: Path, renders: dict[tuple[str, bool], Path]) -> tuple[Path, dict]:
    """Image 01 (draft for the owner's OK, Rule 13): 3000 x 3000 PNG in 02 Listing Images, plus its Quality Gate
    layout (frame top and bottom, product boxes, key texts) on the 1500 grid."""
    canvas = _background()
    keys: list = []
    back = _props_back(canvas)
    pages = _pages(canvas, renders)
    front = _props_front(canvas)
    top = _title(canvas, keys)
    seal = _seal(canvas, SIZE - MARGIN - 128, top + 150, 128, keys)
    _bottom(canvas, keys)
    out = folder / "02 Listing Images" / THUMB_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    gate = {"top": top, "bottom": BAR_TOP, "keys": keys, "product": [*pages, *back, *front, seal]}
    return out, gate


def main(argv: list[str] | None = None) -> int:
    from bot.config import load_config
    from bot.generators.products import train_suite as ts
    from bot.images.render import gate_measure, quality_gate, richness_gate
    parser = argparse.ArgumentParser(description="Christmas Train Activity Book draft thumbnail (Rule 13) + Quality Gate")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    config = load_config()
    work = ProductFolder(args.folder).work
    renders: dict[tuple[str, bool], Path] = {}
    for bw in (False, True):
        keys = [k for k, b, *_ in FAN if b == bw]
        renders |= {(k, bw): p for k, p in ts.render_pages(config, keys, work / "pages", bw=bw).items()}
    out, gate = draft_thumbnail(args.folder, renders)
    problems = quality_gate(out, gate) + richness_gate(out, len(PAGE_KEYS), bundle=False)
    m = gate_measure(out, gate)
    work.mkdir(parents=True, exist_ok=True)
    (work / "gate_01.json").write_text(json.dumps({"measure": m, "problems": problems}, indent=2, default=str),
                                       encoding="utf-8")
    Image.open(out).convert("RGB").resize((300, 300), Image.LANCZOS).save(work / "01_at_300px.png")
    print(f"{out}\nQuality Gate: product {m['product_share']:.0%}, largest empty {m['largest_empty']:.0%}, smallest key "
          f"text {m['smallest_key_text']['px']:.0f} px -> {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
