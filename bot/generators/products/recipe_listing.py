"""Listing images for the Recipe Binder Kit, in the Brand Style (accent: sage).

Benchmark: the top-selling recipe templates and binder kits for the keyword. Ours: a 42-page binder in US Letter, A4 and Half Letter, editable in Google
Slides, shown
printed onto the owner's photos (assets/recipe-template m1-m3). Every number comes from recipe_content /
recipe_suite, so the images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import recipe_content as rc
from bot.generators.products import recipe_suite as rs
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="7D9471", accent_deep="4E6445")      # brand sage
ART = rc.ART_FOLDER
PAGES = rs.page_count()

# The Etsy text (owner: title exactly as given; bot.etsy_text checks lengths and every number)
ETSY_TITLE = ("Recipe Binder Printable Kit, Editable Google Slides Recipe Pages, 4x6 5x7 Recipe Cards, Dividers, "
              "Meal Planner, Letter A4 Half Letter")
ETSY_TAGS = ("recipe binder kit", "recipe binder", "printable recipe", "recipe cards 4x6", "recipe card 5x7",
             "recipe book", "family cookbook", "recipe pages", "recipe dividers", "kitchen printable", "meal planner",
             "editable recipe", "half letter binder")


def etsy_description() -> str:
    n_sec = len(rc.SECTIONS)
    return f"""This recipe binder printable kit turns loose recipes into a beautiful family cookbook. Type your recipes in Google Slides (free, no Canva account needed) or print the pages and write by hand on the ruled lines. Every page comes in {len(rc.PAPERS)} sizes: US Letter, A4 and Half Letter (5.5 x 8.5 in, for a mini binder).

WHAT IS INCLUDED ({PAGES} pages in each size)
- Cover, back cover, spine labels and {n_sec} divider labels
- Clickable contents, how to use and a recipe index
- {n_sec} section dividers, each in its own soft color with watercolor art: {", ".join(s.title for s in rc.SECTIONS)}
- {rc.RECIPE_STYLES} recipe page styles: with photo, classic, family recipe, family recipe story, two recipes per page, lined
- Recipe cards: 4 x 6 and 5 x 7 in, lined or with a watercolor herb frame, plus recipe swap cards, with crop marks
- Kitchen gift tags for treats you share
- Kitchen conversions, cup weights, ingredient swaps and safe cooking temperatures
- Weekly and monthly meal planners, grocery list, pantry inventory, pantry staples checklist, freezer, spice and leftovers logs, baking log, recipes to try and kitchen notes
- Party menu planner, holiday planner and guest list

HOW IT WORKS
1. Download your files and open the Thank You PDF.
2. Click a link to make your own copy of the Google Slides deck in your size, then type your recipes.
3. Print at home at 100% and file each recipe behind its divider.

