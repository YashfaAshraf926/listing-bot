"""William Morris Junk Journal: 128 printable papers + 64 ephemera pieces (morris_content decides every count).

* Papers: 128 JPG files, 8.5 x 11 in at 300 dpi (they also print on A4 with "fill page"), made by morris_art
  from the owner's 8 patterns. Kept in 01 Source Files/Blank/Papers: the buyer's view-only Drive folder (the
  Thank You PDF links to it). The Etsy download also holds 2 ZIPs (originals; faded + textures), each < 20 MB.
* Ephemera: a printable PDF in US Letter and A4 (template printables/morris/kit.html): cover with clickable
  contents, how-to guide, paper index, then the cut sheets (journaling cards, pocket cards, tags, bookmarks,
  belly bands, bookplate labels, folding pockets), all with crop marks.
* Sample: the same PDFs with sample handwriting. A papers preview (one paper per page, in _work) is what the
  listing images print onto the owner's photos; it is not part of the download.

Owner exception to the printable rule: folder_download, so the Drive step makes a Thank You PDF.
"""
from __future__ import annotations

import logging
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import morris_art as ma
from bot.generators.products import morris_content as mc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = mc.STEM
TEMPLATE = "printables/morris/kit.html"
ETSY_MAX_MB = 19.5                                   # Etsy allows 20 MB per file: keep a margin
COVER_PAPER = "p3"
PREVIEW_STEM = f"{STEM}-Papers-Preview"
HEAD_TOP, FOOT_GAP, INNER_TOP, INNER_BOTTOM = 0.42, 0.56, 0.86, 0.86

# The Etsy download: 2 paper ZIPs (each < 20 MB) + the Thank You PDF, whose link opens the view-only Drive folder
# with ALL papers (folder_download: the Thank You PDF is made at the Drive step).
ZIPS = tuple((stem, " + ".join(dict(mc.KIND_LABELS)[k] for k in kinds), (lambda p, kinds=kinds: p.kind in kinds))
             for stem, kinds in mc.DOWNLOAD_KINDS.items())
