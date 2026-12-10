"""Printable Gift Box Templates: every box style, pattern, paper and sample entry (one source of truth).

6 box styles x (12 patterns + 1 plain outline) = 78 print-ready templates, matching gift tags, and an SVG cut
file per style. The PDFs, the SVG files and the listing images all read these constants, so every count in
the images is the one in the files. Sizes are in inches (finished box: width x depth x height).
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Printable Gift Box Templates"
STEM = "Gift-Box-Templates"

# --- design system (Rule 4: the product's own look): Figtree labels + Pinyon Script gift labels -------------
FOREST = "2F5741"          # accent (listing images: brand forest)
FOREST_DEEP = "1F3D2B"
GOLD = "B7892F"
INK = "26302B"
MUTED = "66706A"
PAPER = "FFFFFF"           # templates print on plain white or colored cardstock
CREAM = "FBF7EF"           # info pages
HAND = "34465F"
FONTS = {"sans": {"regular": "Figtree-Regular.ttf", "semibold": "Figtree-SemiBold.ttf",
                  "bold": "Figtree-ExtraBold.ttf"},
         "script": {"regular": "PinyonScript-Regular.ttf"},
         "hand": {"regular": "PlaywriteUSTrad-Regular.ttf"}}


@dataclass(frozen=True)
class Pattern:
    key: str
    name: str
    group: str             # christmas | everyday | plain
    base: str              # background
    ink: str               # main motif color
    accent: str            # second color
    label_ink: str         # gift label border and script


PATTERNS = (
    Pattern("tartan", "Tartan Plaid", "christmas", "8E2B2B", "1F4D3A", "D9B45A", "8E2B2B"),
    Pattern("snow", "Snowflakes", "christmas", "1E3050", "FFFFFF", "AFC4DC", "1E3050"),
    Pattern("pine", "Pine Sprigs", "christmas", "F7F1E3", "3F6B4A", "A8322D", "3F6B4A"),
    Pattern("stars", "Gold Stars", "christmas", "1F4030", "D2AE55", "E8D49A", "1F4030"),
    Pattern("peppermint", "Peppermint Stripe", "christmas", "FFFFFF", "B43A3A", "E9B9B5", "B43A3A"),
    Pattern("buffalo", "Buffalo Check", "christmas", "A7322E", "1E1B1B", "5E1E1C", "A7322E"),
    Pattern("gingham", "Sage Gingham", "everyday", "FFFFFF", "8FAE91", "C9DAC9", "4F7A5A"),
    Pattern("dots", "Blush Polka Dot", "everyday", "F3D3CF", "FFFFFF", "E7B9B3", "A8545F"),
    Pattern("stripe", "Terracotta Stripe", "everyday", "FBF4EA", "C9734F", "E7B49B", "A4553A"),
    Pattern("herringbone", "Dusty Blue Herringbone", "everyday", "DCE6EF", "6E8AA6", "A9BCD0", "3D5670"),
    Pattern("kraft", "Kraft Speckle", "everyday", "C49A6C", "8A6440", "E3C9A6", "6B4A2B"),
    Pattern("scallop", "Plum Scallop", "everyday", "EFE3EE", "8A6585", "D3BCD0", "573F55"),
    Pattern("plain", "Plain Outline", "plain", "FFFFFF", "9A9A9A", "D6D6D6", "4A4A4A"),
)
BY_PATTERN = {p.key: p for p in PATTERNS}
PRINTED = tuple(p for p in PATTERNS if p.group != "plain")


@dataclass(frozen=True)
class Style:
    key: str
    name: str
    size: str              # finished size, for buyers
    use: str               # what it holds


STYLES = (
    Style("cube", "Cube Box", "2.25 x 2.25 x 2.25 in", "Candles, mugs of treats, jewelry"),
    Style("mini", "Mini Cube Box", "1.5 x 1.5 x 1.5 in", "Party favors, chocolates, rings"),
    Style("tall", "Tall Box", "1.75 x 1.75 x 3.5 in", "Mini bottles, ornaments, lip balm"),
    Style("pillow", "Pillow Box", "3.25 x 5 in (flat)", "Gift cards, scarves, cookies"),
    Style("gable", "Gable Box", "2 x 1.5 x 3 in + handle", "Favors, cookies, small toys"),
    Style("lid", "Lid Box", "2.25 x 2.25 x 1.5 in", "Jewelry, keepsakes, cufflinks"),
)
BY_STYLE = {s.key: s for s in STYLES}
TEMPLATE_COUNT = len(STYLES) * len(PATTERNS)


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float
    margin: float = 0.25           # print-safe side margin, inches
    head: float = 0.75             # header band (from the top edge)
    foot: float = 0.45             # legend band (from the bottom edge)

    @property
    def area(self) -> tuple[float, float]:
        """The space a dieline may use (inches)."""
        return self.w - 2 * self.margin, self.h - self.head - self.foot


LETTER = Paper("letter", "US Letter", 8.5, 11)
A4 = Paper("a4", "A4", 8.27, 11.69)
PAPERS = (LETTER, A4)


@dataclass(frozen=True)
class Words:
    sample: bool


BLANK = Words(False)
SAMPLE = Words(True)

# Sample labels and tags: a family's Christmas and a birthday table
SAMPLE_FROM = ("Grandma", "Emma", "Kate", "Aunt Rose", "Noah", "Mia & Leo", "Dad", "Olivia", "Sam",
               "Grace", "Uncle Ben", "Ava", "Liam")
SAMPLE_TO = ("Lucy", "Mom", "Mr. Hale", "Jack", "Nana", "Ella", "Max", "Ruby", "Ms. Ortiz", "Owen", "June", "Theo",
             "Isla")
