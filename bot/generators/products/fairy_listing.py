"""Fairy House Craft Bundle listing images: the draft thumbnail (Rule 13), built on the Rule 15 model's layout.

Model (a top seller for the keyword, with proven sales): a big title over two rows of finished house + fairy
pairs, a color + B&W seal top-right. Ours follows that composition with only our own art: the owner's m1 craft-table
photo, a deep forest title band with gold, the "12 Houses + 12 Fairies" seal, Colored and Black & White chips, and all
12 of our finished houses with their fairies (fairy_art renders of the real wall wraps, roof sectors and fairy
pieces) on three staggered display tiers. Every number is from fairy_content. Drawn at 3000 px (2x the 1500 grid).
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import fairy_art as fa
from bot.generators.products import fairy_content as fc
from bot.layout import ProductFolder

S = 2                                  # 1500 px design grid -> 3000 px file
SIZE = 1500
MARGIN = 72
BAND_H = 318
FOREST = (36, 74, 46)                  # deep forest band (rich, never pale), pops at 300 px
FOREST_DEEP = (22, 48, 29)
GOLD = (214, 172, 92)
CREAM = (251, 246, 234)
ROSE = (192, 88, 122)
THUMB_NAME = "01_Fairy_House_Craft.png"
ROWS = tuple(tuple(h.key for h in fc.HOUSES[i:i + 4]) for i in range(0, 12, 4))   # reading order 1-12, 4 per tier
PAIR_W = 262                           # each house + fairy pair (design px)
SHELF_FACE = 46                        # the shelf's front face: holds the numbered name labels
LABEL_H = 36
LABEL_PX = 28
SCENE_PX = 900                         # fairy_art.scene_png height
SEAL_R = 106
SEAL_C = (1170, BAND_H / 2 + 2)        # the seal; the B&W pages sit just under it, to the right
# Two real B&W pages (wall on the back page's top, the fairy on the front page), in front of everything, overlapping the
# band's bottom edge at the top-right of the photo: (page key, tilt, center). The top tier's step leaves them room.
BW_PAGES = (("rose-bw", -7, (1300, 372)), ("blueberry-bw", 8, (1312, 482)))
BW_PAGE_W = 195                        # 13% of the image width
TOP_STEP = 290                         # the top tier ends at 72 + 3 * 290 + 262 = 1204, left of the pages


def _font(name: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), round(size * S))


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


def _background() -> Image.Image:
    photo = fa.photo("m1")
    side = min(photo.size)
    photo = photo.crop(((photo.width - side) // 2, photo.height - side, (photo.width + side) // 2, photo.height))
    return photo.resize((SIZE * S, SIZE * S), Image.LANCZOS)


def _seal(canvas: Image.Image, cx: float, cy: float, r: float, keys: list) -> None:
    """A scalloped gold + cream seal: 12 HOUSES + 12 FAIRIES (true: len(HOUSES))."""
    d = ImageDraw.Draw(canvas)
    pts = []
    for k in range(360):
        a = math.radians(k)
        rr = r * (1 + 0.045 * math.cos(16 * a))
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 6 * S, y + 10 * S) for x, y in pts], fill=(10, 20, 10, 120))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8 * S)))
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .92, cy - r * .92, cx + r * .92, cy + r * .92), fill=CREAM)
    d.ellipse(_xy(cx - r * .85, cy - r * .85, cx + r * .85, cy + r * .85), outline=GOLD, width=3 * S)
    n = len(fc.HOUSES)
    bold = "Figtree-ExtraBold.ttf"
    d.text(_xy(cx, cy - 31), f"{n} HOUSES", font=_font(bold, 28), fill=FOREST_DEEP, anchor="mm")
    d.text(_xy(cx, cy + 1), "+", font=_font(bold, 34), fill=ROSE, anchor="mm")
    d.text(_xy(cx, cy + 33), f"{n} FAIRIES", font=_font(bold, 28), fill=FOREST_DEEP, anchor="mm")
    keys += [{"text": f"{n} HOUSES", "px": 28}, {"text": "+", "px": 34}, {"text": f"{n} FAIRIES", "px": 28}]


def _chip(canvas: Image.Image, x: float, y: float, h: float, icon: Image.Image | None, text: str, keys: list) -> float:
    """A rounded cream chip with an optional icon; returns its right edge (design px)."""
    d = ImageDraw.Draw(canvas)
    f = _font("Figtree-ExtraBold.ttf", 30)
    tw = d.textlength(text, font=f) / S
    iw = h * .8 if icon else 0
    w = 22 + iw + (10 if icon else 0) + tw + 24
    d.rounded_rectangle(_xy(x, y, x + w, y + h), radius=h * S / 2, fill=CREAM)
    if icon:
        ic = icon.copy()
        ic.thumbnail((round(iw * S), round(h * .86 * S)), Image.LANCZOS)
        canvas.alpha_composite(ic, (round((x + 22) * S), round((y + (h - ic.height / S) / 2) * S)))
    d.text(_xy(x + 22 + iw + (10 if icon else 0), y + h / 2), text, font=f, fill=FOREST_DEEP, anchor="lm")
    keys.append({"text": text, "px": 30})
    return x + w


def _band(canvas: Image.Image, keys: list) -> None:
    d = ImageDraw.Draw(canvas)
    d.rectangle(_xy(0, 0, SIZE, BAND_H), fill=FOREST)
    d.rectangle(_xy(0, BAND_H - 9, SIZE, BAND_H), fill=GOLD)
    left = MARGIN
    d.text(_xy(left + 2, 28), "Printable Papercraft Bundle", font=_font("CormorantGaramond-MediumItalic.ttf", 60),
           fill=(240, 205, 140), anchor="lt")
    d.text(_xy(left, 104), "FAIRY HOUSE CRAFT", font=_font("Figtree-ExtraBold.ttf", 96), fill=(255, 255, 255), anchor="lt")
    keys += [{"text": "Printable Papercraft Bundle", "px": 60}, {"text": "FAIRY HOUSE CRAFT", "px": 96}]
    rose = fc.BY_KEY["rose"]
    x = _chip(canvas, left, 226, 66, Image.open(fa.fairy_png(rose.key)), "COLORED", keys)
    x = _chip(canvas, x + 14, 226, 66, Image.open(fa.fairy_png(rose.key, True)), "BLACK & WHITE", keys)
    _chip(canvas, x + 14, 226, 66, None, "+ PROPS & PLAY MAT", keys)
    _seal(canvas, *SEAL_C, SEAL_R, keys)


def _bw_pages(canvas: Image.Image, folder: Path) -> list[tuple[float, float, float, float]]:
    """Two real black-and-white pages of the PDF (rendered by the suite), tilted in front of everything under the seal,
    each with a soft white glow so the line art stands out at 300 px. Returns their boxes (design px)."""
    boxes = []
    from bot.generators.products import fairy_suite as fs
    pages = ProductFolder(folder).work / "pages"
    for key, tilt, (cx, cy) in BW_PAGES:
        src = Image.open(pages / f"L{fs.page_number(key):02d}.png").convert("RGBA")
        w = round(BW_PAGE_W * S)
        pg = src.resize((w, round(src.height * w / src.width)), Image.LANCZOS)
        ImageDraw.Draw(pg).rectangle((0, 0, pg.width - 1, pg.height - 1), outline=(150, 150, 150, 255), width=S)
        pg = pg.rotate(tilt, Image.BICUBIC, expand=True)
        x, y = round(cx * S - pg.width / 2), round(cy * S - pg.height / 2)
        a = pg.getchannel("A")
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        glow.paste((255, 255, 255, 255), (x, y), a.filter(ImageFilter.MaxFilter(2 * 5 * S + 1)))
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sh.paste((20, 25, 20, 110), (x + 4 * S, y + 7 * S), a)
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7 * S)))
        canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4 * S)))
        canvas.alpha_composite(pg, (x, y))
        boxes.append((x / S, y / S, (x + pg.width) / S, (y + pg.height) / S))
    return boxes


def _pair(key: str, width: float) -> Image.Image:
    img = Image.open(fa.scene_png(key, height=SCENE_PX))
    scale = width * S / img.width
    return img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)


def _tier(canvas: Image.Image, y: float) -> None:
    """A cream display tier (top surface + front face + gold edge) with a soft shadow: the pairs stand on it."""
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle(_xy(24, y + 6, SIZE - 24, y + SHELF_FACE + 10), fill=(40, 22, 10, 100))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * S)))
    d = ImageDraw.Draw(canvas)
    d.rectangle(_xy(30, y - 12, SIZE - 30, y + 4), fill=(248, 241, 228))
    d.rectangle(_xy(30, y + 4, SIZE - 30, y + 4 + SHELF_FACE), fill=(222, 205, 176))
    d.rectangle(_xy(30, y + 2, SIZE - 30, y + 6), fill=GOLD)


def _label(canvas: Image.Image, cx: float, cy: float, text: str) -> tuple[float, float]:
    """A small cream name label with a gold border on the shelf face; returns its left and right edge."""
    d = ImageDraw.Draw(canvas)
    f = _font("Figtree-SemiBold.ttf", LABEL_PX)
    w = d.textlength(text, font=f) / S + 26
    d.rounded_rectangle(_xy(cx - w / 2, cy - LABEL_H / 2, cx + w / 2, cy + LABEL_H / 2), radius=LABEL_H * S / 2,
                        fill=CREAM, outline=GOLD, width=2 * S)
    d.text(_xy(cx, cy + 1), text, font=f, fill=FOREST_DEEP, anchor="mm")
    return cx - w / 2, cx + w / 2


def _pairs(canvas: Image.Image, keys_out: list) -> list[tuple[float, float, float, float]]:
    """The 12 finished houses with their fairies on three tiers (1-12 in reading order), the middle tier half a step
    to the right, each with its numbered name label on the shelf face below it. Returns each pair's box (design px)."""
    boxes = []
    step = (SIZE - 2 * MARGIN - PAIR_W) / 3.5
    top = BAND_H + 14
    number = {h.key: n for n, h in enumerate(fc.HOUSES, 1)}
    for t, keys in enumerate(ROWS):
        imgs = [_pair(k, PAIR_W) for k in keys]
        base = top + max(i.height for i in imgs) / S
        _tier(canvas, base - 10)
        edges = []
        for i, (key, img) in enumerate(zip(keys, imgs)):
            x = MARGIN + i * TOP_STEP if t == 0 else MARGIN + (i + (0.5 if t == 1 else 0)) * step
            y = base - img.height / S
            canvas.alpha_composite(img, (round(x * S), round(y * S)))
            boxes.append((x, y, x + img.width / S, base))
            text = f"{number[key]}. {fc.BY_KEY[key].name} Fairy"
            edges.append(_label(canvas, x + img.width / S / 2, base - 6 + SHELF_FACE / 2, text))
            keys_out.append({"text": text, "px": LABEL_PX})
        if any(a[1] + 6 > b[0] for a, b in zip(edges, edges[1:])) or edges[0][0] < 34 or edges[-1][1] > SIZE - 34:
            raise ValueError(f"Thumbnail: the name labels on tier {t + 1} overlap or leave the shelf")
        top = base - 6 + SHELF_FACE + 10
    return boxes


