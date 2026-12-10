"""Cursive Writing Worksheets (PDF): a 102-page cursive handwriting workbook.

Design system "Rainbow Copybook" (CLAUDE.md Rule 4): bright and kid-friendly but clean. Each section
has its own color (header band, letter tile, baseline, A-Z bar); the owner's art (assets/cursive:
kids, a cat, a rainbow, stickers, a sticker frame) sits on the cover, in the header of every
section's first page, as a sticker on every letter tile, and on the tracker and certificate. The
writing rows stay plain: 4-line school ruling (top line, dashed midline, colored baseline,
descender line). School cursive (Playwrite US Trad) for titles and practice letters, Rubik for labels.

The tracing letters are true dotted centerlines of the cursive font (cursive_trace), drawn as
vector SVG in light gray (easy to see in print, light enough to write over in pencil), so they are
sharp at any print size and joins between letters are exact. Warm-up strokes (cursive_warmup) use
the same dots.

Pages: cover, contents + how to use, parent FAQ, cursive alphabet chart, 3 warm-up pages, a
before-and-after page, 26 lowercase and 26 uppercase letter pages (model, trace, fading trace,
write alone, the letter in words), 6 join pages, 14 themed word pages, 14 sentence pages,
8 copywork pages, write your name, 2 practice-paper pages, a progress tracker and a certificate.

Versions: Large Lines (beginners) and Standard Lines (older kids and adults), each in US Letter
and A4 (Blank), plus a Completed Example (Sample) with every writing line filled in.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import A4, LETTER, PaperSize, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import cursive_content as cc
from bot.generators.products.cursive_art import CursiveArt
from bot.generators.products.cursive_trace import Trace, TraceMaker
from bot.generators.products.cursive_warmup import WARMUPS, Pattern
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TEMPLATE = "printables/cursive.html"
PRODUCT_NAME = "Cursive Writing Worksheets"
PT = 72                                   # points per inch

# Page geometry (pt)
SIDE, TOP, BOTTOM = 0.62 * PT, 0.5 * PT, 0.42 * PT
HEADER_H, HEADER_GAP, FOOTER_H = 1.12 * PT, 0.16 * PT, 0.5 * PT
ROW_PAD = 8.0                             # writing starts this far in from the row's left end
SPACE_EM = 0.32                           # word space in the cursive font
COPY_GAP_EM = 0.5                         # gap between repeated letters / joins
WORD_GAP_EM = 0.85                        # gap between practice words
FADE = (1.0, 0.75, 0.55)                  # trace strength of the fading copies
DOT_COLOUR = "#9AA4AE"                    # light gray tracing dots (the solid model letter stays dark)
INK, PENCIL = "#26313C", "#4A5561"        # model letters / the learner's pencil in the sample
WOBBLE_ROTATE = (-6, 4, -3, 7, -5, 2, 6, -4, 3)     # the sample's "before" handwriting: tilt per letter (deg)
WOBBLE_DY = (0, 1.8, -2.6, 1.6, -1.2, 2.4, -2.0, 1.0, -0.8)   # and bob (pt at a 42 pt row, cumulative)
WARMUP_TRACED = 0.62                      # share of a warm-up row with dots; the rest is free practice


@dataclass(frozen=True)
class Theme:
    key: str
    colour: str                           # header tile, A-Z bar, stars
    deep: str                             # kicker, baseline (prints clearly)
    tint: str                             # header band


THEMES = {t.key: t for t in (
    Theme("blue", "#3D8FD6", "#1F5F9E", "#E6F1FB"), Theme("orange", "#F28A2E", "#B4560C", "#FDEEDF"),
    Theme("coral", "#EE5D5D", "#B8302F", "#FDE8E7"), Theme("violet", "#8C63D4", "#5B3A9E", "#F0EAFB"),
    Theme("amber", "#E9A20F", "#946500", "#FDF3D9"), Theme("green", "#43A85A", "#23703A", "#E5F4E8"),
    Theme("teal", "#1FA39B", "#0F6D67", "#DFF3F1"), Theme("pink", "#E05C9A", "#A52E67", "#FBE7F0"),
)}
RAINBOW = ("coral", "orange", "amber", "green", "teal", "blue", "violet", "pink")


@dataclass(frozen=True)
class LineSize:
    key: str
    label: str
    audience: str
    cap_pt: float                         # top line to baseline (= the font size: cap height is 1 em)
    rows: int                             # writing rows on a practice page
    dot_pt: float                         # tracing dot diameter
    gap_pt: float                         # distance between tracing dots

    @property
    def ruling_pt(self) -> float:
        return self.cap_pt * 1.5          # + descender space (0.5 em)


LARGE = LineSize("large", "Large Lines", "for beginners", 42.0, 7, 1.75, 2.9)
STANDARD = LineSize("standard", "Standard Lines", "for older kids and adults", 29.0, 10, 1.4, 2.15)
SIZES = (LARGE, STANDARD)


# --- rows ----------------------------------------------------------------------------------------

@dataclass
class Item:
    kind: str                             # "solid" (model letter), "trace" (dotted), "ink" (sample cursive),
                                          # "print" (sample print handwriting), "pencil" (sample warm-up stroke)
    x: float                              # pt from the row's left edge
    text: str
    trace: Trace | None = None
    opacity: float = 1.0


@dataclass
class Row:
    items: list[Item] = field(default_factory=list)
    label: str = ""                       # small label above the row (name page)
    model_box: bool = False               # shaded box at the start (practice paper)


@dataclass
class Page:
    kind: str                             # cover | contents | chart | letter | joins | words | sentences | copy | name | paper | tracker | certificate
    title: str
    kicker: str                           # unique on its page (also the render marker)
    instruction: str = ""
    tile: str = ""                        # text in the header tile (cursive)
    rows: list[Row] = field(default_factory=list)
    anchor: str = ""
    section: str = ""                     # contents section this page starts
    case: str = ""                        # "lower" / "upper" for letter pages (A-Z bar)
    letter: str = ""
    number: int = 0
    theme: str = "blue"                   # THEMES key (section color)
    art: str = ""                         # character in the header (a section's first page)
    sticker: int = -1                     # sticker on the letter tile (letter pages)
    panels: list[Row] = field(default_factory=list)   # before-and-after: 2 rows before, then 2 after


class Layout:
    """Lays practice text out on rows, measured with the real cursive traces."""

    def __init__(self, tracer: TraceMaker, size: LineSize, row_width: float, sample: bool):
        self.tracer, self.size, self.width, self.sample = tracer, size, row_width, sample
        self.fs = size.cap_pt

    def t(self, text: str) -> Trace:
        return self.tracer.trace(text)

    def w(self, text: str) -> float:
        return self.t(text).width * self.fs

    def slots(self, text: str) -> list[float]:
        """x of every copy of `text` that fits, spread evenly from edge to edge (same in every row)."""
        width, gap, room = self.w(text), COPY_GAP_EM * self.fs, self.width - 2 * ROW_PAD
        n = int((room + gap) // (width + gap))
        if n < 1:
            raise ValueError(f"'{text}' is too wide for one row")
        step = width + ((room - n * width) / (n - 1) if n > 1 else 0)
        return [ROW_PAD + i * step for i in range(n)]

    def copies(self, text: str, *, model: bool = False, traced: int | None = None,
               opacities: tuple[float, ...] = ()) -> list[Item]:
        """A row of copies: optional solid model first, then `traced` dotted copies (default: all);
        in the sample the remaining slots hold the learner's own copies."""
        xs = self.slots(text)
        items = [Item("solid", xs[0], text)] if model else []
        rest = xs[1:] if model else xs
        traced = len(rest) if traced is None else traced
        for i, x in enumerate(rest[:traced]):
            items.append(Item("trace", x, text, self.t(text), opacities[i] if i < len(opacities) else 1.0))
        if self.sample:
            items.extend(Item("ink", x, text) for x in rest[traced:])
        return items

    def repeat(self, text: str, *, start: float = ROW_PAD, kind: str = "trace", limit: int = 99,
               opacities: tuple[float, ...] = ()) -> tuple[list[Item], float]:
        """Copies of `text` from `start`; returns the items and the x where they end."""
        items, x, gap = [], start, COPY_GAP_EM * self.fs
        width = self.w(text)
        while x + width <= self.width - ROW_PAD and len(items) < limit:
            opacity = opacities[len(items)] if len(items) < len(opacities) else 1.0
            items.append(Item(kind, x, text, self.t(text) if kind == "trace" else None, opacity))
            x += width + gap
        return items, x

    def ink_fill(self, text: str, start: float, gap_em: float = COPY_GAP_EM) -> list[Item]:
        """Sample only: the learner's own copies in the rest of the row."""
        if not self.sample:
            return []
        items, x, width = [], start, self.w(text)
        while x + width <= self.width - ROW_PAD:
            items.append(Item("ink", x, text))
            x += width + gap_em * self.fs
        return items

    def words(self, words: tuple[str, ...], kind: str = "trace", gap_em: float = WORD_GAP_EM) -> list[Item]:
        """As many of `words` as fit, spread evenly across the row."""
        chosen = list(words)
        while chosen and sum(self.w(x) for x in chosen) + (len(chosen) - 1) * gap_em * self.fs > self.width - 2 * ROW_PAD:
            chosen.pop()
        if not chosen:
            raise ValueError(f"No practice word fits a row: {words}")
        free = self.width - 2 * ROW_PAD - sum(self.w(x) for x in chosen)
        gap = free / (len(chosen) - 1) if len(chosen) > 1 else 0
        items, x = [], ROW_PAD
        for word in chosen:
            items.append(Item(kind, x, word, self.t(word) if kind == "trace" else None))
            x += self.w(word) + min(gap, 2.2 * self.fs)
        return items

    def wrap(self, text: str) -> list[str]:
        """Break text into lines that fit a row (greedy, measured)."""
        lines, current = [], ""
        for word in text.split():
            candidate = f"{current} {word}".strip()
            if current and self.w(candidate) > self.width - 2 * ROW_PAD:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        for line in lines:
            if self.w(line) > self.width - 2 * ROW_PAD:
                raise ValueError(f"'{line}' is too wide for one row")
        return lines

    def line(self, text: str, kind: str = "trace", opacity: float = 1.0) -> Row:
        return Row([Item(kind, ROW_PAD, text, self.t(text) if kind == "trace" else None, opacity)])

    def blank(self, copy: str = "") -> Row:
        """An empty writing row; in the sample it holds the learner's copy of `copy`."""
        if self.sample and copy:
            return Row([Item("ink", ROW_PAD, copy)])
        return Row()


