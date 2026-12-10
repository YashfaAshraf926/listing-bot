"""Christmas Bingo pages: the page list, the template context and real page renders (PNG).

One template (printables/bingo/bingo.html) makes every page of the four PDFs (US Letter / A4, colored / black and
white); the listing renders use the same HTML, so an image always shows the real page.

Each PDF, 160 pages: start page with clickable contents, how to play, 100 cards one per page, the same 100 cards two
per page (landscape), 4 calling-card sheets (48 pictures), the caller's checklist, a blank make-your-own card (one and
two per page) and a sheet of 48 bingo markers.
"""
from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError
from bot.generators.products import bingo_art as ba
from bot.generators.products import bingo_content as bc

TEMPLATE = "printables/bingo/bingo.html"
CSS_DPI = 96
CALLS_PER_SHEET = 12
MARKER_PICTURES = ("gold-star", "snowflake", "holly", "ornament", "candy-cane", "jingle-bell")
STRIP2_PICTURES = ("stocking", "hot-cocoa", "snow-globe", "presents", "toy-train", "teddy-bear")
STRIP_PICTURES = ("santa", "reindeer", "snowman", "gingerbread-man", "elf", "penguin")

# Card geometry: % of the card (positions) and pt (type). "one": a card filling a portrait page; "two": half of a
# landscape page. The title sits between the frame's top hollies; the grid inside the plaid band.
_ONE = dict(title_top=10.2, script_pt=62, bingo_pt=50, bingo_gap=-14, grid_left=10.0, grid_top=23.4, grid_h=64.2,
            no_top=88.7, label_pt=12.5, free_pt=19, no_pt=9.5, outer_pt=3.6, rule_pt=2, bw_inset=.42)
_TWO = dict(title_top=10.4, script_pt=38, bingo_pt=34, bingo_gap=-10, grid_left=9.6, grid_top=23.6, grid_h=63.6,
            no_top=88.9, label_pt=8, free_pt=12.5, no_pt=7, outer_pt=2.6, rule_pt=1.4, bw_inset=.3)
COLORS = dict(pine=bc.PINE, pine_deep=bc.PINE_DEEP, cranberry=bc.CRANBERRY, cranberry_deep=bc.CRANBERRY_DEEP,
              gold=bc.GOLD, ink=bc.INK, rule=bc.RULE, label=bc.LABEL, title=bc.TITLE_RED, cream=bc.CREAM, soft="FBF3E4")
PATTERNS = (("Line", [r == 2 for r in range(5) for _c in range(5)]),
            ("4 Corners", [(r, c) in ((0, 0), (0, 4), (4, 0), (4, 4)) for r in range(5) for c in range(5)]),
            ("Letter X", [r == c or r + c == 4 for r in range(5) for c in range(5)]),
            ("Frame", [r in (0, 4) or c in (0, 4) for r in range(5) for c in range(5)]),
            ("Blackout", [True] * 25))


def geometry(paper: bc.Paper) -> dict[str, dict]:
    one = dict(_ONE, w=paper.w)
    two = dict(_TWO, w=round(paper.h / 2, 4))
    if paper.key == "a4":
        one.update(label_pt=12)
        two.update(label_pt=8.2)
    return {"one": one, "two": two}


@dataclass(frozen=True)
class Page:
    kind: str                         # start | howto | card1 | card2 | calls | checklist | blank1 | blank2 | markers
    numbers: tuple[int, ...] = ()     # card numbers on the page
    bw: bool = False
    index: int = 0                    # calling-card sheet

    @property
    def land(self) -> bool:
        return self.kind in ("card2", "blank2")

    @property
    def marker(self) -> str:
        tail = " ".join(f"{n:03d}" for n in self.numbers) or str(self.index)
        return f"ZVXB {self.kind} {tail}{' bw' if self.bw else ''}"


def page_list(bw: bool = False) -> list[Page]:
    pages = [Page("start", bw=bw), Page("howto", bw=bw)]
    pages += [Page("card1", (n,), bw) for n in range(1, bc.CARDS + 1)]
    pages += [Page("card2", (n, n + 1), bw) for n in range(1, bc.CARDS + 1, 2)]
    pages += [Page("calls", bw=bw, index=i) for i in range(call_sheets())]
    pages += [Page("checklist", bw=bw), Page("blank1", bw=bw), Page("blank2", bw=bw), Page("markers", bw=bw)]
    return pages


