"""Listing images for the William Morris Junk Journal, in the Brand Style (accent: forest).

Benchmark: a top-selling William Morris junk journal. Ours: 128 papers (8 patterns x original, 6 colorways, large-scale, aged and faded, + 16
solids and 8 textures) and 64 ephemera pieces in US Letter + A4, shown printed onto the owner's photos
(assets/william-morris-junk-journal m1-m3). Every number comes from morris_content / morris_suite, so the
images only claim what the files hold.
"""
from __future__ import annotations

from bot.generators.products import morris_content as mc
from bot.generators.products import morris_suite as ms
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="3F5A3C", accent_deep="22382A")      # brand forest
ART = mc.ART_FOLDER
TOTAL = len(mc.PAPERS) + mc.EPHEMERA_COUNT
CW = mc.COLORWAYS_EACH

# The Etsy text (owner: title and tags exactly as given; bot.etsy_text checks lengths and every number)
ETSY_TITLE = ("William Morris Printable Junk Journal Kit, 128 Pattern Papers, 64 Ephemera, Journaling Cards, Tags, "
              "Pockets, US Letter A4")
ETSY_TAGS = ("william morris", "junk journal kit", "junk journal pages", "pattern paper", "vintage floral",
             "scrapbook paper", "journaling cards", "junk journal tags", "floral junk journal", "william morris paper",
             "arts and crafts", "botanical paper", "journal ephemera")
ETSY_DESCRIPTION_TEMPLATE = f"""This William Morris printable junk journal kit gives you the papers and the ephemera for a complete journal, all in the Arts and Crafts style: twisting acanthus, birds in the orchard, rose trellis, willow leaves, strawberry gardens, tulips and peonies, honeysuckle and oak.

WHAT IS INCLUDED
- {len(mc.PAPERS)} papers as JPG files, 8.5 x 11 in at 300 dpi (they also print on A4 with "fill page"): {len(mc.PATTERNS)} patterns in their original colors, each in {CW} colorways such as indigo, madder red, willow green and ochre gold, with large-scale, aged and faded versions, plus {mc.KIND_COUNTS["solid"]} matching solids and {mc.KIND_COUNTS["plain"]} textures (parchment, ledger, grid, dot grid, kraft, linen, music staff, tea stained)
- {mc.EPHEMERA_COUNT} ephemera pieces in a printable PDF ({{pdf_pages}} pages, US Letter and A4): {mc.COUNTS["journal"]} journaling cards, {mc.COUNTS["pocket"]} pocket cards, {mc.COUNTS["tag"]} tags, {mc.COUNTS["bookmark"]} bookmarks, {mc.COUNTS["band"]} belly bands, {mc.COUNTS["label"]} bookplate labels and {mc.COUNTS["fold"]} folding pockets, with crop marks
- A how-to guide and a numbered paper index with clickable contents

HOW YOU GET IT
Your download holds the 2 ephemera PDFs, 2 ZIPs (the {mc.KIND_COUNTS["original"]} originals; the faded papers and textures) and a Thank You PDF with the link to the folder of all {len(mc.PAPERS)} papers.

LICENSE
Personal use, and commercial use for handmade items you make and sell (journals, cards, gifts). Please do not resell or share the digital files.

This is a digital download. No physical item will be shipped."""


def paper(key: str, width: int, name: str | None = None) -> RenderTarget:
    """One full paper, from the Sample papers preview."""
    return RenderTarget(name or f"paper_{key}", ms.PREVIEW_STEM, ms.marker(key), width, trim=False)


def page(key: str, width: int, name: str | None = None, box: tuple | None = None,
         anchors: tuple[str, ...] = ()) -> RenderTarget:
    """A page (or part of it) of the US Letter Sample ephemera PDF."""
    return RenderTarget(name or f"page_{key}", Variant.SAMPLE, ms.marker(key), width, trim=False, box=box,
                        anchors=anchors)


def block_box(key: str, pad: float = 0.012) -> tuple[float, float, float, float]:
    """The first block of a sheet page (its pieces), as page fractions, with a little paper around it."""
    sp = next(s for s in mc.SHEET_PAGES if s.key == key)
    n = sp.blocks[0].count - 1
    x0, y0, _, _ = ms.piece_box(mc.LETTER, key, 0, 0)
    _, _, x1, y1 = ms.piece_box(mc.LETTER, key, 0, n)
    return (x0 - pad, y0 - pad, x1 + pad, y1 + pad)


