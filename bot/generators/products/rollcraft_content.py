"""Christmas Paper Roll Craft: every character, size and color (one source of truth).

12 Christmas characters, each a head topper + a body wrap for a standard toilet paper roll, in a colored and a
black-and-white version, plus a blank design-your-own page; US Letter and A4. The PDFs, the art pieces and the
listing images all read these constants, so every count in the images is the one in the files.
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Christmas Paper Roll Craft"
STEM = "Christmas-Paper-Roll-Craft"
ART_DIR_NAME = "christmas-paper-roll-craft"

# --- design system (Rule 4): Rubik labels + Playwrite hand-lettered names, cranberry + pine + gold ------------
CRANBERRY = "8E2433"       # accent (listing images)
CRANBERRY_DEEP = "5E1520"
PINE = "2F5741"
GOLD = "B8893A"
INK = "2B2523"
MUTED = "6E6460"
CREAM = "FBF6EE"
LINE = "E8DFD2"
FONTS = {"sans": {"regular": "Rubik-Regular.ttf", "bold": "Rubik-Bold.ttf"},
         "hand": {"regular": "PlaywriteUSTrad-Regular.ttf"}}

# --- true sizes (inches): a standard roll is 4.0-4.5 in tall and about 1.7 in across (5.4 in around) ---------
ROLL_H = 4.4               # wrap height (trim the bottom for a shorter roll)
ROLL_AROUND = 5.6          # art width = the roll's circumference plus a little overlap
GLUE_TAB = 0.35
ROLL_D = 1.75              # diameter, for the finished-look renders
HEAD_W = 2.55              # head topper width
HEAD_MAX_H = 2.7
DPI = 300                  # print resolution of every art piece


@dataclass(frozen=True)
class Character:
    key: str
    name: str
    head_sheet: int        # heads-N.jpg
    head_slot: int         # 0 top-left, 1 top-right, 2 bottom-left, 3 bottom-right
    body_sheet: int        # bodies-N.jpg
    body_slot: int         # 0 top panel, 1 bottom panel
    base: str              # the wrap's own color around the body art (colored version)
    tip: str               # one line on the craft page


CHARACTERS = (
    Character("santa", "Santa", 1, 0, 1, 0, "B3262C", "Add a cotton-ball pom-pom to his hat for a fluffy finish."),
    Character("mrs-claus", "Mrs. Claus", 1, 1, 1, 1, "B3262C", "Tie a tiny ribbon bow at her apron for a sweet touch."),
    Character("elf", "Elf", 1, 2, 2, 0, "2F7A43", "Glue a small jingle bell to the tip of the hat."),
    Character("snowman", "Snowman", 1, 3, 2, 1, "F4F1EC", "Wrap a strip of real fabric as an extra scarf."),
    Character("reindeer", "Reindeer", 2, 0, 3, 0, "9A6136", "Bend the antlers forward a little so they stand out."),
    Character("penguin", "Penguin", 2, 1, 3, 1, "26313F", "Fold the feet forward so the penguin stands steady."),
    Character("gingerbread", "Gingerbread", 2, 2, 4, 0, "B9783F", "Dab white glitter glue on the icing lines."),
    Character("polar-bear", "Polar Bear", 2, 3, 4, 1, "F4F2EE", "Add a pom-pom to the hat with a dot of glue."),
    Character("angel", "Angel", 3, 0, 5, 0, "EFE3C8", "Make a halo from gold pipe cleaner for extra shine."),
    Character("nutcracker", "Nutcracker", 3, 1, 5, 1, "B3262C", "Stand him in a row with Santa for a holiday mantel."),
    Character("mouse", "Mouse", 3, 2, 6, 0, "9C9A9C", "Add a pipe-cleaner tail at the back of the roll."),
    Character("christmas-tree", "Christmas Tree", 3, 3, 6, 1, "2E6B3E", "Stick on sequins or star stickers as ornaments."),
)
BY_KEY = {c.key: c for c in CHARACTERS}


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float
    margin: float = 0.5


PAPERS = (Paper("letter", "US Letter", 8.5, 11.0), Paper("a4", "A4", 8.27, 11.69))