def draft_thumbnail(folder: Path) -> tuple[Path, dict]:
    """Image 01 (draft for the owner's OK, Rule 13): 3000 x 3000 PNG in 02 Listing Images, plus its Quality Gate
    layout (title block, product boxes, key texts) on the 1500 grid."""
    canvas = _background().convert("RGBA")
    keys: list = []
    boxes = _pairs(canvas, keys)
    if max(b[3] for b in boxes) + SHELF_FACE > SIZE - 24:
        raise ValueError("Thumbnail: the front tier runs off the bottom edge")
    _band(canvas, keys)
    pages = _bw_pages(canvas, folder)
    if any(b[0] < MARGIN - 1 or b[2] > SIZE - MARGIN + 1 for b in pages):
        raise ValueError("Thumbnail: a B&W preview page runs into the side margin")
    out = folder / "02 Listing Images" / THUMB_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    gate = {"top": BAND_H, "bottom": SIZE, "keys": keys, "product": boxes + pages}
    return out, gate


# --- images 02-10 (Brand Style, accent: forest), rendered after the owner's OK (Rule 13) ---------------
def page(key: str, width: int, name: str):
    from bot.generators.products import fairy_suite as fs
    from bot.generators.xlsx_gen import Variant
    from bot.images.content import RenderTarget
    return RenderTarget(name, Variant.SAMPLE, fs.marker(key), width, trim=False)


