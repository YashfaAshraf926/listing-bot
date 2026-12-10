"""Junk Journal Illusion Pockets ("Curiosity Shop"): printable two-piece illusion pockets, ephemera inserts and
journaling cards, US Letter + A4 (owner plan, Nov 29, 2026; benchmark: a top seller with 4 pockets +
32 inserts, A4 PDF, 6 pages).

Every pocket is a FRONT (the object with its window cut out) and a BACK (the object with the window filled by the
inside paper). Cut the two pieces on the dashed outer line, cut the window, glue the front onto the back on the
shaded band (sides and bottom only) and slide inserts in from the top: they show through the window as if they
sit inside the object. Pieces print at real size; cut and glue lines are vector lines traced from the art.

Printable only (no Google file): the Etsy download is the 2 print PDFs, no Thank You PDF (owner rule).
"""
from __future__ import annotations

import logging
import math
import shutil
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import pockets_art as pa
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

PRODUCT_NAME = "Junk Journal Illusion Pockets"
KIT_NAME = "Curiosity Shop Illusion Pockets"
STEM = "Illusion-Pockets"
TEMPLATE = "printables/pockets/kit.html"
ETSY_MAX_MB = 20
FONTS = {"serif": {"regular": "LinLibertine_R_G.ttf", "bold": "LinLibertine_RB_G.ttf", "italic": "LinLibertine_RI_G.ttf"},
         "mono": {"regular": "IBMPlexMono-Regular.ttf", "medium": "IBMPlexMono-Medium.ttf"}}
INK, MUTED, LINE, CREAM, DEEP = "33302C", "6E665E", "CFC6BA", "F4ECDF", "2E5E5A"
NAMES = {"apothecary": "Apothecary Shelf", "bookcase": "Library Bookcase", "cabinet": "Curio Cabinet",
         "birdcage": "Bell Jar", "greenhouse": "Glass Greenhouse", "trunk": "Steamer Trunk",
         "shopfront": "Curiosity Shop Window", "hatbox": "Vintage Hatbox"}
# one soft color per section (Rule 7)
SECTIONS = {"cover": ("F4ECDF", "2E5E5A"), "howto": ("DCEAE6", "2E5E5A"), "pockets": ("F3E1DE", "7E4A4A"),
            "ephemera": ("E4EBDA", "4F6243"), "cards": ("F6EBD2", "7A5F2C")}
CARD_W, CARD_H = 2.25, 3.0
TAG_W, TAG_H = 1.7, 3.5
FOLD_W, FOLD_H = 3.6, 2.4
JOURNAL_CARDS, TAGS, FOLD_CARDS = 9, 4, 4
ITEMS_PER_SHEET = 12
SAMPLE_NOTES = ("Found at the Saturday flea market", "Pressed in Grandma's garden, June", "Tea at four, rain outside",
                "The little shop on Elm Street", "Keep: ticket from our first trip", "A feather from the lake path",
                "Notes for the next spread", "Things I want to remember", "Collected treasures")


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float


LETTER = Paper("letter", "US Letter", 8.5, 11.0)
A4 = Paper("a4", "A4", 8.27, 11.69)
PAPERS = (LETTER, A4)
M, HEAD, FOOT = 0.45, 0.9, 0.42


def print_name(paper: Paper, sample: bool = False) -> str:
    return f"{STEM}-{'Sample-' if sample else ''}{paper.label.replace(' ', '-')}.pdf"


BUYER_FILES = tuple(print_name(p) for p in PAPERS)


def counts(art: dict) -> dict[str, int]:
    pockets, items = len(art["pockets"]), len(art["items"])
    return {"pockets": pockets, "inserts": items, "cards": JOURNAL_CARDS + TAGS + FOLD_CARDS,
            "journaling cards": JOURNAL_CARDS, "tags": TAGS, "fold cards": FOLD_CARDS,
            "pocket pages": len(pocket_groups(art)), "sheets": math.ceil(items / ITEMS_PER_SHEET)}


DEMO_BOX = (0.086, 0.0, 0.914, 1.0)       # the demo pages' content band: a journal page's shape (listing photo)


