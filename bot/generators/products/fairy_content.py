"""Fairy House Craft Bundle: every house, fairy, prop, size and color (one source of truth).

12 roll-style fairy houses (a wall wrap rolled into a tube + a cone roof from the matching roof texture), 12 stand-up
fairies, 12 garden props and a village play mat in 4 pieces, each in a colored and a black-and-white version, plus a
design-your-own house page; US Letter and A4. The PDFs, the art pieces and the listing images all read these
constants, so every count in the images is the one in the files.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

PRODUCT_NAME = "Fairy House Craft Bundle"
STEM = "Fairy-House-Craft"
ART_DIR_NAME = "fairy-house-craft"

# --- design system (Rule 4): Figtree labels + Cormorant Garamond storybook names; forest + rose + gold ----------
FOREST = "2F5A3A"          # accent (listing images)
FOREST_DEEP = "1E3D27"
ROSE = "C0587A"
GOLD = "B8893A"
INK = "2A2A26"
MUTED = "6C6A62"
CREAM = "FAF6EC"
LINE = "E4DDCC"
FONTS = {"sans": {"regular": "Figtree-Regular.ttf", "bold": "Figtree-ExtraBold.ttf", "semi": "Figtree-SemiBold.ttf"},
         "serif": {"regular": "CormorantGaramond-SemiBold.ttf", "italic": "CormorantGaramond-MediumItalic.ttf"}}

# --- true sizes (inches) ---------------------------------------------------------------------------------------
DPI = 300                  # print resolution of every art piece
WALL_AROUND = 6.2          # the wall wrap's art width = the house's circumference (a 1.97 in wide tube)
WALL_ASPECT = 2.15         # every wall panel is cropped to this width / height (the owner's panels are 1.8 to 2.4)
WALL_H = round(WALL_AROUND / WALL_ASPECT, 2)          # 2.88 in
GLUE_TAB = 0.32
HOUSE_R = WALL_AROUND / (2 * math.pi)                 # 0.99 in
ROOF_R = 1.25              # the cone's base radius: eaves overhang the wall by about 0.26 in
ROOF_H = 1.8               # the cone's height
ROOF_SLANT = round(math.hypot(ROOF_R, ROOF_H), 3)     # the printed sector's radius, 2.19 in
ROOF_ANGLE = 2 * math.pi * ROOF_R / ROOF_SLANT        # the printed sector's angle (radians), about 205 degrees
ROOF_TAB = 0.17            # the glue tab's extra angle (radians): about 0.37 in wide at the rim
FAIRY_H = 3.0              # a fairy's height without its stand
PROP_PX_PER_IN = 205       # the props keep their relative sizes: sheet px per printed inch
STAND = (0.55, 0.85, 0.3)  # fold-back stand: base, back leg, glue end (inches, fairy); props use 62%
MAT_GRID = (2, 2)          # play mat pieces: columns x rows
MAT_PIECE = (9.4, 5.25)    # each piece (landscape, inches): fits US Letter and A4 turned sideways


@dataclass(frozen=True)
class House:
    key: str
    name: str              # "Rose" -> Rose Cottage + Rose Fairy
    cottage: str
    wall_sheet: int        # walls-N.jpg
    wall_slot: int         # 0 top panel, 1 bottom panel
    fairy_sheet: int       # fairies-N.jpg
    fairy_slot: int        # 0 top-left, 1 top-right, 2 bottom-left, 3 bottom-right
    roof_tile: int         # 0-11: rows 1, 2 and 4 of the 4 x 4 roofs sheet (row 3 is not used)
    tip: str


HOUSES = (
    House("rose", "Rose", "Rose Cottage", 1, 0, 1, 0, 0, "Glue a tiny paper rose above the door."),
    House("lavender", "Lavender", "Lavender Lodge", 1, 1, 1, 1, 1, "Tuck a sprig of real lavender by the door."),
    House("tulip", "Tulip", "Tulip Cottage", 2, 0, 1, 2, 2, "Fold the roof tip forward like a tulip bud."),
    House("daisy", "Daisy", "Daisy House", 2, 1, 1, 3, 3, "Add a yellow pom-pom on the roof tip."),
    House("strawberry", "Strawberry", "Strawberry Hut", 3, 0, 2, 0, 4, "Paint a few white seed dots on the roof."),
    House("blueberry", "Blueberry", "Blueberry Burrow", 3, 1, 2, 1, 5, "Line it up with Strawberry for a berry lane."),
    House("honeybee", "Honeybee", "Honeybee Hive", 4, 0, 2, 2, 6, "Hang a paper bee from a thread by the door."),
    House("lily-pond", "Lily Pond", "Lily Pond House", 4, 1, 2, 3, 7, "Set it beside the pond on the play mat."),
    House("acorn", "Acorn", "Acorn Hollow", 5, 0, 3, 0, 8, "Glue a real acorn cap on the roof tip."),
    House("cherry-blossom", "Cherry Blossom", "Blossom Cottage", 5, 1, 3, 1, 9, "Sprinkle pink paper petals around it."),
    House("pumpkin", "Pumpkin", "Pumpkin House", 6, 0, 3, 2, 10, "Twist a green pipe cleaner into a vine."),
    House("dewdrop", "Dewdrop", "Dewdrop Den", 6, 1, 3, 3, 11, "Dab clear glitter glue on the roof for dew."),
)
BY_KEY = {h.key: h for h in HOUSES}


@dataclass(frozen=True)
class Prop:
    key: str
    name: str
    slot: int              # reading order on props.jpg (4 rows of 3)


PROPS = (
    Prop("toadstool", "Toadstool", 0), Prop("mushrooms", "Mushroom Pair", 1), Prop("fence", "Garden Fence", 2),
    Prop("bridge", "Little Bridge", 3), Prop("well", "Wishing Well", 4), Prop("lantern", "Lantern Post", 5),
    Prop("flowers", "Flower Bush", 6), Prop("signpost", "Signpost", 7), Prop("stones", "Stepping Stones", 8),
    Prop("butterfly", "Butterfly", 9), Prop("snail", "Snail", 10), Prop("ladybug", "Ladybug", 11),
)
PROPS_PER_PAGE = 4


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float
    margin: float = 0.5


PAPERS = (Paper("letter", "US Letter", 8.5, 11.0), Paper("a4", "A4", 8.27, 11.69))


def mat_size() -> tuple[float, float]:
    """The finished play mat (inches): the pieces put together."""
    return MAT_GRID[0] * MAT_PIECE[0], MAT_GRID[1] * MAT_PIECE[1]
