"""Listing images for the Wedding Seating Chart Template Suite ("Burgundy Bloom" identity, Rule 3).

Benchmark (references/wedding seating chart template/analysis.md): a top seller, a flat
cream/burgundy chart on an easel with no title or badges. Ours: the owner's real venue photos (assets/seating
m1-m4, assets/thankyou/bg6) with our real renders printed onto the blank boards and cards (photo_mockup),
a big Playfair headline and badges on image 01, and alternating burgundy velvet, warm ivory and blush stone
grounds for the flat-render images. Playfair Display ("ListingSerif") + Figtree, Pinyon Script accents:
a pairing no other product uses. Every number comes from seating_content / seating_design / seating_suite.
"""
from __future__ import annotations

from bot.generators.products import seating_content as sc
from bot.generators.products import seating_design as sd
from bot.generators.products import seating_suite as ss
from bot.generators.xlsx_gen import Variant
from bot.images.content import (
    DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, ScreenRender, Shot, VideoDetail,
)
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = Identity(
    key="seating",
    accent="6E1F2F",            # burgundy (brand palette: deep wine)
    accent_deep="4A1220",
    ink="2A1E1F",
    paper="F7F1EA",             # warm ivory
    wash="EADBD3",              # blush stone
    line="D9C3B6",
    display=(FontFace("ListingSerif-Regular.ttf", 400), FontFace("ListingSerif-SemiBold.ttf", 700)),
    sans=(FontFace("Figtree-Regular.ttf", 400), FontFace("Figtree-SemiBold.ttf", 600),
          FontFace("Figtree-ExtraBold.ttf", 800)),
    video_background="4A1220",
)
SIZE = sc.SIZE_BY_KEY["18x24"]


def size_name(z: sc.Size) -> str:
    return z.key if "x" in z.key else z.key.upper()


def chart(shape: str, layout, size: str = "18x24", theme: str = "burgundy", width: int = 2400,
          name: str | None = None) -> RenderTarget:
    """One chart page of the Sample print PDF of `size`, found by its invisible marker."""
    z = sc.SIZE_BY_KEY[size]
    c = sd.chart(shape, layout, z, sc.THEME_BY_KEY[theme], sc.SAMPLE)
    stem = ss.print_name(z, sample=True).removesuffix(".pdf")
    return RenderTarget(name or f"{shape}{layout}_{size}_{theme}", stem if size != "18x24" else Variant.SAMPLE,
                        c.marker, width, trim=False)


def page(chart_: sd.Chart, source: str, name: str, width: int) -> RenderTarget:
    return RenderTarget(name, source, chart_.marker, width, trim=False)


def select_box() -> tuple[float, float, float, float]:
    """Image 09: the Table 1 guest list on the 20-table arch chart (page fractions), from the layout model."""
    c = sd.chart("arch", 20, SIZE, sc.THEMES[0], sc.SAMPLE)
    t = next(t for t in c.texts if t.role == "guests")
    widest = max(sd.text_width(n, t.font, t.size, t.variant) for n in t.lines)
    cx = t.x + t.w / 2
    return ((cx - widest / 2 - 0.12) / c.w, (t.y - 0.08) / c.h, (cx + widest / 2 + 0.12) / c.w,
            (t.y + t.h + 0.06) / c.h)


