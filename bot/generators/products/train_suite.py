"""Christmas Train Activity Book: every page's content, the 4 printable PDFs and the buyer folder (train.html).

* 48 pages in 9 sections (train_content.PAGES), each in full color (one soft pastel per section) and in an ink-saver
  black and white version (pure black line art, no grey), in US Letter and A4: 4 PDFs of 48 pages.
* Blank = the buyer's files. Sample = the color book filled in by a child ("Emma"): names, letters, puzzle answers,
  so the listing images can show it in use.
* Puzzles are deterministic (train_puzzles), so the answer keys always match the pages.

Etsy download (4 files, each under 20 MB): the 4 Blank PDFs. A printable-only product gets no Thank You PDF
(owner rule, bot.publish.is_direct_download).

    python -m bot.generators.products.train_suite "output/Christmas Train Activity Book"
"""
from __future__ import annotations

import functools
import logging
import math
import random
import shutil
from pathlib import Path

import io

import fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment
from PIL import Image

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import train_art as ta
from bot.generators.products import train_content as tc
from bot.generators.products import train_puzzles as tp
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TEMPLATE = "printables/train/train.html"
ETSY_MAX_MB = 20
CHILD = "Emma"                                     # the sample book's young owner
KINDS = {"cover": "cover", "cover-color-me": "cover-bw", "guide": "guide", "tickets": "tickets",
         "tickets-color-me": "tickets", "passport": "passport", "headband": "headband", "gift-tags": "gift-tags",
         "bookmarks": "bookmarks", "letter-k1": "letter", "letter-23": "letter", "story-k1": "story-k1",
         "story-23": "story-23", "if-i-rode": "if-i-rode", "acrostic": "acrostic", "wish-list": "wish-list",
         "thank-you": "thank-you", "wordsearch-k1": "wordsearch", "wordsearch-23": "wordsearch",
         "crossword": "crossword", "scramble": "scramble", "abc-order": "abc-order", "trace": "trace",
         "i-spy": "i-spy", "graph": "graph", "number-train": "number-train", "addition": "addition",
         "add-subtract": "add-subtract", "clocks": "clocks", "patterns": "patterns", "maze": "maze",
         "reading-23": "reading", "read-draw": "read-draw", "sequence": "sequence", "bingo-1": "bingo",
         "bingo-2": "bingo", "would-you-rather": "would-you-rather", "roll-draw": "roll-draw",
         "coloring-1": "coloring", "coloring-2": "coloring", "coloring-3": "coloring", "poster-1": "poster",
         "poster-2": "poster", "certificate": "certificate", "favorite-part": "favorite-part",
         "answers-1": "answers-1", "answers-2": "answers-2", "answers-3": "answers-3"}
NAMED = {"story-k1", "story-23", "if-i-rode", "acrostic", "wish-list", "wordsearch-k1", "wordsearch-23", "crossword",
         "scramble", "abc-order", "trace", "i-spy", "graph", "number-train", "addition", "add-subtract", "clocks",
         "patterns", "maze", "reading-23", "read-draw", "sequence", "would-you-rather", "roll-draw", "favorite-part"}
LETTER_LINES = {"K-1": ("My name is", "", "I wish for", "", "Love,", ""),
                "2-3": ("My name is", "This year I learned to", "", "For Christmas I wish for", "", "",
                        "Thank you for", "Love,")}
LETTER_FILLS = {"K-1": ("Emma", "", "a red train set", "and a puppy", "Emma", ""),
                "2-3": ("Emma", "read chapter books!", "", "a red train set", "and a big box of crayons", "",
                        "visiting every house", "Emma")}
SAMPLE_FILLS = {
    "story-k1": ("a big moon", "the cocoa"),
    "story-23": ("A bell rang at midnight.", "I drank cocoa by the window.", "I got a silver bell."),
    "if-i-rode": ("my teddy bear", "my best friend Leo", "snowy pine trees", "visit the toy workshop"),
    "acrostic": ("Tickets of gold for every child", "Reindeer racing by", "All aboard at midnight",
                 "Into the snowy woods", "North Pole, here we come!"),
    "wish-list": ("a red train set", "a sled", "new crayons", "a puppy"),
    "thank-you": ("", "the magic ride", "the hot cocoa", "Emma"),
    "passport": ("Emma", "7", "Maple Street", "hot cocoa", "12"),
    "favorite-part": ("the hot cocoa", "it had three marshmallows"),
}
CROSS_CELL = 0.41


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def marker(key: str, bw: bool = False) -> str:
    return f"zv-train-{key}{'-bw' if bw else ''}."            # the dot ends it: 'cover' never matches 'cover-color-me'


