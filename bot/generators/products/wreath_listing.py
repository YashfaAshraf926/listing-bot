"""Christmas Wreath Craft listing images: the draft thumbnail (Rule 13), built on the Rule 15 model's layout.

Model (a top seller for the keyword, with proven sales): one big finished
paper wreath, crowded with decorations and a big bow on top, on a light table, loose cut-out pieces around it and a
bold red title band across the bottom. Ours follows that composition with only our own art: the owner's m1 table
photo (Christmas Bingo folder), our real finished wreath (wreath_art.finished: the real base, bow, banner and
decorations, each with its white cut margin), loose real pieces around it (colored and black-and-white, which the
model does not show) and a red band with the title. Ours adds a "72 decorations" seal and a 2-sizes chip. Every number
comes from wreath_content. Drawn at 3000 px (2x the 1500 grid).

    python -m bot.generators.products.wreath_listing "output/Christmas Wreath Craft"   # draft thumbnail + Quality Gate
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import wreath_art as wa
from bot.generators.products import wreath_content as wc
from bot.layout import ProductFolder

S = 2                                   # 1500 px design grid -> 3000 px file
SIZE = 1500
MARGIN = 72
BAND_H = 262                            # the title band at the bottom (the model's place)
RED = (176, 48, 42)
RED_DEEP = (122, 29, 24)
GOLD = (217, 178, 98)
CREAM = (252, 246, 234)
THUMB_NAME = "01_Christmas_Wreath_Craft.png"
WREATH_TOP = 18                         # the bow's top (design px)
WREATH_BOTTOM = SIZE - BAND_H + 34      # the banner's bottom tucks just into the band's top edge
BOLD = "Rubik-Bold.ttf"
SERIF_IT = wc.FONTS["serif"]["italic"]
# The 24 decorations all around the ring, clockwise from the top (behind the bow): even = outer row, odd = inner row.
RING = ("holly", "red-berries", "santa", "candy-cane", "x-cardinal", "ornament", "reindeer", "x-orange-slice",
        "gift-box", "jingle-bell", "penguin", "x-star-cookie", "x-pinecone", "poinsettia", "gingerbread-man", "mitten",
        "elf", "x-peppermint", "polar-bear", "x-lantern", "mrs-claus", "stocking", "angel", "snow-globe")
# Loose pieces around the wreath: (decoration key, black-and-white?, center x, center y, long side, angle)
LOOSE = (("snowman", True, 150, 1000, 190, 8), ("x-robin", False, 160, 760, 180, -6),
         ("tag-joy", False, 1350, 1035, 170, -8), ("gold-star", True, 1345, 800, 160, 10))


def _font(name: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), round(size * S))


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


def _wood(seed: int = 12) -> Image.Image:
    """A light, bright wood table (code-drawn): pale warm planks with a soft grain, so the wreath pops at 300 px."""
    import numpy as np
    rng = np.random.default_rng(seed)
    n = SIZE * S
    y = np.arange(n, dtype=np.float32)[:, None]
    x = np.arange(n, dtype=np.float32)[None, :]
    plank = 250 * S
    rows = (y // plank).astype(int)
    shift = rng.uniform(0, 1000, 16)[rows]                              # every plank its own grain
    grain = (np.sin((y + 9 * np.sin(x / (180 * S) + shift)) / (3.1 * S) + shift) * 0.5
             + np.sin((y + 23 * np.sin(x / (420 * S) + shift * 2)) / (11 * S)) * 0.8)
    fine = rng.normal(0, 1, (n // 8, n // 8)).astype(np.float32)
    fine = np.array(Image.fromarray(fine).resize((n, n), Image.BICUBIC))
    tone = rng.uniform(-4, 4, 16)[rows]
    lum = 3.2 * grain + 1.6 * fine + tone
    seam = (np.abs((y % plank) - plank / 2) > plank / 2 - 1.5 * S)      # thin plank seams
    base = np.array([250, 241, 226], np.float32)
    rgb = base[None, None, :] + lum[..., None] * np.array([1.0, 0.95, 0.85])
    rgb = np.where(seam[..., None], rgb - 15, rgb)
    yy, xx = np.mgrid[0:n:8, 0:n:8]                                     # a soft vignette
    v = 1 - 0.06 * (((xx - n / 2) ** 2 + (yy - n / 2) ** 2) / (n / 2) ** 2)
    v = np.array(Image.fromarray(v.astype(np.float32)).resize((n, n), Image.BILINEAR))
    return Image.fromarray(np.clip(rgb * v[..., None], 0, 255).astype(np.uint8)).convert("RGBA")


def _cutout(key: str) -> Image.Image:
    """A Christmas Bingo picture (our own art) with its white paper made transparent: a sprig to lay on the table."""
    import numpy as np
    from bot.generators.products import bingo_art as ba
    from bot.generators.products import bingo_content as bc
    rgb = np.array(Image.open(ba.piece(bc.BY_KEY[key], False)).convert("RGB")).astype(np.float32)
    alpha = np.clip((252 - rgb.min(axis=2)) / 26, 0, 1) * 255
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")


# A few sprigs at the corners: (bingo picture, center x, center y, long side, angle)
SPRIGS = (("pine-branch", 70, 40, 330, -28), ("holly", 225, 30, 150, 12), ("pine-branch", 1440, 30, 330, 205),
          ("red-berries", 1275, 52, 110, -10), ("pine-branch", 40, 1215, 300, 35), ("pine-branch", 1460, 1215, 300, 150))


def _background() -> Image.Image:
    canvas = _wood()
    for key, cx, cy, long_side, angle in SPRIGS:
        p = _cutout(key)
        k = long_side * S / max(p.size)
        p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS).rotate(angle, Image.BICUBIC, expand=True)
        _shadow_paste(canvas, p, round(cx * S - p.width / 2), round(cy * S - p.height / 2), 4, (2, 4), 70)
    return canvas


def _shadow_paste(canvas: Image.Image, img: Image.Image, x: int, y: int, blur: float, off: tuple[float, float],
                  alpha: int = 120) -> None:
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((35, 20, 10, alpha), (x + round(off[0] * S), y + round(off[1] * S)), img.getchannel("A"))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * S)))
    canvas.alpha_composite(img, (x, y))


def _wreath(canvas: Image.Image) -> tuple[float, float, float, float]:
    """The finished classic wreath, as big as the space between the top and the band allows, centered."""
    img = wa.finished("classic", False, 1700, "Merry Christmas", decorations=RING, full_ring=True)
    h = (WREATH_BOTTOM - WREATH_TOP) * S
    k = h / img.height
    img = img.resize((round(img.width * k), round(h)), Image.LANCZOS)
    x = round(SIZE * S / 2 - img.width / 2)
    y = round(WREATH_TOP * S)
    _shadow_paste(canvas, img, x, y, 10, (6, 12), 110)
    return x / S, y / S, (x + img.width) / S, (y + img.height) / S


def _loose(canvas: Image.Image) -> list[tuple[float, float, float, float]]:
    boxes = []
    for key, bw, cx, cy, long_side, angle in LOOSE:
        p = wa.piece(key, bw)
        k = long_side * S / max(p.size)
        p = p.resize((round(p.width * k), round(p.height * k)), Image.LANCZOS).rotate(angle, Image.BICUBIC, expand=True)
        x, y = round(cx * S - p.width / 2), round(cy * S - p.height / 2)
        _shadow_paste(canvas, p, x, y, 5, (3, 6), 110)
        boxes.append((x / S, y / S, (x + p.width) / S, (y + p.height) / S))
    return boxes


def _seal(canvas: Image.Image, cx: float, cy: float, r: float, keys: list) -> tuple[float, float, float, float]:
    """A scalloped gold + cream seal with the decoration count (true: len(DECORATIONS))."""
    d = ImageDraw.Draw(canvas)
    pts = [((cx + r * (1 + .05 * math.cos(16 * a)) * math.cos(a)) * S, (cy + r * (1 + .05 * math.cos(16 * a))
            * math.sin(a)) * S) for a in (math.radians(k / 2) for k in range(720))]
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 5 * S, y + 9 * S) for x, y in pts], fill=(30, 15, 5, 110))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7 * S)))
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .86, cy - r * .86, cx + r * .86, cy + r * .86), fill=RED)
    d.ellipse(_xy(cx - r * .8, cy - r * .8, cx + r * .8, cy + r * .8), outline=GOLD, width=3 * S)
    n = str(len(wc.DECORATIONS))
    d.text(_xy(cx, cy - 24), n, font=_font(BOLD, 104), fill=(255, 255, 255), anchor="mm")
    d.text(_xy(cx, cy + 46), "DECORATIONS", font=_font(BOLD, 28), fill=CREAM, anchor="mm")
    keys += [{"text": n, "px": 104}, {"text": "DECORATIONS", "px": 28}]
    return cx - r, cy - r, cx + r, cy + r


def _chip(canvas: Image.Image, x: float, y: float, lines: tuple[str, str], keys: list) -> tuple[float, float, float, float]:
    """A cream rounded chip: '2 SIZES' and its detail."""
    d = ImageDraw.Draw(canvas)
    f1, f2 = _font(BOLD, 44), _font(BOLD, 28)
    w = max(d.textlength(lines[0], font=f1), d.textlength(lines[1], font=f2)) / S + 56
    h = 118
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(_xy(x + 4, y + 8, x + w + 4, y + h + 8), radius=26 * S, fill=(30, 15, 5, 100))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * S)))
    d.rounded_rectangle(_xy(x, y, x + w, y + h), radius=26 * S, fill=CREAM, outline=GOLD, width=3 * S)
    d.text(_xy(x + w / 2, y + 42), lines[0], font=f1, fill=RED_DEEP, anchor="mm")
    d.text(_xy(x + w / 2, y + 86), lines[1], font=f2, fill=RED, anchor="mm")
    keys += [{"text": lines[0], "px": 44}, {"text": lines[1], "px": 28}]
    return x, y, x + w, y + h


def _band(canvas: Image.Image, keys: list) -> None:
    d = ImageDraw.Draw(canvas)
    top = SIZE - BAND_H
    d.rectangle(_xy(0, top, SIZE, SIZE), fill=RED)
    d.rectangle(_xy(0, top, SIZE, top + 7), fill=GOLD)
    title = "CHRISTMAS WREATH CRAFT"
    px = 104
    while d.textlength(title, font=_font(BOLD, px)) / S > SIZE - 2 * MARGIN:
        px -= 2
    d.text(_xy(SIZE / 2, top + 104), title, font=_font(BOLD, px), fill=(255, 255, 255), anchor="mm")
    sub = "color  ·  cut  ·  paste  ·  colored + black & white"
    d.text(_xy(SIZE / 2, top + 196), sub, font=_font(SERIF_IT, 50), fill=(255, 226, 170), anchor="mm")
    keys += [{"text": title, "px": px}, {"text": sub, "px": 50}]


def draft_thumbnail(folder: Path) -> tuple[Path, dict]:
    """Image 01 (draft for the owner's OK, Rule 13): 3000 x 3000 PNG in 02 Listing Images, plus its Quality Gate
    layout (frame top and bottom, product boxes, key texts) on the 1500 grid."""
    canvas = _background()
    keys: list = []
    loose = _loose(canvas)
    wreath = _wreath(canvas)
    seal = _seal(canvas, SIZE - MARGIN - 128, MARGIN + 156, 146, keys)
    chip = _chip(canvas, MARGIN - 20, MARGIN + 48, ("2 SIZES", "13.5 in door + 7 in mini"), keys)
    _band(canvas, keys)
    out = folder / "02 Listing Images" / THUMB_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    gate = {"top": MARGIN, "bottom": SIZE - BAND_H, "keys": keys, "product": [wreath, *loose, seal, chip]}
    return out, gate


def main(argv: list[str] | None = None) -> int:
    from bot.config import load_config
    from bot.images.render import gate_measure, quality_gate
    parser = argparse.ArgumentParser(description="Christmas Wreath Craft draft thumbnail (Rule 13) + Quality Gate")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    load_config()
    out, gate = draft_thumbnail(args.folder)
    problems = quality_gate(out, gate)
    m = gate_measure(out, gate)
    work = ProductFolder(args.folder).work
    work.mkdir(parents=True, exist_ok=True)
    (work / "gate_01.json").write_text(json.dumps({"measure": m, "problems": problems}, indent=2, default=str),
                                       encoding="utf-8")
    Image.open(out).convert("RGB").resize((300, 300), Image.LANCZOS).save(work / "01_at_300px.png")
    print(f"{out}\nQuality Gate: product {m['product_share']:.0%}, largest empty {m['largest_empty']:.0%}, smallest key "
          f"text {m['smallest_key_text']['px']:.0f} px -> {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