def listing_content() -> DesignedListing:
    counts = sc.TABLE_COUNTS
    burgundy = sc.THEMES[0]
    extras_stem = ss.EXTRAS_SAMPLE.removesuffix(".pdf")
    thumb = chart("arch", 30, width=2600, name="thumb_chart")
    arch_a2 = chart("arch", 20, "a2", width=2600, name="arch_a2")
    rect_a1 = chart("rect", 15, "a1", width=2600, name="rect_a1")
    grid = [chart("rect", n, width=1400, name=f"rect{n}") for n in counts] + [
        chart("rect", "alpha", width=1400, name="rectalpha")]
    colors = [chart("rect", 20, theme=t.key, width=2700, name=f"color_{t.key}") for t in sc.THEMES]
    alpha = chart("arch", "alpha", width=5400, name="alpha_big")
    arch20 = chart("arch", 20, width=2400, name="arch20")
    welcome = page(sd.welcome_sign(sc.SIZE_BY_KEY["a2"], burgundy, sc.SAMPLE),
                   ss.print_name(sc.SIZE_BY_KEY["a2"], sample=True).removesuffix(".pdf"), "welcome_a2", 2600)
    number = page(sd.table_number(12, burgundy), extras_stem, "number12", 1600)
    numbers = [page(sd.table_number(n, t), extras_stem, f"number{n}_{t.key}", 900)
               for n, t in ((1, sc.THEMES[0]), (7, sc.THEMES[1]), (18, sc.THEMES[2]), (30, sc.THEMES[0]))]
    escort_sheet = page(sd.card_sheet("escort", sc.LETTER, burgundy, sc.SAMPLE), extras_stem, "escort_sheet", 2700)
    place_sheet = page(sd.card_sheet("place", sc.LETTER, sc.THEMES[1], sc.SAMPLE), extras_stem, "place_sheet", 2700)
    cards = [page(c, "proofs", f"card_{c.theme.key}", 2000) for c in sd.proofs()]
    renders = [thumb, arch_a2, rect_a1, *grid, *colors, alpha, arch20, welcome, number, *numbers, escort_sheet,
               place_sheet, *cards]
    photos = (
        # The owner's photos (assets/seating, assets/thankyou): blank boards and cards printed with our renders
        PhotoScene("photo_thumb", "seating/m1.png.jpg", (
            Placement((.50, .40), "thumb_chart", paper=sc.PAPER, margin=0.0),), crop=(0.114, 0.079, 0.776)),
        PhotoScene("photo_arch", "seating/m2.png.jpg", (
            Placement((.50, .32), "arch_a2", paper=sc.PAPER, margin=0.0),), crop=(0.0, 0.10, 1.0)),
        PhotoScene("photo_rect", "seating/m3.png.jpg", (
            Placement((.42, .46), "rect_a1", paper=sc.PAPER, margin=0.0),), crop=(0.0, 0.12, 1.0)),
        PhotoScene("photo_table", "seating/m4.png.jpg", (
            Placement((.69, .18), "number12", paper=sc.PAPER, margin=0.0, stretch=True),
            Placement((.58, .62), "card_burgundy", paper=sc.PAPER, margin=0.0, stretch=True),)),
        PhotoScene("photo_welcome", "seating/m2.png.jpg", (
            Placement((.50, .32), "welcome_a2", paper=sc.PAPER, margin=0.0),), crop=(0.04, 0.12, 0.92)),
        PhotoScene("photo_laptop", "thankyou/bg6.jpg", (
            Placement((.50, .44), "screen_slides", mode="screen"),), crop=(0.17, 0.155, 0.66)),
    )
    screens = (ScreenRender("screen_slides", "seating/screen_slides", 1600, 1000, (
        ("sheet_render", "arch20"), ("select_box", select_box()), ("font", "Cormorant Garamond"),
        ("deck", f"Seating Chart – {SIZE.label}"),
        ("strip_renders", ("rect20", "arch20", "rect30")))),)
    n_layouts = len(counts)
    deck_count = len(ss.deck_pages())
    slots = (
        ImageSlot("Wedding_Seating_Chart", "thumb", "Wedding Seating Chart", "Burgundy floral template",
                  (("photo_render", "photo_thumb"), ("seal", (str(sc.MAX_TABLES), "Tables")),
                   ("colors", tuple(f"#{t.accent}" for t in sc.THEMES)), ("colors_label", f"{len(sc.THEMES)} Colors"),
                   ("pill", "No Canva Needed"), ("pill_sub", "Edit free in Google Slides"))),
        ImageSlot("Rectangle_Or_Arch", "shapes", "Rectangle or Arch", "Both shapes in every color and size",
                  (("left_render", "photo_arch"), ("right_render", "photo_rect"),
                   ("labels", (("Arch", "A2 shown"), ("Rectangle", "A1 shown"))))),
        ImageSlot("Six_To_Thirty_Tables", "tables", f"{counts[0]} to {counts[-1]} Tables",
                  f"Up to {sc.MAX_NAMES} guests per table  ·  plus an A–Z version",
                  (("renders", tuple(f"rect{n}" for n in counts) + ("rectalpha",)),
                   ("labels", tuple(f"{n} Tables" for n in counts) + ("A–Z Guest List",)),
                   ("count", n_layouts))),
        ImageSlot("Three_Colors", "colors", f"{len(sc.THEMES)} Color Themes", "The same florals, your wedding colors",
                  (("renders", tuple(f"color_{t.key}" for t in sc.THEMES)),
                   ("names", tuple(t.name for t in sc.THEMES)), ("swatches", tuple(f"#{t.accent}" for t in sc.THEMES)))),
        ImageSlot("Alphabetical_Chart", "alpha", "A–Z Guest List", "Every guest by last name, with the table number",
                  (("render", "alpha_big"), ("zoom", (0.055, 0.29, 0.53, 0.5)),
                   ("points", (("Last-name order", "Guests find their name fast"),
                               ("Table number beside each name", "No second chart needed"),
                               ("Script letter headings", "Elegant and easy to scan"))))),
        ImageSlot("Table_Numbers", "numbers", f"Table Numbers 1–{sc.MAX_TABLES}",
                  "4 x 6 in  ·  with matching escort cards",
                  (("photo_render", "photo_table"), ("strip", tuple(r.name for r in numbers)))),
        ImageSlot("Escort_And_Place_Cards", "cards", "Escort & Place Cards", "Print at home on US Letter or A4",
                  (("left_render", "escort_sheet"), ("right_render", "place_sheet"),
                   ("cards", tuple(f"card_{t.key}" for t in sc.THEMES)),
                   ("facts", (("10 per page", "escort cards, 3.5 x 2 in"), ("4 per page", "tent place cards"),
                              ("Crop marks", "cut and fold guides"))))),
        ImageSlot("Welcome_Sign", "welcome", "Matching Welcome Sign", "Included in every size and color",
                  (("photo_render", "photo_welcome"),)),
        ImageSlot("Edit_In_Google_Slides", "slides", "Edit Free in Google Slides", "No Canva account needed",
                  (("photo_render", "photo_laptop"),
                   ("steps", (("copy", "Make a copy", "Open your link"),
                              ("edit", "Type your guests", "One name per line"),
                              ("printer", "Download PDF", "Print at 100%"))))),
        ImageSlot("Everything_Included", "files", "Everything Included", "Instant download  ·  5 files",
                  (("files", (("PDF", ss.THANK_YOU_FILE, f"{deck_count} Google Slides links: edit free, no Canva"),
                              ("ZIP", ss.ZIP_US, "Print-ready PDFs, 18 x 24 + 24 x 36 in"),
                              ("ZIP", ss.ZIP_A, "Print-ready PDFs, A2 + A1"),
                              ("PDF", ss.EXTRAS, "Table numbers, escort + place cards"),
                              ("PDF", ss.GUIDE, "Editing, sizes, printing, seating tips"))),
                   ("sizes", tuple(size_name(z) for z in sc.SIZES)),
                   ("totals", ((str(n_layouts + 1), "chart layouts"), ("2", "shapes"), (str(len(sc.THEMES)), "colors"),
                               (str(len(sc.SIZES)), "sizes"))))),
    )
    return DesignedListing(
        title="Wedding Seating Chart Template Suite",
        format_kicker="Google Slides & Printable PDF",
        renders=tuple(renders),
        identity=IDENTITY,
        slots=slots,
        photos=photos,
        screens=screens,
        video_details=(VideoDetail("photo_thumb", "zoom", (0.5, 0.45)), VideoDetail("photo_table", "pan", (0.6, 0.4))),
        highlights=(f"{counts[0]}-{counts[-1]} tables", f"{len(sc.THEMES)} colors", "No Canva needed"),
        features=(
            Feature("pages", f"{n_layouts} table layouts + A–Z", f"{counts[0]} to {counts[-1]} tables, rectangle and arch."),
            Feature("edit", "Edit free in Google Slides", "Every word is editable; fonts are free."),
            Feature("printer", f"{len(sc.SIZES)} print sizes", "18x24, 24x36, A2 and A1."),
            Feature("list", "Matching extras", "Table numbers 1-30, welcome sign, escort and place cards."),
        ),
        included=tuple(Shot(f"color_{t.key}", t.name) for t in sc.THEMES),
        steps=(Feature("copy", "Make a copy", "Open the link and copy the Google Slides deck."),
               Feature("edit", "Edit", "Type your names and guests."),
               Feature("printer", "Print", "Download a PDF and print at a print shop.")),
        apps=("Google Slides", "18x24", "24x36", "A2", "A1"),
        compat_note="Google Slides + PDF  ·  Instant download",
        format_words="Google Slides & PDF",
    )
