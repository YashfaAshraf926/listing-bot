"""Library Card Bookmarks: every design, size, sheet and sample entry (one source of truth).

The printable PDFs and the listing images read these constants, so every count shown in the images is the
one in the files. 30 designs: 24 quote bookmarks (two per vintage motif) + 6 useful ones (date due card,
reading log, to-be-read list, book review, book club, borrower's card). Each prints in two sizes:

* Wide 2.5 x 5 in: a real library card's proportions, 6 per sheet (3 x 2);
* Slim 1.5 x 5 in: 10 per sheet (5 x 2).

Both grids are 7.5 x 10 in, centered on US Letter and A4, with crop marks in the margin. One back design
(the owner's book-stack art + "This book belongs to") prints on the reverse of every sheet.
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Library Card Bookmarks"
STEM = "Library-Card-Bookmarks"
ART_FOLDER = "library-card-bookmark"          # assets/<folder>: a1 (12 motifs, 4 x 3 grid), a2 (book stack)

# --- design system (Rule 4: the product's own look) ------------------------------------------------------
# Vintage library: manila card stock, typewriter labels, rubber-stamp red, Cormorant Garamond quotes.
RUST = "B5643F"            # accent (listing images: terracotta family)
RUST_DEEP = "7A4030"
STAMP = "B23A32"           # sample date stamps
INK = "2E2A26"
MUTED = "6B6259"
PAPER = "FFFDF8"           # page background (prints clean)
HAND = "34465F"            # sample handwriting (blue-black pen)
FONTS = {"serif": {"semibold": "CormorantGaramond-SemiBold.ttf", "medium": "CormorantGaramond-Medium.ttf",
                   "italic": "CormorantGaramond-MediumItalic.ttf"},
         "mono": {"regular": "IBMPlexMono-Regular.ttf", "medium": "IBMPlexMono-Medium.ttf",
                  "semibold": "IBMPlexMono-SemiBold.ttf"},
         "hand": {"regular": "PlaywriteUSTrad-Regular.ttf"}}


@dataclass(frozen=True)
class Tone:
    """One card color: card stock, ruled lines and the deep shade for titles."""
    name: str
    card: str
    line: str
    deep: str

    @property
    def css(self) -> str:
        return f"--card: #{self.card}; --line: #{self.line}; --deep: #{self.deep};"


TONES = (Tone("manila", "F6E9C8", "D9C08A", "7A5A1E"),
         Tone("sage", "E3ECDD", "AFC3A5", "3F5D3A"),
         Tone("blush", "F6E1DC", "DDB0A6", "8A3F33"),
         Tone("sky", "DFE9F1", "A9C0D3", "355672"),
         Tone("butter", "FAF0CF", "E2CE8A", "7D6417"),
         Tone("lilac", "ECE4F0", "C3B2CF", "5B4570"))


# --- the owner's 12 motifs (a1, read left to right, top to bottom) -------------------------------------------
MOTIFS = ("books", "open_book", "glasses", "tea", "stamp", "catalog", "lamp", "pen", "cat", "fern", "shelf",
          "hourglass")


@dataclass(frozen=True)
class Design:
    key: str
    motif: str
    title: str             # the quote, or the useful card's name
    kind: str              # quote | due | log | tbr | review | club | borrower
    tone: Tone


_QUOTES = {
    "books": ("Just One More Chapter", "My TBR Pile Has a TBR Pile"),
    "open_book": ("Lost in a Good Book", "Read Between the Lines"),
    "glasses": ("Professional Page Turner", "Glasses On, World Off"),
    "tea": ("Tea, a Book and Quiet", "Steeped in Stories"),
    "stamp": ("Overdue and Unbothered", "Stamped: Certified Book Lover"),
    "catalog": ("Filed Under: Can't Stop Reading", "Checked Out of Reality"),
    "lamp": ("Up Past Bedtime, Reading", "Reading by Lamplight"),
    "pen": ("Annotate Everything", "Write in the Margins"),
    "cat": ("Do Not Disturb: Reading", "Cat Naps and Chapters"),
    "fern": ("Grow Through What You Read", "Bookish and Blooming"),
    "shelf": ("Shelf Control Is a Myth", "Home Is a Full Bookshelf"),
    "hourglass": ("Five More Minutes", "Time Flies When You Read"),
}
_USEFUL = (("due", "stamp", "Date Due"), ("log", "open_book", "Reading Log"), ("tbr", "books", "To Be Read"),
           ("review", "glasses", "Book Review"), ("club", "tea", "Book Club"),
           ("borrower", "catalog", "Borrower's Card"))


def _designs() -> tuple[Design, ...]:
    out, i = [], 0
    for round_ in (0, 1):
        for motif in MOTIFS:
            out.append(Design(f"q{len(out) + 1:02d}", motif, _QUOTES[motif][round_], "quote", TONES[i % len(TONES)]))
            i += 1
    for kind, motif, title in _USEFUL:
        out.append(Design(kind, motif, title, kind, TONES[i % len(TONES)]))
        i += 1
    return tuple(out)


DESIGNS = _designs()
BY_KEY = {d.key: d for d in DESIGNS}
QUOTE_COUNT = sum(d.kind == "quote" for d in DESIGNS)
USEFUL_COUNT = len(DESIGNS) - QUOTE_COUNT


# --- sizes and papers ------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Size:
    key: str
    label: str
    w: float               # inches
    h: float
    cols: int
    rows: int
    scale: float           # type scale on the card

    @property
    def per_sheet(self) -> int:
        return self.cols * self.rows

    @property
    def sheets(self) -> int:
        return -(-len(DESIGNS) // self.per_sheet)

    @property
    def inches(self) -> str:
        return f"{self.w:g} x {self.h:g} in"


WIDE = Size("wide", "Wide", 2.5, 5.0, 3, 2, 1.0)
SLIM = Size("slim", "Slim", 1.5, 5.0, 5, 2, 0.78)
SIZES = (WIDE, SLIM)
GRID_W, GRID_H = 7.5, 10.0                     # both sizes fill the same 7.5 x 10 in block


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float

    @property
    def left(self) -> float:
        return round((self.w - GRID_W) / 2, 4)

    @property
    def top(self) -> float:
        return round((self.h - GRID_H) / 2, 4)


LETTER = Paper("letter", "US Letter", 8.5, 11)
A4 = Paper("a4", "A4", 8.27, 11.69)
PAPERS = (LETTER, A4)
INFO_MARGIN = 0.5                              # cover and guide pages


@dataclass(frozen=True)
class Words:
    sample: bool


BLANK = Words(False)
SAMPLE = Words(True)

# --- sample entries (a real reader's cards) ----------------------------------------------------------------
SAMPLE_DUE = ("SEP 08 2026", "SEP 29 2026", "OCT 13 2026", "NOV 03 2026", "NOV 24 2026", "DEC 15 2026",
              "JAN 05 2027", "JAN 26 2027", "FEB 16 2027", "MAR 09 2027", "MAR 30 2027")
SAMPLE_BORROWERS = ("M. Carter", "J. Alvarez", "R. Okafor", "L. Chen", "A. Novak", "S. Patel", "E. Brooks",
                    "D. Kim", "H. Moreau")
SAMPLE_LOG = (("The Night Circus", "Oct 2"), ("Circe", "Oct 19"), ("Rebecca", "Nov 4"), ("Piranesi", "Nov 20"),
              ("Emma", "Dec 6"), ("Beloved", "Dec 22"), ("Dune", "Jan 9"))
SAMPLE_TBR = ("Middlemarch", "The Hobbit", "Jane Eyre", "Pachinko", "Educated", "Persuasion", "Kindred")
SAMPLE_REVIEW = ("Little Women", 5, "Warm, funny and wise.")
SAMPLE_CLUB = ("The Secret Garden", "First Tuesday, 7 pm", ("Ch. 1-9", "Ch. 10-18", "Ch. 19-27"))
SAMPLE_OWNER = ("Eleanor Hayes", "Maple Street Book Club")


def sheets(size: Size) -> list[tuple[Design, ...]]:
    """The designs on each sheet of a size, in order (the last sheet repeats the first designs to fill it)."""
    n = size.per_sheet
    out = []
    for s in range(size.sheets):
        chunk = list(DESIGNS[s * n:(s + 1) * n])
        chunk += DESIGNS[:n - len(chunk)]
        out.append(tuple(chunk))
    return out