def pages(art: dict, sample: bool = False) -> list[dict]:
    """The page list (kind + data), the same for both paper sizes. The Sample adds 2 demo pages at the end: a
    journal spread decorated with the kit's own assembled pockets, inserts and a card (listing photos only)."""
    c = counts(art)
    out = [dict(kind="cover", key="cover"), dict(kind="howto", key="howto")]
    pk = art["pockets"]
    first = 1
    for i, group in enumerate(pocket_groups(art)):
        out.append(dict(kind="pockets", key=f"pockets-{i + 1}", pockets=[pc for pc, _s in group], first=first))
        first += len(group)
    it = art["items"]
    out += [dict(kind="ephemera", key=f"ephemera-{i + 1}", inserts=it[ITEMS_PER_SHEET * i:ITEMS_PER_SHEET * (i + 1)],
                 first=ITEMS_PER_SHEET * i + 1) for i in range(c["sheets"])]
    out += [dict(kind="cards", key="cards"), dict(kind="tags", key="tags")]
    if sample:
        out += [dict(kind="demo", key="demo-left", side="left"), dict(kind="demo", key="demo-right", side="right")]
    for n, p in enumerate(out, start=1):
        p["n"], p["marker"] = n, f"ZVIP-{p['key']}"
    return out


def page_count(art: dict | None = None) -> int:
    return len(pages(art or pa.prepare()))


def marker(key: str) -> str:
    return f"ZVIP-{key}"


LABEL, GAP_X = 0.34, 0.35


def _body(paper: Paper) -> tuple[float, float, float]:
    """(top, height, width) of the page body, inches."""
    return HEAD + 0.2, paper.h - HEAD - 0.2 - FOOT - 0.12, paper.w - 2 * M


def widest_insert(art: dict) -> float:
    """The narrow side of the widest ephemera piece (an insert goes in either way round), or a card's 80 %."""
    return max(max(min(it.w, it.h) for it in art["items"]), CARD_W * 0.8)


def need_scale(pc: pa.Piece, widest: float) -> float:
    """The smallest print scale at which every insert slides in between the glue bands (0.1 in to spare)."""
    return (widest + 0.1) / pc.slot_w


def pocket_groups(art: dict) -> list[list[tuple[pa.Piece, float]]]:
    """The pockets packed into pages (the same for US Letter and A4: packed in the smaller body of the two). A
    pocket prints at least at need_scale (narrow pockets print bigger); 2 share a page when both fit."""
    widest = widest_insert(art)
    body_h = min(_body(p)[1] for p in PAPERS)
    avail_w = min(_body(p)[2] for p in PAPERS)

    def max_s(pc):
        return (avail_w - GAP_X) / (2 * pc.w)

    def default(pc):
        return min(1.0, (body_h / 2 - LABEL - 0.08) / pc.h, max_s(pc))

    pockets, groups, i = art["pockets"], [], 0
    while i < len(pockets):
        a = pockets[i]
        sa = max(default(a), need_scale(a, widest))
        if sa > max_s(a) + 1e-6:
            raise PdfError(f"{NAMES.get(a.name, a.name)}: too narrow for the inserts even at full page width")
        if i + 1 < len(pockets):
            b = pockets[i + 1]
            room = body_h - (LABEL + a.h * sa + 0.08)
            sb = min(default(b), (room - LABEL - 0.08) / b.h, max_s(b))
            if sb >= need_scale(b, widest):
                groups.append([(a, sa), (b, sb)])
                i += 2
                continue
        groups.append([(a, sa)])
        i += 1
    return groups


def pocket_rows(paper: Paper, group: list[tuple[pa.Piece, float]]) -> list[dict]:
    """Rows of one pocket page: front + back side by side. A pocket alone on its page prints front above back when
    both fit (the page stays full), else side by side at its own size. Rows share the spare height evenly."""
    top, body_h, avail_w = _body(paper)
    if len(group) == 1:
        pc, s = group[0]
        stacked = min(1.0, (body_h / 2 - LABEL - 0.08) / pc.h, avail_w / pc.w)
        parts = [(pc, stacked, "front"), (pc, stacked, "back")] if stacked >= s else [(pc, s, "both")]
    else:
        parts = [(pc, s, "both") for pc, s in group]
    used = sum(LABEL + pc.h * s for pc, s, _m in parts)
    gap = (body_h - used) / len(parts)
    y = top + gap / 2
    rows = []
    for pc, s, mode in parts:
        fw, fh = pc.w * s, pc.h * s
        width = 2 * fw + GAP_X if mode == "both" else fw
        x0 = (paper.w - width) / 2
        rows.append(dict(piece=pc, s=round(s, 4), name=NAMES.get(pc.name, pc.name.title()), mode=mode,
                         label_y=round(y, 3), py=round(y + LABEL, 3), fx=round(x0, 3),
                         bx=round(x0 + fw + GAP_X if mode == "both" else x0, 3), w=round(fw, 3), h=round(fh, 3),
                         slot=round(pc.slot_w * s, 3)))
        y += LABEL + fh + gap
    return rows


