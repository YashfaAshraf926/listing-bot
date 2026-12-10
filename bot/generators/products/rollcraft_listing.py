"""Christmas Paper Roll Craft listing images: the draft thumbnail (Rule 13), built on the Rule 15 model's layout.

Model (a top seller for the keyword, with proven sales): a deep red title band with a count seal and two version
chips, a row of finished rolls on a table, and the colored vs black-and-white sheets below. Ours follows that
composition with only our own art: the owner's m1 table photo, our 12 real finished rolls (rollcraft_art renders of
the real wraps and heads) and our real PDF pages (Santa, colored and black & white). Every number is from
rollcraft_content. Drawn at 3000 px (2x the 1500 px design grid).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import rollcraft_art as ra
from bot.generators.products import rollcraft_content as rc
from bot.layout import ProductFolder

S = 2                                  # 1500 px design grid -> 3000 px file
SIZE = 1500
MARGIN = 72
BAND_H = 350
RED = (200, 22, 38)                    # bright Christmas red (the model's mood), pops at 300 px
RED_DEEP = (128, 12, 24)
GOLD = (214, 172, 92)
CREAM = (251, 245, 234)
BACK = ("mrs-claus", "elf", "reindeer", "penguin", "angel", "mouse")            # raised row
FRONT = ("snowman", "gingerbread", "santa", "polar-bear", "nutcracker", "christmas-tree")
BACK_W, FRONT_W = 104, 110             # roll (cylinder) widths on the 1500 grid
RISER_TOP = BAND_H + 12                 # the tallest back roll's top
FRONT_DROP = 100                       # front row tops sit this far below the back row tops (staggered rows)
SHEET_W = 600                          # each Santa sheet: about 45% of the image width (owner, Dec 4)
SHEET_CROP = (0.05, 0.133, 0.955, 0.902)   # the page area with the head, the finished-look card and the wrap
STRIP = (0.808, 0.497, 0.847, 0.894)   # the GLUE HERE strip on a craft page (page fractions)
SHEET_TUCK = 74                        # the sheets lie in front of the front rolls' bases
THUMB_NAME = "01_Christmas_Paper_Roll_Craft.png"
ROLL_PX = 420                          # cylinder width of rollcraft_art.roll_png


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / name), size * S)


def _xy(*v: float) -> tuple[int, ...]:
    return tuple(round(x * S) for x in v)


def _background() -> Image.Image:
    photo = ra.photo("m1")
    side = min(photo.size)
    photo = photo.crop(((photo.width - side) // 2, photo.height - side, (photo.width + side) // 2, photo.height))
    return photo.resize((SIZE * S, SIZE * S), Image.LANCZOS)


def _seal(canvas: Image.Image, cx: float, cy: float, r: float, keys: list) -> None:
    """A scalloped gold + cream seal: the character count (true: len(CHARACTERS))."""
    import math
    d = ImageDraw.Draw(canvas)
    pts = []
    for k in range(360):
        a = math.radians(k)
        rr = r * (1 + 0.045 * math.cos(16 * a))
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    d.polygon(pts, fill=GOLD)
    d.ellipse(_xy(cx - r * .9, cy - r * .9, cx + r * .9, cy + r * .9), fill=CREAM)
    d.text(_xy(cx, cy - 24), str(len(rc.CHARACTERS)), font=_font("Rubik-Bold.ttf", 120), fill=RED, anchor="mm")
    d.text(_xy(cx, cy + 56), "CHARACTERS", font=_font("Rubik-Bold.ttf", 29), fill=RED_DEEP, anchor="mm")
    d.text(_xy(cx, cy + 88), "INCLUDED", font=_font("Rubik-Bold.ttf", 28), fill=RED_DEEP, anchor="mm")
    keys += [{"text": str(len(rc.CHARACTERS)), "px": 120}, {"text": "CHARACTERS", "px": 29}, {"text": "INCLUDED", "px": 28}]


def _chip(canvas: Image.Image, x: float, y: float, h: float, icon: Image.Image | None, text: str, keys: list) -> float:
    """A rounded cream chip with an optional icon; returns its right edge (design px)."""
    d = ImageDraw.Draw(canvas)
    f = _font("Rubik-Bold.ttf", 29)
    tw = d.textlength(text, font=f) / S
    iw = h * .82 if icon else 0
    w = 24 + iw + (12 if icon else 0) + tw + 24
    d.rounded_rectangle(_xy(x, y, x + w, y + h), radius=h * S / 2, fill=CREAM)
    if icon:
        ic = icon.copy()
        ic.thumbnail((round(iw * S), round(h * .82 * S)), Image.LANCZOS)
        canvas.paste(ic, (round((x + 24) * S), round((y + (h - ic.height / S) / 2) * S)), ic)
    d.text(_xy(x + 24 + iw + (12 if icon else 0), y + h / 2), text, font=f, fill=RED_DEEP, anchor="lm")
    keys.append({"text": text, "px": 29})
    return x + w


def _band(canvas: Image.Image, keys: list) -> None:
    d = ImageDraw.Draw(canvas)
    d.rectangle(_xy(0, 0, SIZE, BAND_H), fill=RED)
    d.rectangle(_xy(0, BAND_H - 8, SIZE, BAND_H), fill=GOLD)
    _seal(canvas, MARGIN + 135, BAND_H / 2 - 4, 135, keys)
    left = MARGIN + 300
    d.text(_xy(left, 34), "Christmas", font=_font("PlaywriteUSTrad-Regular.ttf", 64), fill=(255, 226, 160), anchor="lt")
    d.text(_xy(left, 128), "PAPER ROLL CRAFT", font=_font("Rubik-Bold.ttf", 92), fill=(255, 255, 255), anchor="lt")
    keys += [{"text": "Christmas", "px": 64}, {"text": "PAPER ROLL CRAFT", "px": 92}]
    x = _chip(canvas, left, 252, 70, ra.head_piece(rc.BY_KEY["santa"], False), "COLORED", keys)
    x = _chip(canvas, x + 16, 252, 70, ra.head_piece(rc.BY_KEY["santa"], True), "BLACK & WHITE", keys)
    _chip(canvas, x + 16, 252, 70, None, "+ DIY PAGE", keys)


def _roll(key: str, width: float, bw: bool = False) -> Image.Image:
    roll = Image.open(ra.roll_png(key, bw))
    scale = width * S / ROLL_PX
    return roll.resize((round(roll.width * scale), round(roll.height * scale)), Image.LANCZOS)


def _riser(canvas: Image.Image, top: float, bottom: float) -> None:
    """A painted cream riser (the raised step for the back row), with a soft shadow on the table."""
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle(_xy(30, top + 10, SIZE - 30, bottom + 18), fill=(40, 22, 10, 120))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 * S)))
    d = ImageDraw.Draw(canvas)
    d.rectangle(_xy(36, top, SIZE - 36, top + 16), fill=(246, 238, 224))              # top surface
    d.rectangle(_xy(36, top + 16, SIZE - 36, bottom), fill=(226, 212, 190))           # front face
    d.rectangle(_xy(36, top + 14, SIZE - 36, top + 18), fill=GOLD)                    # gold edge


def _rolls(canvas: Image.Image) -> tuple[float, float]:
    """The 12 finished rolls in two staggered rows: 6 raised at the back, 6 in front, each front roll standing in
    the gap between two back rolls so every face and most of every body shows. Returns (top, front baseline)."""
    back = [_roll(k, BACK_W) for k in BACK]
    front = [_roll(k, FRONT_W) for k in FRONT]
    span = SIZE - 2 * MARGIN
    step = (span - max(i.width for i in front) / S) / 5.5             # 6 back + 6 front, half a step apart
    back_base = RISER_TOP + max(i.height for i in back) / S
    front_base = RISER_TOP + FRONT_DROP + max(i.height for i in front) / S
    _riser(canvas, back_base - 8, front_base - 40)
    for imgs, offset, base in ((back, 0.0, back_base + 6), (front, 0.5, front_base)):
        for i, img in enumerate(imgs):
            cx = MARGIN + front[0].width / S / 2 + (i + offset) * step
            canvas.alpha_composite(img, (round(cx * S - img.width / 2), round(base * S - img.height)))
    return RISER_TOP, front_base


def _page_image(pdf: Path, index: int, width_px: int) -> Image.Image:
    import pymupdf as fitz
    with fitz.open(pdf) as doc:
        page = doc[index]
        pix = page.get_pixmap(dpi=round(width_px / (page.rect.width / 72)))
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _callout_chip(img: Image.Image, right: float, cy: float, text: str, px: int) -> None:
    """A red pill with an arrow pointing right (at a page's glue strip), drawn on a page image (its own px)."""
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(FONTS_DIR / "Rubik-Bold.ttf"), px)
    tw = d.textlength(text, font=f)
    h = px * 1.75
    x1 = right - h * .55
    x0 = x1 - tw - h * .9
    d.rounded_rectangle((x0, cy - h / 2, x1, cy + h / 2), radius=h / 2, fill=RED, outline=GOLD, width=max(2, px // 9))
    d.polygon([(x1 - 2, cy - h * .32), (right, cy), (x1 - 2, cy + h * .32)], fill=RED)
    d.text(((x0 + x1) / 2, cy), text, font=f, fill=(255, 255, 255), anchor="mm")


def sheet_image(pdf: Path, key: str, width: float, glue_px: int | None = None) -> Image.Image:
    """A real craft page cropped to its head, finished-look card and body wrap (RGBA, ``width`` design px wide);
    with glue_px, a GLUE HERE callout (that many design px) points at the page's glue strip."""
    from bot.generators.products.rollcraft_suite import page_number
    x0, y0, x1, y1 = SHEET_CROP
    full_w = round(width * S / (x1 - x0))
    page = _page_image(pdf, page_number(key) - 1, full_w)
    W, H = page.size
    sheet = page.crop((round(x0 * W), round(y0 * H), round(x1 * W), round(y1 * H))).convert("RGBA")
    if glue_px:
        sx0, sy0, _sx1, sy1 = STRIP
        _callout_chip(sheet, (sx0 - x0) * W - 6 * S, (sy0 + (sy1 - sy0) * .62 - y0) * H, "GLUE HERE", glue_px * S)
    return sheet


def _sheets(canvas: Image.Image, pdf: Path, top: float, keys: list) -> list[tuple[float, float, float, float]]:
    """The real Santa pages (colored left, black & white right), each about 45% of the image width, slightly
    tilted, lying in front of the rolls: the head topper, the body wrap and the GLUE HERE strip."""
    boxes = []
    for key, cx, angle in (("santa", SIZE / 2 - 345, 2.5), ("santa-bw", SIZE / 2 + 345, -2.5)):
        sheet = sheet_image(pdf, key, SHEET_W, glue_px=28)
        rot = sheet.rotate(angle, resample=Image.BICUBIC, expand=True)
        x, y = round(cx * S - rot.width / 2), round(top * S)
        shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        shadow.paste((20, 10, 5, 140), (x + 8 * S, y + 12 * S), rot.getchannel("A"))
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12 * S)))
        canvas.alpha_composite(rot, (x, y))
        boxes.append((x / S, y / S, (x + rot.width) / S, (y + rot.height) / S))
    keys.append({"text": "GLUE HERE", "px": 28})
    return boxes


