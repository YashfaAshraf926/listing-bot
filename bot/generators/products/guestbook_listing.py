"""Listing images for the Baby Shower Guest Book (Baby's First ABC Book), in the Brand Style (accent: dusty
blue, like the matching Baby Shower Games Bundle).

Benchmark: a top-selling ABC coloring baby shower activity; top ABC guest books show 26 letter pages, a cover and a sign,
editable at best in Canva. Ours: 52 letter pages (color and write + color and draw), cover, title page, signs and
wishes pages in 3 themes, US Letter, A4, 5x7 and 4x6, editable in Google Slides, on the owner's photos (assets/baby-shower-games).
"""
from __future__ import annotations

from bot.generators.products import babyshower_art as ba
from bot.generators.products import guestbook_content as gc
from bot.generators.products import guestbook_suite as gs
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="6F87A6", accent_deep="4A5F7D")      # brand dusty blue (the matching set)
ART = gc.ART_FOLDER
PAGES, LETTER_PAGES, THEMES = gc.PAGE_COUNT, gc.LETTER_PAGES, len(gc.THEMES)
SIZES, MINI_PAGES = len(gc.PRINT_PAPERS), len(gc.pages_for(gc.CARD57))
PAPER = "FFFEFC"

ETSY_TITLE = ("Baby Shower Guest Book Printable, ABC Coloring Book, Baby's First ABC Book, Editable Google Slides, "
              "Letter A4 5x7 4x6")
ETSY_TAGS = ("baby guest book", "abc coloring book", "baby's first abc", "guest book sign",
             "baby shower activity", "alphabet coloring", "baby shower keepsake", "guest book ideas",
             "abc baby shower", "baby shower coloring", "printable guest book", "baby book abc", "shower guest book")


def etsy_description() -> str:
    return f"""This baby shower guest book is a printable ABC coloring book: each guest colors a letter and its picture, writes what it stands for and signs it, and the pages become the baby's first ABC book. It comes in {THEMES} color themes (Sage Botanical, Blush Bow and Dusty Blue Clouds) and {SIZES} sizes (US Letter, A4, 5 x 7 and 4 x 6 in), and you can personalize it free in Google Slides.

WHAT IS INCLUDED ({PAGES} pages in every theme, US Letter and A4)
- 26 color and write letter pages: a big letter and a picture to color (A is for Apple to Z is for Zeppelin), "A is for...", a wish for baby and the guest's name
- 26 color and draw letter pages: a letter to color and a frame to draw something that starts with it
- Cover and title page with the baby's name and date
- Guest book sign, 8 x 10 in, and 2 signs, 5 x 7 in
- {gc.WISH_PAGES} wishes for baby pages, a host page and a closing page
- Mini books in 5 x 7 and 4 x 6 in: the same pages without the signs ({MINI_PAGES} pages)

EDIT IT FREE IN GOOGLE SLIDES
Type the baby's name and the date on the cover, title page and signs (US Letter and A4 decks). No Canva account needed.

HOW IT WORKS
1. Download your files and open the Thank You PDF.
2. Click a link to make your own copy in Google Slides (your theme and size) and add the baby's name.
3. Print the pages at home and set them out with crayons or colored pencils.

This is a digital download. No physical item will be shipped. It matches our Baby Shower Games Bundle."""


def page(key: str, width: int, name: str | None = None, variant=Variant.SAMPLE, anchors: tuple[str, ...] = ()) -> RenderTarget:
    return RenderTarget(name or f"page_{key}", variant, gs.marker(key), width, trim=False, anchors=anchors)


TILES = (("cover", "Cover"), ("write-A", "Color and Write"), ("draw-B", "Color and Draw"), ("write-M", "26 Letters"),
         ("title", "Title Page"), ("sign", "Guest Book Sign"), ("wishes-1", "Wishes for Baby"), ("end", "The End"))
# 01 collage (Rule 13, owner Dec 2): colored, filled-in letter pages in all 3 themes around the Blush cover;
# SAMPLE = the Sage sample, "sample_blush" / "sample_blue" = the colored samples of those themes (_work)
COLLAGE_HERO = ("cover", "sample_blush")
COLLAGE = (("write-A", Variant.SAMPLE), ("write-B", "sample_blue"), ("write-D", "sample_blush"),
           ("write-C", Variant.SAMPLE), ("write-H", "sample_blue"), ("write-L", "sample_blush"),
           ("draw-A", "sample_blue"), ("write-M", Variant.SAMPLE), ("write-F", "sample_blush"))
COLLAGE_BG = "C99AA0"                   # a deep dusty rose behind the pages (no cream: Rule 13)


def collage_name(key: str, variant) -> str:
    return f"col_{getattr(variant, 'value', variant)}_{key}"