def page_number(key: str) -> int:
    return [p.key for p in tc.PAGES].index(key) + 1


def _icon(name: str, bw: bool = False) -> str:
    """A picture icon: the watercolor in color, clean outline line art (white inside, to color) on B&W pages."""
    if bw:
        return _uri(ta.line_icon(name))
    return _uri(ta.ticket() if name == "ticket" else ta.icon(name))


def _label(name: str) -> str:
    return "ticket" if name == "ticket" else tc.ICON_LABELS[name]


# --- puzzles (one place, so pages and answer keys agree) ---------------------------------------------------------
def ws_k1() -> tp.WordSearch:
    return tp.word_search(tuple(w for w, _ in tc.WORDS_K1), 9, tp.ACROSS_DOWN, seed=11)


def ws_23() -> tp.WordSearch:
    return tp.word_search(tc.WORDS_23, 14, tp.ALL_FORWARD, seed=11)


def cross() -> tp.Crossword:
    return tp.crossword(tuple(w for w, _ in tc.CROSSWORD))


def the_maze() -> tp.Maze:
    return tp.maze(tc.MAZE_ROWS, tc.MAZE_COLS, seed=5)


def additions():
    return tp.sums(tc.ADDITION_COUNT, tc.ADDITION_LIMIT, seed=3)


def add_subs():
    return tp.sums(tc.ADD_SUB_COUNT, tc.ADD_SUB_LIMIT, seed=8, subtract=True)


def missing():
    return tp.missing_numbers(tc.NUMBER_TRAIN, tc.NUMBER_MISSING)


def bingo_cards() -> list[list[str | None]]:
    """4 different 3 x 3 cards: 8 pictures each and a FREE star in the middle."""
    rng = random.Random(12)
    cards = []
    for _ in range(tc.BINGO_CARDS):
        pics = rng.sample(tc.BINGO_PICTURES, 8)
        cards.append(pics[:4] + [None] + pics[4:])
    return cards


def pattern_rows() -> list[dict]:
    rows = []
    for unit in tc.PATTERNS:
        seq = [unit[i % len(unit)] for i in range(tc.PATTERN_SHOWN + 2)]
        rows.append({"shown": seq[:tc.PATTERN_SHOWN], "next": seq[tc.PATTERN_SHOWN:]})
    return rows


def _hits(ws: tp.WordSearch) -> set[str]:
    return {f"{r},{c}" for p in ws.placed for r, c in p.cells()}


def _time(h: int, m: int) -> str:
    return f"{h}:{m:02d}"


def _maze_view(mz: tp.Maze, cell: float) -> dict:
    """The maze as one SVG path (10 units a cell): inside walls, the border with the start (top-left, top side) and
    the goal (bottom-right, bottom side) open; plus the solution polyline."""
    seg = []
    for (r, c), (r2, c2) in mz.walls:
        if r2 == r:
            seg.append(f"M{(c + 1) * 10} {r * 10}V{(r + 1) * 10}")
        else:
            seg.append(f"M{c * 10} {(r + 1) * 10}H{(c + 1) * 10}")
    w, h = mz.cols * 10, mz.rows * 10
    seg += [f"M10 0H{w}V{h}", f"M{w - 10} {h}H0V0"]
    pts = [(5, -2)] + [(c * 10 + 5, r * 10 + 5) for r, c in mz.path] + [(w - 5, h + 2)]
    k = cell / 10
    return dict(rows=mz.rows, cols=mz.cols, d="".join(sorted(seg)), path_points=" ".join(f"{x},{y}" for x, y in pts),
                w=round((w + 4) * k, 3), h=round((h + 4) * k, 3))