TILES = tuple((h.key, h.cottage) for h in fc.HOUSES) + (("rose-bw", "Black & White"), ("props-1", "Garden Props"),
                                                         ("mat-a", "Village Play Mat"))


def listing_content():
    from bot.generators.products import fairy_suite as fs
    from bot.images import brand
    from bot.images.content import DesignedListing, Feature, ImageSlot, Shot, VideoDetail
    n, pages, props = len(fc.HOUSES), fs.page_count(), len(fc.PROPS)
    tiles = [page(k, 1500, f"tile_{k}") for k, _cap in TILES]
    inside = [page(k, 1800, f"inside_{k}") for k in ("contents", "howto", "diy")]
    color, bw = page("rose", 2200, "compare_color"), page("rose-bw", 2200, "compare_bw")
    close, lens = page("honeybee", 2400, "close_honeybee"), page("honeybee", 6400, "lens_honeybee")
    spec_page = page("daisy", 2400, "spec_daisy")
    slots = (
        ImageSlot("Fairy_House_Craft", "cover", "Fairy House Craft", "Printable PDF",
                  (("subtitle", (f"{n} houses", f"{n} fairies", "colored + black & white")),
                   ("render", "tile_rose"), ("renders", ("tile_rose",)),
                   ("seal", (str(n), "Houses")), ("badges", ("US Letter + A4", "Colored + B&W")))),
        ImageSlot("Everything_Included", "included", f"{n} Houses + {n} Fairies", "Everything included",
                  (("subtitle", (f"{props} garden props", "play mat", "DIY page", "how-to")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 5), ("tile_width", 196), ("chip", f"{pages} pages · US Letter + A4"))),
        ImageSlot("Print_Roll_Build", "signature", "Print, Roll and Build", "Ready to print",
                  (("subtitle", ("True-size pieces", "wall, roof and fairy on one page")),
                   ("render", "compare_color"), ("renders", ("compare_color",)),
                   ("notes", (("Print at 100%", "US Letter or A4"), ("Roll the wall", "Glue strip marked"),
                              ("Cone roof", "Glue edge marked"))))),
        ImageSlot("Color_Them_In", "device", "Color Them In", "Black & white version",
                  (("subtitle", ("Every house and fairy to color",)), ("render", "compare_bw"), ("renders", ("compare_bw",)),
                   ("apps", "Home printer · crayons or markers"),
                   ("features", (("Colored", f"All {n} houses ready to print"), ("Black & white", f"All {n} to color"),
                                 ("Design your own", "A blank house, roof + fairy"))))),
        ImageSlot("Inside_The_PDF", "showcase", "Contents, How-To and DIY", "Inside the PDF",
                  (("subtitle", ("Tap a house", "jump to its page")),
                   ("pages", (("inside_contents", "Clickable Contents", "A button for every page"),
                              ("inside_howto", "How-To Page", "Steps, supplies, tips"),
                              ("inside_diy", "Design Your Own", "A blank house + fairy"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_contents", "inside_howto", "inside_diy")))),
        ImageSlot("Colored_And_BW", "versions", "Colored or Black & White", "Two versions",
                  (("subtitle", ("Ready to print", "or ready to color")),
                   ("render", "compare_color"), ("renders", ("compare_color", "compare_bw")))),
        ImageSlot("How_It_Works", "steps", "Print, Roll, Play", "How it works",
                  (("subtitle", ("Print", "cut", "roll", "glue")),
                   ("steps", (("inside_contents", "Pick a house", "Tap its button"),
                              ("tile_rose", "Print + cut", "Wall, roof + fairy"),
                              ("inside_howto", "Roll + glue", "Cone roof on top"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("inside_contents", "tile_rose", "inside_howto")))),
        ImageSlot("Close_Up", "closeup", "Hand-Painted Detail", "Close-up",
                  (("subtitle", ("Watercolor houses", "clear cut lines")),
                   ("render", "close_honeybee"), ("lens_render", "lens_honeybee"), ("page_width", 560),
                   ("zoom", (0.1, 0.1, 0.5, 0.4)), ("lens", 560),
                   ("notes", (("True size", "Print at 100%"), ("Glue strips marked", "No guessing"))),
                   ("renders", ("close_honeybee", "lens_honeybee")))),
        ImageSlot("Print_And_Use", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_daisy"), ("page_width", 520),
                   ("rows", (("Houses", f"{n} with {n} fairies"), ("Extras", f"{props} props, play mat, DIY page"),
                             ("Versions", "Colored + black & white"), ("Paper", "US Letter + A4"),
                             ("Pages", f"{pages} per PDF"), ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_daisy",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(fs.BUYER_FILES)} files", "instant download")),
                   ("files", tuple(("PDF", fs.print_name(p), f"All {pages} pages, {p.label}") for p in fc.PAPERS)),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Fairy House Craft",
        format_kicker="Printable PDF · US Letter + A4",
        renders=(*tiles, *inside, color, bw, close, lens, spec_page),
        identity=brand.identity(accent=fc.FOREST, accent_deep=fc.FOREST_DEEP),
        slots=slots,
        video_details=(VideoDetail("tile_rose", "zoom", (0.5, 0.5)), VideoDetail("inside_contents", "pan", (0.5, 0.5))),
        highlights=(f"{n} fairy houses + {n} fairies", "colored + black & white", "garden props + play mat"),
        features=(Feature("pages", f"{n} houses", "Wall, cone roof and fairy for each, true size."),
                  Feature("printer", "US Letter + A4", "Print at home at 100%."),
                  Feature("edit", "Colored + B&W", "Ready to print or ready to color, plus a DIY page.")),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("printer", "Print", "Print on cardstock at 100%."),
               Feature("edit", "Cut + roll", "Roll the wall, glue the cone roof."),
               Feature("list", "Play", "Stand the fairies and set up the village.")),
        apps=("PDF",),
        compat_note="Printable PDF  ·  Instant download",
    )
