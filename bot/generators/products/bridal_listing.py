"""Listing images for the Bridal Shower Games Bundle ("Coquette Champagne Pearl Bow", owner Dec 3, 2026).

Thumbnail 01, "Gift Box" concept (owner, Dec 3, 2026): the owner's gift box photo (giftbox-scene) full bleed and
zoomed in, our 3 real pages laid on its 3 blank sheets in perspective (front: Blush Pink Bride or Groom; middle:
Champagne Gold Picture Bingo; back left: Dusty Blue Trivia), an ivory-to-blush title band at the bottom and the
60 GAMES seal on the lid. Still compared with the Rule 15 model (a proven top seller) in
model_vs_mine.png.

Images 02-10 (after the owner's OK, Dec 3): the rich brand style on the owner's art (title-band behind every
title, collage-backdrop behind 02 and the 3 color variants of 06, the frames elsewhere), the game tables shown large
(03 Bride or Groom with callouts, 08 a lens on the Who Knows the Bride Best table), the owner's photos with our real
pages printed on them (m1 04, m2 + m3 07, m4 09) and the cut-out champagne glass on 09. The video plays on the
owner's video-backdrop. Every number comes from bridal_content, so the images only claim what the files hold.
"""
from __future__ import annotations

from pathlib import Path

from bot.generators.products import bridal_art as ra
from bot.generators.products import bridal_content as rc
from bot.images import brand
from bot.generators.xlsx_gen import Variant
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

MOOD = rc.BY_THEME["blush"]           # the model's blush + deep rose mood = our Blush Pink variant
IDENTITY = brand.identity(accent=MOOD.accent, accent_deep=MOOD.deep)
THEMES = len(rc.THEMES)
ART = rc.ART_FOLDER
BAND = "F6D9DD"                       # blush (the bottom band fades from ivory to this)
BAND_BG = "linear-gradient(180deg, rgba(255,250,244,.97) 0%, rgba(248,224,226,.97) 34%, rgba(242,203,211,.98) 100%)"
SUBTITLE = ("Printable + Editable", f"{rc.PLANNED_SIGNS} Signs + Answer Keys")

# "Gift Box" concept (owner, Dec 3, second fix round): the owner's giftbox-scene photo cropped to the square
# x 180-1780, y 300-1900 (the box fills the frame, the lid bow in the top left corner) and made at 2000 x 2000. Our 3
# pages lie exactly on its 3 blank sheets: each page is rendered flat, then warped once onto its sheet (OpenCV, one
# perspective transform per page, 100% opacity), back to front, so table text and tick circles stay aligned and
# nothing leaves the box. The title band sits at the bottom over the pearls; the seal sits on the lid.
SCENE = "giftbox-scene"
SCENE_BOX = (180, 300, 1600)          # source px: left, top, side of the square crop (owner)
SCENE_PX = 2000                       # the scene image (owner: 2000 x 2000)
SOURCE_PX = 2048                      # the photo's side
SCENE_SCALE = 1500 / SCENE_BOX[2]     # source px -> canvas px
# the 3 sheets in the source photo (measured from their edges, Dec 3), corners TL, TR, BR, BL; back to front
SHEETS = (("wedding-trivia", "blue_sample", ((548, 760), (1030, 645), (1210, 1347), (728, 1462))),       # back left
          ("picture-bingo-1", "champagne", ((747, 685), (1284, 667), (1304, 1352), (767, 1370))),        # middle
          ("bride-or-groom", "blush_sample", ((1019, 680), (1528, 786), (1374, 1484), (823, 1355))))     # front
BAND_H = 262
SEAL_AT = (560, 500)                  # source px: on the lid, right of the bow
SEAL_D = 170


def src_to_canvas(x: float, y: float) -> tuple[float, float]:
    return round((x - SCENE_BOX[0]) * SCENE_SCALE, 1), round((y - SCENE_BOX[1]) * SCENE_SCALE, 1)