def call_sheets() -> int:
    return -(-len(bc.PICTURES) // CALLS_PER_SHEET)


def page_count() -> int:
    return len(page_list())


def page_number(kind: str, number: int = 0, index: int = 0) -> int:
    """1-based page of a kind (card1/card2: the page holding card `number`; calls: sheet `index`)."""
    for i, p in enumerate(page_list(), 1):
        if p.kind == kind and (not number or number in p.numbers) and (kind != "calls" or p.index == index):
            return i
    raise KeyError(f"No page {kind} {number or ''}")


def page_size(paper: bc.Paper, page: Page) -> tuple[float, float]:
    return (paper.h, paper.w) if page.land else (paper.w, paper.h)


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def _pic(key: str, bw: bool) -> dict:
    p = bc.BY_KEY[key]
    return dict(label=p.label, src=_uri(ba.print_piece(p, bw)))


def card_squares(number: int, bw: bool) -> list:
    return [None if k is None else _pic(k, bw) for k in bc.cards()[number - 1]]


def blank_squares() -> list:
    return [None if i == bc.FREE_INDEX else "blank" for i in range(bc.GRID * bc.GRID)]


def toc() -> list[dict]:
    n = bc.CARDS
    return [dict(title="How to play", detail="Set-up, calling, winning patterns", page=page_number("howto")),
            dict(title=f"{n} cards, one per page", detail="Big cards: every card different", page=page_number("card1", 1)),
            dict(title=f"{n} cards, two per page", detail="The same cards, half size: saves paper",
                 page=page_number("card2", 1)),
            dict(title="Calling cards", detail=f"All {len(bc.PICTURES)} pictures to cut out", page=page_number("calls")),
            dict(title="Caller's checklist", detail="Tick each call, up to 5 games", page=page_number("checklist")),
            dict(title="Make your own card", detail="Blank cards, one and two per page", page=page_number("blank1")),
            dict(title="Bingo markers", detail="48 round markers to cut out", page=page_number("markers"))]


def _page_ctx(p: Page) -> dict:
    ctx = dict(kind=p.kind, land=p.land, marker=p.marker, index=p.index, numbers=p.numbers)
    if p.kind in ("card1", "card2"):
        ctx["squares"] = [card_squares(n, p.bw) for n in p.numbers]
    elif p.kind in ("blank1", "blank2"):
        ctx["squares"] = [blank_squares(), blank_squares()]
    elif p.kind == "calls":
        keys = [pic.key for pic in bc.PICTURES[p.index * CALLS_PER_SHEET:(p.index + 1) * CALLS_PER_SHEET]]
        ctx["calls"] = [_pic(k, p.bw) for k in keys] + [None] * (CALLS_PER_SHEET - len(keys))
    return ctx


def context(paper: bc.Paper, pages: list[Page], bw: bool, title: str) -> dict:
    frame = _uri(ba.frame())
    half = (len(bc.PICTURES) + 1) // 2
    pics = [_pic(p.key, bw) for p in bc.PICTURES]
    return dict(title=title, paper=paper, bw=bw, fonts=_uri(FONTS_DIR), font_files=bc.FONTS, c=COLORS,
                cg=geometry(paper), frames={"one": frame, "two": frame}, pages=[_page_ctx(p) for p in pages],
                cards=bc.CARDS, pictures=len(bc.PICTURES), call_sheets=call_sheets(), toc=toc(),
                edition="Black & white coloring edition" if bw else "Colored edition",
                other_note=("The colored version of every page is in the colored PDF." if bw else
                            "Every page also comes in black and white, ready to color, in the B&W PDF."),
                strip=[_uri(ba.print_piece(bc.BY_KEY[k], bw)) for k in STRIP_PICTURES],
                strip2=[_uri(ba.print_piece(bc.BY_KEY[k], bw)) for k in STRIP2_PICTURES],
                checklist=[pics[:half], pics[half:]],
                markers=[_uri(ba.print_piece(bc.BY_KEY[k], bw)) for k in MARKER_PICTURES],
                patterns=[dict(name=n, cells=c) for n, c in PATTERNS])


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def html(paper: bc.Paper, pages: list[Page], bw: bool = False, title: str = bc.PRODUCT_NAME) -> str:
    return _env().get_template(TEMPLATE).render(**context(paper, pages, bw, title))


def render_png(browser, page: Page, out: Path, width_px: int, paper: bc.Paper = bc.PAPERS[0]) -> Path:
    """One real page as a PNG, width_px wide (rendered in the browser from the print template). Raises on a layout
    error (zvCheck)."""
    w, h = page_size(paper, page)
    scale = width_px / (w * CSS_DPI)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".render_") as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(html(paper, [page], page.bw), encoding="utf-8")
        tab = browser.new_page(viewport={"width": round(w * CSS_DPI), "height": round(h * CSS_DPI)},
                               device_scale_factor=scale)
        try:
            tab.goto(src.resolve().as_uri(), wait_until="load")
            tab.evaluate("document.fonts.ready")
            errors = tab.evaluate("window.zvCheck().errors")
            if errors:
                raise PdfError(f"{page.marker}: " + "; ".join(errors[:5]))
            tab.locator(".page").first.screenshot(path=str(out))
        finally:
            tab.close()
    return out