COVER_PAPERS = ("p3", "p6")                              # m1: the open journal's two pages
# m1: the two deckled pages merge with the page edges below them, so their corners are measured (2048 px
# photo, set just inside the deckle): TL, TR, BR, BL.
COVER_CORNERS = (((440, 665), (978, 662), (1040, 1420), (468, 1418)),
                 ((1008, 652), (1530, 610), (1615, 1374), (1070, 1426)))
COVER_CROP = (0.153, 0.234, 0.66)                        # the open journal fills the stage
COVER_OFFSET = 44
STACK_PAPER = "p5-teal"
# m2: the front sheet of the aged stack; m3: the top face of the closed stack (torn edges: measured corners).
LOOSE_CORNERS = ((790, 540), (1440, 640), (1395, 1440), (560, 1320))
LOOSE_CROP = (0.2, 0.0, 0.698)          # m2 without the engraved wax seal (bottom) and the pocket watch (left)
STACK_CORNERS = ((935, 1160), (1425, 1245), (1205, 1555), (510, 1465))


def pinned(corners: tuple, render: str) -> Placement:
    """A paper printed onto a sheet whose corners were measured on the owner's 2048 px photo."""
    cx, cy = sum(x for x, _ in corners) / 4 / 2048, sum(y for _, y in corners) / 4 / 2048
    return Placement((cx, cy), render, paper="F4ECDB", margin=0.0, stretch=True,
                     corners=tuple((x / 2048, y / 2048) for x, y in corners))
PAPER_TILES = (("p3", "Thrush Orchard"), ("p6-indigo", "Tulip and Peony Indigo"), ("p2-aged", "Rose Trellis Aged"),
               ("p8-ochre", "Oak Grove Ochre"), ("solid-teal-linen", "Peacock Teal Linen"), ("p1-faded", "Acanthus Faded"))
SHEET_TILES = (("journal-1", "Journaling Cards"), ("pocket-1", "Pocket Cards"), ("tag-2", "Tags"),
               ("bookmark-1", "Bookmarks"), ("label-1", "Bookplate Labels"), ("fold-1", "Folding Pockets"))
_SIG_CARDS = mc.page_items(next(sp for sp in mc.SHEET_PAGES if sp.key == "journal-1"), True)[0][1]
SIG_TITLES = (mc.PAPER_BY_KEY[_SIG_CARDS[1].paper].title, mc.PAPER_BY_KEY[_SIG_CARDS[3].paper].title)  # open cards
SIG_ANCHORS = ("Oct 12", SIG_TITLES[0], SIG_TITLES[1], "Tea at four,")


