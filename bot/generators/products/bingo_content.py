"""Christmas Bingo: every picture, card and color (one source of truth).

48 labeled pictures from the owner's art: 12 character heads (reused from the Christmas Paper Roll Craft sheets),
12 Christmas motifs (christmas-motifs.jpg) and 24 new icons (bingo-icons-1/2.jpg). 100 unique 5 x 5 cards with a FREE
center, each picture used on exactly 50 cards (a fair game). The art module, the pages and the listing images all
read these constants, so every count in the images is the one in the files.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

PRODUCT_NAME = "Christmas Bingo"
STEM = "Christmas-Bingo"
ART_DIR_NAME = "christmas-bingo"
HEADS_DIR_NAME = "christmas-paper-roll-craft"      # the 12 character heads (+ -bw) and christmas-motifs live there

# --- design system (Rule 4): Figtree ExtraBold labels + Pinyon Script "Christmas" title (2 fonts only), pine + cranberry + gold ----------
PINE = "1E4A34"            # accent (listing images)
PINE_DEEP = "123222"
CRANBERRY = "A3202E"
CRANBERRY_DEEP = "6E1019"
GOLD = "C79A3E"
INK = "1F2A24"
CREAM = "FBF6EE"
RULE = "1F4D2B"             # grid lines (owner: dark green, 2x thicker)
TITLE_RED = "9E1B1B"        # the "Christmas" script title (owner, Dec 5)
LABEL = "1A1A1A"            # picture labels (owner: near-black, bold caps)
FONTS = {"sans": {"bold": "Figtree-ExtraBold.ttf", "semi": "Figtree-SemiBold.ttf", "regular": "Figtree-Regular.ttf"},
         "script": {"regular": "PinyonScript-Regular.ttf"}}

GRID = 5
FREE_INDEX = 12            # the center square
CARDS = 100
SEED = 20261205


@dataclass(frozen=True)
class Picture:
    key: str
    label: str
    sheet: str             # source sheet (without .jpg); heads come from the paper roll craft head sheets
    slot: int              # reading order on the sheet (3 x 4 sheets: 0-11; head sheets 2 x 2: 0-3)
    group: str             # heads | motifs | icons


def _icons(sheet: str, labels: tuple[str, ...]) -> tuple[Picture, ...]:
    return tuple(Picture(_key(l), l, sheet, i, "icons" if sheet.startswith("bingo") else "motifs")
                 for i, l in enumerate(labels))


def _key(label: str) -> str:
    return label.lower().replace(".", "").replace(" ", "-")


HEADS = tuple(Picture(_key(name), name, f"heads-{sheet}", slot, "heads") for name, sheet, slot in (
    ("Santa", 1, 0), ("Mrs. Claus", 1, 1), ("Elf", 1, 2), ("Snowman", 1, 3),
    ("Reindeer", 2, 0), ("Penguin", 2, 1), ("Gingerbread Man", 2, 2), ("Polar Bear", 2, 3),
    ("Angel", 3, 0), ("Nutcracker", 3, 1), ("Mouse", 3, 2), ("Christmas Tree", 3, 3)))
# Names keep look-alikes apart: the motif snowflake is blue, the icon one gold-trimmed; two ornaments, two cookies.
MOTIFS = _icons("christmas-motifs", ("Holly", "Gold Star", "Snowflake", "Candy Cane", "Ornament", "Pine Branch",
                                     "Gift Box", "Mitten", "Jingle Bell", "Gingerbread Heart", "Red Berries",
                                     "Green Bow"))
ICONS = (_icons("bingo-icons-1", ("Stocking", "Wreath", "Sleigh", "Hot Cocoa", "Star Ornament", "Lights", "Candle",
                                  "Santa Hat", "Snow Globe", "Sugar Cookie", "Presents", "Drum"))
         + _icons("bingo-icons-2", ("Gold Snowflake", "Mistletoe", "Poinsettia", "Fireplace", "Christmas House",
                                    "Igloo", "Ice Skates", "Sled", "Scarf", "Earmuffs", "Teddy Bear", "Toy Train")))
PICTURES = HEADS + MOTIFS + ICONS
BY_KEY = {p.key: p for p in PICTURES}


def cards(n: int = CARDS, seed: int = SEED) -> tuple[tuple[str | None, ...], ...]:
    """n unique cards of 25 squares (row by row; None = the FREE center). Each card holds 24 different pictures; every
    picture is used equally often (n * 24 / 48 times) and no two cards hold the same set of pictures."""
    rng = random.Random(seed)
    keys = [p.key for p in PICTURES]
    per_card = GRID * GRID - 1
    used = {k: 0 for k in keys}
    seen: set[frozenset[str]] = set()
    out = []
    while len(out) < n:
        order = sorted(keys, key=lambda k: (used[k], rng.random()))
        pick = order[:per_card]
        if frozenset(pick) in seen:
            continue
        seen.add(frozenset(pick))
        for k in pick:
            used[k] += 1
        rng.shuffle(pick)
        out.append(tuple(pick[:FREE_INDEX]) + (None,) + tuple(pick[FREE_INDEX:]))
    return tuple(out)


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float


PAPERS = (Paper("letter", "US Letter", 8.5, 11.0), Paper("a4", "A4", 8.27, 11.69))