def _spots(bw: bool = False) -> list[dict]:
    """I Spy: every picture placed once in a jittered 7 x 6 grid (same layout every build)."""
    rng = random.Random(21)
    items = [k for k, n in tc.I_SPY for _ in range(n)]
    cells = rng.sample(range(42), len(items))
    out = []
    for k, cell in zip(items, cells):
        r, c = divmod(cell, 7)
        out.append(dict(img=_icon(k, bw), x=round(c * 14.2 + rng.uniform(0.5, 2.5), 1),
                        y=round(r * 16.4 + rng.uniform(0.5, 2.5), 1), w=11.5, h=13, a=rng.randint(-16, 16)))
    return out


def _graph_strip(bw: bool = False) -> list[str]:
    rng = random.Random(6)
    items = [k for k, n in tc.GRAPH for _ in range(n)]
    rng.shuffle(items)
    return [_icon(k, bw) for k in items]


# --- page contexts -----------------------------------------------------------------------------------------------
def _sketch_box(paper: tc.Paper, inset: float = 0.3) -> dict:
    """The cover sketch's size on the page (inches): as large as fits inside the inset, its own aspect ratio kept."""
    with Image.open(ta.art("cover-sketch")) as im:
        ratio = im.width / im.height
    w, h = paper.w - 2 * inset, paper.h - 2 * inset
    if w / h > ratio:
        w = h * ratio
    else:
        h = w / ratio
    return dict(w=round(w, 3), h=round(h, 3))


def _toc() -> list[dict]:
    """The guide's contents: per section its page range and its pages, one entry per title (pages that share a
    title, like the two Letters to Santa, get one entry with a small link per level or part)."""
    out = []
    for s in tc.SECTIONS:
        pages = [p for p in tc.PAGES if p.section == s.key]
        nums = [page_number(p.key) for p in pages]
        entries: dict[str, list] = {}
        for p in pages:
            head, _, tail = p.title.partition(": ")
            label = tail if head in ("Coloring", "Poster") else head
            entries.setdefault(label, []).append(p)
        items = []
        for label, group in entries.items():
            levels = [g.level for g in group]
            subs = levels if len(set(levels)) == len(levels) else [str(i + 1) for i in range(len(group))]
            items.append(dict(label=label, first=group[0].key,
                              links=[] if len(group) == 1 else [dict(key=g.key, sub=sub) for g, sub in zip(group, subs)]))
        out.append(dict(name=s.name, first=min(nums), last=max(nums), entries=items))
    return out