SIG_PAGE = "write-A"
SIG_ANCHORS = ("Letter A", "Adventure", "May every day be full of adventure", "Aunt Rose")
THEME_CARDS = ("theme_sage", "theme_blush", "theme_blue")
THEME_CARD_X = (0.4, 0.61, 0.81)


# m1.jpg: the blank sheet's corners and the bootie lying on it (fractions of the photo, measured Dec 2)
M1_SHEET = ((0.2277, 0.146), (0.772, 0.146), (0.772, 0.862), (0.2277, 0.862))
M1_BOOTIE = ((0.22, 0.12), (0.296, 0.12), (0.318, 0.18), (0.318, 0.212), (0.307, 0.245), (0.283, 0.265),
             (0.248, 0.272), (0.22, 0.272))
TILE_THEMES = ("sample_blush", Variant.SAMPLE, "sample_blue", "sample_blush", "sample_blue", Variant.SAMPLE, "sample_blush", "sample_blue")   # 02: the tiles in all 3 themes (colorful, owner Dec 2)


def listing_content() -> DesignedListing:
    hero = page(COLLAGE_HERO[0], 3300, collage_name(*COLLAGE_HERO), COLLAGE_HERO[1])
    collage = [page(k, 1900, collage_name(k, v), v) for k, v in COLLAGE]
    tiles = [page(k, 1400, f"tile_{k}", v) for (k, _cap), v in zip(TILES, TILE_THEMES)]
    sig = page(SIG_PAGE, 3400, "sig_page", anchors=SIG_ANCHORS)
    sign = page("sign", 1600, "photo_sign_page")
    desk = page("draw-B", 1600, "photo_desk_page")
    inside = [page(k, 2700, f"inside_{k}") for k in ("title", "how", "wishes-1")]
    themes = [page("write-B", 1500, "theme_sage"), page("write-B", 1500, "theme_blush", "blush"),
              page("write-B", 1500, "theme_blue", "blue")]
    steps = [page(k, 1800, f"step_{k}") for k in ("cover", "write-C", "end")]
    lens = page("write-A", 5000, "lens_page")
    close = page("write-A", 2800, "close_page")
    spec = page("cover", 2400, "spec_cover")
    photos = (PhotoScene("photo_desk", f"{ART}/m1.jpg",
                         (Placement((0.6, 0.5), "photo_desk_page", paper=PAPER, margin=0.0, stretch=True,
                                    # measured sheet corners: the bootie and its shadow lie on the top-left corner
                                    corners=M1_SHEET, occluded=True, keep=M1_BOOTIE),)),
              PhotoScene("photo_themes", f"{ART}/m2.jpg",
                         tuple(Placement((x, 0.5), name, paper=PAPER, margin=0.03, roi=(x - 0.1, 0.32, x + 0.1, 0.69))
                               for x, name in zip(THEME_CARD_X, THEME_CARDS)), crop=(0.253, 0.0, 1.0)),
              PhotoScene("photo_sign", f"{ART}/m3.jpg",
                         (Placement((0.5, 0.5), "photo_sign_page", paper=PAPER, margin=0.0, stretch=True),),
                         crop=(0.0, 0.18, 1.0)))
    slots = (
        ImageSlot("Baby_Shower_Guest_Book", "cover", "Baby Shower Guest Book", "",
                  (("no_kicker", True),
                   ("collage", brand.collage(hero.name, tuple(t.name for t in collage), COLLAGE_BG, "F3D8D8",
                                              ("3 Color Themes", "Edit in Google Slides"))),
                   ("renders", (hero.name, *(t.name for t in collage))),
                   ("seal", ("ABC", "Book")),
                   ("badges", ("3 Color Themes", "Edit in Google Slides")))),
        ImageSlot("Everything_Included", "included", f"{PAGES} Pages Included", "Everything included",
                  (("subtitle", ("52 letter pages", "signs", "wishes pages")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 4), ("tile_width", 320), ("col_gap", 22), ("grid_top", 394), ("grid_bottom", 150),
                   ("chip", f"{PAGES} pages · {THEMES} themes · {SIZES} sizes · Google Slides"))),
        ImageSlot("Color_A_Letter", "signature", "Color a Letter", "The details",
                  (("subtitle", ("Every guest makes a page", "of the baby's first book")),
                   ("render", "sig_page"), ("page_width", 760),
                   ("anchor_render", "sig_page"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("A page for every letter", "52 pages, 2 styles", "Letter A"),
                              ("A is for...", "Guests fill in a word", "Adventure"),
                              ("A wish for baby", "Room for a long wish", "May every day be full of adventure"),
                              ("Signed by the guest", "A keepsake from everyone", "Aunt Rose"))),
                   ("renders", ("sig_page",)))),
        ImageSlot("At_The_Shower", "device", "At the Shower", "Instant download",
                  (("subtitle", ("Print at home", "set out crayons")),
                   ("photo", ("photo_desk", 1300, -250, -182)), ("panel_width", 740), ("renders", ("photo_desk",)),
                   ("apps", "Google Slides · any PDF reader"),
                   ("features", (("Edit in Google Slides", "The baby's name and date"),
                                 ("2 page styles", "Color and write, color and draw"),
                                 ("4 sizes", "US Letter, A4, 5x7, 4x6"))))),
        ImageSlot("Make_The_Book", "showcase", "Make the Book", "Inside",
                  (("subtitle", ("Title page", "host page", "wishes pages")),
                   ("pages", (("inside_title", "Title Page", "The baby's name"),
                              ("inside_wishes-1", "Wishes for Baby", f"{gc.WISH_PAGES} pages"))),
                   ("page_width", 640), ("top", 400), ("raise", 0),
                   ("renders", ("inside_title", "inside_wishes-1")))),
        ImageSlot("Three_Themes", "versions", "3 Color Themes", "Choose your look",
                  (("subtitle", ("Matches our games bundle", "every page in all 3 themes")),
                   ("photo", ("photo_themes", 150)), ("renders", ("photo_themes",)),
                   ("labels", ((72 + 0.5 * 1356, "Sage, Blush or Dusty Blue", "every page in all 3 themes"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Edit, Print, Color", "How it works",
                  (("subtitle", ("Instant download", "no Canva needed")),
                   ("steps", (("step_cover", "Edit", "The baby's name"),
                              ("step_write-C", "Print", "4 sizes, at home"),
                              ("step_end", "Color", "Then bind the book"))),
                   ("render_height", 560), ("render_max_width", 360), ("fill", True), ("row_side", 72),
                   ("renders", ("step_cover", "step_write-C", "step_end")))),
        ImageSlot("Close_Up", "closeup", "Big Letters to Color", "Close-up",
                  (("subtitle", ("Bold outlines", "easy for every guest")),
                   ("render", "close_page"), ("lens_render", "lens_page"), ("page_width", 640), ("notes_low", True),
                   ("zoom", (0.1, 0.1, 0.6, 0.5)), ("lens", 560),
                   ("notes", (("Bold outline letters", "Upper and lower case"),
                              ("Watercolor details", "In every theme"))),
                   ("renders", ("close_page", "lens_page")))),
        ImageSlot("Sizes_And_Details", "specs", "Sizes and Details", "Print at home",
                  (("subtitle", ("Instant download", "print as many as you need")),
                   ("render", "spec_cover"), ("page_width", 520),
                   ("rows", (("Pages", f"{PAGES} per theme"), ("Letter pages", f"{LETTER_PAGES}, with pictures"),
                             ("Themes", "Sage, Blush, Dusty Blue"), ("Paper", "Letter, A4, 5x7, 4x6"),
                             ("Signs", "8 x 10 + 5 x 7 in"), ("Editable", "Google Slides (free)"))),
                   ("renders", ("spec_cover",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{1 + THEMES} files", "instant download")),
                   ("files", (("PDF", "Thank-You-For-Purchase.pdf", "Your 6 Google Slides links"),
                              *(("ZIP", gs.zip_name(t), f"{t.label}: 4 sizes") for t in gc.THEMES))),
                   ("badges", ()), ("list_fill", True))),
    )
    theme = gc.BY_THEME["blush"]                      # 02-10 on the hero theme's frame (rich style, owner Dec 2)
    slots = brand.rich(slots, ba.prepare()[f"{theme.key}:frame"], theme.wash, "F3D8D8")
    return DesignedListing(
        rich=True, bundle=True,                                    # Rule 13: rich collage thumbnail (owner, Dec 1)
        title="Baby Shower Guest Book",
        format_kicker="Printable PDF + Google Slides",
        renders=(hero, *collage, *tiles, sig, sign, desk, *inside, *themes, *steps, lens, close, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_page", "zoom", (0.5, 0.3)), VideoDetail("tile_write-A", "pan", (0.5, 0.5))),
        highlights=(f"{PAGES} pages", f"{LETTER_PAGES} letter pages", f"{THEMES} themes"),
        features=(Feature("pages", f"{LETTER_PAGES} letter pages", "A letter and a picture to color, or draw."),
                  Feature("edit", "Editable", "The baby's name and date in Google Slides."),
                  Feature("printer", f"{SIZES} sizes", "US Letter, A4, 5 x 7 and 4 x 6 in, 3 color themes.")),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("edit", "Edit", "In Google Slides."), Feature("printer", "Print", "US Letter or A4."),
               Feature("list", "Color", "Then bind the book.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 3 themes, 2 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter, A4, 5 x 7 and 4 x 6 in; signs 8 x 10 and 5 x 7 in.",
    )


def listing_facts() -> dict[str, int]:
    return {"pages": PAGES, "letter pages": LETTER_PAGES, "themes": THEMES, "sizes": SIZES, "pictures": 26,
            "files": 1 + THEMES, "wishes pages": gc.WISH_PAGES}
