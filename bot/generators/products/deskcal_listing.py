"""Listing images for the Cute Desk Calendar 2027, in the Brand Style (accent: dusty rose).

Benchmark: a top-selling pastel desk calendar listing. Ours: 39 designs (3 styles x 13 pages) in Sunday + Monday
start, 4 sizes, editable in Google Slides, shown printed onto the owner's photos (assets/cute-desk-calendar-2027-
printable m1-m4). Every number comes from deskcal_content / deskcal, so the images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import deskcal as d
from bot.generators.products import deskcal_content as dc
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="C2617F", accent_deep="6B2C4B")      # brand rose + deep plum (owner reference)
ART = dc.ART_FOLDER
PAGES = d.page_count()
DESIGNS = dc.DESIGNS
STYLES = len(dc.STYLES)
SIZES = len(dc.PAPERS)

ETSY_TITLE = ("Cute Desk Calendar 2027 Printable, 39 Pastel Designs, Editable Google Slides, Sunday and Monday Start, "
              "5x7 4x6 Letter A4")
ETSY_TAGS = ("desk calendar 2027", "cute desk calendar", "2027 calendar", "pastel calendar", "printable calendar",
             "floral calendar", "watercolor calendar", "mini calendar", "5x7 calendar", "monthly calendar",
             "editable calendar", "4x6 calendar", "calendar printable")


def etsy_description() -> str:
    return f"""This cute desk calendar 2027 is a soft pastel watercolor calendar you can print at home and edit for free in Google Slides. Choose from {DESIGNS} designs in {STYLES} styles, each in a Sunday start and a Monday start version.

WHAT IS INCLUDED ({PAGES} pages in each size)
- {STYLES} styles: Full Illustrated, Minimal Line and Floral Border
- Each style: a cover + 12 monthly pages with a watercolor painting for every month ({DESIGNS} designs)
- Every design in a Sunday start and a Monday start version
- US holidays and popular days on every month
- 2027 year at a glance (Sunday and Monday start), important dates and notes pages
- {SIZES} sizes: US Letter, A4 and the desk sizes 5 x 7 and 4 x 6 in

EDIT IT FREE IN GOOGLE SLIDES
Every day has a text box for your plans. Change the month names, holidays and notes, then print. No Canva account needed.

HOW IT WORKS
1. Download your files and open the Thank You PDF.
2. Click a link to make your copy of the Google Slides calendar in your size, and type your plans.
3. Print at home at 100% on card stock or photo paper and set it on a desk stand or easel.