This is a digital download. No physical item will be shipped."""


def page(key: str, width: int, name: str | None = None, box: tuple | None = None,
         anchors: tuple[str, ...] = ()) -> RenderTarget:
    """A page (or part of it) of the US Letter Sample."""
    return RenderTarget(name or f"page_{key}", Variant.SAMPLE, rs.marker(key), width, trim=False, box=box,
                        anchors=anchors)


COVER_PAGES = ("recipe-photo", "divider-desserts")
# m1: the open binder's two pages, measured on the 2048 px photo (TL, TR, BR, BL); the rings stay on top
COVER_CORNERS = (((440, 668), (982, 668), (982, 1430), (428, 1432)),
                 ((1068, 665), (1612, 662), (1625, 1428), (1068, 1432)))
COVER_CROP = (0.12, 0.2, 0.76)
COVER_OFFSET = 118                                      # the page footers clear the badges
TILES = (("cover", "Binder Cover"), ("contents", "Clickable Contents"), ("divider-breakfast", "8 Section Dividers"),
         ("recipe-photo", "Recipe with Photo"), ("recipe-story", "Family Recipe Story"), ("recipe-two", "Two per Page"),
         ("cards-4x6-frame", "Recipe Cards"), ("gift-tags", "Kitchen Gift Tags"), ("conversions", "Conversions"),
         ("meal-month", "Monthly Meal Planner"), ("holiday", "Holiday Planner"), ("baking", "Baking Log"))
# m2: the front card of the fanned stack (the cards overlap: measured corners, 2048 px photo), TL TR BR BL
CARD_CORNERS = ((695, 982), (1518, 1047), (1440, 1583), (582, 1492))


def card_box(card: rc.Card) -> tuple[float, float, float, float]:
    """The first card of a US Letter card sheet, as page fractions."""
    paper = rc.LETTER
    top = rs.numbers(paper)["card_top"]["cards-4x6-lined" if card is rc.CARD_4X6 else "cards-5x7-lined"]
    x0 = (paper.w - card.w) / 2
    return (x0 / paper.w, top / paper.h, (x0 + card.w) / paper.w, (top + card.h) / paper.h)


SIG_ANCHORS = ("Lemon Herb Roast Chicken", "Family", "1. Heat the oven to 425 °F. Pat the chicken dry.",
               "Dry brine overnight for extra crisp skin.")       # all at the right edge: no line crosses text


def listing_content() -> DesignedListing:
    covers = [page(k, 1500, f"cover_{k}") for k in COVER_PAGES]
    tiles = [page(k, 1100, f"tile_{k}") for k, _cap in TILES]
    sig = page("recipe-photo", 2900, "sig_recipe", anchors=SIG_ANCHORS)
    stand = page("recipe-classic", 1600, "photo_stand_page")
    card = page("cards-4x6-lined", 1600, "photo_card", box=card_box(rc.CARD_4X6))
    inside = [page(k, 1800, f"inside_{k}") for k in ("conversions", "meal-plan", "labels")]
    sizes = [page(k, 1800, f"size_{k}") for k in ("cards-4x6-lined", "cards-5x7-frame")]
    step = page("recipe-photo", 1800, "step_recipe-photo")
    lens = page("cards-4x6-frame", 5000, "lens_frame")
    close = page("cards-4x6-frame", 2600, "close_frame")
    spec = page("recipe-family", 2400, "spec_family")
    photos = (PhotoScene("photo_cover", f"{ART}/m1.jpg",
                         tuple(Placement((sum(x for x, _ in c) / 4 / 2048, sum(y for _, y in c) / 4 / 2048),
                                         f"cover_{k}", paper=rc.CREAM, margin=0.0, stretch=True, occluded=True,
                                         corners=tuple((x / 2048, y / 2048) for x, y in c))
                               for k, c in zip(COVER_PAGES, COVER_CORNERS)), crop=COVER_CROP),
              PhotoScene("photo_cards", f"{ART}/m2.jpg",
                         (Placement((0.53, 0.63), "photo_card", paper=rc.CREAM, margin=0.0, stretch=True,
                                    corners=tuple((x / 2048, y / 2048) for x, y in CARD_CORNERS)),)),
              PhotoScene("photo_stand", f"{ART}/m3.jpg",
                         (Placement((0.5, 0.5), "photo_stand_page", paper=rc.CREAM, margin=0.0, stretch=True),)))
    sections = len(rc.SECTIONS)
    slots = (
        ImageSlot("Recipe_Binder_Kit", "cover", "Recipe Binder Kit", "Printable + editable in Google Slides",
                  (("subtitle", (f"{PAGES} pages", f"{len(rc.PAPERS)} sizes", f"{sections} sections")),
                   ("photo", ("photo_cover", COVER_OFFSET)),
                   ("renders", ("photo_cover",)),
                   ("seal", (str(PAGES), "Pages")),
                   ("badges", ("Edit in Google Slides", "Letter, A4 + Half Letter")))),
        ImageSlot("Everything_Included", "included", f"{PAGES} Pages Included", "Everything included",
                  (("subtitle", ("In each of 3 sizes", "dividers", "recipes", "cards", "planners")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 4), ("tile_width", 198),
                   ("chip", f"{PAGES} pages · {len(rc.PAPERS)} sizes · {sections} sections · {rc.CARD_COUNT} cards"))),
        ImageSlot("Type_Your_Recipes", "signature", "Type or Write It", "The details",
                  (("subtitle", ("Google Slides text boxes", "ruled lines for handwriting")),
                   ("render", "sig_recipe"), ("page_width", 655),
                   ("anchor_render", "sig_recipe"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Your recipe title", "Type it in Google Slides", "Lemon Herb Roast Chicken"),
                              ("Serves, prep, cook", "And where it came from", "Family"),
                              ("Numbered directions", "Typed text sits on the rules",
                               "1. Heat the oven to 425 °F. Pat the chicken dry."),
                              ("Notes and a rating", "Tips, swaps, five stars", "Dry brine overnight for extra crisp skin."))),
                   ("renders", ("sig_recipe",)))),
        ImageSlot("Cook_From_It", "device", "Cook From It", "Instant download",
                  (("subtitle", ("Print at home", "or keep it on your tablet")),
                   ("photo", ("photo_stand", 1300, -322, -182)), ("panel_width", 700), ("renders", ("photo_stand",)),
                   ("apps", "Google Slides · any PDF reader"),
                   ("features", (("Edit in Google Slides", "Free, in your browser"),
                                 ("Print or write by hand", "Ruled lines on every page"),
                                 ("3 sizes", "US Letter, A4 + Half Letter"))))),
        ImageSlot("Kitchen_Guides", "showcase", "Guides and Planners", "Inside the binder",
                  (("subtitle", ("Conversions", "meal planner", "spine labels")),
                   ("pages", (("inside_conversions", "Kitchen Conversions", "Cups, grams, oven temps"),
                              ("inside_meal-plan", "Meal Planner", "A week of meals"),
                              ("inside_labels", "Spine + Divider Labels", "For 1, 1.5 and 2 in binders"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_conversions", "inside_meal-plan", "inside_labels")))),
        ImageSlot("Recipe_Cards", "versions", "4x6 and 5x7 Cards", "Recipe cards",
                  (("subtitle", ("Lined, herb frame or swap card", "with crop marks")),
                   ("photo", ("photo_cards", 240)), ("renders", ("photo_cards",)),
                   ("labels", ((72 + 0.5 * 1356, "4 x 6 and 5 x 7 in", "crop marks included"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Type, Print, Cook", "How it works",
                  (("subtitle", ("Instant download", "no Canva needed")),
                   ("steps", (("size_cards-4x6-lined", "Type", "In Google Slides"),
                              ("size_cards-5x7-frame", "Print", "3 sizes, at home"),
                              ("step_recipe-photo", "Cook", "File it in your binder"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("size_cards-4x6-lined", "size_cards-5x7-frame", "step_recipe-photo")))),
        ImageSlot("Close_Up", "closeup", "Watercolor Herbs", "Close-up",
                  (("subtitle", ("Painted kitchen art", "soft section colors")),
                   ("render", "close_frame"), ("lens_render", "lens_frame"), ("page_width", 590),
                   ("zoom", (0.1, 0.12, 0.6, 0.45)), ("lens", 560),
                   ("notes", (("Watercolor art", "Herbs, lemons and kitchen motifs"),
                              ("8 section colors", "One soft pastel per section"))),
                   ("renders", ("close_frame", "lens_frame")))),
        ImageSlot("Print_At_Home", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_family"), ("page_width", 520),
                   ("rows", (("Pages", f"{PAGES} in each size"),
                             ("Paper", "US Letter, A4 + Half Letter"),
                             ("Editable", "Google Slides (free)"),
                             ("Recipe pages", f"{rc.RECIPE_STYLES} styles"),
                             ("Cards", "4 x 6 and 5 x 7 in"),
                             ("Sections", f"{sections} dividers"))),
                   ("renders", ("spec_family",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{1 + len(rc.PAPERS)} files", "instant download")),
                   ("files", (("PDF", "Thank-You-For-Purchase.pdf", "Your Google Slides links"),
                              *(("PDF", rs.print_name(p), f"All {PAGES} pages, {p.label}") for p in rc.PAPERS))),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Recipe Binder Kit",
        format_kicker="Printable PDF + Google Slides",
        renders=(*covers, *tiles, sig, stand, card, *inside, *sizes, step, lens, close, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_recipe", "zoom", (0.5, 0.3)), VideoDetail("tile_recipe-photo", "pan", (0.5, 0.5))),
        highlights=(f"{PAGES} pages", f"{len(rc.PAPERS)} sizes", f"{sections} sections"),
        features=(
            Feature("pages", f"{PAGES} pages", "Dividers, recipe pages, cards, planners and guides."),
            Feature("edit", "Editable", "Type your recipes in Google Slides, then print."),
            Feature("printer", "3 sizes", "US Letter, A4 and Half Letter, plus 4 x 6 and 5 x 7 cards."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("edit", "Type", "In Google Slides."),
               Feature("printer", "Print", "US Letter or A4."),
               Feature("list", "Cook", "File it in your binder.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 3 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter, A4 and Half Letter (5.5 x 8.5 in), with 4x6 and 5x7 recipe cards.",
    )


def listing_facts() -> dict[str, int]:
    """The real counts every number in the images and the Etsy text must match (bot.etsy_text)."""
    return {"pages": PAGES, "sizes": len(rc.PAPERS), "sections": len(rc.SECTIONS), "cards": rc.CARD_COUNT,
            "section dividers": len(rc.SECTIONS), "divider labels": len(rc.SECTIONS),
            "recipe page styles": rc.RECIPE_STYLES, "styles": rc.RECIPE_STYLES, "files": 1 + len(rc.PAPERS)}
