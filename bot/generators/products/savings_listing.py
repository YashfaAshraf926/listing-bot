"""Listing images for the Savings Challenge Printable Bundle: the first listing in the Brand Style.

Brand style (references/brand_style.md, bot/images/brand.py): the fixed cream base, title block, stage,
badges, seal, footer and 10-image sequence; this product's one accent is sage (gold is the brand's own).
Benchmark: a top seller (busy licensed-cartoon collage, one chart). Ours: three real filled
pages fanned large, a "30 Challenges" seal and two badges. Every number comes from savings_content /
savings_design / savings_suite, so the images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import savings_content as sc
from bot.generators.products import savings_design as sd
from bot.generators.products import savings_sheets as sh
from bot.generators.products import savings_suite as ss
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, ScreenRender, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent=sc.SAGE, accent_deep=sc.SAGE_DEEP)

TILES = (("env100-1", "100 Envelope"), ("week52-1", "52 Week"), ("day365-1", "365 Day Penny"),
         ("save1k-1", "$1,000"), ("save5k-1", "$5,000"), ("save10k-1", "$10,000"),
         ("emergency-1", "Emergency Fund"), ("vacation-1", "Vacation Fund"), ("house-1", "House Fund"),
         ("christmas-1", "Christmas Fund"), ("debt-1", "Debt Payoff"), ("nospend", "No-Spend Month"),
         ("goals", "Goal Planner"), ("year", "Yearly Overview"), ("labels-1", "Envelope Labels"))


# Callout targets on the 100 Envelope Sample page, top to bottom, all on its right side or bottom edge
CALLOUTS = (ss.goal_label(sc.BY_KEY["env100"]), "$50", sc.money(ss.saved(sc.BY_KEY["env100"]), short=False), "Contents")


def page(key: str, width: int, name: str | None = None, anchors: tuple[str, ...] = (),
         paper: sc.Paper = sc.LETTER) -> RenderTarget:
    """A whole page of a Sample PDF (US Letter unless `paper`), found by its invisible marker."""
    source = Variant.SAMPLE if paper is sc.LETTER else ss.print_name(paper, sample=True).removesuffix(".pdf")
    return RenderTarget(name or key, source, sd.Page("", key).marker, width, trim=False, anchors=anchors)


# The owner's photos (assets/savings): s1 A5 binder with cash, s2 hand coloring on a clipboard, s3 three sheets
# on a table, s4 tablet. Our real pages are printed onto their blank paper (photo_mockup: perspective, the
# photo's own paper texture, light and shadow stay). s1's crop puts the binder page left of center, clear of
# the badge corner; the cover shows it from this top offset (px on the 1500 canvas).
COVER_CROP = (0.0, 0.236, 0.764)
COVER_OFFSET = 114
S1_PAGE = ((0.1523, 0.3481), (0.4292, 0.3477), (0.4268, 0.7456), (0.1323, 0.7432))   # binder page corners


def _px(*points: tuple[int, int]) -> tuple[tuple[float, float], ...]:
    """Points measured on the 2048 px photo, as fractions."""
    return tuple((x / 2048, y / 2048) for x, y in points)


# s2: the clipboard page (clip side = top) and the pen, which stays on top with the hand (photo_mockup.clear_paper).
# Image 03 shows the whole photo across the stage from this top offset (px on the 1500 canvas): the page fills
# the upper part, the callout cards sit on the table band below it.
S2_PAGE = _px((958, 712), (1500, 912), (790, 1640), (152, 1265))
S2_PEN = _px((860, 640), (884, 628), (1024, 912), (1006, 926))
COLOR_OFFSET = 314
# s4: the tablet screen (thumbs stay on top); 04 shows the photo at PHOTO4 = (size, left, top) px in its panel.
S4_SCREEN = _px((654, 469), (1413, 467), (1420, 1572), (644, 1571))
PHOTO4 = (1500, -407, -221)
# s3: three blank sheets, found by their seeds; 06 shows the photo from this top offset, labels under the sheets.
S3_SEEDS = ((0.24, 0.5), (0.5, 0.5), (0.76, 0.5))
S3_LEFT = _px((266, 682), (756, 686), (741, 1370), (240, 1368))   # measured: detection overshoots its right edge
SIZES_OFFSET = 170
TRACKER_FILE = "Savings Challenge Tracker"


def listing_content() -> DesignedListing:
    letter_pages = ss.page_count(sc.LETTER)
    n = sc.CHALLENGE_COUNT
    hero = page("env100-1", 3400, "hero_env100", anchors=CALLOUTS)
    fan = [page("save10k-1", 2600, "fan_save10k"), page("env100-1", 2600, "fan_env100"),
           page("week52-1", 2600, "fan_week52")]
    tiles = [page(key, 1100, f"tile_{key}") for key, _cap in TILES]
    a5_env100 = page("env100-1", 2000, "a5_env100", paper=sc.A5)
    color_day365 = page("day365-1", 2400, "photo_day365")
    tracker = ss.TRACKER_SAMPLE.removesuffix(".xlsx")
    sheet_env100 = RenderTarget("sheet_env100", tracker, "Number 100 envelopes $1 to $100", 2400)
    sheet_dash = RenderTarget("sheet_dash", tracker, "Every challenge in one place", 2000)
    sizes3 = [page("env100-1", 1600, f"size_{p.key}", paper=p) for p in sc.PAPERS]
    inside = [page(k, 1800, f"inside_{k}") for k in ("goals", "year", "sinking")]
    contents = page("contents", 1500, "step_contents")
    lens = page("env100-1", 7600, "lens_env100")
    spec_page = page("week52-1", 2400, "spec_week52")
    n_tabs = len(sh.TABS) + 1                                   # + My Challenge
    screens = (ScreenRender("screen_tracker", "brand/screen_sheet", 1100, 1570, (
        ("width", 1100), ("height", 1570), ("sheet_render", "sheet_env100"), ("title", TRACKER_FILE),
        ("tabs", ("Start Here", "Dashboard", *(t[0] for t in sh.TABS[:3]))), ("active", sh.TABS[0][0]),
        ("accent", sc.SAGE_DEEP))),)
    photos = (PhotoScene("photo_cover", "savings/s1.png.jpg",
                         (Placement((0.27, 0.55), "a5_env100", paper=sc.PAPER, margin=0.0, corners=S1_PAGE),),
                         crop=COVER_CROP),
              PhotoScene("photo_color", "savings/s2.png.jpg",
                         (Placement((0.4, 0.6), "photo_day365", paper=sc.PAPER, margin=0.0, stretch=True,
                                    corners=S2_PAGE, occluded=True, keep=S2_PEN),)),
              PhotoScene("photo_tablet", "savings/s4.png.jpg",
                         (Placement((0.5, 0.5), "screen_tracker", mode="screen", corners=S4_SCREEN, occluded=True),)),
              PhotoScene("photo_sizes", "savings/s3.png.jpg",
                         tuple(Placement(seed, f"size_{p.key}", paper=sc.PAPER, margin=0.0,
                                         corners=S3_LEFT if i == 0 else None)
                               for i, (seed, p) in enumerate(zip(S3_SEEDS, sc.PAPERS)))))
    sizes = " · ".join(p.label for p in sc.PAPERS)
    slots = (
        ImageSlot("Savings_Challenge_Bundle", "cover", "Savings Challenges", "Printable PDF + Google Sheets",
                  (("subtitle", ("100 Envelope", "52 Week", "$10K", "Cash envelope labels")),
                   ("photo", ("photo_cover", COVER_OFFSET)),
                   ("renders", ("photo_cover",)),
                   ("seal", (str(n), "Challenges")),
                   ("badges", (sizes, "+ Google Sheets Tracker")))),
        ImageSlot("Everything_Included", "included", f"{n} Challenges + Planners", "Everything included",
                  (("subtitle", (f"{len(sc.CHALLENGES) - 2} color-in challenges", "trackers", "planners", "labels")),
                   ("tiles", tuple((f"tile_{key}", cap) for key, cap in TILES)),
                   ("renders", tuple(f"tile_{key}" for key, _cap in TILES)),
                   ("cols", 5), ("tile_width", 196), ("chip", f"{letter_pages} pages · 3 sizes"))),
        ImageSlot("Color_In_As_You_Save", "signature", "Color In As You Save", "How every challenge works",
                  (("subtitle", ("A real page from the bundle", "Sample shown")),
                   ("photo", ("photo_color", COLOR_OFFSET)),
                   ("renders", ("photo_color",)),
                   ("notes", (("Color each amount", "Save it, then color its box"),
                              ("Watch it grow", "One progress box per 10%"),
                              ("Clickable contents", "Jump to any page and back"))))),
        ImageSlot("Google_Sheets_Tracker", "device", "Auto-Coloring Tracker", "Google Sheets + Excel",
                  (("subtitle", ("Tick an amount", "it colors in")),
                   ("photo", ("photo_tablet", *PHOTO4)), ("panel_width", 700), ("renders", ("photo_tablet",)),
                   ("apps", "Free in Google Sheets or Excel"),
                   ("features", (("Tick ✓, it colors in", "Every amount fills with color"),
                                 (f"{n_tabs} challenge tabs", "100 Envelope to Debt Payoff"),
                                 ("Live dashboard", "Totals, progress bars, 2 charts"))))),
        ImageSlot("Inside_Pages", "showcase", "Planners That Fill the Gaps", "Inside the bundle",
                  (("subtitle", ("Goals", "Yearly overview", "Sinking funds")),
                   ("pages", (("inside_goals", "Goal Planner", "What, why, by when"),
                              ("inside_year", "Yearly Overview", "Plan and color each month"),
                              ("inside_sinking", "Sinking Funds", "6 funds with progress bars"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_goals", "inside_year", "inside_sinking")))),
        ImageSlot("Three_Sizes", "versions", "US Letter, A4 and A5", "Print any size",
                  (("subtitle", ("Every page in all 3 sizes", "A5 fits cash binders")),
                   ("photo", ("photo_sizes", SIZES_OFFSET)), ("renders", ("photo_sizes",)),
                   ("labels", ((72 + 0.24 * 1356, "US Letter", "8.5 x 11 in"), (72 + 0.5 * 1356, "A4", "210 x 297 mm"),
                               (72 + 0.76 * 1356, "A5", "148 x 210 mm"))),
                   ("label_top", 1150))),
        ImageSlot("How_It_Works", "steps", "Print, Color, Save", "How it works",
                  (("subtitle", ("Pick a challenge", "print it", "color as you save")),
                   ("steps", (("step_contents", "Pick & print", "Clickable contents page"),
                              ("hero_env100", "Color it in", "One box per amount saved"),
                              ("sheet_dash", "Track it", "Optional Sheets dashboard"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("step_contents", "hero_env100", "sheet_dash")))),
        ImageSlot("Close_Up", "closeup", "Made to Be Colored In", "Close-up",
                  (("subtitle", ("Big boxes", "clear amounts", "room to write")),
                   ("render", "hero_env100"), ("lens_render", "lens_env100"), ("page_width", 600),
                   ("zoom", (0.58, 0.27, 0.9, 0.46)), ("lens", 560),
                   ("notes", (("Big, clear boxes", "Easy to color with any pen"),
                              ("Write-in details", "Start date, target, your why"))),
                   ("renders", ("hero_env100", "lens_env100")))),
        ImageSlot("Print_And_Use", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_week52"), ("page_width", 520),
                   ("rows", (("Challenges", f"{n} in soft colors"),
                             ("Sizes", "US Letter · A4 · A5"),
                             ("Pages", " · ".join(f"{p.label.split()[-1]} {ss.page_count(p)}" for p in sc.PAPERS)),
                             ("Format", "PDF + Excel tracker"),
                             ("Tracker", "Google Sheets or Excel"),
                             ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_week52",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", ("5 files", "instant download")),
                   ("files", (("PDF", ss.THANK_YOU_FILE, "Your Google Sheets tracker link (free copy)"),
                              *(("PDF", ss.print_name(p), f"All {ss.page_count(p)} pages, {p.label}") for p in sc.PAPERS),
                              ("XLSX", ss.TRACKER, "The tracker for Excel"))),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Savings Challenge Printable Bundle",
        format_kicker="Printable PDF + Google Sheets",
        renders=(hero, *fan, *tiles, a5_env100, color_day365, sheet_env100, sheet_dash, *sizes3, *inside, contents,
                 lens, spec_page),
        photos=photos,
        screens=screens,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("hero_env100", "zoom", (0.5, 0.45)), VideoDetail("fan_save10k", "pan", (0.5, 0.5))),
        highlights=(f"{n} savings challenges", sizes, "Google Sheets tracker"),
        features=(
            Feature("pages", f"{n} savings challenges", "100 envelope, 52 week, 365 day, $1K to $10K, life goals."),
            Feature("printer", "3 print sizes", f"{sizes}: A5 fits cash binders."),
            Feature("sheet", "Google Sheets tracker", "Amounts color in as you tick them; live dashboard."),
            Feature("list", "Planners + labels", "Goal planner, yearly overview, sinking funds, log, envelope labels."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("printer", "Print", "Pick your size and print at 100%."),
               Feature("edit", "Color", "Color in each amount as you save it."),
               Feature("list", "Track", "Log it and watch the progress bar fill.")),
        apps=("PDF", "Google Sheets", "Excel"),
        compat_note="Printable PDF + Google Sheets  ·  Instant download",
    )
