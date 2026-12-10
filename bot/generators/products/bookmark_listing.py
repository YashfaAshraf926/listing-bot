"""Listing images for the Library Card Bookmarks, in the Brand Style (accent: terracotta / rust).

Benchmark: a top-selling library card bookmark listing. Ours: 30 designs in 2 sizes with
backs, shown printed onto the owner's photos (assets/library-card-bookmark m1-m4). Every number comes from
bookmark_content / bookmark_suite, so the images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import bookmark_content as bc
from bot.generators.products import bookmark_suite as bs
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="B86F52", accent_deep="7A4030")      # brand terracotta
ART = bc.ART_FOLDER


def card(key: str, width: int, size: bc.Size = bc.WIDE, name: str | None = None, anchors: tuple[str, ...] = (),
         top_share: float = 1.0) -> RenderTarget:
    """One bookmark of the US Letter Sample, cut out of its sheet (top_share < 1: only its top part)."""
    page_key, slot = bs.find_card(key, size)
    x0, y0, x1, y1 = bs.card_box(bc.LETTER, size, slot)
    return RenderTarget(name or f"{size.key}_{key}", Variant.SAMPLE, bs.marker(page_key), width, trim=False,
                        box=(x0, y0, x1, y0 + (y1 - y0) * top_share), anchors=anchors)


def page(key: str, width: int, name: str, paper: bc.Paper = bc.LETTER, blank: bool = False) -> RenderTarget:
    if paper is bc.LETTER:
        source = Variant.BLANK if blank else Variant.SAMPLE
    else:
        source = bs.print_name(paper, sample=not blank).removesuffix(".pdf")
    return RenderTarget(name, source, bs.marker(key), width, trim=False)


COVER_KEYS = ("q01", "q02", "q03")                    # sheet 1, left to right: manila, sage, blush
COVER_SEEDS = ((0.31, 0.5), (0.5, 0.5), (0.68, 0.5))   # m1: three blank cards on the open book
COVER_CROP = (0.13, 0.15, 0.74)                        # zoom in on the book: the bookmarks shown large
COVER_OFFSET = 150
TILES = (("q01", "Just One More Chapter"), ("q09", "Do Not Disturb"), ("q04", "Tea, a Book and Quiet"),
         ("q06", "Filed Under"), ("q07", "Up Past Bedtime"), ("due", "Date Due Card"), ("log", "Reading Log"),
         ("tbr", "To Be Read"), ("review", "Book Review"), ("borrower", "Borrower's Card"))
SIG_ANCHORS = ("No. 04", "ZVART", "Quiet", "ISSUED TO")
SHEET_SEED, SLIM_SEED = (0.37, 0.5), (0.71, 0.5)
SHELF_SEEDS = ((0.38, 0.3), (0.58, 0.3))
SHELF_SHARE = 0.73                                     # m4: the top 73% of each slim card stands above the books


def listing_content() -> DesignedListing:
    n = len(bc.DESIGNS)
    covers = [card(k, 1400, name=f"cover_{k}") for k in COVER_KEYS]
    tiles = [card(k, 1000, name=f"tile_{k}") for k, _cap in TILES]
    sig = card("q04", 1800, name="sig_card", anchors=SIG_ANCHORS)
    sheet = page("wide-front-1", 2400, "photo_sheet_page")
    slim = card("q02", 900, bc.SLIM, name="photo_slim")
    shelf = [card(k, 900, bc.SLIM, name=f"shelf_{k}", top_share=SHELF_SHARE) for k in ("q07", "q09")]
    sizes = [page(f"{s.key}-front-1", 1800, f"size_{s.key}") for s in bc.SIZES]
    backs = page("wide-back", 1800, "back_wide")
    inside = [page(k, 1800, f"inside_{k}") for k in ("cover", "guide", "slim-front-3")]
    lens_card = card("q01", 3600, name="lens_q01")
    close_card = card("q01", 1800, name="close_q01")
    spec_page = page("slim-front-1", 2400, "spec_slim")
    photos = (PhotoScene("photo_cover", f"{ART}/m1.png.jpg",
                         tuple(Placement(seed, f"cover_{k}", margin=0.0, stretch=True)
                               for seed, k in zip(COVER_SEEDS, COVER_KEYS)), crop=COVER_CROP),
              PhotoScene("photo_sheet", f"{ART}/m3.png.jpg",
                         (Placement(SHEET_SEED, "photo_sheet_page", paper=bc.PAPER, margin=0.0, stretch=True),
                          Placement(SLIM_SEED, "photo_slim", margin=0.0, stretch=True))),
              PhotoScene("photo_shelf", f"{ART}/m4.png.jpg",
                         tuple(Placement(seed, f"shelf_{k}", margin=0.0, stretch=True)
                               for seed, k in zip(SHELF_SEEDS, ("q07", "q09")))))
    size_text = " & ".join(s.label for s in bc.SIZES)
    slots = (
        ImageSlot("Library_Card_Bookmark", "cover", "Library Card Bookmark", "Printable PDF · US Letter + A4",
                  (("subtitle", (f"{bc.QUOTE_COUNT} witty quotes", f"{bc.USEFUL_COUNT} reading logs", "Vintage art")),
                   ("photo", ("photo_cover", COVER_OFFSET)),
                   ("renders", ("photo_cover",)),
                   ("seal", (str(n), "Designs")),
                   ("badges", (f"{size_text} Sizes", "Double-Sided Backs")))),
        ImageSlot("Everything_Included", "included", f"{n} Bookmarks Included", "Everything included",
                  (("subtitle", (f"{bc.QUOTE_COUNT} quote cards", "date due", "reading log", "to be read")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 5), ("tile_width", 196),
                   ("chip", f"{n} designs · {len(bc.SIZES)} sizes · {bs.page_count()} pages"))),
        ImageSlot("Real_Library_Card", "signature", "Just Like a Library Card", "The details",
                  (("subtitle", ("Card number", "date due table", "punch hole")),
                   ("render", "sig_card"), ("page_width", 430),
                   ("anchor_render", "sig_card"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Card number + hole", "Punch it, add a tassel", "No. 04"),
                              ("Painted vintage art", f"{len(bc.MOTIFS)} library illustrations", "ZVART"),
                              ("Witty quotes", f"{bc.QUOTE_COUNT} bookish one-liners", "Quiet"),
                              ("Real date due table", "Stamp it or write it in", "ISSUED TO"))),
                   ("renders", ("sig_card",)))),
        ImageSlot("Ready_To_Read", "device", "Print It, Read Tonight", "Instant download",
                  (("subtitle", ("Print at home", "cut", "read")),
                   ("photo", ("photo_shelf", 1900, -593, -230)), ("panel_width", 700), ("renders", ("photo_shelf",)),
                   ("apps", "Any home printer · cardstock"),
                   ("features", (("Print on cardstock", "65-110 lb, matte or linen"),
                                 ("Cut on crop marks", "On every page"),
                                 ("Add a tassel", "Punch the dotted circle"))))),
        ImageSlot("Inside_The_PDF", "showcase", "Guide and Contents", "Inside the PDF",
                  (("subtitle", ("Clickable contents", "print guide", "useful cards")),
                   ("pages", (("inside_cover", "Cover + Contents", "Tap to jump to any page"),
                              ("inside_guide", "Print & Cut Guide", "Paper, settings, all designs"),
                              ("inside_slim-front-3", "Reading Logs", "Log, to be read, book club"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_cover", "inside_guide", "inside_slim-front-3")))),
        ImageSlot("Two_Sizes", "versions", "Wide and Slim Sizes", "Two sizes",
                  (("subtitle", ("Every design in both sizes", "US Letter + A4")),
                   ("photo", ("photo_sheet", 240)), ("renders", ("photo_sheet",)),
                   ("labels", ((72 + 0.38 * 1356, "Wide", bc.WIDE.inches), (72 + 0.72 * 1356, "Slim", bc.SLIM.inches))),
                   ("label_top", 1262))),                      # under the sheet: no label on a card
        ImageSlot("How_It_Works", "steps", "Print, Cut, Read", "How it works",
                  (("subtitle", ("Instant download", "home printer")),
                   ("steps", (("size_wide", "Print", "Fronts, then backs"),
                              ("back_wide", "Add the backs", "Ex Libris art"),
                              ("tile_q01", "Cut + punch", "Crop marks on every page"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("size_wide", "back_wide", "tile_q01")))),
        ImageSlot("Close_Up", "closeup", "Vintage Art Up Close", "Close-up",
                  (("subtitle", ("Painted illustrations", "crisp type")),
                   ("render", "close_q01"), ("lens_render", "lens_q01"), ("page_width", 420),
                   ("zoom", (0.1, 0.12, 0.9, 0.5)), ("lens", 560),
                   ("notes", (("Painted vintage art", "12 library illustrations"),
                              ("Typewriter details", "Card number, date due table"))),
                   ("renders", ("close_q01", "lens_q01")))),
        ImageSlot("Print_And_Use", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_slim"), ("page_width", 520),
                   ("rows", (("Designs", f"{n} ({bc.QUOTE_COUNT} quotes + {bc.USEFUL_COUNT} useful)"),
                             ("Sizes", " · ".join(s.inches for s in bc.SIZES)),
                             ("Paper", "US Letter + A4"),
                             ("Pages", f"{bs.page_count()} per PDF"),
                             ("Backs", "Ex Libris, double-sided"),
                             ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_slim",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(bs.BUYER_FILES)} files", "instant download")),
                   ("files", tuple(("PDF", bs.print_name(p), f"All {bs.page_count()} pages, {p.label}") for p in bc.PAPERS)),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Library Card Bookmarks",
        format_kicker="Printable PDF · US Letter + A4",
        renders=(*covers, *tiles, sig, sheet, slim, *shelf, *sizes, backs, *inside, lens_card, close_card, spec_page),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_card", "zoom", (0.5, 0.3)), VideoDetail("size_wide", "pan", (0.5, 0.5))),
        highlights=(f"{n} bookmark designs", f"{size_text} sizes", "Double-sided backs"),
        features=(
            Feature("pages", f"{n} designs", f"{bc.QUOTE_COUNT} quote cards + {bc.USEFUL_COUNT} reading logs and trackers."),
            Feature("printer", "2 sizes", " and ".join(f"{s.label} {s.inches}" for s in bc.SIZES) + "."),
            Feature("list", "Double-sided", "Ex Libris back with vintage book art."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("printer", "Print", "Print on cardstock at 100%."),
               Feature("edit", "Cut", "Cut on the crop marks."),
               Feature("list", "Read", "Punch, add a tassel, read.")),
        apps=("PDF",),
        compat_note="Printable PDF  ·  Instant download",
    )
