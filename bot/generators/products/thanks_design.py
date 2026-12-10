"""Card faces and print sheets for the Thank You Suite: one layout model for every format.

A Face is one printed side of a card (e.g. the front of the 4x9 menu) as a list of placed elements in
inches. The same faces are drawn in the print PDFs (HTML), the Google Slides decks (.pptx) and the
Word files (.docx), so the three never drift apart. Faces are centered vertical stacks: fixed elements
plus flexible spaces that share the leftover height, so every card is filled top to bottom.

A Sheet is one printed page: faces placed on US Letter or A4 with crop marks (and fold marks).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from bot.generators.products import thanks_art as art
from bot.generators.products.thanks_content import ITEM_BY_KEY, ITEMS, STYLES, Style, Words

PT = 72.0
# Natural line height of each font (ascent + descent): Word clips glyphs taller than an exact line.
NATURAL = {"pinyon": 1.3, "jost": 1.45, "cormorant": 1.22, "playfair": 1.34}


# --- elements --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Text:
    lines: tuple[str, ...]
    font: str                      # key in thanks_content.FONTS
    size: float                    # pt
    color: str
    variant: str = "normal"        # normal | italic | medium
    tracking: float = 0.0          # em
    leading: float = 1.3
    role: str = "text"             # what it is (editable field name in Slides)

    def height(self, docx: bool = False) -> float:
        lead = max(self.leading, NATURAL[self.font]) if docx else self.leading
        return len(self.lines) * self.size * lead / PT


@dataclass(frozen=True)
class Rule:
    width: float                   # in
    color: str
    weight: float = 0.75           # pt
    double: bool = False
    write_in: bool = False         # a line to write on (blank version)

    def height(self, docx: bool = False) -> float:
        return (self.weight * 4 if self.double else self.weight) / PT


@dataclass(frozen=True)
class Art:
    name: str
    width: float                   # in
    color: str
    color2: str | None = None
    label: Text | None = None      # text drawn in the middle of the art (monogram)

    def height(self, docx: bool = False) -> float:
        return self.width / art.aspect(self.name)


@dataclass(frozen=True)
class Space:
    weight: float = 1.0            # share of the leftover height
    minimum: float = 0.0           # in

    def height(self, docx: bool = False) -> float:
        return self.minimum


@dataclass(frozen=True)
class Frame:
    inset: float                   # in from the card edge
    color: str
    weight: float = 0.75           # pt
    double: bool = False


@dataclass(frozen=True)
class Placed:
    el: Text | Rule | Art
    x: float
    y: float
    w: float
    h: float


@dataclass
class Face:
    key: str                       # e.g. "menu-front"
    label: str                     # e.g. "Menu, front"
    w: float
    h: float
    style: Style
    placed: list[Placed] = field(default_factory=list)
    frame: Frame | None = None
    stack: tuple = ()              # the elements in order (Word flows them)
    pad: tuple[float, float] = (0.0, 0.0)


class LayoutError(ValueError):
    """A card's content does not fit its face."""


def stack(key: str, label: str, w: float, h: float, style: Style, items: list, *, top: float, bottom: float,
          side: float, frame: Frame | None = None) -> Face:
    """Place items top to bottom; Spaces share the leftover height (by weight)."""
    fixed = sum(it.height() for it in items)
    weights = sum(it.weight for it in items if isinstance(it, Space))
    free = h - top - bottom - fixed
    if free < -0.005:
        raise LayoutError(f"{style.name} {label}: content is {-free:.2f} in too tall for the card")
    face = Face(key, label, w, h, style, frame=frame, stack=tuple(items), pad=(top, bottom))
    y = top
    for it in items:
        if isinstance(it, Space):
            y += it.minimum + (free * it.weight / weights if weights else 0)
            continue
        iw = w - 2 * side if isinstance(it, Text) else it.width
        ih = it.height()
        face.placed.append(Placed(it, round((w - iw) / 2, 4), round(y, 4), round(iw, 4), round(ih, 4)))
        y += ih
    return face