def item_cells(paper: Paper, items: list[pa.Item]) -> list[dict]:
    body_top, body_h = HEAD + 0.2, paper.h - HEAD - 0.2 - FOOT - 0.12
    cols, rows = 3, ITEMS_PER_SHEET // 3
    cw, ch = (paper.w - 2 * M) / cols, body_h / rows
    out = []
    for k, it in enumerate(items):
        cx, cy = M + (k % cols + 0.5) * cw, body_top + (k // cols + 0.5) * ch
        out.append(dict(item=it, x=round(cx - it.w / 2, 3), y=round(cy - it.h / 2, 3)))
    return out


def card_grid(paper: Paper) -> dict:
    body_top, body_h = HEAD + 0.2, paper.h - HEAD - 0.2 - FOOT - 0.12
    gx = (paper.w - 2 * M - 3 * CARD_W) / 2
    gy = (body_h - 3 * CARD_H) / 2
    cards = [dict(x=round(M + (k % 3) * (CARD_W + gx), 3), y=round(body_top + (k // 3) * (CARD_H + gy), 3),
                  style=("lines", "grid", "dots")[k % 3], paper="paper-1" if k % 2 == 0 else "paper-2",
                  note=SAMPLE_NOTES[k]) for k in range(JOURNAL_CARDS)]
    tag_gap = (paper.w - 2 * M - TAGS * TAG_W) / (TAGS - 1)
    tags = [dict(x=round(M + k * (TAG_W + tag_gap), 3), y=round(body_top, 3), paper="paper-2" if k % 2 == 0 else "paper-1",
                 note=SAMPLE_NOTES[(k + 3) % len(SAMPLE_NOTES)]) for k in range(TAGS)]
    fold_top = body_top + TAG_H + 0.35
    fold_gy = (paper.h - FOOT - 0.12 - fold_top - 2 * FOLD_H) / 1
    fold_gx = paper.w - 2 * M - 2 * FOLD_W
    folds = [dict(x=round(M + (k % 2) * (FOLD_W + fold_gx), 3), y=round(fold_top + (k // 2) * (FOLD_H + fold_gy), 3),
                  note=SAMPLE_NOTES[(k + 5) % len(SAMPLE_NOTES)]) for k in range(FOLD_CARDS)]
    return dict(cards=cards, tags=tags, folds=folds)


HOW = (("Print", "Print at 100% (actual size) on 65 to 110 lb card stock, US Letter or A4."),
       ("Cut out both pieces", "Cut the front and the back on the dashed outer line."),
       ("Cut the window", "On the front, cut out the window along the dashed line (a craft knife helps)."),
       ("Glue", "Glue the front onto the back on the shaded band only: sides and bottom. Keep the top open."),
       ("Slide in an insert", "Slide an ephemera piece or a card in from the top: it shows through the window."))


def demo_layout(art: dict) -> dict:
    """Where the demo spread puts the kit's pieces (inches on US Letter, inside DEMO_BOX)."""
    by = {pc.name: pc for pc in art["pockets"]}
    pk = art["pockets"]
    pick = lambda *names: next((by[n] for n in names if n in by), pk[0])          # noqa: E731
    items = {f"{it.sheet}-{it.index:02d}": it for it in art["items"]}
    item = lambda key, k: items.get(key, art["items"][k % len(art["items"])])    # noqa: E731
    # big, bold pockets filling the spread (listing thumbnail): bottom-left (badges) and top-right (seal) kept free
    return {"left": dict(pockets=[(pick("apothecary", "cabinet"), 0.85, 0.75, 5.45), (pick("trunk", "hatbox"), 3.15, 6.05, 4.5)],
                         card=(5.15, 0.55, -4), inserts=[(item("ephemera-1-01", 1), 5.5, 3.75, 8)]),
            "right": dict(pockets=[(pick("shopfront", "bookcase"), 0.7, 0.75, 5.3), (pick("hatbox", "trunk"), 3.35, 5.85, 5.0)],
                          card=None, inserts=[(item("ephemera-3-08", 20), 5.6, 3.55, 6),
                                              (item("ephemera-4-03", 40), 0.8, 7.4, -7)])}


def context(paper: Paper, mode: str, title: str, art: dict) -> dict:
    pg = pages(art, mode == "sample")
    for p in pg:
        if p["kind"] == "pockets":
            group = next(g for g in pocket_groups(art) if [pc for pc, _s in g] == p["pockets"])
            p["rows"] = pocket_rows(paper, group)
        if p["kind"] == "ephemera":
            p["cells"] = item_cells(paper, p["inserts"])
    demo = art["pockets"][0]
    body_h = paper.h - HEAD - 0.2 - FOOT - 0.12
    return dict(title=title, mode=mode, paper=paper, pages=pg, fonts=FONTS_DIR.resolve().as_uri(), font_files=FONTS,
                c=dict(ink=INK, muted=MUTED, line=LINE, cream=CREAM, deep=DEEP), sections=SECTIONS, m=M, head=HEAD,
                foot=FOOT, body_top=HEAD + 0.2, body_h=round(body_h, 3), kit=KIT_NAME, how=HOW, howto_piece=demo,
                pockets=art["pockets"], uri=lambda p: Path(p).resolve().as_uri(),
                papers={k: v.resolve().as_uri() for k, v in art["papers"].items()}, n=counts(art),
                cards=card_grid(paper), card=dict(w=CARD_W, h=CARD_H), tag=dict(w=TAG_W, h=TAG_H),
                fold=dict(w=FOLD_W, h=FOLD_H), names=NAMES, sample=mode == "sample", demo=demo_layout(art))


def fit_problems(art: dict) -> list[str]:
    """Every insert fits every pocket it is sold with: the widest ephemera piece (either way round) and a journaling
    card slide in between the glue bands of every pocket, at the size each pocket prints on both papers."""
    problems = []
    widest = widest_insert(art)
    for paper in PAPERS:
        for group in pocket_groups(art):
            for row in pocket_rows(paper, group):
                if row["slot"] < widest + 0.1 - 1e-6:
                    problems.append(f"{row['name']} ({paper.label}): slot {row['slot']:.2f} in < widest insert "
                                    f"{widest:.2f} in + 0.1 in")
    return problems


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def render_html(paper: Paper, mode: str, art: dict) -> str:
    label = " (example)" if mode == "sample" else ""
    return _env().get_template(TEMPLATE).render(**context(paper, mode, f"{KIT_NAME}{label}, {paper.label}", art))


class PocketsBuilder:
    archetype = "junk-journal-illusion-pockets"
    format = "pdf"
    name = PRODUCT_NAME
    convert_sample = False
    type_label = "Printable illusion pockets: PDF (US Letter + A4), pockets, inserts and journaling cards"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        if path.suffix.lower() != ".pdf" or not path.name.startswith(STEM):
            return None
        return page_count() + (2 if "-Sample-" in path.name else 0)

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in PAPERS:
            out[f"print_{paper.key}"] = layout.blank_dir / print_name(paper)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, sample=True)
        return out

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_letter", "sample_letter"))
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full, extras=extras)

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = pa.prepare()
        if not art["pockets"]:
            raise PdfError("No pocket art passes the art check: " + "; ".join(
                f"{p}: {', '.join(pa.pocket_problems(p))}" for p in pa.POCKETS))
        errors = fit_problems(art)
        n = page_count(art)
        with PdfRenderer(config.brand) as renderer:
            for paper in PAPERS:
                for mode, key in (("blank", f"print_{paper.key}"), ("sample", f"sample_{paper.key}")):
                    pages_n = len(pages(art, mode == "sample"))
                    errors += [f"{f[key].name}: {e}" for e in print_pdf(renderer.browser, render_html(paper, mode, art),
                                                                       f[key], [(paper.w, paper.h)] * pages_n)]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, n, f[key].stat().st_size / 1e6)
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("cover"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The Etsy files: the 2 print PDFs (printable only: no Thank You PDF)."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for paper in PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.pockets_listing import listing_content
        return listing_content()


register(Archetype("junk-journal-illusion-pockets", "pdf", "illusion pockets (printable PDF, pockets + inserts)",
                   lambda t: "illusion" in t and ("pocket" in t or "pockets" in t),
                   lambda keyword: PocketsBuilder(),
                   core_words=frozenset({"pocket", "pockets", "illusion"}),
                   vocabulary=frozenset({"junk", "journal", "illusion", "pocket", "pockets", "printable", "vintage",
                                         "ephemera", "inserts", "interactive", "scrapbook", "kit", "pdf", "cards"}),
                   tag_ideas=("illusion pockets", "junk journal pocket", "vintage ephemera", "junk journal kit",
                              "printable ephemera", "journal inserts", "scrapbook pockets", "journaling cards",
                              "interactive journal", "junk journal tags", "vintage junk journal")))