def listing_content() -> DesignedListing:
    papers = [paper(k, 1400, f"cover_{k}") for k in COVER_PAPERS]
    paper_tiles = [paper(k, 1100, f"tile_{k}") for k, _cap in PAPER_TILES]
    sheet_tiles = [page(k, 1100, f"tile_{k}") for k, _cap in SHEET_TILES]
    sig = page("journal-1", 2900, "sig_cards", box=block_box("journal-1"), anchors=SIG_ANCHORS)
    stack = paper(STACK_PAPER, 1600, "photo_stack_paper")
    loose = paper("p7-madder", 1600, "photo_loose_paper")
    inside = [page(k, 1800, f"inside_{k}") for k in ("cover", "guide", "index-1")]
    sizes = [page(k, 1800, f"size_{k}") for k in ("tag-1", "fold-1")]
    step = page("journal-1", 1800, "step_journal-1")
    lens = paper("p3", 4200, "lens_paper")
    close = paper("p3", 2600, "close_paper")
    spec = page("pocket-1", 2400, "spec_pocket")
    photos = (PhotoScene("photo_cover", f"{ART}/m1.jpg",
                         tuple(Placement((sum(x for x, _ in c) / 4 / 2048, sum(y for _, y in c) / 4 / 2048),
                                         f"cover_{k}", paper="F4ECDB", margin=0.0, stretch=True,
                                         corners=tuple((x / 2048, y / 2048) for x, y in c))
                               for c, k in zip(COVER_CORNERS, COVER_PAPERS)), crop=COVER_CROP),
              PhotoScene("photo_loose", f"{ART}/m2.jpg", (pinned(LOOSE_CORNERS, "photo_loose_paper"),),
                         crop=LOOSE_CROP),
              PhotoScene("photo_stack", f"{ART}/m3.jpg", (pinned(STACK_CORNERS, "photo_stack_paper"),)))
    pieces_line = f"{mc.EPHEMERA_COUNT} ephemera"
    slots = (
        ImageSlot("William_Morris_Junk_Journal", "cover", "Morris Junk Journal",
                  "William Morris style · printable kit",
                  (("subtitle", (f"{len(mc.PAPERS)} papers", pieces_line, "US Letter + A4")),
                   ("photo", ("photo_cover", COVER_OFFSET)),
                   ("renders", ("photo_cover",)),
                   ("seal", (str(TOTAL), "Pieces")),
                   ("badges", (f"{len(mc.PATTERNS)} Patterns · {CW} Colorways", "Cards, Tags + Pockets")))),
        ImageSlot("Everything_Included", "included", f"{TOTAL} Pieces Included", "Everything included",
                  (("subtitle", (f"{len(mc.PAPERS)} papers", "journaling cards", "tags", "labels", "pockets")),
                   ("tiles", (*((f"tile_{k}", cap) for k, cap in PAPER_TILES),
                              *((f"tile_{k}", cap) for k, cap in SHEET_TILES))),
                   ("renders", (*(f"tile_{k}" for k, _c in PAPER_TILES), *(f"tile_{k}" for k, _c in SHEET_TILES))),
                   ("cols", 4), ("tile_width", 198),
                   ("chip", f"{len(mc.PAPERS)} papers · {mc.EPHEMERA_COUNT} ephemera · {ms.page_count()}-page PDF"))),
        ImageSlot("Write_On_Every_Card", "signature", "Ready to Write On", "The details",
                  (("subtitle", ("Cream writing panels", "pattern frames", "crop marks")),
                   ("render", "sig_cards"), ("page_width", 640),
                   ("anchor_render", "sig_cards"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Lined writing panels", "Write, stamp or collage", "Oct 12"),
                              ("Every paper named", "Match cards to your pages", SIG_TITLES[0]),
                              (f"{CW} colorways", "Of every pattern, plus the original", SIG_TITLES[1]),
                              ("Blank in your file", "Example writing shown here", "Tea at four,"))),
                   ("renders", ("sig_cards",)))),
        ImageSlot("Print_And_Bind", "device", "Print, Cut, Bind", "Instant download",
                  (("subtitle", ("Print at home", "cut", "bind")),
                   ("photo", ("photo_stack", 1400, -486, -437)), ("panel_width", 700), ("renders", ("photo_stack",)),
                   ("apps", "Any home printer · JPG + PDF"),
                   ("features", (("Papers as JPG files", "8.5 x 11 in, fit A4"),
                                 ("Ephemera as PDF", "US Letter + A4, crop marks"),
                                 ("Fold the pockets", "Score lines printed on"))))),
        ImageSlot("Inside_The_PDF", "showcase", "Guide and Index", "Inside the PDF",
                  (("subtitle", ("Clickable contents", "how-to guide", "paper index")),
                   ("pages", (("inside_cover", "Cover + Contents", "Tap to jump to any page"),
                              ("inside_guide", "How to Use", "Printing, paper, the 8 patterns"),
                              ("inside_index-1", "Paper Index", f"All {len(mc.PAPERS)} papers by number"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_cover", "inside_guide", "inside_index-1")))),
        ImageSlot("Colorways", "versions", f"{CW} Colorways Each", "More ways to use it",
                  (("subtitle", (f"Every pattern in {CW} more colors", "plus aged and faded")),
                   ("photo", ("photo_loose", 240)), ("renders", ("photo_loose",)),
                   ("labels", ((72 + 0.5 * 1356, f"Original + {CW} colorways", "for every pattern"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Print, Cut, Journal", "How it works",
                  (("subtitle", ("Instant download", "home printer")),
                   ("steps", (("size_tag-1", "Print", "PDF at 100%"),
                              ("size_fold-1", "Cut + fold", "Crop marks, score lines"),
                              ("step_journal-1", "Journal", "Write, tuck, tie"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("size_tag-1", "size_fold-1", "step_journal-1")))),
        ImageSlot("Close_Up", "closeup", "Painted Patterns Up Close", "Close-up",
                  (("subtitle", ("Arts and Crafts style", "rich detail")),
                   ("render", "close_paper"), ("lens_render", "lens_paper"), ("page_width", 590),
                   ("zoom", (0.2, 0.22, 0.8, 0.68)), ("lens", 560),
                   ("notes", (("8 original patterns", "Birds, roses, willow, oak"),
                              ("300 dpi papers", "Print sharp at 8.5 x 11 in"))),
                   ("renders", ("close_paper", "lens_paper")))),
        ImageSlot("Print_At_Home", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_pocket"), ("page_width", 520),
                   ("rows", (("Papers", f"{len(mc.PAPERS)} JPG, 8.5 x 11 in, 300 dpi"),
                             ("Ephemera", f"{mc.EPHEMERA_COUNT} ephemera, {ms.page_count()}-page PDF"),
                             ("Paper sizes", "US Letter + A4"),
                             ("Patterns", f"{len(mc.PATTERNS)}, each in {CW} colorways"),
                             ("Pieces", "cards, tags, labels, pockets"),
                             ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_pocket",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(ms.BUYER_FILES) + 1} files", "instant download")),
                   ("files", (("PDF", ms.THANK_YOU, f"Link to all {len(mc.PAPERS)} papers"),
                              *(("PDF", ms.ephemera_name(s), f"Ephemera, {ms.page_count()} pages, {s.label}")
                                for s in mc.SHEETS),
                              *(("ZIP", ms.zip_name(stem), label.capitalize()) for stem, label, _rule in ms.ZIPS))),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="William Morris Junk Journal",
        format_kicker="JPG papers + printable PDF",
        renders=(*papers, *paper_tiles, *sheet_tiles, sig, stack, loose, *inside, *sizes, step, lens, close, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_cards", "zoom", (0.5, 0.3)), VideoDetail("tile_journal-1", "pan", (0.5, 0.5))),
        highlights=(f"{len(mc.PAPERS)} papers", pieces_line, "US Letter + A4"),
        features=(
            Feature("pages", f"{len(mc.PAPERS)} papers", f"{len(mc.PATTERNS)} patterns in {CW} colorways, large, aged and faded."),
            Feature("printer", f"{mc.EPHEMERA_COUNT} ephemera", "Cards, tags, bookmarks, labels and pockets."),
            Feature("list", "2 sizes", "US Letter and A4, with crop marks."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in PAPER_TILES[:3]),
        steps=(Feature("printer", "Print", "Papers and ephemera at home."),
               Feature("edit", "Cut", "Cut on the crop marks."),
               Feature("list", "Journal", "Bind, write, tuck and tie.")),
        apps=("JPG", "PDF"),
        compat_note="JPG papers + printable PDF  ·  Instant download",
    )


def etsy_description() -> str:
    return ETSY_DESCRIPTION_TEMPLATE.replace("{pdf_pages}", str(ms.page_count()))


def listing_facts() -> dict[str, int]:
    """The real counts every number in the images and the Etsy text must match (bot.etsy_text)."""
    return {"papers": len(mc.PAPERS), "pieces": TOTAL, "ephemera": mc.EPHEMERA_COUNT, "colorways": CW,
            "patterns": len(mc.PATTERNS), "pages": ms.page_count(), "journaling cards": mc.COUNTS["journal"],
            "pocket cards": mc.COUNTS["pocket"], "bookmarks": mc.COUNTS["bookmark"], "belly bands": mc.COUNTS["band"],
            "folding pockets": mc.COUNTS["fold"], "solids": mc.KIND_COUNTS["solid"], "textures": mc.KIND_COUNTS["plain"],
            "originals": mc.KIND_COUNTS["original"], "files": len(ms.BUYER_FILES) + 1}