THANK_YOU = "Thank-You-For-Purchase.pdf"
INDEX_PER_PAGE = -(-len(mc.PAPERS) // 3)                  # 3 even index pages


def ephemera_name(sheet: mc.Sheet, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[sheet.key]
    return f"{STEM}-Ephemera-{'Sample-' if sample else ''}{label}.pdf"


def zip_name(stem: str) -> str:
    return f"William-Morris-{stem}.zip"


BUYER_FILES = (*(ephemera_name(s) for s in mc.SHEETS), *(zip_name(z[0]) for z in ZIPS))   # + THANK_YOU (Drive step)


@dataclass(frozen=True)
class Page:
    kind: str                     # cover | guide | index | sheet | fold | gallery
    key: str
    title: str = ""
    tip: str = ""
    items: tuple = field(default=())
    top: float = 0.0

    @property
    def marker(self) -> str:
        return f"ZVWM:{self.key}:"            # closed, so "p3" never matches "p3-madder"


def marker(key: str) -> str:
    return Page("", key).marker


def pages(sheet: mc.Sheet = mc.LETTER, sample: bool = False) -> list[Page]:
    out = [Page("cover", "cover"), Page("guide", "guide")]
    for i in range(0, len(mc.PAPERS), INDEX_PER_PAGE):
        out.append(Page("index", f"index-{i // INDEX_PER_PAGE + 1}", items=mc.PAPERS[i:i + INDEX_PER_PAGE]))
    for sp in mc.SHEET_PAGES:
        items = tuple(mc.page_items(sp, sample))
        kind = "fold" if sp.blocks[0].piece == "fold" else "sheet"
        top = round((sheet.h - sp.height) / 2 + 0.04, 3)
        out.append(Page(kind, sp.key, sp.title, sp.tip, items, top))
    return out


def page_count() -> int:
    return len(pages())


def gallery_pages() -> list[Page]:
    return [Page("gallery", p.key, p.title) for p in mc.PAPERS]


def first_page(prefix: str) -> int:
    return next(i for i, p in enumerate(pages(), start=1) if p.key.startswith(prefix))


def toc() -> list[dict]:
    rows = [("How to Use Your Kit", "steps, printing, contents", "guide"),
            ("Paper Index", f"all {len(mc.PAPERS)} papers by number", "index-1")]
    for piece in mc.PIECES:
        if piece.key == "band":
            continue
        prefix = {"journal": "journal", "pocket": "pocket", "tag": "tag", "bookmark": "bookmark",
                  "label": "label", "fold": "fold"}[piece.key]
        note = f"{mc.COUNTS[piece.key]} pieces, {piece.inches}"
        if piece.key in ("pocket", "bookmark"):
            note += " + belly bands"
        rows.append((piece.label, note, prefix))
    return [dict(title=t, note=n, page=first_page(k)) for t, n, k in rows]


def stats() -> tuple:
    return ((str(len(mc.PAPERS)), "Papers", "JPG, 8.5 x 11 in, 300 dpi"),
            (str(mc.EPHEMERA_COUNT), "Ephemera", "cards, tags, labels, pockets"),
            (str(len(mc.SHEETS)), "Print sizes", "US Letter + A4"))


def guide() -> dict:
    return dict(
        steps=(("1", "Print the papers", f"The link in your Thank You PDF opens the folder with all {len(mc.PAPERS)} "
                                         "papers. Print any JPG on US Letter, or on A4 with \"fill page\"."),
               ("2", "Print the ephemera", "Print the sheets of this PDF at 100% (Actual size) on cardstock or "
                                           "heavy paper. Every sheet shows the piece's size."),
               ("3", "Cut and fold", "Cut on the gray crop marks. On the folding pockets, score the dashed lines "
                                     "before you fold them."),
               ("4", "Bind and decorate", "Stitch or staple the pages into signatures, tuck cards into pockets "
                                          "and tie the tags with twine or ribbon.")),
        printing=(("Papers", "Matte paper, 24 to 32 lb (90 to 120 gsm)"),
                  ("Ephemera", "Cardstock, 65 to 110 lb (176 to 300 gsm)"),
                  ("Scale", "100% or Actual size for this PDF"),
                  ("Quality", "Best or High quality, color"),
                  ("Use", "Personal use + handmade items you sell")))


def context(sheet: mc.Sheet, sample: bool, title: str, art: dict[str, dict[str, Path]], gallery: bool = False) -> dict:
    left = round((sheet.w - mc.GRID_W) / 2, 4)
    return dict(
        title=title, sheet=sheet, pages=gallery_pages() if gallery else pages(sheet, sample),
        fonts=FONTS_DIR.resolve().as_uri(), font_files=mc.FONTS,
        c=dict(forest=mc.FOREST, forest_deep=mc.FOREST_DEEP, gold=mc.GOLD, ink=mc.INK, muted=mc.MUTED,
               parchment=mc.PARCHMENT, page=mc.PAGE, hand=mc.HAND),
        left=left, grid_w=mc.GRID_W, head_top=HEAD_TOP, foot_top=round(sheet.h - FOOT_GAP, 3), gap=mc.BLOCK_GAP,
        inner_top=INNER_TOP, inner_bottom=INNER_BOTTOM, fold_top=round((sheet.h - 8.0) / 2 + 0.04, 3),
        papers=mc.PAPERS, papers_by_key=mc.PAPER_BY_KEY, patterns=mc.BY_KEY, pieces=mc.PIECE_BY_KEY,
        small={k: v["small"].resolve().as_uri() for k, v in art.items()},
        full={k: v["preview"].resolve().as_uri() for k, v in art.items()},     # gallery = listing renders only
        thumb={k: v.resolve().as_uri() for k, v in ma.thumbs(art).items()},
        cover_paper=COVER_PAPER, stats=stats(), toc=toc(), guide=guide())


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The cover's contents links all work; every other page links back to the cover."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = [link.get("page") for link in pdf[0].get_links()]
        no_back = [n + 1 for n in range(1, len(pdf)) if 0 not in [link.get("page") for link in pdf[n].get_links()]]
    errors = []
    if len(targets) != len(toc()) or any(t is None or t < 0 for t in targets):
        errors.append(f"{pdf_path.name}: contents page has {len(targets)} working links, expected {len(toc())}")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back}")
    return errors


def piece_box(sheet: mc.Sheet, page_key: str, block_no: int, slot: int) -> tuple[float, float, float, float]:
    """Where one piece sits on a sheet page, as page fractions (x0, y0, x1, y1)."""
    page = next(p for p in pages(sheet) if p.key == page_key)
    sp = next(s for s in mc.SHEET_PAGES if s.key == page_key)
    y = page.top
    for b in sp.blocks[:block_no]:
        y += b.size[1] + mc.BLOCK_GAP
    block = sp.blocks[block_no]
    piece = mc.PIECE_BY_KEY[block.piece]
    x = (sheet.w - block.size[0]) / 2
    col, row = slot % block.cols, slot // block.cols
    x0, y0 = x + col * piece.w, y + row * piece.h
    return (x0 / sheet.w, y0 / sheet.h, (x0 + piece.w) / sheet.w, (y0 + piece.h) / sheet.h)


class MorrisBuilder:
    archetype = "william-morris-junk-journal"
    format = "pdf"
    name = mc.PRODUCT_NAME
    convert_sample = False
    type_label = "Printable junk journal kit: 128 JPG papers (Drive folder) + ephemera PDF (US Letter + A4)"
    folder_download = True                     # the Thank You PDF links to the view-only folder with every paper
    thank_you_name = THANK_YOU

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        if path.suffix.lower() != ".pdf":
            return None
        if path.name.startswith(PREVIEW_STEM):
            return len(mc.PAPERS)
        return page_count() if path.name.startswith(f"{STEM}-Ephemera") else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for sheet in mc.SHEETS:
            out[f"print_{sheet.key}"] = layout.blank_dir / ephemera_name(sheet)
            out[f"sample_{sheet.key}"] = layout.sample_dir / ephemera_name(sheet, sample=True)
        return out

    def preview_file(self, folder: Path) -> Path:
        """The papers preview: render-only (the listing images print it onto the photos), not a deliverable."""
        return ProductFolder(folder).work / f"{PREVIEW_STEM}.pdf"

    def papers_dir(self, folder: Path) -> Path:
        return ProductFolder(folder).blank_dir / "Papers"

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_letter", "sample_letter"))
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full, extras=extras,
                           previews={PREVIEW_STEM: self.preview_file(folder)})

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = ma.prepare()
        problems = ma.quality_problems(art)
        if problems:
            raise PdfError("Paper quality:\n  " + "\n  ".join(problems[:20]))
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for sheet in mc.SHEETS:
                for sample, key, label in ((False, f"print_{sheet.key}", ""), (True, f"sample_{sheet.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(sheet, sample, f"{mc.PRODUCT_NAME} Ephemera{label}, {sheet.label}", art))
                    errors += [f"{f[key].name}: {e}" for e in
                               print_pdf(renderer.browser, html, f[key], [(sheet.w, sheet.h)] * page_count())]
                    errors += check_links(f[key])
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
            html = env.get_template(TEMPLATE).render(**context(mc.LETTER, True, f"{mc.PRODUCT_NAME} Papers", art, gallery=True))
            errors += print_pdf(renderer.browser, html, self.preview_file(folder),
                                [(mc.LETTER.w, mc.LETTER.h)] * len(mc.PAPERS))
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._papers(folder, art)
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("journal-1"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _papers(self, folder: Path, art: dict[str, dict[str, Path]]) -> None:
        out = self.papers_dir(folder)
        out.mkdir(parents=True, exist_ok=True)
        names = {p.file for p in mc.PAPERS}
        for stale in out.iterdir():
            if stale.is_file() and stale.name not in names:
                stale.unlink()
        for p in mc.PAPERS:
            shutil.copy2(art[p.key]["full"], out / p.file)

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The Etsy files: the two ephemera PDFs and the papers in 3 ZIPs (each under 20 MB)."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for sheet in mc.SHEETS:
            shutil.copy2(f[f"print_{sheet.key}"], buyer / ephemera_name(sheet))
        papers = self.papers_dir(folder)
        for stem, _label, rule in ZIPS:
            with zipfile.ZipFile(buyer / zip_name(stem), "w", zipfile.ZIP_STORED) as z:
                for p in mc.PAPERS:
                    if rule(p):
                        z.write(papers / p.file, p.file)
        too_big = [f"{p.name} ({p.stat().st_size / 1e6:.1f} MB)" for p in buyer.iterdir()
                   if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def thank_you_page(self, links: dict[str, str]) -> "LinksPage":
        """Page 2 of the Thank You PDF: the button to the view-only folder with every paper."""
        from bot.thankyou import LinkButton, LinksPage
        if "folder" not in links:
            raise PdfError("No Drive folder link for the papers.")
        papers = LinkButton(f"All {len(mc.PAPERS)} Papers", "JPG, 8.5 x 11 in, 300 dpi", links["folder"])
        return LinksPage(title="Your Papers",
                         intro="Click the button to open the folder, then download the papers you want.",
                         columns=(("The papers", (papers,)),),
                         note="The ephemera PDFs and 2 ZIPs of papers are in your Etsy download.",
                         link_text="Click here to open your papers",
                         hint=f"All {len(mc.PAPERS)} papers are in one folder: see page 2",
                         accent=tuple(int(mc.FOREST[i:i + 2], 16) / 255 for i in (0, 2, 4)))

    def listing_content(self, year: int):
        from bot.generators.products.morris_listing import listing_content
        return listing_content()


register(Archetype("william-morris-junk-journal", "pdf", "junk journal kit (JPG papers + ephemera PDF)",
                   lambda t: "morris" in t and "journal" in t,
                   lambda keyword: MorrisBuilder(),
                   core_words=frozenset({"morris", "journal"}),
                   vocabulary=frozenset({"william", "morris", "junk", "journal", "printable", "papers", "paper",
                                         "kit", "ephemera", "vintage", "floral", "botanical", "pattern", "digital",
                                         "scrapbook", "pages", "arts", "crafts", "tags", "cards", "download"}),
                   tag_ideas=("william morris", "junk journal kit", "junk journal pages", "printable junk journal",
                              "vintage floral paper", "pattern paper", "scrapbook paper", "journal ephemera",
                              "botanical paper", "journaling cards", "digital paper pack", "arts and crafts",
                              "junk journal papers")))
