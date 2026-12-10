"""Christmas Wreath Craft: every piece, size and color (one source of truth).

A build-your-own Christmas wreath for kids (color, cut and paste): 2 wreath bases (classic evergreen and gingerbread
cookie), 72 decorations (12 character heads, 12 Christmas motifs and 24 icons reused from our Christmas art, 12 new
wreath extras and 12 word tags), 4 bows and a name banner, all colored and black-and-white, in 2 sizes: a big door
wreath (each base split across 4 pages with tape tabs) and a 1-page small wreath. The art module, the pages and the
listing images all read these constants, so every count in the images is the one in the files.

Owner's art (assets/christmas-wreath/): wreath-classic, wreath-gingerbread, wreath-bows (2 x 2: red, gold, plaid,
green), wreath-extras (3 x 4), name-banner, and their -bw line-art copies (the owner saved four of them under generated
names: identified by their drawing and renamed on Dec 5). wreath-extras has no line-art sheet: wreath_art traces it.
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Christmas Wreath Craft"
STEM = "Christmas-Wreath-Craft"
ART_DIR_NAME = "christmas-wreath"

# --- design system (Rule 4): ListingSerif titles + Jost labels, poppy red + forest + gold on warm cream --------
RED = "B0302A"             # accent (listing images): a warm poppy red, apart from the bingo pine and roll cranberry
RED_DEEP = "7A1D18"
FOREST = "2F5B3A"
GOLD = "C29A45"
INK = "2A2422"
MUTED = "6B625D"
CREAM = "FBF5EA"
LINE = "E9DFCF"
FONTS = {"serif": {"semibold": "ListingSerif-SemiBold.ttf", "italic": "ListingSerif-MediumItalic.ttf"},
         "sans": {"regular": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf", "semibold": "Jost-SemiBold.ttf"}}

# --- true sizes (inches) ---------------------------------------------------------------------------------------
DPI = 300                  # art pieces are made at this resolution (the big bases at BIG_DPI)
BIG_D = 13.5               # big door wreath: outer cut diameter; each quarter fits one page with its tape tab
BIG_DPI = 200              # the owner's 2048 px sheets hold the ring at about 130 dpi at 13.5 in: 200 dpi is plenty
TAB = 0.4                  # tape / glue tab on one joint of each quarter
SMALL_D = 7.0              # small wreath: one page
BIG_PIECE = 2.0            # decoration size (longest side, cut line included) for the big wreath
SMALL_PIECE = 1.05         # ... and for the small wreath
BIG_BOW = 4.2              # bow height, big wreath
SMALL_BOW = 2.0
BIG_BANNER = 7.0           # banner width, big wreath
SMALL_BANNER = 3.5
BIG_PER_PAGE = 12          # decorations per page (3 x 4) for the big wreath
SMALL_PER_PAGE = 36        # (6 x 6) for the small wreath


@dataclass(frozen=True)
class Base:
    key: str
    name: str
    sheet: str             # without .jpg; the line art is <sheet>-bw.jpg


BASES = (Base("classic", "Classic Evergreen", "wreath-classic"), Base("gingerbread", "Gingerbread Cookie", "wreath-gingerbread"))
BASE_BY_KEY = {b.key: b for b in BASES}
QUARTERS = (("tl", "top left"), ("tr", "top right"), ("br", "bottom right"), ("bl", "bottom left"))   # glue order


@dataclass(frozen=True)
class Bow:
    key: str
    name: str
    slot: int              # reading order on wreath-bows (2 x 2)


BOWS = (Bow("red", "Red Bow", 0), Bow("gold", "Gold Bow", 1), Bow("plaid", "Plaid Bow", 2), Bow("green", "Green Bow", 3))


@dataclass(frozen=True)
class Decoration:
    key: str
    label: str
    source: str            # bingo (a Christmas Bingo picture, by its key) | extras (wreath-extras slot) | tag (word tag)
    ref: str | int         # the bingo picture key, the extras slot, or the tag's words


EXTRAS = ("Pinecone", "Cinnamon Sticks", "Orange Slice", "Lantern", "Cardinal", "Robin", "Gingerbread House",
          "Fairy Lights", "Peppermint", "Toy Drum", "Star Cookie", "Little Angel")
TAGS = ("Merry Christmas", "Joy", "Noel", "Peace", "Ho Ho Ho", "Let It Snow", "Believe", "Warm Wishes",
        "Happy Holidays", "Cheer", "Love", "Jingle All the Way")
BINGO_KEYS = ("santa", "mrs-claus", "elf", "snowman", "reindeer", "penguin", "gingerbread-man", "polar-bear", "angel",
              "nutcracker", "mouse", "christmas-tree",
              "holly", "gold-star", "snowflake", "candy-cane", "ornament", "pine-branch", "gift-box", "mitten",
              "jingle-bell", "gingerbread-heart", "red-berries", "green-bow",
              "stocking", "wreath", "sleigh", "hot-cocoa", "star-ornament", "lights", "candle", "santa-hat",
              "snow-globe", "sugar-cookie", "presents", "drum",
              "gold-snowflake", "mistletoe", "poinsettia", "fireplace", "christmas-house", "igloo", "ice-skates",
              "sled", "scarf", "earmuffs", "teddy-bear", "toy-train")


def _key(label: str) -> str:
    return label.lower().replace(".", "").replace("'", "").replace(" ", "-")


def _decorations() -> tuple[Decoration, ...]:
    from bot.generators.products import bingo_content as bc
    out = [Decoration(k, bc.BY_KEY[k].label, "bingo", k) for k in BINGO_KEYS]
    out += [Decoration(f"x-{_key(label)}", label, "extras", i) for i, label in enumerate(EXTRAS)]
    out += [Decoration(f"tag-{_key(words)}", f"“{words}”", "tag", words) for words in TAGS]
    return tuple(out)


DECORATIONS = _decorations()
DECO_BY_KEY = {d.key: d for d in DECORATIONS}

# The finished-look wreaths (cover, how-to, listing images): which decorations go around each base, clockwise from
# the top right (the bow covers the top). Characters, then motifs and extras in turn, so every look is varied.
LOOK = {
    "classic": ("santa", "x-cardinal", "candy-cane", "snowman", "x-orange-slice", "ornament", "reindeer", "gift-box",
                "x-pinecone", "penguin", "jingle-bell", "x-star-cookie", "elf", "poinsettia", "x-lantern",
                "gingerbread-man", "holly", "polar-bear"),
    "gingerbread": ("mrs-claus", "x-peppermint", "gold-star", "x-gingerbread-house", "snow-globe", "angel",
                    "x-cinnamon-sticks", "mitten", "nutcracker", "sugar-cookie", "x-robin", "christmas-tree",
                    "hot-cocoa", "mouse", "stocking", "x-toy-drum"),
}

SAMPLE_NAMES = ("Emma", "The Carter Family", "Merry Christmas")   # the Sample file's filled-in banners


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float
    margin: float = 0.5


PAPERS = (Paper("letter", "US Letter", 8.5, 11.0), Paper("a4", "A4", 8.27, 11.69))