# --- style vocabulary ------------------------------------------------------------------------------

class Kit:
    """How one style writes headlines, caps lines, body text and ornaments."""

    def __init__(self, style: Style, words: Words):
        self.s, self.w = style, words

    # type
    def head(self, text: str | tuple[str, ...], size: float, role: str = "headline") -> Text:
        lines = (text,) if isinstance(text, str) else text
        s = self.s
        if s.key == "minimal":
            return Text(lines, "pinyon", size * 1.2, s.ink, leading=1.3, role=role)
        if s.key == "oldmoney":
            return Text(lines, "cormorant", size * 1.08, s.ink, variant="italic", leading=1.18, role=role)
        return Text(lines, "playfair", size * 0.95, s.ink, variant="italic", leading=1.28, role=role)

    def caps(self, text: str, size: float, color: str | None = None, role: str = "caps",
             tracking: float | None = None) -> Text:
        s = self.s
        if s.key == "minimal":
            return Text((text.upper(),), "jost", size, color or s.ink, tracking=0.3 if tracking is None else tracking,
                        leading=1.5, role=role)
        if s.key == "oldmoney":
            return Text((text.upper(),), "cormorant", size * 1.12, color or s.ink, variant="medium",
                        tracking=0.24 if tracking is None else tracking, leading=1.4, role=role)
        return Text((text.upper(),), "playfair", size * 0.95, color or s.ink,
                    tracking=0.22 if tracking is None else tracking, leading=1.5, role=role)

    def body(self, lines: tuple[str, ...], size: float, color: str | None = None, italic: bool = False,
             role: str = "message") -> Text:
        s = self.s
        if s.key == "minimal":
            return Text(lines, "jost", size, color or s.ink, leading=1.55, role=role)
        if s.key == "oldmoney":
            return Text(lines, "cormorant", size * 1.18, color or s.ink, variant="italic" if italic else "normal",
                        leading=1.36, role=role)
        return Text(lines, "playfair", size * 0.97, color or s.ink, variant="italic" if italic else "normal",
                    leading=1.55, role=role)

    def names(self, size: float) -> Text | Rule:
        """The couple's names in the display face, or a signature line (blank version)."""
        if self.w.write_in:
            return Rule(size / 11, self.s.soft, 0.6, write_in=True)
        return self.head(self.w.names, size, role="names")

    # ornaments
    def top(self, width: float) -> list:
        s = self.s
        if s.key == "minimal":
            return [Rule(min(0.5, width * 0.25), s.ink, 0.75)]
        if s.key == "oldmoney":
            return [self.monogram(width)]
        return [Art("swag", width, s.accent, s.accent2)]

    def monogram(self, width: float) -> Art:
        a, b = self.w.initials
        text = f"{a} & {b}" if a else "&"
        size = width * 15 if a else width * 22
        label = Text((text,), "cormorant", size, self.s.ink, variant="italic", leading=1.0, role="monogram")
        return Art("laurel", width, self.s.accent, label=label)

    def divider(self, width: float) -> Rule | Art:
        s = self.s
        if s.key == "oldmoney":
            return Art("diamond", width, s.accent)
        if s.key == "botanical":
            return Art("sprig", width * 0.9, s.accent, s.accent2)
        return Rule(width * 0.5, s.ink, 0.6)

    def frame(self, w: float) -> Frame | None:
        if self.s.key == "oldmoney":
            inset = 0.16 if w <= 4.5 else 0.22
            return Frame(inset, self.s.accent, 0.8, double=True)
        return None

    def date_line(self, size: float) -> Text | None:
        if not self.w.date:
            return None
        return self.caps(f"{self.w.date}  ·  {self.w.venue}", size, self.s.soft, role="date")


def _clean(items: list) -> list:
    return [it for it in items if it is not None]


# --- faces -----------------------------------------------------------------------------------------

