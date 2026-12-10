"""Words, themes, sizes and sample guests for the Wedding Seating Chart Template Suite.

Everything the files and listing images say comes from here, so the images never claim more than the files.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

# Fonts: free Google Fonts only (built into Google Slides). key -> (family, {variant: file})
FONTS = {
    "script": ("Pinyon Script", {"normal": "PinyonScript-Regular.ttf"}),
    "serif": ("Cormorant Garamond", {"normal": "CormorantGaramond-Medium.ttf",
                                     "italic": "CormorantGaramond-MediumItalic.ttf",
                                     "bold": "CormorantGaramond-SemiBold.ttf"}),
}

PAPER = "FBF7F1"          # warm cream
INK = "2E2724"            # guest names: near-black, readable from across a room


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    accent: str           # rules, table titles, headline
    soft: str             # thin inner rule, separators


THEMES = (
    Theme("burgundy", "Burgundy", "6E1F2F", "B98A8F"),
    Theme("sage", "Sage", "56684F", "A3B09A"),
    Theme("blue", "Dusty Blue", "4D6580", "9FB0C2"),
)
THEME_BY_KEY = {t.key: t for t in THEMES}


@dataclass(frozen=True)
class Size:
    key: str
    label: str            # shown to buyers
    w: float              # in
    h: float


SIZES = (
    Size("18x24", "18 x 24 in", 18.0, 24.0),
    Size("24x36", "24 x 36 in", 24.0, 36.0),
    Size("a2", "A2 (42 x 59.4 cm)", 420 / 25.4, 594 / 25.4),
    Size("a1", "A1 (59.4 x 84.1 cm)", 594 / 25.4, 841 / 25.4),
)
SIZE_BY_KEY = {s.key: s for s in SIZES}
TABLE_NUMBER = Size("4x6", "4 x 6 in", 4.0, 6.0)
LETTER = Size("letter", "US Letter", 8.5, 11.0)
A4 = Size("a4", "A4", 210 / 25.4, 297 / 25.4)
CARD = Size("card", "3.5 x 2 in", 3.5, 2.0)

SHAPES = (("rect", "Rectangle"), ("arch", "Arch"))

# Table counts and their grids (columns, rows)
GRIDS = {6: (3, 2), 9: (3, 3), 12: (4, 3), 15: (5, 3), 20: (5, 4), 25: (5, 5), 30: (6, 5)}
TABLE_COUNTS = tuple(GRIDS)
MAX_NAMES = 10                      # names per table
ALPHA_GUESTS = 160                  # sample guests on the alphabetical chart
MAX_TABLES = max(TABLE_COUNTS)


@dataclass(frozen=True)
class Words:
    key: str                         # sample | blank
    headline: str
    names: str                       # couple
    date: str
    guest: str | None                # blank: placeholder for every guest line
    table_word: str = "Table"


SAMPLE = Words("sample", "Find Your Seat", "Sophia & Daniel", "June 12, 2027", None)
BLANK = Words("blank", "Find Your Seat", "Your Names", "Your Wedding Date", "Guest Name")

_FIRST = (
    "Olivia", "James", "Emma", "Liam", "Ava", "Noah", "Charlotte", "Lucas", "Amelia", "Henry", "Grace",
    "Benjamin", "Harper", "Samuel", "Ella", "Jack", "Lily", "Owen", "Chloe", "Daniel", "Nora", "Matthew",
    "Hazel", "Leo", "Violet", "Thomas", "Aurora", "Isaac", "Stella", "Caleb", "Lucy", "Wyatt", "Audrey",
    "Julian", "Claire", "Elijah", "Paisley", "Gabriel", "Naomi", "Miles", "Eliza", "Adrian", "Ruby", "Hudson",
    "Ivy", "Nathan", "Madeline", "Eli", "Sadie", "Rowan", "Margaret", "Theo", "Rose", "Arthur", "Jane",
    "Vincent", "Alice", "Marcus", "Celeste", "Peter", "Evelyn", "Simon", "Hannah", "Felix", "Josephine",
)
_LAST = (
    "Bennett", "Carter", "Hughes", "Foster", "Morgan", "Reed", "Collins", "Hayes", "Brooks", "Sullivan",
    "Russell", "Griffin", "Hayward", "Porter", "Bishop", "Fletcher", "Warren", "Hamilton", "Ellis", "Graham",
    "Murphy", "Coleman", "Spencer", "Lawson", "Pierce", "Harper", "Dalton", "Barrett", "Whitaker", "Monroe",
    "Sinclair", "Prescott", "Holloway", "Ashford", "Kendall", "Lowell", "Mercer", "Thornton", "Wheeler",
    "Caldwell", "Donovan", "Garrison", "Langley", "Marshall", "Norris", "Vaughn", "Winslow", "Abbott",
    "Fairchild", "Quinn", "Romero", "Castillo", "Nguyen", "Patel", "Kim", "Rossi", "Becker", "Novak",
)


def guests(count: int, seed: int = 612) -> list[str]:
    """`count` distinct, realistic guest names (fixed seed: the same names on every build)."""
    rng = random.Random(seed)
    seen: set[str] = set()
    out: list[str] = []
    while len(out) < count:
        name = f"{rng.choice(_FIRST)} {rng.choice(_LAST)}"
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def tables(count: int, words: Words) -> list[list[str]]:
    """Guest lines per table. Sample: 8 to 10 real-looking names; blank: 10 placeholder lines."""
    if words.guest:
        return [[words.guest] * MAX_NAMES for _ in range(count)]
    pool = guests(count * MAX_NAMES)
    rng = random.Random(count)
    out, i = [], 0
    for _ in range(count):
        n = rng.choice((8, 9, 10, 10))
        out.append(pool[i:i + n])
        i += n
    return out


def alphabetical(words: Words, count: int = ALPHA_GUESTS, n_tables: int = 20) -> list[tuple[str, str]]:
    """(guest, table number) sorted by last name, for the A-Z chart."""
    if words.guest:
        return [(words.guest, "00")] * count
    rng = random.Random(77)
    pairs = [(name, str(rng.randint(1, n_tables))) for name in guests(count, seed=901)]
    return sorted(pairs, key=lambda p: (p[0].split()[-1], p[0]))


def escort_pairs(words: Words, count: int) -> list[tuple[str, str]]:
    """(guest, "Table n") for escort and place cards."""
    if words.guest:
        return [(words.guest, "Table 00")] * count
    return [(name, f"Table {table}") for name, table in alphabetical(words)[:count]]
