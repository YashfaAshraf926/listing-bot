"""Christmas Paper Roll Craft: 12 Christmas characters for toilet paper rolls, colored + black-and-white.

* Printable PDF in US Letter and A4 (28 pages): cover, clickable contents, an illustrated how-to page, 12 colored
  craft pages, 12 black-and-white coloring pages and a design-your-own page. Each craft page holds the true-size
  head topper (dashed cut line), the true-size body wrap with its glue strip, and a render of the finished roll.
* Blank = the buyer's file. Sample = the same pages with the design-your-own page decorated as an example.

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

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import rollcraft_art as ra
from bot.generators.products import rollcraft_content as rc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = rc.STEM
ETSY_MAX_MB = 20
TEMPLATE = "printables/rollcraft/rollcraft.html"
INFO_PAGES = 3             # cover, contents, how-to


def print_name(paper: rc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = tuple(print_name(p) for p in rc.PAPERS)      # printable-only: no Thank You PDF (owner rule)


@dataclass(frozen=True)
class Page:
    kind: str                         # cover | contents | howto | craft | diy
    key: str
    character: rc.Character | None = None
    bw: bool = False

    @property
    def marker(self) -> str:
        return f"ZVRC {self.key}"


def marker(key: str) -> str:
    return Page("", key).marker


def page_list() -> list[Page]:
    out = [Page("cover", "cover"), Page("contents", "contents"), Page("howto", "howto")]
    out += [Page("craft", c.key, c, False) for c in rc.CHARACTERS]
    out += [Page("craft", f"{c.key}-bw", c, True) for c in rc.CHARACTERS]
    out.append(Page("diy", "diy"))
    return out


def page_count() -> int:
    return len(page_list())


def page_number(key: str) -> int:
    return [p.key for p in page_list()].index(key) + 1


def _uri(path: Path) -> str:
    return path.resolve().as_uri()


def craft_context(c: rc.Character, bw: bool, n: int) -> dict:
    return dict(head=_uri(ra.head_print(c, bw)), wrap=_uri(ra.wrap_print(c, bw)), roll=_uri(ra.roll_jpg(c.key, bw)),
                number=f"{n:02d}", name=c.name, tip=c.tip)


def stats() -> tuple:
    return ((str(len(rc.CHARACTERS)), "Christmas characters"), ("2", "versions: colored + black & white"),
            ("1", "design-your-own page"), ("2", "sizes: US Letter + A4"))


def howto() -> dict:
    return dict(
        steps=(("1", "Print", "Print at 100% (Actual size) on cardstock or thick paper."),
               ("2", "Cut", "Cut out the head on the dashed line and the body wrap on its outline."),
               ("3", "Wrap", "Wrap the body around an empty toilet paper roll; glue the strip underneath."),
               ("4", "Add the head", "Glue the head on the dotted guide, its chin just over the body design.")),
        supplies=(("Paper", "Cardstock 65 to 110 lb (176 to 300 gsm), or plain printer paper"),
                  ("Rolls", "Empty toilet paper rolls (about 4 to 4.5 in tall)"),
                  ("Tools", "Scissors, glue stick or tape; crayons or markers for the coloring pages"),
                  ("Scale", "100% or Actual size, never Fit to page"),
                  ("Shorter roll?", "Trim the bottom of the wrap to the height of your roll")),
        tips=(("Classroom ready", "Print the black & white pages for a whole class: one page = one craft."),
              ("Color first", "Color the black & white pieces before cutting: it is easier on a flat sheet."),
              ("Glue stick, not liquid", "A glue stick keeps the paper flat and dries fast."),
              ("Make a scene", "Line them up on a mantel or use them as place cards at dinner.")))


def context(paper: rc.Paper, sample: bool, title: str) -> dict:
    pages = []
    for pg in page_list():
        extra = {}
        if pg.kind == "craft":
            idx = [c.key for c in rc.CHARACTERS].index(pg.character.key) + 1
            extra = craft_context(pg.character, pg.bw, idx)
        pages.append(dict(kind=pg.kind, key=pg.key, marker=pg.marker, bw=pg.bw, **extra))
    tiles = [dict(name=c.name, number=f"{i:02d}", head=_uri(ra.head_print(c, False)),
                  color=page_number(c.key), bw=page_number(f"{c.key}-bw")) for i, c in enumerate(rc.CHARACTERS, 1)]
    cover_rolls = [_uri(ra.roll_jpg(c.key, bg="FFFFFF")) for c in rc.CHARACTERS]
    motifs = _uri(ra.ART / "christmas-motifs.jpg")
    return dict(title=title, pages=pages, paper=paper, fonts=FONTS_DIR.resolve().as_uri(), font_files=rc.FONTS,
                c=dict(cran=rc.CRANBERRY, deep=rc.CRANBERRY_DEEP, pine=rc.PINE, gold=rc.GOLD, ink=rc.INK,
                       muted=rc.MUTED, cream=rc.CREAM, line=rc.LINE),
                size=dict(wrap_w=rc.ROLL_AROUND + rc.GLUE_TAB, wrap_h=rc.ROLL_H, head_w=rc.HEAD_W),
                stats=stats(), howto=howto(), tiles=tiles, cover_rolls=cover_rolls, motifs=motifs,
                sample=sample, howto_rolls=[_uri(ra.roll_jpg(k, bg="FFFFFF")) for k in ("santa", "snowman", "reindeer")],
                howto_bw=_uri(ra.roll_jpg("santa", True, bg="FFFFFF")), howto_wrap=_uri(ra.wrap_print(rc.BY_KEY["santa"], False)),
                howto_head=_uri(ra.head_print(rc.BY_KEY["santa"], False)),
                diy_page=page_count(), first_bw=page_number(f"{rc.CHARACTERS[0].key}-bw"))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to all 24 craft pages; every later page links back to the contents."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[1].get_links()}
        no_back = [n + 1 for n in range(2, len(pdf)) if 1 not in [link.get("page") for link in pdf[n].get_links()]]
    want = {page_number(p.key) - 1 for p in page_list() if p.kind == "craft"}
    errors = []
    if not want <= targets:
        errors.append(f"{pdf_path.name}: contents page misses links to {len(want - targets)} craft pages")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


class RollCraftBuilder:
    archetype = "paper-roll-craft"
    format = "pdf"
    name = rc.PRODUCT_NAME
    convert_sample = False
    type_label = "Christmas paper roll craft: printable PDF (US Letter + A4), colored + black & white"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() == ".pdf" and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in rc.PAPERS:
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
        ra.build_pieces()
        f = self.files(folder)
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in rc.PAPERS:
                for sample, key, label in ((False, f"print_{paper.key}", ""), (True, f"sample_{paper.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(paper, sample, f"{rc.PRODUCT_NAME}{label}, {paper.label}"))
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
        for paper in rc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.rollcraft_listing import listing_content
        return listing_content()


register(Archetype("paper-roll-craft", "pdf", "Christmas paper roll craft (printable PDF, colored + black & white)",
                   lambda t: "roll" in t and bool(t & {"paper", "toilet", "tube", "craft"}),
                   lambda keyword: RollCraftBuilder(),
                   core_words=frozenset({"roll", "craft"}),
                   vocabulary=frozenset({"christmas", "toilet", "paper", "roll", "craft", "crafts", "printable",
                                         "kids", "activity", "coloring", "xmas", "holiday", "tube", "diy", "classroom",
                                         "santa", "elf", "snowman", "reindeer", "template", "winter", "cut", "paste"}),
                   tag_ideas=("christmas craft", "kids christmas craft", "paper roll craft", "toilet roll craft",
                              "christmas activity", "classroom craft", "christmas printable", "coloring craft",
                              "holiday kids activity", "santa craft", "snowman craft", "reindeer craft",
                              "xmas activity")))
