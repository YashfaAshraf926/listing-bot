"""Christmas Wreath Craft: build-your-own Christmas wreath for kids (color, cut and paste), colored + black & white.

* Printable PDF in US Letter and A4 (45 pages): cover, clickable contents, an illustrated how-to page, then the same
  21 craft pages colored and black & white:
  - the big door wreath (13.5 in): both bases, each split across 4 pages with a tape tab and match letters A-D;
    a page with the 4 bows (4.2 in); a page with 3 name banners (7 in); 6 pages of the 72 decorations (2 in, named);
  - the small wreath (7 in): both bases on 1 page each; a page with the 4 bows and 4 banners; 2 pages of the
    72 decorations (1 in).
* Blank = the buyer's file (empty banners). Sample = the same pages with example names on the banners.

Etsy download (2 files, each under 20 MB): the Letter and A4 PDFs. A printable-only product gets no Thank You PDF
(owner rule, bot.publish.is_direct_download).
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment
from PIL import Image

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import wreath_art as wa
from bot.generators.products import wreath_content as wc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = wc.STEM
ETSY_MAX_MB = 20
TEMPLATE = "printables/wreath/wreath.html"
BIG_DECO_PAGES = -(-len(wc.DECORATIONS) // wc.BIG_PER_PAGE)
SMALL_DECO_PAGES = -(-len(wc.DECORATIONS) // wc.SMALL_PER_PAGE)
GROUPS = (("Characters", 0, 12), ("Christmas motifs", 12, 24), ("Christmas icons", 24, 48), ("Wreath extras", 48, 60),
          ("Word tags", 60, 72))


def print_name(paper: wc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = tuple(print_name(p) for p in wc.PAPERS)      # printable-only: no Thank You PDF (owner rule)


@dataclass(frozen=True)
class Page:
    kind: str                  # cover | contents | howto | quarter | bows | banners | deco | small | smallkit
    key: str
    bw: bool = False
    base: str = ""
    quarter: str = ""
    size: str = ""             # big | small
    index: int = 0             # decoration page number (1-based)
    decos: tuple[str, ...] = field(default_factory=tuple)

    @property
    def marker(self) -> str:
        return f"ZVWR {self.key}"


def marker(key: str) -> str:
    return Page("", key).marker


def _version(bw: bool) -> list[Page]:
    v = "-bw" if bw else ""
    keys = [d.key for d in wc.DECORATIONS]
    out = [Page("quarter", f"big-{b.key}-{q}{v}", bw, b.key, q, "big") for b in wc.BASES for q, _ in wc.QUARTERS]
    out += [Page("bows", f"big-bows{v}", bw, size="big"), Page("banners", f"big-banners{v}", bw, size="big")]
    out += [Page("deco", f"big-deco-{i}{v}", bw, size="big", index=i,
                 decos=tuple(keys[(i - 1) * wc.BIG_PER_PAGE:i * wc.BIG_PER_PAGE])) for i in range(1, BIG_DECO_PAGES + 1)]
    out += [Page("small", f"small-{b.key}{v}", bw, b.key, size="small") for b in wc.BASES]
    out.append(Page("smallkit", f"small-kit{v}", bw, size="small"))
    out += [Page("deco", f"small-deco-{i}{v}", bw, size="small", index=i,
                 decos=tuple(keys[(i - 1) * wc.SMALL_PER_PAGE:i * wc.SMALL_PER_PAGE]))
            for i in range(1, SMALL_DECO_PAGES + 1)]
    return out


def page_list() -> list[Page]:
    return [Page("cover", "cover"), Page("contents", "contents"), Page("howto", "howto"), *_version(False),
            *_version(True)]


def page_count() -> int:
    return len(page_list())


def page_number(key: str) -> int:
    return [p.key for p in page_list()].index(key) + 1


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def _inches(path: Path, dpi: float) -> tuple[float, float]:
    with Image.open(path) as im:
        return round(im.width / dpi, 3), round(im.height / dpi, 3)


def _group(index: int) -> str:
    return next(name for name, a, b in GROUPS if a <= index < b)


def deco_page_title(pg: Page) -> str:
    keys = [d.key for d in wc.DECORATIONS]
    groups = []
    for k in pg.decos:
        g = _group(keys.index(k))
        if g not in groups:
            groups.append(g)
    return " + ".join(groups)


def page_context(pg: Page, sample: bool) -> dict:
    ctx: dict = dict(kind=pg.kind, key=pg.key, marker=pg.marker, bw=pg.bw, size=pg.size)
    sfx = "-bw" if pg.bw else ""
    if pg.kind == "quarter":
        path = wa.quarter_print(pg.base, pg.quarter, pg.bw)
        w, h = _inches(path, wc.BIG_DPI)
        qi = [q for q, _ in wc.QUARTERS].index(pg.quarter)
        letter = wa.TAB_OF[pg.quarter]
        receives = next(j for j, (a, b, _ax, _s) in wa.JOINTS.items() if pg.quarter in (a, b) and j != letter)
        under = wa.JOINTS[letter][1]
        ctx.update(img=_uri(path), w=w, h=h, part=qi + 1, where=dict(wc.QUARTERS)[pg.quarter], quarter=pg.quarter,
                   base_name=wc.BASE_BY_KEY[pg.base].name, tab=letter, receives=receives,
                   under=dict(wc.QUARTERS)[under])
    elif pg.kind == "bows":
        ctx["items"] = [dict(img=_uri(wa.bow_print(b.key, pg.bw)), name=b.name) for b in wc.BOWS]
    elif pg.kind == "banners":
        names = wc.SAMPLE_NAMES if sample else (None,) * 3
        ctx["items"] = [_uri(wa.banner_print(pg.bw, n)) for n in names]
    elif pg.kind == "deco":
        ctx.update(items=[dict(img=_uri(wa.piece_print(k, pg.bw)), name=wc.DECO_BY_KEY[k].label) for k in pg.decos],
                   index=pg.index, of=BIG_DECO_PAGES if pg.size == "big" else SMALL_DECO_PAGES,
                   title=deco_page_title(pg),
                   first=[d.key for d in wc.DECORATIONS].index(pg.decos[0]) + 1,
                   last=[d.key for d in wc.DECORATIONS].index(pg.decos[-1]) + 1)
    elif pg.kind == "small":
        name = (wc.SAMPLE_NAMES[0] if pg.base == "gingerbread" else wc.SAMPLE_NAMES[1]) if sample else None
        ctx.update(img=_uri(wa.small_print(pg.base, pg.bw)), base_name=wc.BASE_BY_KEY[pg.base].name,
                   look=_uri(wa.finished_jpg(pg.base, pg.bw, name, width=700)))
    elif pg.kind == "smallkit":
        names = (wc.SAMPLE_NAMES[0], wc.SAMPLE_NAMES[1], wc.SAMPLE_NAMES[2], None) if sample else (None,) * 4
        ctx.update(bows=[dict(img=_uri(wa.bow_print(b.key, pg.bw)), name=b.name) for b in wc.BOWS],
                   banners=[_uri(wa.banner_print(pg.bw, n)) for n in names],
                   look=_uri(wa.finished_jpg("gingerbread", pg.bw, wc.SAMPLE_NAMES[0] if sample else None, width=700)))
    ctx["sfx"] = sfx
    return ctx


def stats() -> tuple:
    return (("2", "wreath bases: classic + gingerbread"), (str(len(wc.DECORATIONS)), "decorations to color and cut"),
            ("2", "sizes: 13.5 in door wreath + 7 in mini"), ("2", "versions: colored + black & white"))


def contents(sample: bool) -> list[dict]:
    """The contents rows: a section, a picture, and a Color and a B&W button to its first page."""
    def row(title: str, sub: str, key: str, pic: Path) -> dict:
        return dict(title=title, sub=sub, color=page_number(key), bw=page_number(f"{key}-bw"), pic=_uri(pic))
    deco0 = wc.DECORATIONS[0].key
    return [
        dict(head="Big door wreath · 13.5 in", rows=[
            row("Classic Evergreen base", "4 pages · tape the quarters together", "big-classic-tl",
                wa.small_print("classic", False)),
            row("Gingerbread Cookie base", "4 pages · tape the quarters together", "big-gingerbread-tl",
                wa.small_print("gingerbread", False)),
            row("4 bows", "red, gold, plaid, green · 1 page", "big-bows", wa.bow_print("red", False)),
            row("Name banners", "3 banners · write a name", "big-banners", wa.banner_print(False)),
            row(f"{len(wc.DECORATIONS)} decorations", f"{BIG_DECO_PAGES} pages · about 2 in each", "big-deco-1",
                wa.piece_print(deco0, False))]),
        dict(head="Small wreath · 7 in", rows=[
            row("Classic Evergreen base", "1 page", "small-classic", wa.small_print("classic", False)),
            row("Gingerbread Cookie base", "1 page", "small-gingerbread", wa.small_print("gingerbread", False)),
            row("Bows + banners", "4 bows · 4 banners · 1 page", "small-kit", wa.bow_print("plaid", False)),
            row(f"{len(wc.DECORATIONS)} decorations", f"{SMALL_DECO_PAGES} pages · about 1 in each", "small-deco-1",
                wa.piece_print("x-cardinal", False))]),
    ]


def howto() -> dict:
    return dict(
        steps=(("1", "Print + color", "Print at 100% (Actual size). Color the black & white pages first."),
               ("2", "Cut out", "Decorations on their dashed lines; the base on its dark round lines, center hole too."),
               ("3", "Tape the big wreath", "Lay the 4 quarters face down, slide each gray tab under the next piece "
                                            "(A to A, B to B...), tape."),
               ("4", "Decorate", "Glue on the bow, the decorations and the banner. Write a name, hang it up!")),
        supplies=(("Paper", "Cardstock 65 to 110 lb (176 to 300 gsm), or plain printer paper"),
                  ("Tools", "Scissors, glue stick, clear tape; crayons or markers for black & white"),
                  ("Scale", "100% or Actual size, never Fit to page"),
                  ("Big wreath", "13.5 in (34 cm) across, 4 pages per base + bows, banners, decorations"),
                  ("Small wreath", "7 in (18 cm) across, 1 page per base")),
        tips=(("Stronger door wreath", "Glue the taped base onto a cardboard or paper-plate ring."),
              ("Classroom ready", "One small wreath page + one decoration page per child."),
              ("Mix and match", "Every decoration and bow fits both bases."),
              ("Hang it", "Punch a hole above the bow and add a ribbon loop.")))


def context(paper: wc.Paper, sample: bool, title: str) -> dict:
    pages = [page_context(pg, sample) for pg in page_list()]
    return dict(
        title=title, pages=pages, paper=paper, sample=sample, fonts=FONTS_DIR.resolve().as_uri(), font_files=wc.FONTS,
        c=dict(red=wc.RED, deep=wc.RED_DEEP, forest=wc.FOREST, gold=wc.GOLD, ink=wc.INK, muted=wc.MUTED,
               cream=wc.CREAM, line=wc.LINE),
        sizes=dict(big_piece=wc.BIG_PIECE, small_piece=wc.SMALL_PIECE, big_bow=wc.BIG_BOW, small_bow=wc.SMALL_BOW,
                   big_banner=wc.BIG_BANNER, small_banner=wc.SMALL_BANNER, small_d=wc.SMALL_D),
        stats=stats(), howto=howto(), contents=contents(sample), n_deco=len(wc.DECORATIONS),
        cover_looks=[_uri(wa.finished_jpg("classic", False, "The Carter Family" if sample else None, width=900,
                                          bg="FFFFFF")),
                     _uri(wa.finished_jpg("gingerbread", False, "Emma" if sample else None, width=900, bg="FFFFFF"))],
        cover_bw=_uri(wa.finished_jpg("classic", True, None, width=700, bg="FFFFFF")),
        cover_pieces=[_uri(wa.piece_print(k, False)) for k in ("reindeer", "x-cardinal", "tag-joy")],
        howto_assembly=_uri(wa.assembly_jpg("classic", False)),
        howto_piece=_uri(wa.piece_print("snowman", True)), howto_piece2=_uri(wa.piece_print("snowman", False)),
        howto_small=_uri(wa.small_print("gingerbread", False)),
        howto_look=_uri(wa.finished_jpg("classic", False, "The Carter Family" if sample else None, width=700)),
        first_bw=page_number("big-classic-tl-bw"))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to the first page of every section (both versions); every later page links back."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[1].get_links()}
        no_back = [n + 1 for n in range(2, len(pdf)) if 1 not in [link.get("page") for link in pdf[n].get_links()]]
    starts = ["big-classic-tl", "big-gingerbread-tl", "big-bows", "big-banners", "big-deco-1", "small-classic",
              "small-gingerbread", "small-kit", "small-deco-1"]
    want = {page_number(k + v) - 1 for k in starts for v in ("", "-bw")}
    errors = []
    if not want <= targets:
        errors.append(f"{pdf_path.name}: contents page misses links to {len(want - targets)} sections")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


class WreathCraftBuilder:
    archetype = "wreath-craft"
    format = "pdf"
    name = wc.PRODUCT_NAME
    convert_sample = False
    type_label = "Christmas wreath craft for kids: printable PDF (US Letter + A4), colored + black & white"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() == ".pdf" and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in wc.PAPERS:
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
        wa.build_pieces()
        f = self.files(folder)
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in wc.PAPERS:
                for sample, key, label in ((False, f"print_{paper.key}", ""), (True, f"sample_{paper.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(paper, sample, f"{wc.PRODUCT_NAME}{label}, {paper.label}"))
                    errors += [f"{f[key].name}: {e}" for e in
                               print_pdf(renderer.browser, html, f[key], [(paper.w, paper.h)] * page_count())]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
                    errors += check_links(f[key])
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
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
        for paper in wc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")


register(Archetype("wreath-craft", "pdf", "Christmas wreath craft for kids (printable PDF, colored + black & white)",
                   lambda t: "wreath" in t and bool(t & {"craft", "kids", "coloring", "paste", "cut"}),
                   lambda keyword: WreathCraftBuilder(),
                   core_words=frozenset({"wreath", "craft"}),
                   vocabulary=frozenset({"christmas", "wreath", "craft", "crafts", "kids", "printable", "coloring",
                                         "cut", "paste", "activity", "classroom", "holiday", "xmas", "diy", "door",
                                         "decoration", "template", "preschool", "winter", "paper", "build", "own"}),
                   tag_ideas=("christmas wreath", "wreath craft", "kids christmas craft", "christmas craft",
                              "cut and paste craft", "christmas coloring", "classroom craft", "christmas printable",
                              "build a wreath", "holiday kids activity", "door wreath craft", "xmas activity",
                              "preschool christmas")))
