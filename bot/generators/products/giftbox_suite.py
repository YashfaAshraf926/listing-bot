"""Printable Gift Box Templates: 6 box styles x (12 patterns + a plain outline) = 78 templates.

* Printable PDF in US Letter and A4, Blank (the buyer's file) and Sample (gift labels and tags filled in, for
  the listing images): cover, clickable contents (a swatch per template), a how-to guide, the 78 true-size
  dielines (pages with room also hold 3 or 6 matching gift tags), and a sheet of 12 gift tags.
* SVG cut files (Cricut / Silhouette): one per box style, cut and score layers, real size, in one ZIP.

Etsy download (3 files, each under 20 MB): the two print PDFs and Gift-Box-SVG-Cut-Files.zip. A printable-only
product gets no Thank You PDF (owner rule, bot.publish.is_direct_download).
"""
from __future__ import annotations

import logging
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import giftbox_content as gc
from bot.generators.products import giftbox_dielines as gd
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = gc.STEM
SVG_ZIP = "Gift-Box-SVG-Cut-Files.zip"
ETSY_MAX_MB = 20
TEMPLATE = "printables/giftbox/giftbox.html"
TAG_GAP = 0.25             # between tags, and between the dieline and the tags
INFO_PAGES = 3             # cover, contents, guide