def draft_thumbnail(folder: Path) -> tuple[Path, dict]:
    """Image 01 (draft for the owner's OK, Rule 13): 3000 x 3000 PNG in 02 Listing Images, plus its Quality Gate
    layout (title block, product boxes, key texts) on the 1500 grid."""
    layout = ProductFolder(folder)
    pdf = layout.blank_dir / "Christmas-Paper-Roll-Craft-US-Letter.pdf"
    if not pdf.is_file():
        raise FileNotFoundError(f"Build the PDFs first: {pdf}")
    canvas = _background().convert("RGBA")
    top, front_base = _rolls(canvas)
    keys: list = []
    sheet_boxes = _sheets(canvas, pdf, front_base - SHEET_TUCK, keys)
    if max(b[3] for b in sheet_boxes) > SIZE - 14:
        raise ValueError("Thumbnail: the Santa sheets run off the bottom edge")
    _band(canvas, keys)
    out = folder / "02 Listing Images" / THUMB_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out)
    gate = {"top": BAND_H, "bottom": SIZE, "keys": keys,
            "product": [(MARGIN, top, SIZE - MARGIN, front_base), *sheet_boxes]}
    return out, gate


# --- images 02-10 (Brand Style, accent: cranberry), rendered after the owner's OK (Rule 13) -----------
def page(key: str, width: int, name: str):
    from bot.generators.products import rollcraft_suite as rs
    from bot.generators.xlsx_gen import Variant
    from bot.images.content import RenderTarget
    return RenderTarget(name, Variant.SAMPLE, rs.marker(key), width, trim=False)


