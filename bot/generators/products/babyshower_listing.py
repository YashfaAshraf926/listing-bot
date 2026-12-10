"""Listing images for the Baby Shower Games Printable Bundle, in the Brand Style (accent: dusty blue).

Benchmark: a top-selling baby shower games bundle (studied through the official Etsy API). Ours: 60 games + 12 signs in 3 color themes, US Letter
and A4, editable in Google Slides, shown printed onto the owner's photos (assets/baby-shower-games m1-m4). Every
number comes from babyshower_content, so the images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import babyshower_art as ba
from bot.generators.products import babyshower_content as bc
from bot.generators.products import babyshower_suite as bs
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="6F87A6", accent_deep="4A5F7D")      # brand dusty blue
ART = bc.ART_FOLDER
GAMES, SIGNS, THEMES = bc.GAME_COUNT, bc.SIGN_COUNT, len(bc.THEMES)
PAPER = "FFFEFC"

ETSY_TITLE = ("Baby Shower Games Printable Bundle, 60 Baby Shower Games, Pass the Bottle, Bingo, Who Knows Mommy "
              "Best, Gender Neutral, A4 Letter")
ETSY_TAGS = ("baby shower games", "baby shower bundle", "baby shower game", "pass the bottle", "baby shower bingo",
             "who knows mommy", "baby shower trivia", "baby predictions", "baby sprinkle game", "gender neutral game",
             "baby shower activity", "printable games", "shower game bundle")


def etsy_description() -> str:
    return f"""These baby shower games printable sheets are ready to print at home or edit for free in Google Slides. You get {GAMES} games and {SIGNS} signs in {THEMES} color themes (Sage Botanical, Blush Bow and Dusty Blue Clouds), each in US Letter and A4, with answer keys and a host guide.

WHAT IS INCLUDED (in every theme and size)
- {GAMES} printable games: picture bingo ({bc.PICTURE_BINGO_CARDS} unique cards), word bingo ({bc.WORD_BINGO_CARDS} cards), find the guest bingo, gift bingo, baby trivia, true or false, nursery rhyme and lullaby quizzes, baby emoji quiz, guess the silhouette, word scrambles, 2 word searches, who knows mommy best, who knows daddy best, mommy or daddy, would she rather, guess the baby stats, pass the bottle, pass the gift story, what's in your purse, what's on your phone, guess the price, baby charades, selfie scavenger hunt, guess how many, baby predictions, advice and wishes cards, baby story fill-in, draw the baby, baby food taste test, don't say baby pins, diaper raffle tickets, seek and find and more
- {SIGNS} signs in 8 x 10 and 5 x 7 in
- Answer keys for {len(bc.KEYED)} games and a host guide with the rules of every game
- Clickable contents page

EDIT IT FREE IN GOOGLE SLIDES
Add names and prizes or change any question. No Canva account needed.

HOW IT WORKS
1. Download your files and open the Thank You PDF.
2. Click a link to make your own copy in Google Slides (your theme and size), or print the PDFs as they are.
3. Print at home at 100% and play!

This is a digital download. No physical item will be shipped."""


def page(key: str, width: int, name: str | None = None, variant=Variant.SAMPLE, anchors: tuple[str, ...] = (),
         box: tuple | None = None) -> RenderTarget:
    """A page of the US Letter Sample (Sage) or, with variant "blush"/"blue", of that theme's Blank file."""
    return RenderTarget(name or f"page_{key}", variant, bs.marker(key), width, trim=False, anchors=anchors, box=box)


TILES = (("picture-bingo-1", "Picture Bingo"), ("mommy-best", "Who Knows Mommy Best"),
         ("pass-the-bottle", "Pass the Bottle"), ("emoji-quiz", "Baby Emoji Quiz"),
         ("silhouette", "Guess the Silhouette"), ("seek-and-find", "Seek and Find"),
         ("purse", "What's in Your Purse"), ("sign-welcome", "12 Signs"))
THEME_CARDS = ("theme_sage", "theme_blush", "theme_blue")
THEME_CARD_X = (0.4, 0.61, 0.81)                # 3 of the 4 blank cards of m2 (fractions of the photo width)
# 01 collage (Rule 13, owner Dec 2): 12 real pages in all 3 themes around the Dusty Blue cover; variant
# SAMPLE = the filled Sage sample, "blush" / "blue" = those themes' print files
COLLAGE_HERO = ("cover", "blue")
COLLAGE = (("picture-bingo-1", "blush"), ("mommy-best", Variant.SAMPLE), ("emoji-quiz", "blue"),
           ("pass-the-bottle", "blush"), ("wordsearch-easy", Variant.SAMPLE), ("silhouette", "blue"),
           ("word-scramble", "blue"), ("purse", "blush"), ("baby-trivia", Variant.SAMPLE))
