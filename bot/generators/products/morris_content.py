"""William Morris Junk Journal Kit: every paper, ephemera piece and page (one source of truth).

The kit is built from the owner's 8 Arts-and-Crafts style patterns (assets/william-morris-junk-journal p1-p8):

* Papers (JPG, 8.5 x 11 in, also fits A4 when printed "fill"): each pattern in its original colors, in 3 more
  colorways (printed-style tritone recolors) and as a large-scale detail, plus 4 coordinating papers drawn by
  code (aged parchment, ledger, grid, dot grid).
* Ephemera (printable PDF, US Letter + A4): journaling cards, pocket cards, tags, bookmarks, belly bands,
  labels and folding pockets cut from the same patterns, with cream writing panels and crop marks.

The printables and the listing images read these constants, so every count shown in the images is the one in
the files.
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "William Morris Junk Journal"
STEM = "William-Morris-Junk-Journal"
ART_FOLDER = "william-morris-junk-journal"

# --- design system (Rule 4: the product's own look) ------------------------------------------------------
# Arts-and-Crafts library: deep forest green and antique gold on warm parchment, Cormorant Garamond titles,
# Jost small-caps labels, double-rule frames like a 19th-century bookplate.
FOREST = "2F4A36"
FOREST_DEEP = "1E3124"
GOLD = "A8823C"
INK = "2B2620"
MUTED = "6E6556"
PARCHMENT = "F4ECDB"           # writing panels
PAGE = "FBF7EE"                # page background (prints clean)
HAND = "3A3226"                # sample handwriting (sepia ink)
FONTS = {"serif": {"semibold": "CormorantGaramond-SemiBold.ttf", "medium": "CormorantGaramond-Medium.ttf",
                   "italic": "CormorantGaramond-MediumItalic.ttf"},
         "sans": {"regular": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf", "semibold": "Jost-SemiBold.ttf"},
         "hand": {"regular": "PlaywriteUSTrad-Regular.ttf"}}


@dataclass(frozen=True)
class Pattern:
    key: str                   # p1..p8 (the owner's file)
    name: str                  # our own name (never a historic pattern's name)
    ink: str                   # its deepest color, for frames and titles on that pattern's pieces
    colorways: tuple[str, ...]


@dataclass(frozen=True)
class Colorway:
    key: str
    name: str
    shadow: str
    mid: str
    light: str


COLORWAYS = {c.key: c for c in (
    Colorway("indigo", "Indigo", "1D2742", "4D6890", "F2EAD8"),
    Colorway("madder", "Madder Red", "45201A", "A5493A", "F4E5CF"),
    Colorway("willow", "Willow Green", "22352A", "6E8D63", "F0EAD6"),
    Colorway("ochre", "Ochre Gold", "3D2E14", "B08A3A", "F6ECD0"),
    Colorway("plum", "Plum", "2D1F33", "7B5B87", "F1E7E9"),
    Colorway("teal", "Peacock Teal", "16343A", "4E8A88", "EEF0E6"),
    Colorway("rose", "Dusty Rose", "4A1F2B", "B0606E", "F6E6E6"),
    Colorway("slate", "Slate", "1F2428", "5E6A72", "EEEDEA"),
)}

# Each pattern in 6 of the 8 colorways (the two closest to its own colors are left out).
PATTERNS = (
    Pattern("p1", "Acanthus Scroll", "3B5A2B", ("indigo", "madder", "ochre", "plum", "rose", "slate")),
    Pattern("p2", "Rose Trellis", "6B4B4E", ("willow", "plum", "indigo", "ochre", "teal", "slate")),
    Pattern("p3", "Thrush Orchard", "22304F", ("madder", "willow", "ochre", "plum", "teal", "rose")),
    Pattern("p4", "Willow Leaf", "3F6B66", ("madder", "plum", "ochre", "indigo", "rose", "slate")),
    Pattern("p5", "Strawberry Garden", "1F2A44", ("teal", "madder", "willow", "ochre", "rose", "slate")),
    Pattern("p6", "Tulip and Peony", "8A3B24", ("indigo", "willow", "plum", "teal", "rose", "slate")),
    Pattern("p7", "Honeysuckle Meadow", "5D6E4E", ("indigo", "madder", "teal", "plum", "ochre", "rose")),
    Pattern("p8", "Oak Grove", "22382A", ("ochre", "madder", "indigo", "plum", "rose", "slate")),
)
BY_KEY = {p.key: p for p in PATTERNS}


@dataclass(frozen=True)
class Paper:
    number: int
    key: str                   # file stem part, e.g. p1-indigo
    title: str
    pattern: str | None        # p1..p8, None for a solid or plain paper
    kind: str                  # original | colorway | detail | aged | faded | solid | plain
    colorway: str | None = None

    @property
    def file(self) -> str:
        return f"WM-{self.number:03d}-{self.title.replace(' and ', ' ').replace(' ', '-')}.jpg"


# Coordinating papers drawn by code (seeded, identical in every build)
PLAINS = (("parchment", "Aged Parchment"), ("ledger", "Ledger Paper"), ("grid", "Grid Paper"),
          ("dots", "Dot Grid Paper"), ("kraft", "Kraft Paper"), ("linen", "Cream Linen"),
          ("music", "Music Staff Paper"), ("stained", "Tea Stained Paper"))
SOLID_STYLES = (("linen", "Linen"), ("wash", "Wash"))       # each colorway as a deep linen and a soft wash


def _papers() -> tuple[Paper, ...]:
    out: list[Paper] = []

    def add(key: str, title: str, pattern: str | None, kind: str, colorway: str | None = None) -> None:
        out.append(Paper(len(out) + 1, key, title, pattern, kind, colorway))

    for p in PATTERNS:
        add(p.key, p.name, p.key, "original")
    for p in PATTERNS:
        for c in p.colorways:
            add(f"{p.key}-{c}", f"{p.name} {COLORWAYS[c].name}", p.key, "colorway", c)
    for p in PATTERNS:
        add(f"{p.key}-detail", f"{p.name} Large", p.key, "detail")
    for p in PATTERNS:                                          # large scale in 3 of its colorways
        for c in p.colorways[:3]:
            add(f"{p.key}-{c}-large", f"{p.name} {COLORWAYS[c].name} Large", p.key, "detail", c)
    for p in PATTERNS:
        add(f"{p.key}-aged", f"{p.name} Aged", p.key, "aged")
    for p in PATTERNS:
        add(f"{p.key}-faded", f"{p.name} Faded", p.key, "faded")
    for c in COLORWAYS.values():
        for style, label in SOLID_STYLES:
            add(f"solid-{c.key}-{style}", f"{c.name} {label}", None, "solid", c.key)
    for key, title in PLAINS:
        add(key, title, None, "plain")
    return tuple(out)


PAPERS = _papers()
COLORWAYS_EACH = len(PATTERNS[0].colorways)            # 48 colorway papers / 8 patterns = 6: the one number
assert all(len(p.colorways) == COLORWAYS_EACH for p in PATTERNS)
PAPER_BY_KEY = {p.key: p for p in PAPERS}
PAPER_W_IN, PAPER_H_IN, PAPER_DPI = 8.5, 11.0, 300      # print resolution; the Drive folder has every paper
KIND_LABELS = (("original", "originals"), ("colorway", "colorways"), ("detail", "large-scale"), ("aged", "aged"),
               ("faded", "faded"), ("solid", "solids"), ("plain", "textures"))
KIND_COUNTS = {k: sum(1 for p in PAPERS if p.kind == k) for k, _l in KIND_LABELS}
# The Etsy download holds 2 ZIPs (each < 20 MB); every paper is in the Drive folder (Thank You PDF link)
DOWNLOAD_KINDS = {"Papers-Part-1": ("original",), "Papers-Part-2": ("plain", "faded")}
LICENSE = ("Personal use, and commercial use for handmade items you make and sell (journals, cards, gifts). "
           "Do not resell or share the digital files.")


# --- print sizes -------------------------------------------------------------------------------------------
GRID_W, GRID_H = 7.5, 10.0


@dataclass(frozen=True)
class Sheet:
    key: str
    label: str
    w: float
    h: float


LETTER = Sheet("letter", "US Letter", 8.5, 11)
A4 = Sheet("a4", "A4", 8.27, 11.69)
SHEETS = (LETTER, A4)


@dataclass(frozen=True)
class Piece:
    """One kind of ephemera and its cut size (inches)."""
    key: str
    label: str
    w: float
    h: float
    note: str

    @property
    def inches(self) -> str:
        return f"{self.w:g} x {self.h:g} in"


PIECES = (
    Piece("journal", "Journaling Cards", 3.0, 4.0, "Lined cream panel on a pattern frame"),
    Piece("pocket", "Pocket Cards", 2.5, 3.5, "Fits a standard trading-card sleeve"),
    Piece("tag", "Tags", 2.25, 4.5, "Punch the ring, add twine or ribbon"),
    Piece("bookmark", "Bookmarks", 2.0, 7.0, "Double the paper for a sturdy marker"),
    Piece("band", "Belly Bands", 7.5, 1.25, "Wrap a signature or a bundle of cards"),
    Piece("label", "Labels", 3.5, 1.5, "Bookplate frames for titles and dates"),
    Piece("fold", "Folding Pockets", 6.0, 8.0, "Cut, score the dashed lines, fold and glue"),
)
PIECE_BY_KEY = {p.key: p for p in PIECES}


@dataclass(frozen=True)
class Block:
    piece: str
    cols: int
    rows: int

    @property
    def count(self) -> int:
        return self.cols * self.rows

    @property
    def size(self) -> tuple[float, float]:
        p = PIECE_BY_KEY[self.piece]
        return p.w * self.cols, p.h * self.rows


@dataclass(frozen=True)
class SheetPage:
    key: str
    title: str
    blocks: tuple[Block, ...]
    tip: str

    @property
    def height(self) -> float:
        return sum(b.size[1] for b in self.blocks) + BLOCK_GAP * (len(self.blocks) - 1)


BLOCK_GAP = 0.3
SHEET_PAGES = (
    *(SheetPage(f"journal-{i}", "Journaling Cards", (Block("journal", 2, 2),),
                "3 x 4 in. Write on the cream panel, or cut it out as a separate card.") for i in (1, 2, 3, 4)),
    *(SheetPage(f"pocket-{i}", "Pocket Cards and Belly Band", (Block("pocket", 3, 2), Block("band", 1, 1)),
                "Pocket cards 2.5 x 3.5 in. The band wraps a signature or a bundle of cards.") for i in (1, 2)),
    *(SheetPage(f"tag-{i}", "Tags", (Block("tag", 3, 2),),
                "2.25 x 4.5 in. Punch the ring and add twine, ribbon or lace.") for i in (1, 2)),
    *(SheetPage(f"bookmark-{i}", "Bookmarks and Belly Band", (Block("bookmark", 3, 1), Block("band", 1, 1)),
                "Bookmarks 2 x 7 in. Print two and glue them back to back for a sturdy marker.") for i in (1, 2)),
    SheetPage("label-1", "Bookplate Labels", (Block("label", 2, 6),),
              "3.5 x 1.5 in. Titles, dates and names for pages, pockets and spines."),
    *(SheetPage(f"fold-{i}", "Folding Pocket", (Block("fold", 1, 1),),
                "Cut on the solid line, score the dashed lines, fold the flaps in and glue.") for i in (1, 2)),
)
COUNTS = {p.key: sum(b.count for page in SHEET_PAGES for b in page.blocks if b.piece == p.key) for p in PIECES}
EPHEMERA_COUNT = sum(COUNTS.values())


@dataclass(frozen=True)
class Item:
    """One printed piece: its paper (pattern or colorway) and, in the Sample, its handwriting."""
    piece: str
    paper: str                 # key into PAPERS
    words: tuple[str, ...] = ()


# Sample journaling (the listing images): the buyer is a junk journaler, so the cards hold short nature-diary
# notes in sepia handwriting.
SAMPLE_WORDS = (
    ("Oct 12", "A slow walk through", "the orchard, pockets", "full of oak leaves."),
    ("Tea at four,", "rain on the window,", "a new chapter begun."),
    ("Pressed today:", "two violets and", "a sprig of fern."),
    ("Remember", "the robin on the", "garden gate."),
    ("Nov 3", "Bound the first", "signature, deep", "green thread."),
    ("Little joys:", "warm bread,", "a letter from Anne."),
)
LABEL_WORDS = ("Botanical Notes", "Autumn 2026", "Pressed Flowers", "Letters", "Garden Diary", "Tea and Pages")
POOL = tuple(p.key for p in PAPERS if p.kind == "original" or
             (p.kind == "colorway" and p.colorway in ("indigo", "madder", "willow", "ochre", "plum", "teal")))


def page_items(page: SheetPage, sample: bool) -> list[tuple[Block, tuple[Item, ...]]]:
    """Each block of a sheet page with its pieces; papers rotate through all patterns and colorways so every
    sheet is varied and every paper appears on some ephemera."""
    out = []
    page_no = SHEET_PAGES.index(page)
    first = sum(b.count for sp in SHEET_PAGES[:page_no] for b in sp.blocks)   # pieces before this page
    for b_no, block in enumerate(page.blocks):
        pieces = []
        start = first + sum(b.count for b in page.blocks[:b_no])
        for i in range(block.count):
            n = start + i                            # every piece in print order: 0, 1, 2 ... 63
            paper = POOL[(n * 5) % len(POOL)]        # steps of 5 through a pool of 43: every paper is used
            words: tuple[str, ...] = ()
            if sample and block.piece == "journal" and i % 2 == 0:
                words = SAMPLE_WORDS[(page_no * 2 + i // 2) % len(SAMPLE_WORDS)]
            elif sample and block.piece == "label" and i < len(LABEL_WORDS):
                words = (LABEL_WORDS[i],)
            pieces.append(Item(block.piece, paper, words))
        out.append((block, tuple(pieces)))
    return out