# --- pages ---------------------------------------------------------------------------------------

LETTER_INSTRUCTION = "Start at the model letter. Trace the dots, then write it on your own."


def letter_rows(lay: Layout, letter: str, words: tuple[str, ...]) -> list[Row]:
    n = lay.size.rows
    plan = (["model", "trace", "trace", "fade", "blank", "words", "wblank"] if n == 7 else
            ["model", "trace", "trace", "trace", "fade", "fade", "blank", "words", "wblank", "wblank"])
    if len(plan) != n:
        raise ValueError(f"No letter-page plan for {n} rows")
    rows = []
    for kind in plan:
        if kind == "model":
            rows.append(Row(lay.copies(letter, model=True)))
        elif kind == "trace":
            rows.append(Row(lay.copies(letter)))
        elif kind == "fade":
            rows.append(Row(lay.copies(letter, traced=len(FADE), opacities=FADE)))
        elif kind == "blank":
            rows.append(Row(lay.copies(letter, traced=0)))
        elif kind == "words":
            rows.append(Row(lay.words(words)))
        else:
            rows.append(Row(lay.words(words, kind="ink")) if lay.sample else Row())
    return rows


def pair_rows(lay: Layout, texts: tuple[str, ...], repeat: bool) -> list[Row]:
    """Practice rows for joins (repeated) or words (twice): one row each while they fit."""
    rows = []
    for text in texts[:lay.size.rows]:
        if repeat:
            items, end = lay.repeat(text, limit=4)
        else:
            first = Item("trace", ROW_PAD, text, lay.t(text))
            end = ROW_PAD + lay.w(text) + WORD_GAP_EM * lay.fs
            items = [first]
            if end + lay.w(text) <= lay.width - ROW_PAD:
                items.append(Item("trace", end, text, lay.t(text), FADE[1]))
                end += lay.w(text) + WORD_GAP_EM * lay.fs
        rows.append(Row(items + lay.ink_fill(text, end, WORD_GAP_EM)))
    return rows