COLLAGE_BG = "8FA4BF"                   # a deep dusty blue behind the pages (no cream: Rule 13)


def collage_name(key: str, variant) -> str:
    return f"col_{getattr(variant, 'value', variant)}_{key}"


SIG_PAGE = "mommy-best"
SIG_ANCHORS = ("Who Knows Mommy Best?", "Aunt Rose", "Tacos", "Peonies")     # right-hand texts: no line crosses text


# m1.jpg: the blank sheet's corners and the bootie lying on it (fractions of the photo, measured Dec 2)
M1_SHEET = ((0.2277, 0.146), (0.772, 0.146), (0.772, 0.862), (0.2277, 0.862))
M1_BOOTIE = ((0.22, 0.12), (0.296, 0.12), (0.318, 0.18), (0.318, 0.212), (0.307, 0.245), (0.283, 0.265),
             (0.248, 0.272), (0.22, 0.272))
TILE_THEMES = ("blush", Variant.SAMPLE, "blue", "blush", "blue", Variant.SAMPLE, "blush", "blue")   # 02: the tiles in all 3 themes (colorful, owner Dec 2)


def listing_content() -> DesignedListing:
    hero = page(COLLAGE_HERO[0], 3300, collage_name(*COLLAGE_HERO), COLLAGE_HERO[1])
    collage = [page(k, 1900, collage_name(k, v), v) for k, v in COLLAGE]
    tiles = [page(k, 1400, f"tile_{k}", v) for (k, _cap), v in zip(TILES, TILE_THEMES)]
    sig = page(SIG_PAGE, 3400, "sig_page", anchors=SIG_ANCHORS)
    sign = page("sign-welcome", 1600, "photo_sign_page")
    desk = page("baby-trivia", 1600, "photo_desk_page")
    inside = [page(k, 2700, f"inside_{k}") for k in ("keys-1", "guide-1")]
    themes = [page("emoji-quiz", 1500, "theme_sage"), page("emoji-quiz", 1500, "theme_blush", "blush"),
              page("emoji-quiz", 1500, "theme_blue", "blue")]
    steps = [page(k, 1800, f"step_{k}") for k in ("how", "true-false", "pass-the-bottle")]
    lens = page("silhouette", 5000, "lens_page")
    close = page("silhouette", 2800, "close_page")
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
                         crop=(0.0, 0.18, 1.0)),
)
    slots = (
        ImageSlot("Baby_Shower_Games", "cover", "Baby Shower Games Printable", "",
                  (("no_kicker", True),
                   ("collage", brand.collage(hero.name, tuple(t.name for t in collage), COLLAGE_BG, "D3DEEC",
                                              ("3 Color Themes", "Edit in Google Slides"))),
                   ("renders", (hero.name, *(t.name for t in collage))),
                   ("seal", (str(GAMES), "Games")),
                   ("badges", ("3 Color Themes", "Edit in Google Slides")))),
        ImageSlot("Everything_Included", "included", f"{GAMES} Games Included", "Everything included",
                  (("subtitle", (f"{SIGNS} signs", "answer keys", "host guide")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 4), ("tile_width", 320), ("col_gap", 22), ("grid_top", 394), ("grid_bottom", 150),
                   ("chip", f"{GAMES} games · {SIGNS} signs · {THEMES} themes · US Letter + A4"))),
        ImageSlot("Edit_And_Play", "signature", "Edit, Print, Play", "The details",
                  (("subtitle", ("Every question is a text box", "big answer lines")),
                   ("render", "sig_page"), ("page_width", 760),
                   ("anchor_render", "sig_page"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Rename any game", "Edit it in Google Slides", "Who Knows Mommy Best?"),
                              ("A name on every page", "Easy to score", "Aunt Rose"),
                              ("Room to write", "Long answer lines", "Tacos"),
                              ("Edit any question", "Or keep all 15", "Peonies"))),
                   ("renders", ("sig_page",)))),
        ImageSlot("Ready_To_Play", "device", "Ready to Play", "Instant download",
                  (("subtitle", ("Print at home", "or at any print shop")),
                   ("photo", ("photo_desk", 1300, -250, -182)), ("panel_width", 740), ("renders", ("photo_desk",)),
                   ("apps", "Google Slides · any PDF reader"),
                   ("features", (("Edit in Google Slides", "Free, in your browser"),
                                 ("Answer keys", f"For {len(bc.KEYED)} games"),
                                 ("2 sizes", "US Letter + A4"))))),
        ImageSlot("Host_Guide", "showcase", "Host Made Easy", "Inside the bundle",
                  (("subtitle", ("Answer keys", "host guide", "clickable contents page")),
                   ("pages", (("inside_keys-1", "Answer Keys", f"For {len(bc.KEYED)} games"),
                              ("inside_guide-1", "Host Guide", "Rules for every game"))),
                   ("page_width", 640), ("top", 400), ("raise", 0),
                   ("renders", ("inside_keys-1", "inside_guide-1")))),
        ImageSlot("Three_Themes", "versions", "3 Color Themes", "Choose your look",
                  (("subtitle", ("Sage, blush or dusty blue", "every game in every theme")),
                   ("photo", ("photo_themes", 150)), ("renders", ("photo_themes",)),
                   ("labels", ((72 + 0.5 * 1356, "Sage, Blush or Dusty Blue", "every game in all 3 themes"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Edit, Print, Play", "How it works",
                  (("subtitle", ("Instant download", "no Canva needed")),
                   ("steps", (("step_how", "Edit", "In Google Slides"),
                              ("step_true-false", "Print", "US Letter or A4"),
                              ("step_pass-the-bottle", "Play", "With the host guide"))),
                   ("render_height", 560), ("render_max_width", 360), ("fill", True), ("row_side", 72),
                   ("renders", ("step_how", "step_true-false", "step_pass-the-bottle")))),
        ImageSlot("Close_Up", "closeup", "Watercolor Details", "Close-up",
                  (("subtitle", ("Painted art", "soft pastel pages")),
                   ("render", "close_page"), ("lens_render", "lens_page"), ("page_width", 640), ("notes_low", True),
                   ("zoom", (0.08, 0.3, 0.55, 0.62)), ("lens", 560),
                   ("notes", (("Watercolor art", "Nursery motifs in every theme"),
                              ("Soft pastel pages", "One color per game group"))),
                   ("renders", ("close_page", "lens_page")))),
        ImageSlot("Sizes_And_Details", "specs", "Sizes and Details", "Print at home",
                  (("subtitle", ("Instant download", "print as many as you need")),
                   ("render", "spec_cover"), ("page_width", 520),
                   ("rows", (("Games", f"{GAMES}"), ("Signs", f"{SIGNS}, 8 x 10 + 5 x 7 in"),
                             ("Themes", "Sage, Blush, Dusty Blue"), ("Paper", "US Letter + A4"),
                             ("Editable", "Google Slides (free)"), ("Pages", f"{bc.PAGE_COUNT} per theme"))),
                   ("renders", ("spec_cover",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{1 + THEMES} files", "instant download")),
                   ("files", (("PDF", "Thank-You-For-Purchase.pdf", "Your 6 Google Slides links"),
                              *(("ZIP", bs.zip_name(t), f"{t.label}: US Letter + A4 PDFs") for t in bc.THEMES))),
                   ("badges", ()), ("list_fill", True))),
    )
    theme = bc.BY_THEME["blue"]                      # 02-10 on the hero theme's frame (rich style, owner Dec 2)
    slots = brand.rich(slots, ba.prepare()[f"{theme.key}:frame"], theme.wash, "D3DEEC")
    return DesignedListing(
        rich=True, bundle=True,                                    # Rule 13: rich collage thumbnail (owner, Dec 1)
        title="Baby Shower Games",
        format_kicker="Printable PDF + Google Slides",
        renders=(hero, *collage, *tiles, sig, sign, desk, *inside, *themes, *steps, lens, close, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_page", "zoom", (0.5, 0.3)), VideoDetail("tile_picture-bingo-1", "pan", (0.5, 0.5))),
        highlights=(f"{GAMES} games", f"{SIGNS} signs", f"{THEMES} themes"),
        features=(Feature("pages", f"{GAMES} games", f"Plus {SIGNS} signs, answer keys and a host guide."),
                  Feature("edit", "Editable", "Change names, prizes and questions in Google Slides."),
                  Feature("printer", "2 sizes", "US Letter and A4, in 3 color themes.")),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("edit", "Edit", "In Google Slides."), Feature("printer", "Print", "US Letter or A4."),
               Feature("list", "Play", "With the host guide.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 3 themes, 2 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter and A4; signs 8 x 10 and 5 x 7 in.",
    )


def listing_facts() -> dict[str, int]:
    """The real counts every number in the images and the Etsy text must match (bot.etsy_text)."""
    return {"games": GAMES, "signs": SIGNS, "themes": THEMES, "sizes": len(bc.PAPERS), "files": 1 + THEMES,
            "pages": bc.PAGE_COUNT, "cards": bc.PICTURE_BINGO_CARDS}