This is a digital download. No physical item will be shipped."""


def page(key: str, width: int, name: str | None = None, paper: str = "letter", anchors: tuple[str, ...] = (),
         box: tuple | None = None) -> RenderTarget:
    """A page of a Sample PDF (US Letter unless `paper` says 5x7 or 4x6)."""
    variant = Variant.SAMPLE if paper == "letter" else f"sample_{paper}"
    return RenderTarget(name or f"page_{key}", variant, d.marker(key), width, trim=False, box=box, anchors=anchors)


# Image 02: 6 large tiles (2 per style), each cropped to its month name and dates (readable at full size); the crop
# keeps the same height (78 % of the page) for every style
TILE_BOX = {"full": (0, 0.2, 1, 0.98), "minimal": (0, 0.02, 1, 0.8), "floral": (0, 0.1, 1, 0.88)}
TILES = (("full-sun-may", "Full Illustrated · May"), ("minimal-sun-mar", "Minimal Line · March"),
         ("floral-sun-apr", "Floral Border · April"), ("floral-sun-jul", "Floral Border · July"),
         ("full-sun-oct", "Full Illustrated · October"), ("minimal-mon-jun", "Minimal · Monday Start"))
SIG_ANCHORS = ("January", "New Year's Day", "Dentist 9:30", "Pay rent")
# Image 01 (owner's reference layout): 4 real pages on oak stands in the owner's desk photo, back to front:
# (render, x, base y, width) on the 1500 canvas; May in front and biggest
STANDS = (("cover_card", 1010, 1040, 350), ("july_card", 50, 1100, 360), ("april_card", 200, 1145, 450),
          ("may_card", 440, 1190, 620))
BUBBLE = dict(x=1050, y=1050, size=400)
# m1: the card's visible part above the stand slot (TL, TR, BR, BL; 2048 px photo, measured)
STAND_CORNERS = ((452, 432), (1255, 432), (1283, 1538), (462, 1542))
THUMB_TITLE = "Desk Calendar 2027"                  # the full "Cute Desk Calendar 2027" touches the edges at 128 px
FLAT = ("full-sun-jan", "floral-sun-apr", "minimal-sun-jun", "full-sun-oct")       # m3: 4 cards in a row
FLAT_SEEDS = ((0.184, 0.5), (0.393, 0.5), (0.603, 0.5), (0.8125, 0.5))


def bubble() -> dict:
    """The zoom bubble: May 2027's first 4 weeks (Sunday start, as on the May page), Mother's Day marked, and a short
    leader from the May page's edge (level with that week) to the bubble's rim."""
    import math
    weeks = [[(c.day, bool(c.day) and dc.dt.date(dc.YEAR, 5, c.day).weekday() == 5) for c in wk]   # Saturdays
             for wk in dc.month_weeks(5, dc.SUNDAY, False)[:4]]
    mothers = next(day for day, name, _f in dc.month_holidays(5) if name == "Mother's Day")
    name, x, base, w = STANDS[-1]
    g = d.numbers(dc.LETTER)
    h = w / (dc.LETTER.w / dc.LETTER.h)
    head = g["dow"] * 2.3 / 72
    row = next(i for i, wk in enumerate(dc.month_weeks(5, dc.SUNDAY, False)) if any(c.day == mothers for c in wk))
    rows = len(dc.month_weeks(5, dc.SUNDAY, False))
    fy = (g["full_grid_top"] + head + (row + 0.5) * (g["full_grid_h"] - head) / rows) / dc.LETTER.h
    sx, sy = x + w, base - h + fy * h
    r = BUBBLE["size"] / 2
    cx, cy = BUBBLE["x"] + r, BUBBLE["y"] + r
    ang = math.atan2(sy - cy, sx - cx)
    tail = (round(sx), round(sy), round(cx + (r + 14) * math.cos(ang)), round(cy + (r + 14) * math.sin(ang)))
    return {**BUBBLE, "title": f"May {dc.YEAR}", "dows": "SMTWTFS", "weeks": weeks, "mark": mothers,
            "note": f"{mothers} · Mother's Day", "tail": tail}


def listing_content() -> DesignedListing:
    stand = page("full-sun-may", 1500, "stand_card", paper="5x7")
    cards = [page("full-sun-cover", 1500, "cover_card"), page("floral-sun-jul", 1500, "july_card"),
             page("floral-sun-apr", 1900, "april_card"), page("full-sun-may", 2600, "may_card")]
    tiles = [RenderTarget(f"tile_{k}", Variant.SAMPLE, d.marker(k), 1800, trim=False, box=TILE_BOX[k.split("-")[0]])
             for k, _cap in TILES]
    sig = page("full-sun-jan", 3100, "sig_month", anchors=SIG_ANCHORS)
    wall = page("minimal-sun-may", 1700, "wall_page")     # white page (the photo paper is white), short title clear of the clip
    hand = page("floral-mon-nov", 1500, "hand_card", paper="5x7")
    flat = [page(k, 1100, f"flat_{k}", paper="5x7") for k in FLAT]
    inside = [page(k, 2600, f"inside_{k}") for k in ("yag-sun", "dates")]
    steps = [page("full-sun-may", 1900, "step_type", paper="4x6"), page("floral-sun-sep", 1900, "step_print", paper="4x6"),
             page("minimal-mon-dec", 1900, "step_display", paper="4x6")]
    lens = page("full-sun-jun", 6000, "lens_month")
    close = page("full-sun-jun", 3000, "close_month")
    spec = page("minimal-mon-cover", 2200, "spec_cover")
    from bot.generators.products import deskcal_art as da
    scene = da.scene_files()
    photos = (
        PhotoScene("scene_bg", str(scene["bg"]), ()),
        PhotoScene("stand_src", str(scene["stand"]), ()),
        PhotoScene("photo_stand", f"{ART}/m1.jpg",
                   (Placement((0.42, 0.45), "stand_card", stretch=True, margin=0.0,
                              corners=tuple((x / 2048, y / 2048) for x, y in STAND_CORNERS)),),
                   crop=(0.0, 0.1, 0.9)),
        PhotoScene("photo_hand", f"{ART}/m2.jpg", (Placement((0.5, 0.42), "hand_card", stretch=True, margin=0.0),)),
        PhotoScene("photo_flat", f"{ART}/m3.jpg",
                   tuple(Placement(s, f"flat_{k}", stretch=True, margin=0.0) for k, s in zip(FLAT, FLAT_SEEDS)),
                   crop=(0.127, 0.0, 1.0)),
        PhotoScene("photo_wall", f"{ART}/m4.jpg", (Placement((0.48, 0.45), "wall_page", stretch=True, margin=0.0,
                                                             paper=dc.PAPER_WHITE),),
                   crop=(0.0, 0.12, 1.0)),
    )
    slots = (
        ImageSlot("Cute_Desk_Calendar_2027", "cover", THUMB_TITLE, "Cute pastel · printable + editable",
                  (("subtitle", (f"{DESIGNS} Designs", f"{STYLES} Styles", f"{SIZES} Sizes", "Editable")),
                   ("title_accent", "Cute"), ("no_kicker", True),
                   ("scene", ("scene_bg", 300, 300)),
                   ("stand", ("stand_src", (0, 0, 1, round((da.M1_STAND[3] - da.M1_STAND[1]) /
                                                         (da.M1_STAND[2] - da.M1_STAND[0]), 4)))),
                   ("stands", STANDS), ("bubble", bubble()),
                   ("renders", ("scene_bg", "stand_src", *(n for n, *_r in STANDS))),
                   ("seal", (str(DESIGNS), "Designs")),
                   ("badges", ("Edit in Google Slides", "Sunday + Monday Start")))),
        ImageSlot("39_Designs", "included", f"{DESIGNS} Designs Included", "Everything included",
                  (("subtitle", (f"{STYLES} styles", "cover + 12 months", "Sunday + Monday start")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 3), ("tile_width", 410), ("col_gap", 36), ("grid_top", 394), ("grid_bottom", 150),
                   ("chip", f"{DESIGNS} designs · {STYLES} styles · {SIZES} sizes · Google Slides"))),
        ImageSlot("Plan_Every_Day", "signature", "Plan Every Day", "The details",
                  (("subtitle", ("A text box in every day", "edit free in Google Slides")),
                   ("render", "sig_month"), ("page_width", 760),
                   ("anchor_render", "sig_month"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("US holidays", "Federal + popular days", "New Year's Day"),
                              ("Type your plans", "Every day has a text box", "Dentist 9:30"),
                              ("Rename anything", "Month names, holidays, notes", "January"),
                              ("Print and use", "Or write by hand", "Pay rent"))),
                   ("renders", ("sig_month",)))),
        ImageSlot("On_Your_Wall", "device", "Print at Home", "Instant download",
                  (("subtitle", ("US Letter and A4 pages", "or desk cards")),
                   ("photo", ("photo_wall", 1300, -322, -110)), ("panel_width", 700), ("renders", ("photo_wall",)),
                   ("apps", "Google Slides · any PDF reader"),
                   ("side_gap", 40),
                   ("features", (("Edit in Google Slides", "Free, in your browser"),
                                 ("Sunday or Monday start", "Both in every size"),
                                 (f"{SIZES} sizes", "Letter, A4, 5 x 7 + 4 x 6 in"),
                                 ("US holidays", "Federal + popular days"))))),
        ImageSlot("Year_Planning_Pages", "showcase", "Plan the Whole Year", "Inside the calendar",
                  (("subtitle", ("Year at a glance", "important dates", "notes")),
                   ("pages", (("inside_yag-sun", "2027 at a Glance", "Sunday + Monday start"),
                              ("inside_dates", "Important Dates", "Birthdays and plans"))),
                   ("page_width", 640), ("top", 382), ("raise", 0),
                   ("renders", ("inside_yag-sun", "inside_dates")))),
        ImageSlot("Desk_Cards", "versions", "5x7 and 4x6 Desk Cards", "Desk sizes",
                  (("subtitle", ("Set them on a stand", "or an easel")),
                   ("photo", ("photo_flat", 240)), ("renders", ("photo_flat",)),
                   ("labels", ((72 + 0.5 * 1356, "Every design, every size", "Sunday + Monday start"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Type, Print, Display", "How it works",
                  (("subtitle", ("Instant download", "no Canva needed")),
                   ("steps", (("step_type", "Type", "In Google Slides"),
                              ("step_print", "Print", f"{SIZES} sizes, at home"),
                              ("step_display", "Display", "On your desk or wall"))),
                   ("render_height", 560), ("render_max_width", 374), ("row_side", 72), ("fill", True),
                   ("renders", ("step_type", "step_print", "step_display")))),
        ImageSlot("Close_Up", "closeup", "Watercolor Months", "Close-up",
                  (("subtitle", ("A painting for every month", "soft month colors")),
                   ("render", "close_month"), ("lens_render", "lens_month"), ("page_width", 640),
                   ("zoom", (0.25, 0.06, 0.75, 0.36)), ("lens", 600), ("notes_low", True),
                   ("notes", (("13 watercolor paintings", "Cover + every month"),
                              ("12 month colors", "One soft pastel per month"))),
                   ("renders", ("close_month", "lens_month")))),
        ImageSlot("Sizes_And_Details", "specs", "Sizes and Details", "The details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_cover"), ("page_width", 520),
                   ("rows", (("Designs", f"{DESIGNS} ({STYLES} styles x 13)"),
                             ("Pages", f"{PAGES} in each size"),
                             ("Sizes", "Letter, A4, 5 x 7, 4 x 6 in"),
                             ("Week start", "Sunday + Monday"),
                             ("Editable", "Google Slides (free)"),
                             ("Holidays", "US federal + popular days"))),
                   ("renders", ("spec_cover",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{1 + SIZES} files", "instant download")),
                   ("files", (("PDF", "Thank-You-For-Purchase.pdf", "Your 4 Google Slides links"),
                              *(("PDF", d.print_name(p), f"All {PAGES} pages, {p.label}") for p in dc.PAPERS))),
                   ("badges", ()), ("list_fill", True))),
    )
    return DesignedListing(
        title=dc.PRODUCT_NAME,
        format_kicker="Printable PDF + Google Slides",
        renders=(stand, *cards, *tiles, sig, wall, hand, *flat, *inside, *steps, lens, close, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_month", "zoom", (0.5, 0.3)), VideoDetail("tile_floral-sun-apr", "pan", (0.5, 0.5))),
        highlights=(f"{DESIGNS} designs", f"{STYLES} styles", f"{SIZES} sizes"),
        features=(
            Feature("pages", f"{DESIGNS} designs", "3 styles, each a cover + 12 watercolor months."),
            Feature("edit", "Editable", "Type your plans in Google Slides, then print."),
            Feature("printer", f"{SIZES} sizes", "US Letter, A4 and 5 x 7 and 4 x 6 desk cards."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("edit", "Type", "In Google Slides."),
               Feature("printer", "Print", "Letter, A4, 5x7 or 4x6."),
               Feature("list", "Display", "On your desk.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 4 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter, A4, and 5 x 7 and 4 x 6 in desk cards.",
    )


def listing_facts() -> dict[str, int]:
    """The real counts every number in the images and the Etsy text must match (bot.etsy_text)."""
    return {"designs": DESIGNS, "styles": STYLES, "sizes": SIZES, "pages": PAGES, "files": 1 + SIZES,
            "watercolor paintings": len(dc.TONES), "month colors": len(dc.MONTHS)}