def page_context(key: str, bw: bool, paper: tc.Paper = tc.PAPERS[0]) -> dict:
    pg = tc.PAGE_BY_KEY[key]
    ic = functools.partial(_icon, bw=bw)              # B&W pages get the outline icons
    sec = tc.SECTION_BY_KEY[pg.section]
    kind = KINDS[key]
    name = ("Colored by" if kind == "coloring" else "Name") if (key in NAMED or kind == "coloring") else None
    ctx = dict(key=key, kind=kind, title=pg.title, level=pg.level, section=sec.name, marker=marker(key, bw),
               number=page_number(key), icon=ic(sec.icon), tint=sec.tint, name=name, child=CHILD,
               fills=SAMPLE_FILLS.get(key, ("",) * 8))
    if key == "cover":
        ctx["img"] = _uri(ta.art("train-poster-2"))
    elif key == "cover-color-me":                         # the owner's sketch, box lines removed, pure black
        ctx.update(img=_uri(ta.ink("cover-sketch", strip_box=True)), sketch=_sketch_box(paper))
    elif key == "guide":
        ctx.update(intro=tc.GUIDE_INTRO, toc=_toc(), tips=tc.GUIDE_TIPS, schedule=tc.SCHEDULE)
    elif kind == "tickets":
        color_me = key == "tickets-color-me"
        ticket = (ta.ink("golden-ticket-trim", from_watercolor=True, threshold=185, bold=3, source=ta.ticket())
                  if color_me else ta.ticket())
        tip = ("Color your tickets, cut along the dashed lines and hand them out to your passengers."
               if color_me else "Cut along the dashed lines · write your name and seat · keep your ticket safe!")
        ctx.update(ticket=_uri(ticket), count=tc.TICKETS_PER_PAGE, fields=tc.TICKET_FIELDS, tip=tip)
    elif key == "passport":
        icons = ("lantern", "pocket-watch", "bell", "station-clock", "cocoa", "gift", "snow-globe", "conductor-hat")
        ctx.update(fields=tc.PASSPORT_FIELDS, stamps=[dict(name=n, img=ic(i)) for n, i in zip(tc.STAMPS, icons)])
    elif key == "headband":
        ctx.update(bands=[dict(label="A", word="CONDUCTOR", icons=(ic("engine"), ic("passenger-car"))),
                          dict(label="B", word="ALL ABOARD", icons=(ic("caboose"), ic("lantern"))),
                          dict(label="C", word="NORTH POLE", icons=(ic("bell"), ic("gift")))],
                   badge_icon=ic("conductor-hat"),
                   steps=("Color the 3 strips and the badge.", "Cut them out along the dashed lines.",
                          "Glue the 3 strips into a ring at the GLUE tabs to fit your head.",
                          "Glue the badge to the front. All aboard!"))
    elif key == "gift-tags":
        ctx.update(tags=[ic(k) for k in tc.GIFT_TAG_ICONS], to="Grandma")
    elif key == "bookmarks":
        ctx["marks"] = [dict(img=ic(k), text=t) for k, t in tc.BOOKMARKS]
    elif kind == "letter":
        frame = ta.ink("letter-frame", from_watercolor=True, threshold=185, bold=3) if bw else ta.art("letter-frame")
        ctx.update(frame=_uri(frame), lines=LETTER_LINES[pg.level], fills=LETTER_FILLS[pg.level])
    elif key == "story-k1":
        ctx["starters"] = tc.STORY_K1_STARTERS
    elif key == "story-23":
        ctx["prompts"] = tc.STORY_23_PROMPTS
    elif key == "if-i-rode":
        ctx["prompts"] = tc.IF_I_RODE
    elif key == "acrostic":
        ctx.update(letters=tc.ACROSTIC, example=tc.ACROSTIC_EXAMPLE)
    elif key == "wish-list":
        ctx.update(engine=ic("engine"), cars=tc.WISH_CARS)
    elif key == "thank-you":
        ctx.update(lines=tc.THANK_YOU_LINES, icons=(ic("conductor-hat"), ic("engine")))
    elif key == "wordsearch-k1":
        ws = ws_k1()
        ctx.update(grid=ws.grid, cell=0.56, letter_pt=24, pictures=True,
                   bank=[dict(word=w, img=None if pic == "star" else ic(pic)) for w, pic in tc.WORDS_K1])
    elif key == "wordsearch-23":
        ws = ws_23()
        ctx.update(grid=ws.grid, cell=0.37, letter_pt=15, pictures=False,
                   bank=[dict(word=w, img=None) for w in tc.WORDS_23])
    elif key == "crossword":
        cw = cross()
        letters = cw.letters()
        nums = {(e.row, e.col): e.number for e in cw.entries}
        pics = dict(tc.CROSSWORD)
        ctx.update(cols=cw.cols, cell=CROSS_CELL,
                   cells=[dict(on=(r, c) in letters, ch=letters.get((r, c), ""), num=nums.get((r, c)))
                          for r in range(cw.rows) for c in range(cw.cols)],
                   clues=[dict(name=side, entries=[dict(number=e.number, img=ic(pics[e.word]), length=len(e.word))
                                                   for e in cw.entries if e.across == (side == "Across")])
                          for side in ("Across", "Down")])
    elif key == "scramble":
        ctx["entries"] = [dict(img=ic(k), mixed=tp.scramble(w, 2), word=w) for w, k in tc.SCRAMBLE]
    elif key == "abc-order":
        ctx.update(words=tc.ABC_WORDS, order=sorted(tc.ABC_WORDS))
    elif key == "trace":
        ctx["entries"] = [dict(word=w, img=ic(k)) for w, k in tc.TRACE]
    elif key == "i-spy":
        ctx.update(spots=_spots(bw), count=[dict(img=ic(k), n=n) for k, n in tc.I_SPY])
    elif key == "graph":
        ctx.update(strip=_graph_strip(bw), max=tc.GRAPH_MAX, cols=[dict(img=ic(k), n=n) for k, n in tc.GRAPH])
    elif key == "number-train":
        gone = set(missing())
        ctx.update(total=tc.NUMBER_TRAIN,
                   numbers=[dict(n=n, show=n not in gone) for n in range(1, tc.NUMBER_TRAIN + 1)])
    elif key == "addition":
        ctx["problems"] = [dict(a=a, b=b, ans=s) for a, _o, b, s in additions()]
    elif key == "add-subtract":
        ctx["problems"] = [dict(a=a, op=o, b=b, ans=s) for a, o, b, s in add_subs()]
    elif key == "clocks":
        ctx.update(read=[dict(h=h, m=m, text=_time(h, m)) for h, m in tc.CLOCKS_READ[:4]],
                   draw=[dict(h=h, m=m, text=_time(h, m)) for h, m in tc.CLOCKS_DRAW])
    elif key == "patterns":
        ctx["rows"] = [dict(shown=[ic(k) for k in r["shown"]], next=[ic(k) for k in r["next"]])
                       for r in pattern_rows()]
    elif key == "maze":
        cell = min((paper.w - 2 * paper.margin - 2.1) / tc.MAZE_COLS, 6.3 / tc.MAZE_ROWS)
        ctx.update(maze=_maze_view(the_maze(), cell), start=ic("engine"), goal=ic("gift"))
    elif key == "reading-23":
        ctx.update(story_title=tc.READING_TITLE, story=tc.READING,
                   questions=[dict(q=q, options=o, answer=a) for q, o, a in tc.READING_QUESTIONS])
    elif key == "read-draw":
        ctx["entries"] = tc.READ_DRAW
    elif key == "sequence":
        ctx["panels"] = [dict(img=ic(tc.SEQUENCE[i][0]), text=tc.SEQUENCE[i][1]) for i in tc.SEQUENCE_SHOWN]
    elif kind == "bingo":
        cards = bingo_cards()
        first = key == "bingo-1"
        pick = cards[:2] if first else cards[2:]
        ctx.update(stacked=first,
                   cards=[dict(n=i + (1 if first else 3),
                               cells=[None if k is None else dict(img=ic(k), label=_label(k)) for k in card])
                          for i, card in enumerate(pick)],
                   calls=[] if first else [dict(img=ic(k), label=_label(k)) for k in tc.BINGO_PICTURES])
    elif key == "would-you-rather":
        ctx["entries"] = tc.WOULD_YOU_RATHER
    elif key == "roll-draw":
        ctx["table"] = tc.ROLL_DRAW
    elif kind == "coloring":
        ctx["img"] = _uri(ta.ink(key))
    elif kind == "poster":
        ctx["img"] = _uri(ta.art("train-" + key))
    elif key == "certificate":
        ctx["seal"] = ic("engine")
    elif key == "favorite-part":
        ctx["stars"] = tc.RATING_STARS
    elif key == "answers-1":
        a, b, cw = ws_k1(), ws_23(), cross()
        ctx.update(ws1=dict(n=page_number("wordsearch-k1"), grid=a.grid, hits=_hits(a)),
                   ws2=dict(n=page_number("wordsearch-23"), grid=b.grid, hits=_hits(b)),
                   xw=dict(n=page_number("crossword"), entries=cw.entries),
                   scr=dict(n=page_number("scramble"), words=[w for w, _ in tc.SCRAMBLE]),
                   abc=dict(n=page_number("abc-order"), words=sorted(tc.ABC_WORDS)))
    elif key == "answers-2":
        ctx.update(spy=dict(n=page_number("i-spy"), entries=[dict(label=_label(k), n=n) for k, n in tc.I_SPY]),
                   graph=dict(n=page_number("graph"), entries=[dict(label=_label(k), n=n) for k, n in tc.GRAPH]),
                   ntrain=dict(n=page_number("number-train"), missing=missing()),
                   clocks=dict(n=page_number("clocks"), times=[_time(h, m) for h, m in tc.CLOCKS_READ[:4]]),
                   add=dict(n=page_number("addition"), entries=[dict(a=a, b=b, ans=s) for a, _o, b, s in additions()]),
                   addsub=dict(n=page_number("add-subtract"),
                               entries=[dict(a=a, op=o, b=b, ans=s) for a, o, b, s in add_subs()]),
                   pat=dict(n=page_number("patterns"), rows=[[_label(k) for k in r["next"]] for r in pattern_rows()]))
    elif key == "answers-3":
        ctx.update(read=dict(n=page_number("reading-23"),
                             answers=[o[a] if o else a for _q, o, a in tc.READING_QUESTIONS]),
                   seq=dict(n=page_number("sequence"), order=[t for _k, t in tc.SEQUENCE]),
                   mz=dict(n=page_number("maze"), maze=_maze_view(the_maze(), 0.34)))
    return ctx