def print_name(paper: gc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = (*(print_name(p) for p in gc.PAPERS), SVG_ZIP)     # printable-only: no Thank You PDF (owner rule)


@dataclass(frozen=True)
class Page:
    kind: str                         # cover | contents | guide | template | tagsheet
    key: str
    style: gc.Style | None = None
    pattern: gc.Pattern | None = None

    @property
    def marker(self) -> str:
        return f"ZVGB {self.key}"


def marker(key: str) -> str:
    return Page("", key).marker


def page_list() -> list[Page]:
    out = [Page("cover", "cover"), Page("contents", "contents"), Page("guide", "guide")]
    out += [Page("template", f"{s.key}-{p.key}", s, p) for s in gc.STYLES for p in gc.PATTERNS]
    out.append(Page("tagsheet", "tags"))
    return out


def page_count() -> int:
    return len(page_list())


def page_number(style: str, pattern: str) -> int:
    i = [s.key for s in gc.STYLES].index(style) * len(gc.PATTERNS) + [p.key for p in gc.PATTERNS].index(pattern)
    return INFO_PAGES + 1 + i


def tag_rows(d: gd.Dieline, paper: gc.Paper) -> int:
    """How many rows of 3 matching tags fit under the dieline (0, 1 or 2)."""
    _aw, ah = paper.area
    dh = d.width if d.rotate else d.height
    free = ah - dh - 0.04 * 2
    row = gd.TAG_H + 0.04 + TAG_GAP
    return max(0, min(2, int(free // row)))


def placement(style: str, paper: gc.Paper) -> dict:
    """Where the dieline (and its tags) sit on a template page, in inches from the page's top-left."""
    d = gd.dieline(style)
    dw, dh = ((d.height, d.width) if d.rotate else (d.width, d.height))
    dw, dh = dw + 0.08, dh + 0.08                               # the SVG's own 0.04 in padding
    aw, ah = paper.area
    rows = tag_rows(d, paper)
    tw = 3 * (gd.TAG_W + 0.04) + 2 * TAG_GAP
    block = dh + (rows * (gd.TAG_H + 0.04 + TAG_GAP) if rows else 0)
    top = paper.head + (ah - block) / 2
    return dict(dieline=d, x=round(paper.margin + (aw - dw) / 2, 4), y=round(top, 4), rows=rows,
                tags_x=round(paper.margin + (aw - tw) / 2, 4), tags_y=round(top + dh + TAG_GAP, 4))


def names(i: int) -> tuple[str, str]:
    return gc.SAMPLE_TO[i % len(gc.SAMPLE_TO)], gc.SAMPLE_FROM[i % len(gc.SAMPLE_FROM)]


def template_pages(paper: gc.Paper, sample: bool) -> dict[str, dict]:
    out = {}
    for si, s in enumerate(gc.STYLES):
        at = placement(s.key, paper)
        for pi, p in enumerate(gc.PATTERNS):
            uid = f"{s.key}-{p.key}"
            i = si * 3 + pi
            to, fr = names(i)
            tags = [gd.tag_svg(p, f"{uid}-t{k}", sample=sample and k == 0, to=names(i + k)[0], from_=names(i + k)[1])
                    for k in range(3 * at["rows"])]
            out[uid] = dict(svg=gd.svg(at["dieline"], p, sample=sample, uid=uid, names=(to, fr)),
                            x=at["x"], y=at["y"], tags=tags, tags_x=at["tags_x"], tags_y=at["tags_y"])
    return out


def contents() -> list[dict]:
    rows = []
    for s in gc.STYLES:
        first = page_number(s.key, gc.PATTERNS[0].key)
        sws = [dict(page=page_number(s.key, p.key), name=p.name,
                    svg=f'<svg viewBox="0 0 1 1" width="0.36in" height="0.36in"><defs>{gd.pattern_def(p, f"sw-{s.key}-{p.key}")}</defs>'
                        f'<rect width="1" height="1" fill="{"#FFFFFF" if p.group == "plain" else f"url(#sw-{s.key}-{p.key})"}"/>'
                        + ('<path d="M0.2 0.2h0.6v0.6h-0.6z" fill="none" stroke="#888" stroke-width="0.03" stroke-dasharray="0.06 0.04"/>'
                           if p.group == "plain" else "") + '</svg>')
               for p in gc.PATTERNS]
        rows.append(dict(style=s, first=first, last=first + len(gc.PATTERNS) - 1, swatches=sws,
                         thumb=gd.svg(gd.dieline(s.key), gc.BY_PATTERN["plain"], uid=f"th-{s.key}", scale_in=0.95,
                                      show_glue_text=False)))
    return rows


def stats() -> tuple:
    return ((str(gc.TEMPLATE_COUNT), "print-ready templates"), (str(len(gc.STYLES)), "box styles"),
            (str(len(gc.PRINTED)), "patterns + plain outline"), ("SVG", "cut files for Cricut and Silhouette"))


def guide() -> dict:
    return dict(
        steps=(("1", "Print", "Print the page at 100% (Actual size) on cardstock. US Letter and A4 files included."),
               ("2", "Cut", "Cut on the solid outline with scissors or a craft knife; cut out the handle holes."),
               ("3", "Score & fold", "Run a bone folder or an empty pen along every dashed line, then fold."),
               ("4", "Glue & close", "Glue the GLUE tab inside the opposite edge, let it dry, fill and tuck closed.")),
        printing=(("Paper", "Cardstock 65 to 110 lb (176 to 300 gsm); 80 lb is ideal for boxes"),
                  ("Scale", "100% or Actual size, never Fit to page"),
                  ("Tools", "Scissors or craft knife, ruler, bone folder, glue stick or double-sided tape"),
                  ("Cutting machine", f"Upload the SVG cut file of a style to Cricut Design Space or Silhouette "
                                      f"Studio; it opens at its real size with cut and score lines"),
                  ("Plain outline", "Print on colored or kraft cardstock, or decorate your own")),
        tips=(("Score before you fold", "A scored line folds straight and never cracks the print."),
              ("Let the ink dry", "Wait a few minutes after printing so the colors do not smudge."),
              ("Fold toward the plain side", "Every fold goes away from the printed pattern."),
              ("Glue just the tab", "A thin line of glue keeps the box square and neat."),
              ("Use the matching tags", "Each pattern has a gift tag; punch the circle for ribbon."),
              ("Print the plain outline", "Use it on kraft or colored cardstock, or as a practice run.")))


def cover_svgs() -> list[str]:
    picks = (("tall", "tartan", 2.1), ("cube", "gingham", 2.35), ("gable", "stars", 2.1))
    return [gd.svg(gd.dieline(s), gc.BY_PATTERN[p], uid=f"cv-{s}", scale_in=w, show_glue_text=False,
                   names=("You", "")) for s, p, w in picks]


def context(paper: gc.Paper, words: gc.Words, title: str) -> dict:
    tpl = template_pages(paper, words.sample)
    pages = []
    for pg in page_list():
        extra = tpl.get(pg.key, {}) if pg.kind == "template" else {}
        pages.append(dict(kind=pg.kind, key=pg.key, marker=pg.marker, style=pg.style, pattern=pg.pattern, **extra))
    tag_svgs = [gd.tag_svg(p, f"sheet-{p.key}", sample=words.sample, to=names(i)[0], from_=names(i)[1])
                for i, p in enumerate(gc.PRINTED)]
    return dict(title=title, pages=pages, paper=paper, fonts=FONTS_DIR.resolve().as_uri(), font_files=gc.FONTS,
                c=dict(forest=gc.FOREST, deep=gc.FOREST_DEEP, gold=gc.GOLD, ink=gc.INK, muted=gc.MUTED, cream=gc.CREAM),
                counts=dict(templates=gc.TEMPLATE_COUNT, styles=len(gc.STYLES), patterns=len(gc.PRINTED)),
                stats=stats(), guide=guide(), contents=contents(), cover_svgs=cover_svgs(), tag_svgs=tag_svgs,
                cover_tags=[gd.tag_svg(gc.BY_PATTERN[k], f"cvt-{k}", sample=words.sample, to=names(i)[0], from_=names(i)[1])
                            for i, k in enumerate(("tartan", "gingham", "stars"))],
                tag_page=page_count(), tag_w=round(gd.TAG_W + 0.04, 3))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to all 78 templates; every other page links back to the contents."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[1].get_links()}
        no_back = [n + 1 for n in range(2, len(pdf)) if 1 not in [link.get("page") for link in pdf[n].get_links()]]
    want = {page_number(s.key, p.key) - 1 for s in gc.STYLES for p in gc.PATTERNS}
    errors = []
    if not want <= targets:
        errors.append(f"{pdf_path.name}: contents page misses links to {len(want - targets)} templates")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


def face_box(style: str, paper: gc.Paper) -> tuple[float, float, float, float]:
    """The first front face on a template page as page fractions (x0, y0, x1, y1)."""
    at = placement(style, paper)
    x0, y0, x1, y1 = gd.face_box(at["dieline"], (at["x"], at["y"]))
    return x0 / paper.w, y0 / paper.h, x1 / paper.w, y1 / paper.h


def write_svgs(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for s in gc.STYLES:
        path = folder / f"{s.name.replace(' ', '-')}-{s.size.split(' in')[0].replace(' ', '')}in.svg"
        path.write_text(gd.cut_file(gd.dieline(s.key)), encoding="utf-8")
        out.append(path)
    return out


README = """Gift Box SVG Cut Files

One SVG per box style, at its real size (inches). Each file has two layers:
  cut   - the outline and the handle holes (black)
  score - the fold lines (red, dashed): set them to Score in Cricut Design Space, or to a light
          "perforate/score" pass in Silhouette Studio.

Cricut: Upload > Upload Image > choose the SVG > check the size matches the file name.
Use 65 to 110 lb cardstock. Personal use only.
"""


class GiftBoxBuilder:
    archetype = "gift-box-templates"
    format = "pdf"
    name = gc.PRODUCT_NAME
    convert_sample = False
    type_label = "Gift box templates: printable PDF dielines (US Letter + A4) + SVG cut files"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() == ".pdf" and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in gc.PAPERS:
            out[f"print_{paper.key}"] = layout.blank_dir / print_name(paper)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, sample=True)
        out["svg_zip"] = layout.blank_dir / SVG_ZIP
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
        layout = ProductFolder(folder).create()
        f = self.files(folder)
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in gc.PAPERS:
                for words, key, label in ((gc.BLANK, f"print_{paper.key}", ""),
                                          (gc.SAMPLE, f"sample_{paper.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(paper, words, f"Gift Box Templates{label}, {paper.label}"))
                    errors += [f"{f[key].name}: {e}" for e in
                               print_pdf(renderer.browser, html, f[key], [(paper.w, paper.h)] * page_count())]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
                    errors += check_links(f[key])
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._svg_zip(layout.work / "svg", f["svg_zip"])
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("cube-tartan"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    @staticmethod
    def _svg_zip(work: Path, out: Path) -> None:
        svgs = write_svgs(work)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in svgs:
                z.write(p, p.name)
            z.writestr("README.txt", README)
        log.info("Built %s (%d cut files)", out.name, len(svgs))

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for key in (*(f"print_{p.key}" for p in gc.PAPERS), "svg_zip"):
            shutil.copy2(f[key], buyer / f[key].name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.giftbox_listing import listing_content
        return listing_content()


register(Archetype("gift-box-templates", "pdf", "gift box templates (printable PDF dielines + SVG cut files)",
                   lambda t: "box" in t and bool(t & {"gift", "favor", "treat", "pillow", "gable"}),
                   lambda keyword: GiftBoxBuilder(),
                   core_words=frozenset({"box"}),
                   vocabulary=frozenset({"gift", "box", "boxes", "template", "printable", "favor", "party", "pillow",
                                         "gable", "cube", "christmas", "diy", "packaging", "svg", "cricut", "tag",
                                         "tags", "treat", "wrap", "holiday", "bundle", "paper", "cut", "file"}),
                   tag_ideas=("gift box template", "printable gift box", "party favor box", "christmas gift box",
                              "pillow box template", "gable box template", "diy gift packaging", "box template svg",
                              "cricut box template", "gift tags printable", "treat box printable",
                              "favor box template", "holiday gift wrap")))