TILES = (("santa", "Santa"), ("mrs-claus", "Mrs. Claus"), ("elf", "Elf"), ("snowman", "Snowman"),
         ("reindeer", "Reindeer"), ("penguin", "Penguin"), ("gingerbread", "Gingerbread"), ("polar-bear", "Polar Bear"),
         ("angel", "Angel"), ("nutcracker", "Nutcracker"), ("mouse", "Mouse"), ("christmas-tree", "Christmas Tree"),
         ("santa-bw", "Black & White"), ("diy", "Design Your Own"), ("contents", "Clickable Contents"))


def listing_content():
    from bot.generators.products import rollcraft_suite as rs
    from bot.images import brand
    from bot.images.content import DesignedListing, Feature, ImageSlot, Shot, VideoDetail
    n, pages = len(rc.CHARACTERS), rs.page_count()
    tiles = [page(k, 1500, f"tile_{k}") for k, _cap in TILES]
    inside = [page(k, 1800, f"inside_{k}") for k in ("contents", "howto", "diy")]
    color, bw = page("santa", 2200, "compare_color"), page("santa-bw", 2200, "compare_bw")
    close, lens = page("gingerbread", 2400, "close_gingerbread"), page("gingerbread", 6400, "lens_gingerbread")
    spec_page = page("snowman", 2400, "spec_snowman")
    slots = (
        ImageSlot("Christmas_Paper_Roll_Craft", "cover", "Christmas Paper Roll Craft", "Printable PDF",
                  (("subtitle", (f"{n} characters", "colored + black & white", "design your own")),
                   ("render", "tile_santa"), ("renders", ("tile_santa",)),
                   ("seal", (str(n), "Characters")), ("badges", ("US Letter + A4", "Colored + B&W")))),
        ImageSlot("Everything_Included", "included", f"{n} Characters Included", "Everything included",
                  (("subtitle", (f"{n} colored", f"{n} black & white", "a DIY page", "how-to")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 5), ("tile_width", 196), ("chip", f"{pages} pages · US Letter + A4"))),
        ImageSlot("Print_Cut_Wrap", "signature", "Print, Cut and Wrap", "Ready to print",
                  (("subtitle", ("True-size pieces", "fits a standard roll")),
                   ("render", "compare_color"), ("renders", ("compare_color",)),
                   ("notes", (("Print at 100%", "US Letter or A4"), ("Cut + wrap", "Glue strip marked"),
                              ("Add the head", "On the dotted guide"))))),
        ImageSlot("Color_Them_In", "device", "Color Them In", "Black & white version",
                  (("subtitle", ("Every character to color",)), ("render", "compare_bw"), ("renders", ("compare_bw",)),
                   ("apps", "Home printer · crayons or markers"),
                   ("features", (("Colored", f"All {n} ready to print"), ("Black & white", f"All {n} to color"),
                                 ("Design your own", "A blank head + wrap"))))),
        ImageSlot("Inside_The_PDF", "showcase", "Contents, How-To and DIY", "Inside the PDF",
                  (("subtitle", ("Tap a character", "jump to its page")),
                   ("pages", (("inside_contents", "Clickable Contents", "A button for every page"),
                              ("inside_howto", "How-To Page", "Steps, supplies, tips"),
                              ("inside_diy", "Design Your Own", "A blank head + wrap"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_contents", "inside_howto", "inside_diy")))),
        ImageSlot("Colored_And_BW", "versions", "Colored or Black & White", "Two versions",
                  (("subtitle", ("Ready to print", "or ready to color")),
                   ("render", "compare_color"), ("renders", ("compare_color", "compare_bw")))),
        ImageSlot("How_It_Works", "steps", "Print, Wrap, Play", "How it works",
                  (("subtitle", ("Print", "cut", "wrap", "glue")),
                   ("steps", (("inside_contents", "Pick a character", "Tap its button"),
                              ("tile_santa", "Print + cut", "Head + body wrap"),
                              ("inside_howto", "Wrap + glue", "Head on the guide"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("inside_contents", "tile_santa", "inside_howto")))),
        ImageSlot("Close_Up", "closeup", "Hand-Painted Detail", "Close-up",
                  (("subtitle", ("Watercolor characters", "clear cut lines")),
                   ("render", "close_gingerbread"), ("lens_render", "lens_gingerbread"), ("page_width", 560),
                   ("zoom", (0.1, 0.1, 0.5, 0.4)), ("lens", 560),
                   ("notes", (("True size", "Print at 100%"), ("Glue strip marked", "No guessing"))),
                   ("renders", ("close_gingerbread", "lens_gingerbread")))),
        ImageSlot("Print_And_Use", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_snowman"), ("page_width", 520),
                   ("rows", (("Characters", f"{n}, colored + black & white"), ("Extra", "Design-your-own page"),
                             ("Paper", "US Letter + A4"), ("Pages", f"{pages} per PDF"),
                             ("Fits", f"Rolls about 4 to {rc.ROLL_H} in tall"),
                             ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_snowman",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(rs.BUYER_FILES)} files", "instant download")),
                   ("files", tuple(("PDF", rs.print_name(p), f"All {pages} pages, {p.label}") for p in rc.PAPERS)),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Christmas Paper Roll Craft",
        format_kicker="Printable PDF · US Letter + A4",
        renders=(*tiles, *inside, color, bw, close, lens, spec_page),
        identity=brand.identity(accent=rc.CRANBERRY, accent_deep=rc.CRANBERRY_DEEP),
        slots=slots,
        video_details=(VideoDetail("tile_santa", "zoom", (0.5, 0.5)), VideoDetail("inside_contents", "pan", (0.5, 0.5))),
        highlights=(f"{n} Christmas characters", "colored + black & white", "design-your-own page"),
        features=(Feature("pages", f"{n} characters", "Head topper + body wrap for each, true size."),
                  Feature("printer", "US Letter + A4", "Print at home at 100%."),
                  Feature("edit", "Colored + B&W", "Ready to print or ready to color, plus a DIY page.")),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("printer", "Print", "Print on cardstock at 100%."),
               Feature("edit", "Cut + wrap", "Cut the pieces, wrap the roll, glue the strip."),
               Feature("list", "Play", "Glue on the head and line them up.")),
        apps=("PDF",),
        compat_note="Printable PDF  ·  Instant download",
    )
