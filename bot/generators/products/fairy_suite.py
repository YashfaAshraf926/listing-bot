"""Fairy House Craft Bundle: 12 fairy houses + 12 fairies + 12 garden props + a play mat, colored + black-and-white.

* Printable PDF in US Letter and A4 (40 pages): cover, clickable contents, an illustrated how-to page; the colored
  set (12 house pages, 2 garden-prop pages, the play mat in 4 pieces), the same black-and-white set, and a
  design-your-own house page. Each house page holds the true-size wall wrap (glue strip), the cone-roof sector
  (glue tab), the house's fairy with her fold-back stand and a render of the finished house.
* Blank = the buyer's file. Sample = the same pages with the design-your-own page filled in as an example.

Etsy download (2 files, each under 20 MB): the Letter and A4 PDFs. A printable-only product gets no Thank You PDF
(owner rule, bot.publish.is_direct_download).
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment
from PIL import Image

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import fairy_art as fa
from bot.generators.products import fairy_content as fc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = fc.STEM
ETSY_MAX_MB = 20
TEMPLATE = "printables/fairyhouse/fairyhouse.html"
MAT_LETTERS = "ABCD"


def print_name(paper: fc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = tuple(print_name(p) for p in fc.PAPERS)      # printable-only: no Thank You PDF (owner rule)


@dataclass(frozen=True)
class Page:
    kind: str                         # cover | contents | howto | house | props | mat | diy
    key: str
    house: fc.House | None = None
    bw: bool = False
    index: int = 0                    # props page (0, 1) or mat piece (0-3)

    @property
    def marker(self) -> str:
        return f"ZVFH {self.key}"


def marker(key: str) -> str:
    return Page("", key).marker


def _set(bw: bool) -> list[Page]:
    s = "-bw" if bw else ""
    out = [Page("house", f"{h.key}{s}", h, bw) for h in fc.HOUSES]
    out += [Page("props", f"props-{i + 1}{s}", None, bw, i) for i in range(len(fc.PROPS) // fc.PROPS_PER_PAGE)]
    out += [Page("mat", f"mat-{MAT_LETTERS[i].lower()}{s}", None, bw, i) for i in range(len(MAT_LETTERS))]
    return out


def page_list() -> list[Page]:
    return [Page("cover", "cover"), Page("contents", "contents"), Page("howto", "howto"),
            *_set(False), *_set(True), Page("diy", "diy")]


def page_count() -> int:
    return len(page_list())


def page_number(key: str) -> int:
    return [p.key for p in page_list()].index(key) + 1


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def _img(path: Path) -> dict:
    """An image and its true printed size in inches (from its pixels and its saved dpi)."""
    with Image.open(path) as im:
        dpi = im.info.get("dpi", (fc.DPI, fc.DPI))[0] or fc.DPI
        return dict(src=_uri(path), w=round(im.width / dpi, 3), h=round(im.height / dpi, 3))


def house_context(h: fc.House, bw: bool) -> dict:
    n = fc.HOUSES.index(h) + 1
    return dict(wall=_img(fa.wall_print(h, bw)), roof=_img(fa.roof_print(h, bw)), fairy=_img(fa.fairy_print(h, bw)),
                scene=_uri(fa.flat_jpg(fa.scene_png(h.key, bw), fc.CREAM, 420, f"{h.key}-scene{'-bw' if bw else ''}")),
                number=f"{n:02d}", name=h.name, cottage=h.cottage, tip=h.tip)


def props_context(index: int, bw: bool) -> dict:
    chunk = fc.PROPS[index * fc.PROPS_PER_PAGE:(index + 1) * fc.PROPS_PER_PAGE]
    return dict(props=[dict(name=p.name, **_img(fa.prop_print(p, bw))) for p in chunk],
                first=index * fc.PROPS_PER_PAGE + 1, last=index * fc.PROPS_PER_PAGE + len(chunk))


def mat_joins(index: int) -> list[str]:
    """What mat piece `index` is taped to (its right and bottom neighbors; the last piece has none)."""
    cols, rows = fc.MAT_GRID
    c, r = index % cols, index // cols
    joins = []
    if c < cols - 1:
        joins.append(f"its right edge to piece {MAT_LETTERS[index + 1]}")
    if r < rows - 1:
        joins.append(f"its bottom edge to piece {MAT_LETTERS[index + cols]}")
    return joins


def mat_context(index: int, bw: bool) -> dict:
    c, r = index % fc.MAT_GRID[0], index // fc.MAT_GRID[0]
    return dict(piece=_img(fa.mat_print(c, r, bw)), letter=MAT_LETTERS[index], col=c, row=r, joins=mat_joins(index))


def stats() -> tuple:
    return ((str(len(fc.HOUSES)), "fairy houses"), (str(len(fc.HOUSES)), "stand-up fairies"),
            (str(len(fc.PROPS)), "garden props"), (str(len(MAT_LETTERS)), "piece village play mat"))


def howto() -> dict:
    w, h = fc.mat_size()
    return dict(
        steps=(("1", "Print + cut", "Print at 100% on cardstock. Cut the wall, the roof and the fairy on their lines."),
               ("2", "Roll the wall", "Roll the wall into a tube, picture outside; glue the strip under the other end."),
               ("3", "Add the roof", "Glue the tab under the other edge to make a cone; set it on top of the tube."),
               ("4", "Stand them up", "Fold the fairy's stand back, fold it up and glue its end to her back.")),
        supplies=(("Paper", "Cardstock 65 to 110 lb (176 to 300 gsm); plain paper works for the play mat"),
                  ("Tools", "Scissors, glue stick or double-sided tape; crayons or markers for the coloring pages"),
                  ("Scale", "100% or Actual size, never Fit to page"),
                  ("House", f"About {2 * fc.HOUSE_R:.0f} in wide and {fc.WALL_H + fc.ROOF_H * fc.HOUSE_R / fc.ROOF_R:.1f} in tall"),
                  ("Play mat", f"4 pieces, about {w:.0f} x {h:.1f} in together (A B on top, C D below)")),
        tips=(("Sturdier house", "Slide a toilet paper roll cut to the wall's height inside the tube."),
              ("Color first", "Color the black & white pieces before cutting: it is easier on a flat sheet."),
              ("Play mat", "Trim the white margin, butt the edges together and tape them from the back."),
              ("Classroom ready", "One house page = one child's craft: houses, roofs and fairies on one sheet.")))


def context(paper: fc.Paper, sample: bool, title: str) -> dict:
    pages = []
    for pg in page_list():
        extra = {}
        if pg.kind == "house":
            extra = house_context(pg.house, pg.bw)
        elif pg.kind == "props":
            extra = props_context(pg.index, pg.bw)
        elif pg.kind == "mat":
            extra = mat_context(pg.index, pg.bw)
        pages.append(dict(kind=pg.kind, key=pg.key, marker=pg.marker, bw=pg.bw, **extra))
    tiles = [dict(name=h.name, cottage=h.cottage, number=f"{i:02d}", img=_uri(fa.flat_jpg(fa.scene_png(h.key), "FFFFFF", 300, f"{h.key}-tile")),
                  color=page_number(h.key), bw=page_number(f"{h.key}-bw")) for i, h in enumerate(fc.HOUSES, 1)]
    extras = [dict(name="Garden Props", text=f"{len(fc.PROPS)} pieces with stands", color=page_number("props-1"), bw=page_number("props-1-bw")),
              dict(name="Village Play Mat", text=f"{len(MAT_LETTERS)} pieces to tape together", color=page_number("mat-a"), bw=page_number("mat-a-bw"))]
    cover = [_uri(fa.flat_jpg(fa.scene_png(h.key), "FFFFFF", 300, f"{h.key}-tile")) for h in fc.HOUSES]
    rose = fc.BY_KEY["rose"]
    mw, mh = fc.mat_size()
    return dict(title=title, pages=pages, paper=paper, fonts=FONTS_DIR.resolve().as_uri(), font_files=fc.FONTS,
                c=dict(forest=fc.FOREST, deep=fc.FOREST_DEEP, rose=fc.ROSE, gold=fc.GOLD, ink=fc.INK, muted=fc.MUTED,
                       cream=fc.CREAM, line=fc.LINE),
                stats=stats(), howto=howto(), tiles=tiles, extras=extras, cover=cover, sample=sample,
                howto_img=dict(wall=_uri(fa.wall_print(rose, False)), tube=_uri(fa.flat_jpg(_tube_png(), "FFFFFF", 300, "rose-tube")),
                               roof=_uri(fa.roof_print(rose, False)), house=_uri(fa.house_jpg("rose", width=300)),
                               fairy=_uri(fa.fairy_print(rose, False)), scene=_uri(fa.flat_jpg(fa.scene_png("rose"), "FFFFFF", 360, "rose-scene"))),
                diy=dict(roof=_img(fa.diy_roof_print(sample)), fairy=_img(fa.diy_fairy_print(sample)),
                         wall_w=fc.WALL_AROUND, wall_h=fc.WALL_H, tab=fc.GLUE_TAB),
                mat=dict(w=mw, h=mh, letters=MAT_LETTERS, cols=fc.MAT_GRID[0], preview=_uri(fa.mat_preview(False)),
                         bw_preview=_uri(fa.mat_preview(True))),
                diy_page=page_count(), first_bw=page_number(f"{fc.HOUSES[0].key}-bw"),
                last_color=page_number("mat-d"))


def _tube_png() -> Path:
    """The rolled Rose wall without its roof (how-to step 2)."""
    out = fa.PIECES / "rose-tube.png"
    src = fa.ART / "walls-1.jpg"
    if not (out.is_file() and out.stat().st_mtime >= src.stat().st_mtime):
        fa.house_render(fc.BY_KEY["rose"], False, 420, with_roof=False).save(out)
    return out


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to every house, props and mat page (both versions) and the DIY page; every later
    page links back to the contents."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[1].get_links()}
        no_back = [n + 1 for n in range(2, len(pdf)) if 1 not in [link.get("page") for link in pdf[n].get_links()]]
    want = {page_number(p.key) - 1 for p in page_list()
            if p.kind in ("house", "diy") or (p.kind in ("props", "mat") and p.index == 0)}
    errors = []
    if not want <= targets:
        errors.append(f"{pdf_path.name}: contents page misses links to {len(want - targets)} pages")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


class FairyHouseBuilder:
    archetype = "fairy-house-craft"
    format = "pdf"
    name = fc.PRODUCT_NAME
    convert_sample = False
    type_label = "Fairy house paper craft: printable PDF (US Letter + A4), colored + black & white"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() == ".pdf" and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in fc.PAPERS:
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
        fa.build_pieces()
        f = self.files(folder)
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in fc.PAPERS:
                for sample, key, label in ((False, f"print_{paper.key}", ""), (True, f"sample_{paper.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(paper, sample, f"{fc.PRODUCT_NAME}{label}, {paper.label}"))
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
        for paper in fc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.fairy_listing import listing_content
        return listing_content()


register(Archetype("fairy-house-craft", "pdf", "Fairy house paper craft (printable PDF, colored + black & white)",
                   lambda t: "fairy" in t and bool(t & {"house", "houses", "craft", "papercraft", "village"}),
                   lambda keyword: FairyHouseBuilder(),
                   core_words=frozenset({"fairy", "fairies"}),
                   vocabulary=frozenset({"fairy", "fairies", "house", "houses", "craft", "crafts", "printable", "paper",
                                         "papercraft", "kids", "activity", "coloring", "garden", "village", "diy",
                                         "classroom", "cut", "paste", "template", "doll", "dolls", "play", "spring",
                                         "toilet", "roll", "mat", "bundle", "girls"}),
                   tag_ideas=("fairy house craft", "fairy craft", "paper fairy house", "fairy printable",
                              "kids paper craft", "fairy garden craft", "papercraft kids", "fairy coloring page",
                              "printable craft", "paper doll fairy", "classroom craft", "girls craft activity",
                              "fairy village")))