def join_rows(lay: Layout, joins: tuple[str, ...]) -> list[Row]:
    """A dotted row of each join, then a row to write it (as many joins as fit)."""
    rows: list[Row] = []
    for join in joins:
        if len(rows) + 2 > lay.size.rows:
            break
        rows.append(Row(lay.copies(join)))
        rows.append(Row(lay.copies(join, traced=0)))
    while len(rows) < lay.size.rows:
        rows.append(Row())
    return rows


def sentence_rows(lay: Layout, sentences: tuple[str, ...]) -> list[Row]:
    rows: list[Row] = []
    for sentence in sentences:
        lines = lay.wrap(sentence)
        if len(rows) + 2 * len(lines) > lay.size.rows:
            break
        for line in lines:
            rows.append(lay.line(line))
            rows.append(lay.blank(line))
    while len(rows) < lay.size.rows:
        rows.append(Row())
    return rows


def copy_rows(lay: Layout, passage: str) -> list[Row]:
    lines = lay.wrap(passage)
    if 2 * len(lines) > lay.size.rows:
        raise ValueError(f"Copywork does not fit {lay.size.label}: {passage}")
    rows = []
    for line in lines:
        rows.append(lay.line(line))
        rows.append(lay.blank(line))
    # Extra rows: write the passage again from memory (sample: its lines in order)
    for i in range(lay.size.rows - len(rows)):
        rows.append(lay.blank(lines[i % len(lines)]))
    return rows