def _clock_xy() -> dict[int, tuple[float, float]]:
    return {n: (round(32 * math.sin(math.radians(n * 30)), 2), round(-32 * math.cos(math.radians(n * 30)) + 4, 2))
            for n in range(1, 13)}


DICE = {1: ((15, 15),), 2: ((9, 9), (21, 21)), 3: ((8, 8), (15, 15), (22, 22)),
        4: ((9, 9), (21, 9), (9, 21), (21, 21)), 5: ((8, 8), (22, 8), (15, 15), (8, 22), (22, 22)),
        6: ((9, 7), (21, 7), (9, 15), (21, 15), (9, 23), (21, 23))}


def context(paper: tc.Paper, keys: list[str], bw: bool, sample: bool = False) -> dict:
    with Image.open(ta.ticket()) as t:
        ratio = f"{t.width} / {t.height}"
    return dict(title=f"{tc.PRODUCT_NAME}, {paper.label}", fonts=FONTS_DIR.resolve().as_uri(), font_files=tc.FONTS,
                paper=paper, bw=bw, sample=sample, total=tc.PAGE_COUNT, ticket_ratio=ratio, clock_xy=_clock_xy(),
                dice=DICE,
                c=dict(navy=tc.NAVY, deep=tc.NAVY_DEEP, red=tc.RED, gold=tc.GOLD, pine=tc.PINE, ink=tc.INK,
                       muted=tc.MUTED, cream=tc.CREAM, line=tc.LINE),
                pages=[page_context(k, bw, paper) for k in keys])


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def shrink_images(pdf: Path, *, over: int = 600_000, quality: int = 90) -> None:
    """Store every big image (the full-page watercolor art) as a high-quality JPEG in place of Chromium's lossless
    copy, so each Etsy file stays under 20 MB. A transparency mask (SMask) is kept as it is; small images and the
    1-bit line art are left untouched."""
    with fitz.open(pdf) as doc:
        done: set[int] = set()
        for page in doc:
            for im in page.get_images(full=True):
                xref = im[0]
                if xref in done or len(doc.xref_stream_raw(xref)) < over:
                    continue
                done.add(xref)
                pix = fitz.Pixmap(doc, xref)
                if pix.alpha or pix.colorspace is None or pix.colorspace.n != 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix, 0)
                buf = io.BytesIO()
                Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(buf, "JPEG", quality=quality,
                                                                                  subsampling=0)
                doc.update_stream(xref, buf.getvalue(), compress=False)
                doc.xref_set_key(xref, "Filter", "/DCTDecode")
                doc.xref_set_key(xref, "DecodeParms", "null")
                doc.xref_set_key(xref, "ColorSpace", "/DeviceRGB")
                doc.xref_set_key(xref, "BitsPerComponent", "8")
        if done:
            tmp = pdf.with_suffix(".tmp.pdf")
            doc.save(tmp, garbage=3, deflate=True)
    if done:
        tmp.replace(pdf)


