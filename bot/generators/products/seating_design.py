"""Seating chart layouts: one model (inches) for the print PDFs and the Google Slides decks.

A Chart is a page: the paper, a frame (double-rule rectangle or arch), the owner's florals and text blocks.
Every size is drawn from the 18 x 24 in master scaled by the page width (s = W / 18), so A2, A1 and 24 x 36
look the same; taller pages give the guest grid more height. The guest-name size is the largest that fits
both the row height and the longest name in its column (measured with the real font).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

from bot.generators.products import seating_content as sc

FONTS_DIR = Path(__file__).resolve().parents[3] / "assets" / "fonts"
PT = 72.0
ART_ASPECT = {"corner": 1547 / 1459, "corner_r": 1547 / 1459, "swag": 1935 / 779, "crown": 1480 / 717,
              "arch": 1546 / 1951}                     # w / h of the seating_art pieces
MIN_NAME_PT = 12.0                     # at 18 x 24 (scaled with the page)


class LayoutError(ValueError):
    """The content does not fit the page."""


# --- elements --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Text:
    lines: tuple[str, ...]
    x: float
    y: float
    w: float
    font: str                          # script | serif
    size: float                        # pt
    color: str
    variant: str = "normal"            # normal | italic | bold
    align: str = "center"
    tracking: float = 0.0              # em
    leading: float = 1.2
    caps: bool = False
    role: str = "text"
    rotate: bool = False               # upside down (the back of a tent card)

    @property
    def h(self) -> float:
        return len(self.lines) * self.size * self.leading / PT


@dataclass(frozen=True)
class Art:
    name: str                          # a seating_art piece: corner | corner_r | swag | crown | arch
    x: float
    y: float
    w: float

    @property
    def h(self) -> float:
        return self.w / ART_ASPECT[self.name]


@dataclass(frozen=True)
class Frame:
    shape: str                         # rect | arch
    x: float
    y: float
    w: float
    h: float
    color: str
    weight: float                      # pt (outer line)
    gap: float                         # in between the two lines
    inner: float                       # pt (inner line)
    inner_color: str


@dataclass(frozen=True)
class Line:
    """A straight line (crop and fold marks)."""
    x1: float
    y1: float
    x2: float
    y2: float
    color: str = "8A817B"
    weight: float = 0.5                # pt
    dash: bool = False


@dataclass
class Chart:
    key: str                           # e.g. "arch-30" / "rect-alpha"
    label: str
    shape: str
    size: sc.Size
    theme: sc.Theme
    words: sc.Words
    frames: list[Frame] = field(default_factory=list)
    art: list[Art] = field(default_factory=list)
    texts: list[Text] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)
    name_pt: float = 0.0               # guest-name size used (for QA and listing facts)

    @property
    def frame(self) -> Frame:
        return self.frames[0]

    @property
    def w(self) -> float:
        return self.size.w

    @property
    def h(self) -> float:
        return self.size.h

    @property
    def marker(self) -> str:           # unique text placed invisibly on the page (finds it in the PDF)
        return f"zvchart {self.shape} {self.key} {self.size.key} {self.theme.key} {self.words.key}"


# --- measuring -------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _font(font: str, variant: str) -> ImageFont.FreeTypeFont:
    files = sc.FONTS[font][1]
    return ImageFont.truetype(str(FONTS_DIR / files.get(variant, files["normal"])), 200)


def text_width(text: str, font: str, size: float, variant: str = "normal", tracking: float = 0.0,
               caps: bool = False) -> float:
    """Width in inches of one line at `size` pt."""
    t = text.upper() if caps else text
    return (_font(font, variant).getlength(t) / 200 * size + tracking * size * max(len(t) - 1, 0)) / PT


# --- shared header ---------------------------------------------------------------------------------

def _header(chart: Chart, top: float, s: float, width: float, sub: str | None = None, head_pt: float = 104) -> float:
    """Headline, couple, date (centered). Returns the y below it."""
    t, w = chart.theme, chart.words
    x = (chart.w - width) / 2
    head = Text((w.headline,), x, top, width, "script", head_pt * s, t.accent, leading=1.25, role="headline")
    names = Text((w.names,), x, head.y + head.h + 0.02 * s, width, "serif", 25 * s, sc.INK, "bold",
                 tracking=0.2, caps=True, leading=1.2, role="names")
    date = Text((sub or w.date,), x, names.y + names.h + 0.04 * s, width, "serif", 21 * s, t.accent, "italic",
                leading=1.2, role="date")
    chart.texts += [head, names, date]
    return date.y + date.h


def _frame(shape: str, x: float, y: float, w: float, h: float, theme: sc.Theme, s: float) -> Frame:
    return Frame(shape, x, y, w, h, theme.accent, 2.4 * s, 0.16 * s, 0.9 * s, theme.soft)


# --- the guest grid --------------------------------------------------------------------------------

def _grid(chart: Chart, groups: list[list[str]], box: tuple[float, float, float, float], s: float) -> None:
    x0, y0, gw, gh = box
    cols, rows = sc.GRIDS[len(groups)]
    col_w, pitch = gw / cols, gh / rows
    longest = max((n for g in groups for n in g), key=lambda n: text_width(n, "serif", 10))
    title_ratio, title_lead, name_lead, rule_gap = (1.65 if rows < 5 else 1.45), 1.0, 1.2, 0.5
    per_pt = (title_ratio * title_lead + rule_gap + sc.MAX_NAMES * name_lead) / PT       # in per name-pt
    fit_h = pitch * 0.9 / per_pt
    fit_w = col_w * 0.88 / text_width(longest, "serif", 1)
    size = min(30 * s, fit_h, fit_w)
    if size < MIN_NAME_PT * s:
        raise LayoutError(f"{chart.key} {chart.size.key}: names would be {size / s:.1f} pt at 18x24 scale")
    chart.name_pt = size
    block = size * per_pt
    pad = (pitch - block) / 2
    t = chart.theme
    for i, names in enumerate(groups):
        c, r = i % cols, i // cols
        x, y = x0 + c * col_w, y0 + r * pitch + pad
        title = Text((f"{chart.words.table_word} {i + 1}",), x, y, col_w, "script", size * title_ratio, t.accent,
                     leading=title_lead, role="table")
        lines = tuple(names)
        body = Text(lines, x, y + title.h + size * rule_gap / PT, col_w, "serif", size, sc.INK,
                    "italic" if chart.words.guest else "normal", leading=name_lead, role="guests")
        chart.texts += [title, body]


def _alpha(chart: Chart, pairs: list[tuple[str, str]], box: tuple[float, float, float, float], s: float) -> None:
    """Guests A-Z in columns: name left, table number right, a script letter before each new letter."""
    x0, y0, gw, gh = box
    cols = 5
    gutter = 0.45 * s
    col_w = (gw - gutter * (cols - 1)) / cols
    grouped = not chart.words.guest
    lead, letter_ratio = 1.3, 1.6
    items: list[tuple[str, str, str]] = []           # (kind, text, table)
    last = ""
    for name, table in pairs:
        letter = name.split()[-1][0]
        if grouped and letter != last:
            items.append(("letter", letter, ""))
            last = letter
        items.append(("guest", name, table))

    def fill(heights: list[float], cap: float):
        """Greedy columns of at most `cap`; a letter never ends a column (it moves to the next)."""
        columns, used = [[]], 0.0
        for item, h in zip(items, heights):
            need = h + (heights[0] if item[0] == "letter" else 0)     # a letter brings its first name
            if columns[-1] and used + need > cap + 1e-6:
                columns.append([])
                used = 0.0
            columns[-1].append((item, used, h))
            used += h
        return columns

    def flow(size: float):
        line = size * lead / PT
        heights = [line * (letter_ratio if k == "letter" else 1) for k, _t, _n in items]
        cap = sum(heights) / cols                                     # balanced: grow until it fits
        while cap <= gh + 1e-6:
            columns = fill(heights, cap)
            if len(columns) <= cols:
                return columns
            cap += line / 4
        return None

    size = 24 * s
    longest = max(text_width(n, "serif", 1) for _k, n, _t in items if _k == "guest")
    size = min(size, (col_w * 0.78) / longest)
    columns = flow(size)
    while columns is None and size > MIN_NAME_PT * s:
        size -= 0.25 * s
        columns = flow(size)
    if columns is None:
        raise LayoutError(f"{chart.key}: {len(pairs)} guests do not fit")
    chart.name_pt = size
    t = chart.theme
    total = max(sum(h for _i, _u, h in col) for col in columns)
    top = y0 + (gh - total) / 2
    for c, col in enumerate(columns):
        x = x0 + c * (col_w + gutter)
        for (kind, text, table), used, h in col:
            y = top + used
            if kind == "letter":                       # the letter sits low in its slot, close to its names
                glyph = size * letter_ratio * 1.05 / PT
                chart.texts.append(Text((text,), x, y + h - glyph, col_w, "script", size * letter_ratio, t.accent,
                                        align="left", leading=1.05, role="letter"))
            else:
                ital = "italic" if chart.words.guest else "normal"
                chart.texts.append(Text((text,), x, y, col_w, "serif", size, sc.INK, ital, align="left",
                                        leading=lead, role="guest"))
                chart.texts.append(Text((table,), x, y, col_w, "serif", size, t.accent, "bold", align="right",
                                        leading=lead, role="table-no"))


# --- the two shapes --------------------------------------------------------------------------------

def arch_x(fr: Frame, y: float) -> float:
    """x of the inner arch line at height y (left side); the straight sides below the spring line."""
    import math
    r = fr.w / 2 - fr.gap
    cy = fr.y + fr.w / 2
    dy = cy - y
    if dy <= 0:
        return fr.x + fr.gap
    return fr.x + fr.w / 2 - math.sqrt(max(r * r - dy * dy, 0.0))


def chart(shape: str, layout: int | str, size: sc.Size, theme: sc.Theme, words: sc.Words) -> Chart:
    """One seating chart page. layout = a table count from seating_content.GRIDS, or "alpha"."""
    W, H = size.w, size.h
    s = W / 18.0
    key = f"{shape}-{layout}"
    label = (f"{layout} Tables" if layout != "alpha" else "Alphabetical") + f", {dict(sc.SHAPES)[shape]}"
    sub = "Guests in alphabetical order" if layout == "alpha" else None
    swag_w = 8.8 * s
    swag = Art("swag", (W - swag_w) / 2, H - swag_w / ART_ASPECT["swag"] - 0.15 * s, swag_w)
    if shape == "rect":
        fr = _frame("rect", 0.5 * s, 0.5 * s, W - 1.0 * s, H - 1.0 * s, theme, s)
        c = Chart(key, label, shape, size, theme, words, [fr])
        corner = 5.4 * s
        c.art += [Art("corner", 0.16 * s, 0.16 * s, corner), Art("corner_r", W - 0.16 * s - corner, 0.16 * s, corner),
                  swag]
        below = _header(c, 1.05 * s, s, 9.4 * s, sub)
        grid_top = below + 0.6 * s
        side = 1.25 * s
    elif shape == "arch":
        # concentric with a page-wide arch (an arch-cut board): its center sits W/2 below the top
        fr = _frame("arch", 1.0 * s, 1.0 * s, W - 2.0 * s, H - 1.0 * s - 0.75 * s, theme, s)
        c = Chart(key, label, shape, size, theme, words, [fr])
        crown_w = 10.6 * s
        c.art += [Art("crown", (W - crown_w) / 2, 0.2 * s, crown_w), swag]
        below = _header(c, 4.3 * s, s, 8.4 * s, sub, head_pt=90)
        grid_top = below + 0.5 * s
        side = max(1.55 * s, arch_x(fr, grid_top) + 0.55 * s)
    else:
        raise LayoutError(f"Unknown shape {shape!r}")
    grid_bottom = swag.y - 0.1 * s
    box = (side, grid_top, W - 2 * side, grid_bottom - grid_top)
    if layout == "alpha":
        _alpha(c, sc.alphabetical(words), box, s)
    else:
        if layout not in sc.GRIDS:
            raise LayoutError(f"No grid for {layout} tables")
        _grid(c, sc.tables(layout, words), box, s)
    return c


LAYOUTS = (*sc.TABLE_COUNTS, "alpha")


def charts(words: sc.Words, size: sc.Size, theme: sc.Theme) -> list[Chart]:
    """Every chart for one size and theme: both shapes x (7 table counts + alphabetical)."""
    return [chart(shape, layout, size, theme, words) for shape, _n in sc.SHAPES for layout in LAYOUTS]


def size_pages(words: sc.Words, size: sc.Size) -> list[Chart]:
    """One size: per color, the 16 charts then the welcome sign (print PDF and Slides deck)."""
    return [p for theme in sc.THEMES for p in (*charts(words, size, theme), welcome_sign(size, theme, words))]


# --- matching extras -------------------------------------------------------------------------------

def table_number(n: int, theme: sc.Theme) -> Chart:
    """A 4 x 6 in table number: corner sprays, "Table" in caps, the number in script, the swag below."""
    size = sc.TABLE_NUMBER
    W, H = size.w, size.h
    c = Chart(f"number-{n}", f"Table {n}", "number", size, theme, sc.SAMPLE,
              [Frame("rect", 0.18, 0.18, W - 0.36, H - 0.36, theme.accent, 1.2, 0.07, 0.5, theme.soft)])
    corner = 1.75
    c.art += [Art("corner", 0.06, 0.06, corner), Art("corner_r", W - 0.06 - corner, 0.06, corner)]
    swag_w = 3.1
    c.art.append(Art("swag", (W - swag_w) / 2, H - swag_w / ART_ASPECT["swag"] - 0.08, swag_w))
    label = Text(("Table",), 0.5, 2.2, W - 1.0, "serif", 17, sc.INK, "bold", tracking=0.35, caps=True, role="table")
    number = Text((str(n),), 0.4, label.y + label.h + 0.02, W - 0.8, "script", 118, theme.accent, leading=1.05,
                  role="number")
    c.texts += [label, number]
    return c


def welcome_sign(size: sc.Size, theme: sc.Theme, words: sc.Words) -> Chart:
    """The Find Your Seat welcome sign: the full floral arch with the words inside its opening."""
    W, H = size.w, size.h
    s = W / 18.0
    c = Chart("welcome", "Welcome Sign", "welcome", size, theme, words)
    aw = min(16.4 * s, (H - 1.4 * s) * ART_ASPECT["arch"])
    ah = aw / ART_ASPECT["arch"]
    ax, ay = (W - aw) / 2, (H - ah) / 2
    c.art.append(Art("arch", ax, ay, aw))
    inner_w = aw * 0.44                                     # the opening between the garlands
    x = (W - inner_w) / 2
    blocks = [
        Text(("Welcome",), x, 0, inner_w, "script", 132 * s, theme.accent, leading=1.25, role="headline"),
        Text(("to the wedding of",), x, 0, inner_w, "serif", 30 * s, sc.INK, "italic", leading=1.3, role="intro"),
        Text((words.names,), x, 0, inner_w, "serif", 31 * s, sc.INK, "bold", tracking=0.14, caps=True,
             leading=1.3, role="names"),
        Text((words.date,), x, 0, inner_w, "serif", 26 * s, theme.accent, "italic", leading=1.3, role="date"),
        Text(("Please find", "your seat"), x, 0, inner_w, "script", 80 * s, theme.accent, leading=1.1, role="find"),
    ]
    gaps = [0, 0.0, 0.35, 0.1, 1.15]
    block = sum(t.h for t in blocks) + sum(gaps) * s
    top, bottom = ay + ah * 0.27, ay + ah * 0.93            # the open part of the arch
    y = top + (bottom - top - block) / 2
    for t, gap in zip(blocks, gaps):
        t = Text(t.lines, t.x, y + gap * s, t.w, t.font, t.size, t.color, t.variant, t.align, t.tracking, t.leading,
                 t.caps, t.role)
        c.texts.append(t)
        y = t.y + t.h
    date = c.texts[3]
    rule_y = date.y + date.h + 0.55 * s
    c.lines.append(Line(W / 2 - 1.1 * s, rule_y, W / 2 + 1.1 * s, rule_y, theme.soft, 1.2 * s))
    return c


def _marks(c: Chart, x0: float, y0: float, cols: int, rows: int, cw: float, ch: float, folds: bool) -> None:
    """Crop marks outside the block of cards (a gap of 0.08 in, 0.25 in long); dashed fold marks in the margin."""
    gap, ln = 0.08, 0.25
    xs = [x0 + i * cw for i in range(cols + 1)]
    ys = [y0 + j * ch for j in range(rows + 1)]
    x1, y1 = xs[-1], ys[-1]
    for x in xs:
        c.lines += [Line(x, y0 - gap - ln, x, y0 - gap), Line(x, y1 + gap, x, y1 + gap + ln)]
    for y in ys:
        c.lines += [Line(x0 - gap - ln, y, x0 - gap, y), Line(x1 + gap, y, x1 + gap + ln, y)]
    if folds:
        for j in range(rows):
            y = y0 + j * ch + ch / 2
            c.lines += [Line(x0 - gap - ln, y, x0 - gap, y, dash=True), Line(x1 + gap, y, x1 + gap + ln, y, dash=True)]


def _card(c: Chart, x: float, y: float, w: float, h: float, theme: sc.Theme, name: str, table: str,
          back: bool = False) -> None:
    """One card face (w x h) at (x, y): thin frame, small corner spray, the guest name and table.
    back: the upper half of a tent card, drawn upside down (no art, so it reads from the other side)."""
    c.frames.append(Frame("rect", x + 0.1, y + 0.1, w - 0.2, h - 0.2, theme.accent, 0.8, 0.045, 0.4, theme.soft))
    if not back:
        c.art.append(Art("corner", x + 0.03, y + 0.03, 0.95))
    nm_h = 24 * 1.15 / PT
    tb_h = 10 * 1.2 / PT
    top = y + (h - nm_h - 0.04 - tb_h) / 2 + 0.06
    nm = Text((name,), x + 0.3, top, w - 0.6, "script", 24, theme.accent, leading=1.15, role="guest", rotate=back)
    tb = Text((table,), x + 0.3, top + nm_h + 0.04, w - 0.6, "serif", 10, sc.INK, "bold", tracking=0.25,
              caps=True, leading=1.2, role="table", rotate=back)
    if back:                                           # mirror the stack about the face middle
        mid = y + h / 2
        nm = Text(nm.lines, nm.x, 2 * mid - nm.y - nm.h, nm.w, nm.font, nm.size, nm.color, leading=nm.leading,
                  role=nm.role, rotate=True)
        tb = Text(tb.lines, tb.x, 2 * mid - tb.y - tb.h, tb.w, tb.font, tb.size, tb.color, tb.variant,
                  tracking=tb.tracking, caps=True, leading=tb.leading, role=tb.role, rotate=True)
    c.texts += [nm, tb]


def card_sheet(kind: str, paper: sc.Size, theme: sc.Theme, words: sc.Words) -> Chart:
    """A print sheet of escort cards (3.5 x 2 in, 10 per page) or tent place cards (3.5 x 4 in flat, 4 per page)."""
    cols, rows, cw, ch = (2, 5, 3.5, 2.0) if kind == "escort" else (2, 2, 3.5, 4.0)
    c = Chart(f"{kind}-sheet", "Escort Cards" if kind == "escort" else "Place Cards (tent)", kind, paper, theme, words)
    x0, y0 = (paper.w - cols * cw) / 2, (paper.h - rows * ch) / 2
    for i, (name, table) in enumerate(sc.escort_pairs(words, cols * rows)):
        x, y = x0 + (i % cols) * cw, y0 + (i // cols) * ch
        if kind == "escort":
            _card(c, x, y, cw, ch, theme, name, table)
        else:                                          # tent: front below the fold, back above it
            _card(c, x, y + ch / 2, cw, ch / 2, theme, name, table)
            _card(c, x, y, cw, ch / 2, theme, name, table, back=True)
    _marks(c, x0, y0, cols, rows, cw, ch, folds=kind == "place")
    note = ("Cut on the marks: 10 escort cards, 3.5 x 2 in." if kind == "escort"
            else "Cut on the marks, fold on the dashed marks: 4 tent place cards, 3.5 x 2 in folded.")
    c.texts.append(Text((note,), 0.6, paper.h - 0.45, paper.w - 1.2, "serif", 10, "6B625C", "italic", role="note"))
    return c


def extras(words: sc.Words) -> list[Chart]:
    """Table numbers 1-30 (every color), then escort + place card sheets on US Letter and A4."""
    out = [table_number(n, t) for t in sc.THEMES for n in range(1, sc.MAX_TABLES + 1)]
    out += [card_sheet(kind, paper, t, words) for paper in (sc.LETTER, sc.A4) for t in sc.THEMES
            for kind in ("escort", "place")]
    return out


def single_card(theme: sc.Theme, name: str, table: str) -> Chart:
    """One escort card on its own 3.5 x 2 in page (listing photos only)."""
    c = Chart(f"card-{theme.key}", "Escort Card", "card", sc.CARD, theme, sc.SAMPLE)
    _card(c, 0, 0, sc.CARD.w, sc.CARD.h, theme, name, table)
    return c


def proofs() -> list[Chart]:
    """Render-only pages for the listing images: one escort card per color."""
    pairs = sc.escort_pairs(sc.SAMPLE, 40)
    return [single_card(t, *pairs[i]) for i, t in zip((5, 17, 29), sc.THEMES)]