def warmup_rows(lay: Layout, patterns: tuple[Pattern, ...]) -> list[Row]:
    """Each row: a pattern in dots across the first part, the rest free; patterns repeat to fill the page."""
    room = (lay.width - 2 * ROW_PAD) / lay.fs
    rows = []
    for i in range(lay.size.rows):
        pattern = patterns[i % len(patterns)]
        items = [Item("trace", ROW_PAD, pattern.name, pattern.trace(room * WARMUP_TRACED))]
        if lay.sample:                                # the learner traced the dots and carried on
            items.append(Item("pencil", ROW_PAD, pattern.name, pattern.trace(room)))
        rows.append(Row(items, label=pattern.name.capitalize() if i < len(patterns) else ""))
    return rows


BEFORE_AFTER_LABELS = ("Copy the sentence", "Write your name")


def before_after_rows(lay: Layout) -> list[Row]:
    """Two rows before (sample: print handwriting) and the same two after (sample: cursive)."""
    if len(lay.wrap(cc.BEFORE_AFTER_SENTENCE)) != 1:
        raise ValueError(f"'{cc.BEFORE_AFTER_SENTENCE}' must fit one {lay.size.label} row")
    texts = (cc.BEFORE_AFTER_SENTENCE, cc.SAMPLE_NAME)
    rows = []
    for kind in ("print", "ink"):
        for label, text in zip(BEFORE_AFTER_LABELS, texts):
            rows.append(Row([Item(kind, ROW_PAD, text)] if lay.sample else [], label=label))
    return rows


NAME_LABELS = ("My first name", "My last name", "My full name", "My signature")