def render_pages(config: AppConfig, keys: list[str], out_dir: Path, *, bw: bool = False,
                 paper: tc.Paper = tc.PAPERS[0], dpi: int = 220, sample: bool = False) -> dict[str, Path]:
    """Print the listed pages to one PDF and save each page as a PNG (key -> path)."""
    from bot.generators.products.thanks_suite import print_pdf
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f"{'_bw' if bw else ''}{'_sample' if sample else ''}"
    pdf = out_dir / f"pages_{paper.key}{tag}.pdf"
    html = _env().get_template(TEMPLATE).render(**context(paper, keys, bw, sample))
    with PdfRenderer(config.brand) as renderer:
        errors = print_pdf(renderer.browser, html, pdf, [(paper.w, paper.h)] * len(keys))
    if errors:
        raise PdfError("Page layout errors: " + "; ".join(errors))
    out = {}
    with fitz.open(pdf) as doc:
        for key, page in zip(keys, doc):
            path = out_dir / f"{key}{tag}.png"
            page.get_pixmap(dpi=dpi).save(path)
            out[key] = path
    return out


# --- the product -------------------------------------------------------------------------------------------------
def print_name(paper: tc.Paper, bw: bool, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{tc.STEM}-{'Sample-' if sample else ''}{'Black-White' if bw else 'Color'}-{label}.pdf"


VERSIONS = ((False, "color"), (True, "bw"))
BUYER_FILES = tuple(print_name(p, bw) for p in tc.PAPERS for bw, _ in VERSIONS)   # printable-only: no Thank You PDF


def check_links(pdf_path: Path) -> list[str]:
    """The guide links to every page of the book."""
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[page_number("guide") - 1].get_links()}
    lost = sorted(n + 1 for n in set(range(tc.PAGE_COUNT)) - targets)
    return [f"{pdf_path.name}: the guide has no link to pages {lost[:10]}"] if lost else []


