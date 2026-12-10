"""Page model of the Savings Challenge bundle: which pages each paper size gets and how every grid is laid out.

All measures are in points (1/72 in). Color-in grids are fitted per paper: the most columns that keep every
cell at least the paper's min_cell wide and every amount at least MIN_AMOUNT_PT; a grid that cannot fit is split
over 2 or 3 pages (e.g. the 365 day challenge). The template only draws what this module decides, and
its zvCheck reports any text that overflows its box.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from bot.generators.products import savings_content as sc

SHAPE_ASPECT = {"circle": 1.0, "coin": 1.0, "tile": 0.74, "envelope": 0.70}   # height / width
GAP = 0.16                     # gap between cells, as a share of the cell width
MAX_CELL_PT = 96
HEAD_PT, FOOT_PT, PAGE_FOOT_PT, PANEL_PAD_PT = 128, 66, 20, 12


@dataclass(frozen=True)
class Grid:
    cols: int
    rows: int
    cell_w: float
    cell_h: float
    gap: float
    font: float                # amount size, pt

    @property
    def width(self) -> float:
        return self.cols * self.cell_w + (self.cols - 1) * self.gap

    @property
    def height(self) -> float:
        return self.rows * self.cell_h + (self.rows - 1) * self.gap


@dataclass
class Page:
    kind: str
    key: str                   # unique per document; also the marker suffix the listing renders look for
    title: str = ""
    challenge: sc.Challenge | None = None
    cells: list[tuple[int, int, bool]] = field(default_factory=list)   # (index, cents, colored in)
    grid: Grid | None = None
    part: tuple[int, int] = (1, 1)
    first_cell: int = 0
    data: dict = field(default_factory=dict)
    number: int = 0
    pastel: sc.Pastel | None = None      # the page's soft accent (None: the bundle's sage)

    @property
    def marker(self) -> str:
        return f"zv-sav-{self.key}"


def usable(paper: sc.Paper) -> tuple[float, float]:
    return (paper.w - 2 * paper.margin) * 72, (paper.h - 2 * paper.margin) * 72


def grid_area(paper: sc.Paper) -> tuple[float, float]:
    w, h = usable(paper)
    s = paper.scale
    return w - 2 * PANEL_PAD_PT, h - (HEAD_PT + FOOT_PT + PAGE_FOOT_PT) * s - 2 * PANEL_PAD_PT - 18 * s


def label_chars(c: sc.Challenge) -> int:
    return max((len(c.label(a)) for a in c.amounts if a), default=4)


def fit_grid(c: sc.Challenge, count: int, paper: sc.Paper) -> Grid | None:
    """Biggest grid for `count` cells of this challenge on one page, or None if cells would be too small."""
    W, H = grid_area(paper)
    aspect = SHAPE_ASPECT[c.shape]
    options = []
    for cols in range(2, 21):
        rows = math.ceil(count / cols)
        if (rows - 1) * cols >= count:               # an empty last row
            continue
        cw = min(W / (cols + (cols - 1) * GAP), H / (rows * aspect + (rows - 1) * GAP), MAX_CELL_PT)
        options.append((cols, cw, rows * cols - count))
    top = max(cw for _, cw, _ in options)
    # nearly as big but with fewer empty cells in the last row wins (10 x 10 over 9 x 12)
    cols, cw, _ = min((o for o in options if o[1] >= top * 0.85), key=lambda o: (o[2], -o[1]))
    rows = math.ceil(count / cols)
    inner = cw * (0.70 if c.shape in ("circle", "coin") else 0.84)      # text room inside the shape
    font = min(cw * 0.30, inner / (label_chars(c) * 0.60), 22 * paper.scale)
    if cw < paper.min_cell or (not c.custom and font < sc.MIN_AMOUNT_PT):
        return None
    ch = cw * aspect
    if c.shape in ("tile", "envelope"):              # taller boxes fill the panel (never taller than wide)
        ch = max(ch, min(cw * 0.95, (H - (rows - 1) * cw * GAP) / rows))
    return Grid(cols, rows, round(cw, 2), round(ch, 2), round(cw * GAP, 2), round(font, 2))


def split(c: sc.Challenge, paper: sc.Paper) -> list[tuple[int, int, Grid]]:
    """(first cell, cell count, grid) per page: as few pages as the minimum cell size allows."""
    for parts in (1, 2, 3, 4):
        per = math.ceil(c.cells / parts)
        grids = []
        for i in range(parts):
            n = min(per, c.cells - i * per)
            g = fit_grid(c, n, paper)
            if g is None:
                break
            grids.append((i * per, n, g))
        else:
            if parts > 1:                            # same cell size on every part
                g0 = grids[0][2]
                grids = [(s, n, Grid(g0.cols, math.ceil(n / g0.cols), g0.cell_w, g0.cell_h, g0.gap, g0.font))
                         for s, n, _ in grids]
            return grids
    raise ValueError(f"{c.title} does not fit {paper.label} even on 4 pages.")


def challenge_pages(c: sc.Challenge, paper: sc.Paper, words: sc.Words) -> list[Page]:
    done = sc.sample_done(c) if words.sample and not c.custom else set()
    parts = split(c, paper)
    pages = []
    for i, (start, n, g) in enumerate(parts, 1):
        cells = [(k, c.amounts[k], k in done) for k in range(start, start + n)]
        pages.append(Page("challenge", f"{c.key}-{i}", c.title, c, cells, g, (i, len(parts)), start))
    return pages


LABELS_PER_PAGE = 12            # 24 categories = 2 full pages, + 1 blank page


def labels_layout(paper: sc.Paper) -> tuple[int, int, float, float]:
    """Cash envelope labels: (cols, rows, width, height) in pt, 2 x 6 filling the page's label area."""
    w, h = usable(paper)
    cols, rows, gap = 2, LABELS_PER_PAGE // 2, 10
    area = h - (84 + 12 + 10) * paper.scale - 1.2 - PAGE_FOOT_PT
    return cols, rows, (w - 14) / cols, round((area - (rows - 1) * gap) / rows, 2)