def menu_front(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["menu"]
    items: list = [*k.top(1.1 if s.key == "oldmoney" else 2.6 if s.key == "botanical" else 1.0), Space(0.7)]
    if w.names and s.key != "oldmoney":
        items += [k.caps(w.names, 8.5, s.soft, role="names"), Space(0.25)]
    items += [k.head(w.menu_title, 44), k.caps("Menu", 13, tracking=0.55), Space(1.0, 0.1)]
    for course, dish, desc in w.courses:
        if course == "Or":
            items += [Space(0.18, 0.04), k.body(("or",), 10.5, s.soft, italic=True, role="or"), Space(0.18, 0.04)]
        else:
            items += [Space(0.4, 0.1), k.caps(course, 8.5, s.accent if s.key != "minimal" else s.soft, role="course")]
        items += [Space(0.0, 0.03), k.body((dish,), 12.5, role="dish"), k.body((desc,), 10, s.soft, italic=True,
                                                                               role="description")]
    items += [Space(1.0, 0.1), k.divider(1.6), Space(0.25)]
    items += [k.date_line(8) or k.caps("With love and gratitude", 8.5, s.soft), Space(0.4)]
    top = 0.55 if s.key != "oldmoney" else 0.45
    return stack("menu-front", "Menu, front", item.face_w, item.face_h, s, _clean(items), top=top, bottom=0.5,
                 side=0.42, frame=k.frame(item.face_w))


def menu_back(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["menu"]
    items = [*k.top(1.1 if s.key == "oldmoney" else 2.6 if s.key == "botanical" else 1.0), Space(1.0),
             k.head("Thank you", 46), Space(0.0, 0.06), k.caps("For celebrating with us", 8.5), Space(1.0),
             k.body(w.back_message, 11.5), Space(0.8), k.body((w.sign_off,), 11, s.soft, italic=True),
             Space(0.0, 0.06), k.names(24), Space(0.6), k.date_line(8), Space(1.0), k.divider(1.6)]
    return stack("menu-back", "Menu, thank-you back", item.face_w, item.face_h, s, _clean(items), top=0.6,
                 bottom=0.7, side=0.42, frame=k.frame(item.face_w))


def card57(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["card57"]
    items = [*k.top(1.2 if s.key == "oldmoney" else 3.2 if s.key == "botanical" else 1.0), Space(0.8),
             k.head("Thank you", 60), Space(0.0, 0.05), k.caps("For celebrating with us", 9.5), Space(1.0),
             k.body(w.card_message, 12), Space(0.8), k.body((w.sign_off,), 12, s.soft, italic=True),
             Space(0.0, 0.05), k.names(28), Space(0.5), k.date_line(8.5), Space(0.6)]
    return stack("card57", "Thank you card", item.face_w, item.face_h, s, _clean(items), top=0.55, bottom=0.5,
                 side=0.45, frame=k.frame(item.face_w))


def note46(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["note46"]
    head = [Art("sprig", 1.5, s.accent, s.accent2)] if s.key == "botanical" else \
        [Art("diamond", 1.6, s.accent)] if s.key == "oldmoney" else [Rule(0.45, s.ink, 0.75)]
    items = [*head, Space(0.5), k.head("Thank you", 42), Space(0.9), k.body(w.note_message, 11),
             Space(0.7), k.body((w.sign_off,), 11, s.soft, italic=True), Space(0.0, 0.03), k.names(20), Space(0.4)]
    return stack("note46", "Flat note", item.face_w, item.face_h, s, _clean(items), top=0.4, bottom=0.36, side=0.5,
                 frame=k.frame(item.face_w))


def a2_front(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["a2"]
    items = [*k.top(1.0 if s.key == "oldmoney" else 2.4 if s.key == "botanical" else 0.9), Space(0.8),
             k.head("Thank you", 50), Space(0.45), k.divider(1.2), Space(0.3),
             (k.caps(w.names, 8.5, s.soft, role="names") if w.names else None), Space(0.0, 0.03), k.date_line(7.5),
             Space(0.7)]
    return stack("a2-front", "Folded card, front", item.face_w, item.face_h, s, _clean(items), top=0.42,
                 bottom=0.36, side=0.35, frame=k.frame(item.face_w))


def a2_back(k: Kit) -> Face:
    """Back panel (printed upside down above the front, so it reads correctly once folded)."""
    s, w = k.s, k.w
    item = ITEM_BY_KEY["a2"]
    mark = k.monogram(0.8) if s.key == "oldmoney" else Art("sprig", 1.1, s.accent, s.accent2)         if s.key == "botanical" else Rule(0.4, s.ink, 0.6)
    initials = f"{w.initials[0]} & {w.initials[1]}" if w.initials[0] else ""
    items = [Space(1.0), mark, Space(0.0, 0.08),
             (k.caps(initials, 7.5, s.soft, role="initials") if initials and s.key != "oldmoney" else None)]
    return stack("a2-back", "Folded card, back", item.face_w, item.face_h, s, _clean(items), top=0.4, bottom=0.4,
                 side=0.35, frame=k.frame(item.face_w))


def a2_inside_top(k: Kit) -> Face:
    """Inside top panel: free for a handwritten line (a small ornament at the bottom)."""
    s = k.s
    item = ITEM_BY_KEY["a2"]
    mark = Art("sprig", 1.0, s.accent, s.accent2) if s.key == "botanical" else         Art("diamond", 1.0, s.accent) if s.key == "oldmoney" else Rule(0.35, s.ink, 0.6)
    return stack("a2-inside-top", "Folded card, inside top", item.face_w, item.face_h, s, [Space(1.0), mark],
                 top=0.4, bottom=0.4, side=0.35, frame=k.frame(item.face_w))


def a2_inside(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["a2"]
    items = [Space(0.6), k.caps("With gratitude", 8, s.accent if s.key != "minimal" else s.soft), Space(0.5),
             k.body(w.a2_message, 11), Space(0.6), k.body((w.sign_off,), 10.5, s.soft, italic=True),
             Space(0.0, 0.03), k.names(20), Space(0.6)]
    return stack("a2-inside", "Folded card, inside", item.face_w, item.face_h, s, _clean(items), top=0.36,
                 bottom=0.36, side=0.35, frame=k.frame(item.face_w))


def place(k: Kit, n: int = 0) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["place"]
    guest, table = w.guests[n % len(w.guests)]
    if w.write_in:
        name = Rule(2.2, s.soft, 0.6, write_in=True)
        tab = k.caps("Table  ____", 8.5, s.soft, role="table")
    else:
        name = k.head(guest, 26, role="guest")
        tab = k.caps(table, 8.5, s.soft, role="table")
    mark = Art("sprig", 1.0, s.accent, s.accent2) if s.key == "botanical" else         Art("diamond", 1.1, s.accent) if s.key == "oldmoney" else Rule(0.35, s.ink, 0.6)
    items = [mark, Space(1.0), name, Space(0.6), tab, Space(0.4)]
    return stack(f"place-{n + 1}", "Place card", item.face_w, item.face_h, s, items, top=0.22, bottom=0.16,
                 side=0.3, frame=Frame(0.1, s.accent, 0.6) if s.key == "oldmoney" else None)


def sign(k: Kit) -> Face:
    s, w = k.s, k.w
    item = ITEM_BY_KEY["sign"]
    items = [*k.top(2.0 if s.key == "oldmoney" else 5.4 if s.key == "botanical" else 1.6), Space(1.0),
             k.head("Thank you", 96), Space(0.0, 0.1), k.caps("For celebrating with us", 17), Space(1.0),
             k.body(w.sign_message, 21), Space(1.0), (k.names(46) if w.names else None),
             Space(0.0, 0.1), k.date_line(13), Space(0.6), k.divider(2.6)]
    return stack("sign", "Table sign", item.face_w, item.face_h, s, _clean(items), top=0.8, bottom=0.8, side=0.7,
                 frame=k.frame(item.face_w))


FACE_BUILDERS = (menu_front, menu_back, card57, note46, a2_front, a2_back, a2_inside_top, a2_inside, sign)
PLACE_PER_SHEET = 4


def faces(style: Style, words: Words) -> dict[str, Face]:
    kit = Kit(style, words)
    out = {f.key: f for f in (build(kit) for build in FACE_BUILDERS)}
    out.update({f.key: f for f in (place(kit, n) for n in range(PLACE_PER_SHEET))})
    return out


# --- print sheets ----------------------------------------------------------------------------------

@dataclass(frozen=True)
class PaperSpec:
    key: str
    label: str
    w: float                       # portrait
    h: float


LETTER = PaperSpec("letter", "US Letter", 8.5, 11)
A4 = PaperSpec("a4", "A4", 8.27, 11.69)
PAPERS = (LETTER, A4)


@dataclass
class Slot:
    face: Face
    x: float
    y: float
    rotate: bool = False           # turned 180 degrees (top panel of a tent card)


@dataclass
class Sheet:
    style: Style
    item_key: str
    title: str                     # e.g. "Dinner Menu, front"
    w: float
    h: float
    slots: list[Slot]
    trims: list[tuple[float, float, float, float]]      # card cut boxes (x, y, w, h)
    folds: list[tuple[str, float, float, float]]        # ("v" | "h", position, start, end)
    per_sheet: int
    note: str
    number: int = 0
    anchor: str = ""

    @property
    def landscape(self) -> bool:
        return self.w > self.h


def _grid(paper: PaperSpec, landscape: bool, cw: float, ch: float, cols: int, rows: int):
    pw, ph = (paper.h, paper.w) if landscape else (paper.w, paper.h)
    x0, y0 = (pw - cols * cw) / 2, (ph - rows * ch) / 2
    if x0 < 0.12 or y0 < 0.12:
        raise LayoutError(f"{cols}x{rows} cards of {cw}x{ch} in do not fit {paper.label}")
    return pw, ph, [(x0 + c * cw, y0 + r * ch) for r in range(rows) for c in range(cols)]


def sheets_for(style: Style, words: Words, paper: PaperSpec) -> list[Sheet]:
    f = faces(style, words)
    out: list[Sheet] = []

    def simple(item_key, face, title, landscape, cols, rows, note):
        pw, ph, spots = _grid(paper, landscape, face.w, face.h, cols, rows)
        out.append(Sheet(style, item_key, title, pw, ph, [Slot(face, x, y) for x, y in spots],
                         [(x, y, face.w, face.h) for x, y in spots], [], cols * rows, note))

    simple("menu", f["menu-front"], "Dinner Menu, front", False, 2, 1,
           "Print this sheet, then the thank-you back on the other side.")
    simple("menu", f["menu-back"], "Dinner Menu, thank-you back", False, 2, 1,
           "The back of the menu sheet before. Test the direction on plain paper first.")
    simple("card57", f["card57"], "Thank You Card 5 x 7 in", False, 1, 1, "Fits an A7 envelope (5.25 x 7.25 in).")
    simple("note46", f["note46"], "Flat Thank You Note 4 x 6 in", False, 1, 2, "Fits an A6 envelope (4.75 x 6.5 in).")
    # A2 top-fold: 5.5 x 8.5 in flat, one per sheet; outside (back turned above the front), then inside
    for top, bottom, turn, title, note in (
            ("a2-back", "a2-front", True, "Folded Card, outside", "Fold on the middle marks."),
            ("a2-inside-top", "a2-inside", False, "Folded Card, inside", "Print on the back of the outside sheet.")):
        pw, ph, spots = _grid(paper, False, 5.5, 8.5, 1, 1)
        x, y = spots[0]
        out.append(Sheet(style, "a2", title, pw, ph, [Slot(f[top], x, y, rotate=turn), Slot(f[bottom], x, y + 4.25)],
                         [(x, y, 5.5, 8.5)], [("h", y + 4.25, x, x + 5.5)], 1, note))
    # Tent place cards: 3.5 x 4 in flat, the name on both halves (top half turned for the other side)
    pw, ph, spots = _grid(paper, False, 3.5, 4.0, 2, 2)
    slots, folds = [], []
    for n, (x, y) in enumerate(spots):
        slots += [Slot(f[f"place-{n + 1}"], x, y, rotate=True), Slot(f[f"place-{n + 1}"], x, y + 2)]
        folds.append(("h", y + 2, x, x + 3.5))
    out.append(Sheet(style, "place", "Place Cards (tent)", pw, ph, slots, [(x, y, 3.5, 4.0) for x, y in spots],
                     folds, PLACE_PER_SHEET, "Fold each card in half on the middle marks."))
    simple("sign", f["sign"], "Table Sign 8 x 10 in", False, 1, 1, "Fits a standard 8 x 10 in frame.")
    return out


def all_sheets(words: Words, paper: PaperSpec) -> list[Sheet]:
    sheets = [sh for style in STYLES for sh in sheets_for(style, words, paper)]
    for n, sh in enumerate(sheets, start=2):          # page 1 is the index
        sh.number = n
        sh.anchor = f"p{n}"
    return sheets


SHEETS_PER_STYLE = 8
PRINT_PAGES = 1 + SHEETS_PER_STYLE * len(STYLES)        # 25


@dataclass(frozen=True)
class Mark:
    x1: float
    y1: float
    x2: float
    y2: float
    dashed: bool = False


MARK_GAP, MARK_LEN, SAFE = 0.06, 0.25, 0.08


def crop_marks(sheet: Sheet) -> list[Mark]:
    """Crop marks outside the cards: every cut line gets a short mark at both ends; folds get dashed marks."""
    x0 = min(t[0] for t in sheet.trims)
    y0 = min(t[1] for t in sheet.trims)
    x1 = max(t[0] + t[2] for t in sheet.trims)
    y1 = max(t[1] + t[3] for t in sheet.trims)
    xs = sorted({round(v, 4) for t in sheet.trims for v in (t[0], t[0] + t[2])})
    ys = sorted({round(v, 4) for t in sheet.trims for v in (t[1], t[1] + t[3])})
    marks = []

    def length(space: float) -> float:
        return max(0.0, min(MARK_LEN, space - MARK_GAP - SAFE))

    top, bottom, left, right = length(y0), length(sheet.h - y1), length(x0), length(sheet.w - x1)
    for x in xs:
        if top:
            marks.append(Mark(x, y0 - MARK_GAP - top, x, y0 - MARK_GAP))
        if bottom:
            marks.append(Mark(x, y1 + MARK_GAP, x, y1 + MARK_GAP + bottom))
    for y in ys:
        if left:
            marks.append(Mark(x0 - MARK_GAP - left, y, x0 - MARK_GAP, y))
        if right:
            marks.append(Mark(x1 + MARK_GAP, y, x1 + MARK_GAP + right, y))
    for kind, pos, a, b in sheet.folds:
        if kind == "v":
            if top:
                marks.append(Mark(pos, y0 - MARK_GAP - top, pos, y0 - MARK_GAP, dashed=True))
            if bottom:
                marks.append(Mark(pos, y1 + MARK_GAP, pos, y1 + MARK_GAP + bottom, dashed=True))
        else:
            sp_l, sp_r = length(a), length(sheet.w - b)
            if sp_l:
                marks.append(Mark(a - MARK_GAP - sp_l, pos, a - MARK_GAP, pos, dashed=True))
            if sp_r:
                marks.append(Mark(b + MARK_GAP, pos, b + MARK_GAP + sp_r, pos, dashed=True))
    return marks


def rotated(p: Placed, face: Face) -> Placed:
    """The element's box after turning its face 180 degrees."""
    return replace(p, x=round(face.w - p.x - p.w, 4), y=round(face.h - p.y - p.h, 4))


def item_names() -> list[str]:
    return [i.name for i in ITEMS]