class TrainBookBuilder:
    archetype = "train-activity-book"
    format = "pdf"
    name = tc.PRODUCT_NAME
    convert_sample = False
    type_label = "Christmas train activity book for kids K-3: printable PDF (US Letter + A4), color + black & white"

    @property
    def pages(self) -> int:
        return tc.PAGE_COUNT

    def expected_pages(self, path: Path) -> int | None:
        return tc.PAGE_COUNT if path.suffix.lower() == ".pdf" and path.name.startswith(tc.STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in tc.PAPERS:
            for bw, tag in VERSIONS:
                out[f"print_{tag}_{paper.key}"] = layout.blank_dir / print_name(paper, bw)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, False, sample=True)
        return out

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_color_letter", "sample_letter"))
        return SourceFiles(folder, f["print_color_letter"], f["sample_letter"], layout.hero, layout.hero_full,
                           extras=extras)

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice | None = None) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        env = _env()
        keys = [p.key for p in tc.PAGES]
        jobs = [(paper, bw, False, f"print_{tag}_{paper.key}") for paper in tc.PAPERS for bw, tag in VERSIONS]
        jobs += [(paper, False, True, f"sample_{paper.key}") for paper in tc.PAPERS]
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper, bw, sample, key in jobs:
                html = env.get_template(TEMPLATE).render(**context(paper, keys, bw, sample))
                errors += [f"{f[key].name}: {e}" for e in
                           print_pdf(renderer.browser, html, f[key], [(paper.w, paper.h)] * tc.PAGE_COUNT)]
                shrink_images(f[key])
                errors += check_links(f[key])
                log.info("Built %s (%d pages, %.1f MB)", f[key].name, tc.PAGE_COUNT, f[key].stat().st_size / 1e6)
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:30]))
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("cover"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for paper in tc.PAPERS:
            for bw, tag in VERSIONS:
                shutil.copy2(f[f"print_{tag}_{paper.key}"], buyer / print_name(paper, bw))
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")


register(Archetype("train-activity-book", "pdf", "Christmas train activity book for kids K-3 (printable PDF)",
                   lambda t: "train" in t and bool(t & {"activity", "activities", "book", "kids", "worksheets"}),
                   lambda keyword: TrainBookBuilder(),
                   core_words=frozenset({"train", "activity", "activities"}),
                   vocabulary=frozenset({"christmas", "train", "activity", "activities", "book", "kids", "printable",
                                         "worksheets", "classroom", "holiday", "xmas", "coloring", "pages",
                                         "kindergarten", "first", "grade", "homeschool", "winter", "games", "letter",
                                         "santa", "word", "search", "north", "pole", "ticket", "golden"}),
                   tag_ideas=("christmas train", "train activities", "kids activity book", "christmas worksheets",
                              "letter to santa", "golden ticket", "christmas coloring", "classroom activity",
                              "homeschool christmas", "christmas printable", "kindergarten xmas", "north pole train",
                              "holiday kids games")))


def main(argv: list[str] | None = None) -> int:
    import argparse
    from bot.config import load_config
    parser = argparse.ArgumentParser(description="Christmas Train Activity Book: build the 4 PDFs + samples")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    TrainBookBuilder().build(load_config(), args.folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