def title_pt(p: Page, paper: sc.Paper) -> float:
    """Page title size: 24 pt (x scale), smaller when a long title would reach the goal seal."""
    w, _h = usable(paper)
    room = w - (46 + 24 + (80 if p.challenge and not p.challenge.custom else 0)) * paper.scale - 8
    return round(min(24 * paper.scale, room / (len(p.title) * 0.53)), 2)


def pages(paper: sc.Paper, words: sc.Words) -> list[Page]:
    """Every page of one paper size, numbered; the contents page lists the real page numbers."""
    out: list[Page] = [Page("cover", "cover", sc.PRODUCT_NAME), Page("guide", "guide", "How to Use Your Bundle"),
                       Page("contents", "contents", "Contents"), Page("goals", "goals", "My Savings Goals"),
                       Page("year", "year", "Yearly Savings Overview")]
    for c in sc.CHALLENGES:
        if c.key == "own50":                         # the No-Spend Month sits before "create your own"
            out.append(Page("nospend", "nospend", sc.NO_SPEND))
        out += challenge_pages(c, paper, words)
    out += [Page("sinking", "sinking", "Sinking Funds Tracker"), Page("log", "log", "Savings Log")]
    per = LABELS_PER_PAGE
    cats = list(sc.ENVELOPE_CATEGORIES)
    for i in range(0, len(cats), per):
        out.append(Page("labels", f"labels-{i // per + 1}", "Cash Envelope Labels", data={"names": cats[i:i + per]}))
    out.append(Page("labels", "labels-blank", "Cash Envelope Labels", data={"names": [""] * per}))
    planning = {"guide": "mint", "contents": "sky", "goals": "blush", "year": "butter", "nospend": "lilac",
                "sinking": "peach", "log": "mint", "labels": "sky"}
    order = {c.key: i for i, c in enumerate(sc.CHALLENGES)}
    for n, p in enumerate(out, 1):
        p.number = n
        if p.challenge:
            p.pastel = sc.pastel(order[p.challenge.key])
        elif p.kind in planning:
            p.pastel = sc.PASTEL[planning[p.kind]]
    contents = [(g, [p for p in out if p.challenge and p.challenge.group == g and p.part[0] == 1]) for g in sc.GROUPS]
    nospend = next(p for p in out if p.kind == "nospend")
    contents[-1][1].insert(1, nospend)
    planning = [p for p in out if p.kind in ("goals", "year", "sinking", "log")] + \
               [next(p for p in out if p.kind == "labels")]
    out[2].data = {"groups": contents, "planning": planning}
    return out