SEAL = (str(rc.PLANNED_GAMES), "GAMES", *map(round, src_to_canvas(*SEAL_AT)), SEAL_D)


def gift_box_scene(names: list[str]) -> PhotoScene:
    """The thumbnail's photo scene: the 3 page renders (back to front) warped onto the 3 sheets."""
    return PhotoScene("gift_box", f"{ART}/{ra.source(SCENE, ra.ASSETS).name}",
                      tuple(Placement((sum(x for x, _ in q) / 4 / SOURCE_PX, sum(y for _, y in q) / 4 / SOURCE_PX),
                                      name, mode="screen", paper="FFFFFF", margin=0.0, stretch=True,
                                      corners=tuple((x / SOURCE_PX, y / SOURCE_PX) for x, y in q))
                            for name, (_k, _v, q) in zip(names, SHEETS)),
                      crop=(SCENE_BOX[0] / SOURCE_PX, SCENE_BOX[1] / SOURCE_PX, SCENE_BOX[2] / SOURCE_PX),
                      size=SCENE_PX)


def page(key: str, width: int, name: str, variant, anchors: tuple[str, ...] = (),
         box: tuple | None = None) -> RenderTarget:
    """A page of a variant: Variant.SAMPLE (Champagne Gold, filled), Variant.BLANK (Champagne Gold), or a previews
    key of the builder ("blush", "blue", "champagne_a4", "blush_sample", "blue_sample")."""
    return RenderTarget(name, variant, rc.BY_PAGE[key].marker, width, trim=False, anchors=anchors, box=box)