def name_rows(lay: Layout) -> list[Row]:
    first, last = cc.SAMPLE_NAME.split()
    texts = (first, last, cc.SAMPLE_NAME, cc.SAMPLE_NAME)
    rows = []
    for i in range(lay.size.rows):
        label = NAME_LABELS[i // 2] if i < 2 * len(NAME_LABELS) and i % 2 == 0 else ""
        text = texts[min(i // 2, len(texts) - 1)]
        rows.append(Row([Item("ink", ROW_PAD, text)] if lay.sample else [], label=label))
    return rows


def paper_rows(lay: Layout, model_box: bool) -> list[Row]:
    examples = ("am", "be", "my", "so", "up", "we", "go", "at", "on", "it")
    rows = []
    for i in range(lay.size.rows):
        text = examples[i % len(examples)]
        if model_box:
            start = ROW_PAD + MODEL_BOX_EM * lay.fs + COPY_GAP_EM * lay.fs
            centered = ROW_PAD + (MODEL_BOX_EM * lay.fs - lay.w(text)) / 2
            items = ([Item("ink", centered, text)] + lay.ink_fill(text, start)) if lay.sample else []
        else:
            items = lay.ink_fill("cursive is fun" if i % 2 == 0 else "my best writing", ROW_PAD, WORD_GAP_EM)
        rows.append(Row(items, model_box=model_box))
    return rows


CERTIFICATE_LINE = "I can write in cursive!"
MODEL_BOX_EM = 2.1                       # holds a 2-3 letter model word
LOWER_TITLE, UPPER_TITLE = "Lowercase", "Uppercase"


def letter_marker(letter: str) -> str:
    """Kicker found only on that letter's page."""
    case = "LOWERCASE" if letter.islower() else "UPPERCASE"
    index = (cc.LOWER if letter.islower() else cc.UPPER).index(letter) + 1
    return f"{case} {index} OF 26"


def _initials(title: str) -> str:
    """Header tile text for list pages, e.g. 'Animals' -> 'Aa'."""
    return title[0].upper() + title[0].lower()


# (contents name, first page anchor, section color, character on that page)
SECTION_STYLE = (
    ("Start here", "contents", "blue", "girl"), ("Parent FAQ", "faq", "blue", "cat"),
    ("Cursive alphabet", "chart", "blue", "boy"), ("Warm-ups", "warmup-1", "orange", "cat"),
    ("Before and after", "before-after", "orange", "girl"), ("Lowercase letters a-z", "lower-a", "coral", "boy"),
    ("Uppercase letters A-Z", "upper-A", "violet", "cat"), ("Letter joins", "joins-1", "amber", "boy"),
    ("Word practice", "words-1", "green", "girl"), ("Sentence practice", "sentences-1", "teal", "cat"),
    ("Copywork", "copy-1", "pink", "girl"), ("Write your name", "name", "blue", "boy"),
    ("Practice paper", "paper-1", "blue", "cat"), ("Progress tracker", "tracker", "amber", "rainbow"),
    ("Certificate", "certificate", "amber", "rainbow"),
)
SECTIONS = tuple((name, anchor) for name, anchor, _, _ in SECTION_STYLE)


def build_pages(lay: Layout) -> list[Page]:
    pages = [Page("cover", "Cursive Writing Worksheets", "Cursive handwriting workbook", anchor="cover"),
             Page("contents", "Start Here", "Contents and how to use", anchor="contents", tile="Hi",
                  instruction="Pick a page, print it and have fun. A few minutes a day is plenty."),
             Page("faq", "Parent FAQ", "For parents and teachers", anchor="faq", tile="?",
                  instruction="Quick answers to help you get the most out of these worksheets."),
             Page("chart", "The Cursive Alphabet", "Cursive alphabet chart", anchor="chart", tile="Aa",
                  instruction="Keep this page beside you. Tap a letter to open its practice page.")]
    for i, (title, note, patterns) in enumerate(WARMUPS, start=1):
        pages.append(Page("warmup", title, f"warm-up {i} of {len(WARMUPS)}", note, tile="~",
                          rows=warmup_rows(lay, patterns), anchor=f"warmup-{i}"))
    pages.append(Page("beforeafter", "Before and After", "see how you grow",
                      "Write here before you start, then again when you finish. See how you grew!",
                      tile="Me", panels=before_after_rows(lay), anchor="before-after"))
    for case, letters, words, title in (("lower", cc.LOWER, cc.LOWER_WORDS, LOWER_TITLE),
                                        ("upper", cc.UPPER, cc.UPPER_WORDS, UPPER_TITLE)):
        for letter in letters:
            pages.append(Page("letter", f"{title} {letter}", letter_marker(letter), LETTER_INSTRUCTION, tile=letter,
                              rows=letter_rows(lay, letter, words[letter]), anchor=f"{case}-{letter}",
                              case=case, letter=letter))
    for i, (title, note, joins) in enumerate(cc.JOINS, start=1):
        pages.append(Page("joins", title, f"letter joins {i} of {len(cc.JOINS)}", note + " Trace, then write.",
                          tile=joins[0], rows=join_rows(lay, joins), anchor=f"joins-{i}"))
    for i, (theme, words) in enumerate(cc.WORD_THEMES, start=1):
        pages.append(Page("words", theme, f"word practice {i} of {len(cc.WORD_THEMES)}",
                          "Trace each word twice, then write it on the rest of the line.", tile=_initials(theme),
                          rows=pair_rows(lay, words, repeat=False), anchor=f"words-{i}"))
    for i, (title, sentences) in enumerate(cc.SENTENCES, start=1):
        pages.append(Page("sentences", title, f"sentence practice {i} of {len(cc.SENTENCES)}",
                          "Trace the sentence, then copy it on the line below.", tile=_initials(title),
                          rows=sentence_rows(lay, sentences), anchor=f"sentences-{i}"))
    for i, (author, passage) in enumerate(cc.COPYWORK, start=1):
        pages.append(Page("copy", f"Copywork {i}", f"copywork {i} of {len(cc.COPYWORK)}",
                          f"{author}. Trace each line, copy it below, then write it from memory.", tile="Cc",
                          rows=copy_rows(lay, passage), anchor=f"copy-{i}"))
    pages.append(Page("name", "Write Your Name", "name practice",
                      "Ask a grown-up to write your name on the first line, then copy it.", tile="Me",
                      rows=name_rows(lay), anchor="name"))
    pages.append(Page("paper", "Practice Paper", "practice paper 1 of 2",
                      "Your own letters, words or a short note. Print as many as you like.", tile="Ab",
                      rows=paper_rows(lay, False), anchor="paper-1"))
    pages.append(Page("paper", "Model and Copy", "practice paper 2 of 2",
                      "Write a model in the box, then copy it across the line.", tile="Ab",
                      rows=paper_rows(lay, True), anchor="paper-2"))
    pages.append(Page("tracker", "My Progress", "progress tracker", tile="Aa",
                      instruction="Color a star each time you finish a page. Aim for all of them!",
                      anchor="tracker"))
    pages.append(Page("certificate", "Certificate", "certificate of completion", anchor="certificate"))
    style = {anchor: (theme, art) for _, anchor, theme, art in SECTION_STYLE}
    theme, sticker = "blue", 0
    for number, page in enumerate(pages, start=1):
        page.number = number
        page.kicker = page.kicker.upper()
        page.section = next((name for name, anchor in SECTIONS if anchor == page.anchor), "")
        if page.anchor in style:                      # a section starts: its color and character
            theme, page.art = style[page.anchor]
        page.theme = theme
        if page.kind == "letter":
            page.sticker, sticker = sticker, sticker + 1
    return pages


PAGES = 4 + len(WARMUPS) + 1 + 52 + len(cc.JOINS) + len(cc.WORD_THEMES) + len(cc.SENTENCES) + \
    len(cc.COPYWORK) + 5   # 107


def page_numbers(pages: list[Page]) -> dict[str, int]:
    return {p.anchor: p.number for p in pages}


# --- rendering -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Version:
    label: str                            # file name part
    paper: PaperSize
    size: LineSize
    sample: bool


VERSIONS = {
    "blank": Version("Large Lines (US Letter)", LETTER, LARGE, False),
    "sample": Version("Completed Example (US Letter)", LETTER, LARGE, True),
    "large_a4": Version("Large Lines (A4)", A4, LARGE, False),
    "standard": Version("Standard Lines (US Letter)", LETTER, STANDARD, False),
    "standard_a4": Version("Standard Lines (A4)", A4, STANDARD, False),
}


def row_pitch(paper: PaperSize, size: LineSize) -> float:
    """Height of one writing row incl. its gap: the rows fill the page body exactly."""
    body = paper.height_in * PT - TOP - BOTTOM - HEADER_H - HEADER_GAP - FOOTER_H
    return body / size.rows


def template_context(tracer: TraceMaker, version: Version) -> dict:
    paper, size = version.paper, version.size
    width = paper.width_in * PT - 2 * SIDE
    lay = Layout(tracer, size, width, version.sample)
    pages = build_pages(lay)
    if len(pages) != PAGES:
        raise ValueError(f"Expected {PAGES} pages, built {len(pages)}")
    pitch = row_pitch(paper, size)
    art = art_context(paper)
    chart = {case: [(ch, tracer.trace(ch)) for ch in letters] for case, letters in (("lower", cc.LOWER), ("upper", cc.UPPER))}
    return dict(
        sheets=pages, page_total=PAGES, numbers=page_numbers(pages), sections=SECTIONS,
        size=size, sizes=SIZES, version=version, sample=version.sample,
        side=SIDE, top=TOP, bottom=BOTTOM, header_h=HEADER_H, header_gap=HEADER_GAP, footer_h=FOOTER_H,
        row_w=width, pitch=pitch, fs=size.cap_pt, gap_top=(pitch - size.ruling_pt) * 0.62,
        dot=size.dot_pt, dot_gap=size.gap_pt, model_box=MODEL_BOX_EM * size.cap_pt, row_pad=ROW_PAD,
        lower=cc.LOWER, upper=cc.UPPER, chart=chart,
        cover_traces=[tracer.trace(t) for t in ("Aa Bb Cc", CERTIFICATE_LINE)],
        sample_name=cc.SAMPLE_NAME, sample_date=cc.SAMPLE_DATE, sample_after_date=cc.SAMPLE_AFTER_DATE,
        section_style=SECTION_STYLE, wobble_rotate=WOBBLE_ROTATE, wobble_dy=WOBBLE_DY,
        counts=dict(joins=len(cc.JOINS), words=len(cc.WORD_THEMES), sentences=len(cc.SENTENCES),
                    copy=len(cc.COPYWORK)),
        product=PRODUCT_NAME, themes=THEMES, rainbow=[THEMES[k] for k in RAINBOW], art=art,
        dot_colour=DOT_COLOUR, ink=INK, pencil=PENCIL, faq=cc.FAQ, ba_sentence=cc.BEFORE_AFTER_SENTENCE,
        improve=cc.IMPROVEMENTS, warmups=len(WARMUPS),
    )


ART_PX = {"character": 700, "sticker": 260, "rainbow": 1000, "frame": 2000}


def art_context(paper: PaperSize, art: CursiveArt | None = None) -> dict:
    """The owner's art at print resolution (a character is ~1 in tall: 700 px is plenty)."""
    art = art or CursiveArt()
    return dict(
        characters={name: art.character(name, ART_PX["rainbow" if name == "rainbow" else "character"])
                    for name in ("girl", "boy", "cat", "rainbow")},
        stickers=art.round_stickers(ART_PX["sticker"]),
        frame=art.frame(paper.height_in / paper.width_in, ART_PX["frame"], flatten="FFFFFF"),
    )


class CursiveBuilder:
    archetype = "cursive-worksheets"
    format = "pdf"
    name = PRODUCT_NAME
    pages = PAGES

    def _files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        return {key: (layout.sample_dir if v.sample else layout.blank_dir) / f"{self.name} - {v.label}.pdf"
                for key, v in VERSIONS.items()}

    def expected(self, folder: Path) -> SourceFiles:
        files = self._files(folder)
        layout = ProductFolder(folder)
        return SourceFiles(folder, files["blank"], files["sample"], layout.hero, layout.hero_full,
                           extras=(files["large_a4"], files["standard"], files["standard_a4"]))

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        layout = ProductFolder(folder).create()
        files = self._files(folder)
        with PdfRenderer(config.brand) as renderer, \
                TraceMaker(layout.work / "traces", browser=renderer.browser) as tracer:
            for key, version in VERSIONS.items():
                renderer.render(TEMPLATE, files[key], paper=version.paper, landscape=False, pages=PAGES,
                                **template_context(tracer, version))
                log.info("Built %s", files[key].name)
        source = self.expected(folder)
        render_pdf_images(files["sample"], marker=letter_marker("a"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def listing_content(self, year: int):
        from bot.generators.products.cursive_listing import listing_content
        return listing_content()


register(Archetype("cursive-worksheets", "pdf", "cursive writing worksheets (PDF)",
                   # Cursive fonts, SVG lettering, tattoos and signs are other products
                   lambda t: bool(t & {"cursive", "handwriting"}) and not t & {"font", "svg", "tattoo", "sign", "stamp"},
                   lambda keyword: CursiveBuilder(),
                   core_words=frozenset({"cursive", "handwriting"}),
                   vocabulary=frozenset({"cursive", "handwriting", "writing", "worksheet", "practice", "letter",
                                         "alphabet", "tracing", "trace", "kid", "homeschool", "workbook", "sheet",
                                         "penmanship", "script", "learn", "adult", "printable"}),
                   tag_ideas=("cursive worksheets", "cursive practice", "handwriting practice", "cursive alphabet",
                              "cursive writing", "tracing worksheets", "homeschool printable", "penmanship practice",
                              "cursive workbook", "letter tracing", "handwriting worksheet", "learn cursive",
                              "cursive for kids")))