def draft_listing() -> DesignedListing:
    """Rule 13 + 15 draft: image 01 only, on the model's layout. The title shows the planned 60 games (the full build
    must hold them)."""
    from bot.generators.xlsx_gen import Variant
    variants = {"champagne": Variant.SAMPLE}                        # the Champagne Gold file with sample answers
    pages = [page(k, 3200, f"gift_{getattr(variants.get(v, v), 'value', v)}_{k}", variants.get(v, v))
             for k, v, _q in SHEETS]
    slot = ImageSlot("Bridal_Shower_Games", "cover", f"{rc.PLANNED_GAMES} Bridal Shower Games", "",
                     (("no_kicker", True),
                      ("banner", brand.banner((), None, BAND, band_h=BAND_H, seal=SEAL, scene="gift_box",
                                              band_bottom=True, band_bg=BAND_BG,
                                              mock=(0, 0, 1500, 1500 - BAND_H))),     # the box fills the frame
                      ("subtitle", SUBTITLE),
                      ("renders", ("gift_box",))))
    return DesignedListing(
        rich=True, bundle=False,                     # the model shows 3 pages (Rule 15)
        title="Bridal Shower Games",
        format_kicker="Printable PDF + Google Slides",
        renders=tuple(pages),
        photos=(gift_box_scene([t.name for t in pages]),),
        identity=IDENTITY,
        slots=(slot,),
        video_details=(VideoDetail(pages[1].name, "zoom", (0.5, 0.4)), VideoDetail(pages[0].name, "pan", (0.5, 0.5))),
        highlights=(f"{rc.PLANNED_GAMES} games", f"{rc.PLANNED_SIGNS} signs", f"{THEMES} themes"),
        features=(Feature("pages", f"{rc.PLANNED_GAMES} games", f"Plus {rc.PLANNED_SIGNS} signs and answer keys."),
                  Feature("edit", "Editable", "Change names, prizes and questions in Google Slides."),
                  Feature("printer", "2 sizes", "US Letter and A4, in 3 color themes.")),
        included=(Shot(pages[1].name, "Who Knows the Bride Best?"),),
        steps=(Feature("edit", "Edit", "In Google Slides."), Feature("printer", "Print", "US Letter or A4."),
               Feature("list", "Play", "With the host guide.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 3 themes, 2 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter and A4; signs 8 x 10 and 5 x 7 in.",
    )



# ---------------------------------------------------------------- images 02-10 + video (after the owner's OK)
GAMES, SIGNS, KEYED, PAGES = rc.GAME_COUNT, rc.SIGN_COUNT, len(rc.KEYED), rc.PAGE_COUNT
PRINT = "FFFFFF"                      # placements keep the page's own tint (blush, champagne, blue) when printed
TILES = (("picture-bingo-1", "Picture Bingo", "champagne"), ("bride-or-groom", "Bride or Groom", "blush_sample"),
         ("he-said-she-said", "He Said, She Said", "blue_sample"), ("wedding-trivia", "Wedding Trivia", Variant.SAMPLE),
         ("emoji-quiz", "Emoji Quiz", "blush"), ("would-she-rather", "Would She Rather", "blue_sample"),
         ("purse", "What's in Your Purse?", "champagne"), ("sign-welcome", f"{SIGNS} Signs", "blush"))
SIG_PAGE = ("bride-or-groom", "blush_sample")
SIG_ANCHORS = ("guess who", "Aunt Rose", "Made the first move", "Kills the spiders")
VERSION_PAGE = "would-she-rather"
VERSIONS = (("champagne", "Champagne Gold"), ("blush", "Blush Pink"), ("blue", "Dusty Blue"))
# the 3 pages laid on the collage backdrop, in front of its bows (fractions of the square painting), left to right;
# owner, Dec 3: bigger, filling the top center (the painting's top row of bows shows above them)
VERSION_X = (0.0175, 0.3425, 0.6675)
VERSION_W, VERSION_Y = 0.315, 0.14
VERSION_LABEL_TOP = round(329 + (VERSION_Y + VERSION_W * 11 / 8.5) * 1356 + 18)   # just under the pages
CARD_BOX = (0.0882, 0.0318, 0.9118, 0.4864)     # the top 5 x 7 in card of a US Letter card sheet (page fractions)
# the owner's photos: measured corners (TL, TR, BR, BL; fractions of the photo), Dec 3
M1_SHEET = ((0.2676, 0.1953), (0.7432, 0.1953), (0.7432, 0.8682), (0.2676, 0.8682))        # an A4 sheet on marble
M2_SHEETS = (((0.2125, 0.2567), (0.4883, 0.2567), (0.4883, 0.7366), (0.2125, 0.7366)),     # 2 US Letter sheets
             ((0.5117, 0.2567), (0.7875, 0.2567), (0.7875, 0.7366), (0.5117, 0.7366)))
M3_CARD = ((0.425, 0.5636), (0.7771, 0.6222), (0.7521, 0.8343), (0.4229, 0.7746))          # the front card on the tray
M4_BOARD = ((0.3445, 0.2188), (0.6563, 0.2188), (0.6563, 0.599), (0.3445, 0.599))          # the easel's board


# images 11-15 (owner, Dec 3): every name and count comes from bridal_content
LIST_COLUMNS = (("bingo", "quiz"), ("bride", "party"), ("keepsake", "table", "more"))
# the single cards of a picture bingo page (page fractions x0, y0, x1, y1 with its "Card N" label; measured from the
# page layout, Dec 3); image 12 shows cards 1-4 (page 1) and 5-6 (page 2)
BINGO_CARDS = ((0.1675, 0.418, 0.4266, 0.6612), (0.5734, 0.418, 0.8325, 0.6612),
               (0.1675, 0.6622, 0.4266, 0.904), (0.5734, 0.6622, 0.8325, 0.904))
BINGO_SHOWN = (("picture-bingo-1", 0), ("picture-bingo-1", 1), ("picture-bingo-1", 2), ("picture-bingo-1", 3),
               ("picture-bingo-2", 0), ("picture-bingo-2", 1))
SPLIT_PAGE = "he-said-she-said"
# 8 games image 02 does not show (TILES), with short names for the print frames
MORE = (("wordsearch", "Word Search", "champagne"), ("wedding-riddles", "Riddles", "blush"),
        ("true-false", "True or False", "blue"), ("over-under", "Over or Under", "champagne"),
        ("flower-match", "Flower Match", "blush"), ("honeymoon-scramble", "Scramble", "blue"),
        ("silhouette", "Silhouette", "champagne"), ("selfie-hunt", "Selfie Hunt", "blush"))


def game_columns() -> tuple:
    """Image 11: every game name, grouped by type, in 3 columns (group title, count, names)."""
    games = {g.key: [x.title for x in rc.GAMES if x.group == g.key] for g in rc.GROUPS}
    titles = {g.key: g.title for g in rc.GROUPS}
    return tuple(tuple((titles[k], f"{len(games[k])}", tuple(games[k])) for k in col) for col in LIST_COLUMNS)


def _version_corners(x: float) -> tuple:
    h = VERSION_W * 11 / 8.5
    return ((x, VERSION_Y), (x + VERSION_W, VERSION_Y), (x + VERSION_W, VERSION_Y + h), (x, VERSION_Y + h))


def listing_content() -> DesignedListing:
    draft = draft_listing()
    tiles = [page(k, 1400, f"tile_{getattr(v, 'value', v)}_{k}", v) for k, _cap, v in TILES]
    sig = page(SIG_PAGE[0], 3400, "sig_page", SIG_PAGE[1], anchors=SIG_ANCHORS)
    m1_page = page("bride-best", 1800, "photo_m1_page", "champagne_a4")
    m2_page = page("would-she-rather", 1800, "photo_m2_page", "blush_sample")
    m3_card = page("advice-card", 2000, "photo_m3_card", "blush", box=CARD_BOX)
    m4_sign = page("signs57-1", 2400, "photo_m4_sign", "champagne", box=CARD_BOX)
    inside = [page(k, 2700, f"inside_{k}", Variant.SAMPLE) for k in ("keys-1", "guide-1")]
    versions = [page(VERSION_PAGE, 1700, f"version_{k}", k) for k, _label in VERSIONS]
    step_edit = page("bride-best", 2200, "step_edit", "blush")
    lens = page("bride-best", 5000, "lens_page", Variant.SAMPLE)
    close = page("bride-best", 2800, "close_page", Variant.SAMPLE)
    calls = page("picture-bingo-calls", 3000, "bingo_calls", "blush")
    cards = [page(k, 3000, f"bingo_card_{i + 1}", "blush", box=BINGO_CARDS[c]) for i, (k, c) in enumerate(BINGO_SHOWN)]
    m3_sign = page("signs57-2", 2000, "photo_m3_sign_page", "champagne", box=CARD_BOX)
    split = [page(SPLIT_PAGE, 3400, f"split_{v}", v) for v in ("blush_sample", "blush")]
    more = [page(k, 1300, f"more_{v}_{k}", v) for k, _n, v in MORE]
    photos = (
        *draft.photos,
        PhotoScene("photo_m1", f"{ART}/m1.png",
                   (Placement((0.5, 0.5), m1_page.name, mode="screen", paper=PRINT, margin=0.0, stretch=True,
                              corners=M1_SHEET),), size=1800),          # the page in front of the bow (owner)
        PhotoScene("photo_m2", f"{ART}/m2.png",            # the left sheet, close up (step 2 of image 07)
                   (Placement((0.35, 0.5), m2_page.name, paper=PRINT, margin=0.0, stretch=True, corners=M2_SHEETS[0]),),
                   crop=(0.1633, 0.2467, 0.5), size=2800),
        PhotoScene("photo_m3", f"{ART}/m3.png",
                   (Placement((0.6, 0.7), m3_card.name, paper=PRINT, margin=0.0, stretch=True, corners=M3_CARD,
                              occluded=True),), crop=(0.2833, 0.1518, 0.848), size=2800),
        PhotoScene("photo_m4", f"{ART}/m4.png",
                   (Placement((0.5, 0.4), m4_sign.name, paper=PRINT, margin=0.0, stretch=True, corners=M4_BOARD),),
                   crop=(0.2209, 0.0, 1.0), size=2600),
        PhotoScene("photo_m3_sign", f"{ART}/m3.png",     # image 13: a 5 x 7 sign on the tray
                   (Placement((0.6, 0.7), m3_sign.name, paper=PRINT, margin=0.0, stretch=True, corners=M3_CARD,
                              occluded=True),), crop=(0.2833, 0.1518, 0.848), size=2800),
        PhotoScene("photo_versions", f"{ART}/collage-backdrop.png",
                   tuple(Placement((x + VERSION_W / 2, 0.5), t.name, mode="screen", paper=PRINT, margin=0.0,
                                   stretch=True, corners=_version_corners(x)) for x, t in zip(VERSION_X, versions)),
                   size=2000),
    )
    art = ra.prepare()
    slots = (
        draft.slots[0],
        ImageSlot("Everything_Included", "included", f"{GAMES} Games Included", "Everything included",
                  (("subtitle", (f"{SIGNS} signs", "answer keys", "host guide")),
                   ("tiles", tuple((t.name, cap) for t, (_k, cap, _v) in zip(tiles, TILES))),
                   ("renders", tuple(t.name for t in tiles)),
                   ("cols", 4), ("tile_width", 320), ("col_gap", 22), ("grid_top", 394), ("grid_bottom", 150),
                   ("chip", f"{GAMES} games · {SIGNS} signs · {THEMES} colors · US Letter + A4"))),
        ImageSlot("Elegant_Game_Tables", "signature", "Elegant Game Tables", "The details",
                  (("subtitle", ("Pearl tick circles", "a score box on every quiz")),
                   ("render", "sig_page"), ("page_width", 760),
                   ("anchor_render", "sig_page"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Huge game titles", "Easy to read across the room", "guess who"),
                              ("A name on every page", "Easy to score", "Aunt Rose"),
                              ("15 fun questions", "Edit any of them", "Made the first move"),
                              ("Tick bride or groom", "Pearl circles, gold border", "Kills the spiders"))),
                   ("renders", ("sig_page",)))),
        ImageSlot("Ready_To_Play", "device", "Print and Play", "Instant download",
                  (("subtitle", ("Print at home", "or at any print shop")),
                   ("photo", ("photo_m1", 1100, -180, -150)), ("panel_width", 740), ("renders", ("photo_m1",)),
                   ("apps", "Google Slides + PDF"),
                   ("features", (("Edit in Google Slides", "Free, in your browser"),
                                 ("Answer keys", f"For {KEYED} games"),
                                 ("2 sizes", "US Letter + A4"))))),
        ImageSlot("Host_Guide", "showcase", "Host Made Easy", "Inside the bundle",
                  (("subtitle", ("Answer keys", "host guide", "clickable contents page")),
                   ("pages", (("inside_keys-1", "Answer Keys", f"For {KEYED} games"),
                              ("inside_guide-1", "Host Guide", "Rules for every game"))),
                   ("page_width", 640), ("top", 400), ("raise", 0),
                   ("renders", ("inside_keys-1", "inside_guide-1")))),
        ImageSlot("Three_Colors", "versions", f"{THEMES} Color Variants", "Choose your look",
                  (("subtitle", ("Champagne, blush or dusty blue", "every game in every color")),
                   ("photo", ("photo_versions", 0)), ("renders", ("photo_versions",)),
                   ("labels", tuple((72 + (x + VERSION_W / 2) * 1356, label, f"{GAMES} games")
                                    for x, (_k, label) in zip(VERSION_X, VERSIONS))),
                   ("label_top", VERSION_LABEL_TOP))),
        ImageSlot("How_It_Works", "steps", "Edit, Print, Play", "How it works",
                  (("subtitle", ("Instant download", "no Canva needed")),
                   ("steps", (("step_edit", "Edit", "In Google Slides"),
                              ("photo_m2", "Print", "US Letter or A4"),
                              ("photo_m3", "Play", "With the host guide"))),
                   ("render_height", 640), ("render_max_width", 433), ("pic_bleed", True), ("row_side", 72),
                   ("renders", ("step_edit", "photo_m2", "photo_m3")))),
        ImageSlot("Close_Up", "closeup", "Readable Game Tables", "Close-up",
                  (("subtitle", ("Big clear text", "room to write")),
                   ("render", "close_page"), ("lens_render", "lens_page"), ("page_width", 640), ("notes_low", True),
                   ("zoom", (0.1, 0.44, 0.62, 0.7)), ("lens", 560),
                   ("notes", (("Clear table rows", "Numbered, easy to score"),
                              ("Long answer lines", "Room for every guess"))),
                   ("renders", ("close_page", "lens_page")))),
        ImageSlot("Sizes_And_Details", "specs", "Sizes and Details", "Print at home",
                  (("subtitle", ("Instant download", "print as many as you need")),
                   ("render", "photo_m4"), ("page_width", 520),
                   ("rows", (("Games", f"{GAMES}"), ("Signs", f"{SIGNS}, 8 x 10 + 5 x 7 in"),
                             ("Colors", "Champagne, Blush, Blue"), ("Paper", "US Letter + A4"),
                             ("Editable", "Google Slides (free)"), ("Pages", f"{PAGES} per color"))),
                   ("prop", (art["champagne:cutout"].resolve().as_uri(), 400, 880, 520)),   # beside the easel photo
                   ("renders", ("photo_m4",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{1 + THEMES} files", "instant download")),
                   ("files", (("PDF", "Thank-You-For-Purchase.pdf", "Your 6 Google Slides links"),
                              *(("ZIP", f"{rc.STEM}-{t.label.replace(' ', '-')}.zip", f"{t.label}: Letter, A4, sample")
                                for t in rc.THEMES))),
                   ("badges", ()), ("list_fill", True))),
    )
    extras = (
        ImageSlot("All_Games", "gamelist", f"All {GAMES} Games", "The full list",
                  (("subtitle", (f"{len(rc.GROUPS)} game types", "every game in 3 colors")),
                   ("columns", game_columns()), ("top", 300), ("bottom", 112), ("name_px", 24), ("group_gap", 22))),
        ImageSlot("Picture_Bingo", "bingo", "Picture Bingo", "Close-up",
                  (("subtitle", (f"{rc.PICTURE_BINGO_CARDS} picture cards", "picture calls to cut out")),
                   ("calls_render", calls.name), ("calls", calls.name), ("calls_width", 690),
                   ("cards", tuple(c.name for c in cards)), ("renders", tuple(c.name for c in cards)),
                   ("card_width", 262), ("top", 312), ("chip_top", 1262),
                   ("chip", f"{rc.PICTURE_BINGO_CARDS} cards · cut-out calls · 3 colors"))),
        ImageSlot("Twelve_Signs", "signs", f"{SIGNS} Party Signs", "Decorate the table",
                  (("subtitle", ("8 x 10 and 5 x 7 in", "in all 3 colors")),
                   ("renders", ("photo_m4", "photo_m3_sign")),
                   ("shots", (("photo_m4", "Welcome sign", "50% 42%"), ("photo_m3_sign", "Prizes sign", "50% 60%"))),
                   ("top", 306), ("shot_height", 640), ("list_cols", 3), ("list_title", f"All {SIGNS} signs"),
                   ("signs", tuple(x.title for x in rc.SIGNS)))),
        ImageSlot("Sample_And_Blank", "split", "Sample and Blank", "Two ways to use it",
                  (("subtitle", ("The blank to print", "plus a filled example")),
                   ("left_render", split[0].name), ("right_render", split[1].name),
                   ("left", (split[1].name, "Blank", "Ready to print")),
                   ("right", (split[0].name, "Filled sample", "Ticks, names and score")),
                   ("page_width", 630), ("gap", 44), ("top", 336))),
        ImageSlot("More_Games", "wall", "Even More Games", "Inside the bundle",
                  (("subtitle", ("Puzzles, quizzes and riddles", "all in 3 colors")),
                   ("prints", tuple((t.name, n) for t, (_k, n, _v) in zip(more, MORE))),
                   ("renders", tuple(t.name for t in more)),
                   ("cols", 4), ("print_width", 300), ("side", 24), ("top", 318), ("row_h", 520), ("stagger", 34))),
    )
    every = brand.rich((*slots, *extras), art["champagne:frame"], rc.BY_THEME["champagne"].wash, BAND,
                       band_img=ra.title_band(1500, brand.RICH_BAND),
                       frames={"Everything_Included": ra.source("collage-backdrop", ra.ASSETS),
                               "Elegant_Game_Tables": art["blush:frame"], "Three_Colors": art["blue:frame"],
                               "Close_Up": art["blush:frame"], "Picture_Bingo": art["blush:frame"],
                               "Sample_And_Blank": art["blue:frame"]})
    slots, extras = every[:10], every[10:]
    return DesignedListing(
        rich=True, bundle=False,
        title="Bridal Shower Games",
        format_kicker="Printable PDF + Google Slides",
        renders=(*draft.renders, *tiles, sig, m1_page, m2_page, m3_card, m4_sign, *inside, *versions, step_edit,
                 lens, close, calls, *cards, m3_sign, *split, *more),
        extra_slots=extras, gate_images=10 + len(extras),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_page", "zoom", (0.45, 0.62)), VideoDetail("close_page", "zoom", (0.4, 0.55))),
        video_backdrop=ra.source("video-backdrop", ra.ASSETS),
        highlights=(f"{GAMES} games", f"{SIGNS} signs", f"{THEMES} colors"),
        features=(Feature("pages", f"{GAMES} games", f"Plus {SIGNS} signs, answer keys and a host guide."),
                  Feature("edit", "Editable", "Change names, prizes and questions in Google Slides."),
                  Feature("printer", "2 sizes", "US Letter and A4, in 3 color variants.")),
        included=tuple(Shot(t.name, cap) for t, (_k, cap, _v) in zip(tiles[:3], TILES)),
        steps=(Feature("edit", "Edit", "In Google Slides."), Feature("printer", "Print", "US Letter or A4."),
               Feature("list", "Play", "With the host guide.")),
        apps=("Google Slides", "PDF"),
        compat_note="Google Slides + printable PDF, 3 colors, 2 sizes  ·  Instant download",
        format_words="Google Slides & PDF",
        sizes="US Letter and A4; signs 8 x 10 and 5 x 7 in.",
    )


def listing_facts() -> dict[str, int]:
    """The real counts every number in the images and the Etsy text must match."""
    return {"games": GAMES, "signs": SIGNS, "themes": THEMES, "sizes": len(rc.PAPERS), "files": 1 + THEMES,
            "pages": PAGES, "cards": rc.PICTURE_BINGO_CARDS}


# owner, Dec 4: the Etsy upload order (position -> original image number); copies go to
# "02 Listing Images/Etsy Upload Order", the originals keep their numbers
UPLOAD_ORDER = (1, 11, 2, 6, 3, 12, 15, 13, 8, 14, 7, 4, 5, 9, 10)
UPLOAD_DIR = "Etsy Upload Order"


def write_upload_order(images_dir: Path) -> list[Path]:
    """Copy the 15 listing images into `images_dir / UPLOAD_DIR`, renamed "NN <Name With Spaces>.png" in
    UPLOAD_ORDER (stale copies removed first). The originals are not touched."""
    import shutil
    by_number = {int(p.name[:2]): p for p in images_dir.glob("[0-9][0-9]_*.png")}
    missing = [n for n in UPLOAD_ORDER if n not in by_number]
    if missing:
        raise FileNotFoundError(f"Listing images missing for the upload order: {missing}")
    out = images_dir / UPLOAD_DIR
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    made = []
    for pos, n in enumerate(UPLOAD_ORDER, start=1):
        src = by_number[n]
        dst = out / f"{pos:02d} {src.stem[3:].replace('_', ' ')}.png"
        shutil.copy2(src, dst)
        made.append(dst)
    return made
