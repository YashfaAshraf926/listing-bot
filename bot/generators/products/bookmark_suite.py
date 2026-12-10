"""Library Card Bookmarks: 30 printable bookmarks in two sizes with double-sided backs.

* Printable PDF in US Letter and A4, Blank (the buyer's file) and Sample (filled date stamps and handwriting,
  for the listing images). Pages: cover with clickable contents, a print-and-cut guide, then for each size its
  front sheets and one back sheet (bookmark_content decides every sheet; the template is
  printables/bookmark/bookmarks.html).
* The owner's art (assets/library-card-bookmark): 12 vintage motifs on the fronts, the book stack on the backs.

Etsy download (2 files, each under 20 MB): the two print PDFs. A printable-only product gets no Thank You PDF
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
from bot.generators.products import bookmark_art as ba
from bot.generators.products import bookmark_content as bc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = bc.STEM
ETSY_MAX_MB = 20
TEMPLATE = "printables/bookmark/bookmarks.html"
SHOW_KEYS = ("q01", "q16", "q07", "q22")          # the cover's four bookmarks
SHOW_SCALE = 0.66
CROP_MARK_IN = 0.14


def print_name(paper: bc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = tuple(print_name(p) for p in bc.PAPERS)     # printable-only: no Thank You PDF (owner rule)


@dataclass(frozen=True)
class Page:
    kind: str                     # cover | guide | front | back
    key: str                      # e.g. wide-front-2
    size: bc.Size | None = None
    designs: tuple[bc.Design, ...] = ()
    label: str = ""
    side: str = ""
    tip: str = ""

    @property
    def marker(self) -> str:
        return f"ZVBM {self.key}"


def marker(key: str) -> str:
    return Page("", key).marker


def pages() -> list[Page]:
    out = [Page("cover", "cover"), Page("guide", "guide")]
    for size in bc.SIZES:
        sheets = bc.sheets(size)
        for i, chunk in enumerate(sheets, start=1):
            out.append(Page("front", f"{size.key}-front-{i}", size, chunk, f"Sheet {i} of {len(sheets)}", "Fronts",
                            "Print at 100% (Actual size) on cardstock, then cut on the crop marks."))
        out.append(Page("back", f"{size.key}-back", size, (), "Back sheet", "Backs",
                        f"Optional: print on the reverse of each {size.label} sheet (flip on long edge)."))
    return out


def page_count() -> int:
    return len(pages())


def toc() -> list[dict]:
    out = [dict(title="How to Print & Cut", page=2)]
    n = 3
    for size in bc.SIZES:
        out.append(dict(title=f"{size.label} {size.inches} fronts", page=n))
        n += size.sheets
        out.append(dict(title=f"{size.label} backs", page=n))
        n += 1
    out.append(dict(title="All the designs", page=2))
    return out


def stats() -> tuple:
    return ((str(len(bc.DESIGNS)), "Designs", f"{bc.QUOTE_COUNT} quote cards + {bc.USEFUL_COUNT} reading logs and trackers"),
            (str(len(bc.SIZES)), "Sizes", " and ".join(f"{s.label} {s.inches}" for s in bc.SIZES)),
            ("1", "Matching back", "Ex Libris book-stack art on the reverse"))


def guide() -> dict:
    return dict(
        steps=(("1", "Print the fronts", "Choose a size and print its sheets at 100% (Actual size) on cardstock."),
               ("2", "Add the backs", "Optional: put the printed sheet back in, blank side up, and print the back "
                                     "sheet. Duplex printers: flip on long edge."),
               ("3", "Cut", "Cut on the gray crop marks with a paper trimmer or a ruler and craft knife."),
               ("4", "Finish", "Punch the dotted circle and add a tassel or ribbon. Laminate for extra strength.")),
        printing=(("Paper", "Cardstock 65 to 110 lb (176 to 300 gsm), matte or linen"),
                  ("Scale", "100% or Actual size (never Fit to page)"),
                  ("Quality", "Best or High quality, color"),
                  ("Backs", "Print a test sheet on plain paper first to check how your printer lines up")))


def due_entries(slim: bool, n: int, card: int = 1) -> tuple:
    """The Sample's first `n` stamped dates and borrowers; each card starts at its own point in the year."""
    k = len(bc.SAMPLE_DUE)
    start = (card * 3) % (k - n + 1)
    picks = [(bc.SAMPLE_DUE[start + i], bc.SAMPLE_BORROWERS[(card + i) % len(bc.SAMPLE_BORROWERS)]) for i in range(n)]
    return tuple((d,) if slim else (d, b) for d, b in picks)


def log_entries(slim: bool) -> tuple:
    return tuple((t,) if slim else (t, day) for t, day in bc.SAMPLE_LOG)


def lent_entries(slim: bool) -> tuple:
    names = ("Sam P.", "Grace W.", "Theo M.")
    dates = ("Oct 14", "Nov 2", "Nov 21")
    return tuple((d,) if slim else (d, n) for d, n in zip(dates, names))


def context(paper: bc.Paper, words: bc.Words, title: str, art: dict[str, Path]) -> dict:
    margin = paper.top
    return dict(
        title=title, pages=pages(), paper=paper, sample=words.sample, fonts=FONTS_DIR.resolve().as_uri(),
        font_files=bc.FONTS, art={k: p.resolve().as_uri() for k, p in art.items()},
        c=dict(rust=bc.RUST, rust_deep=bc.RUST_DEEP, stamp=bc.STAMP, ink=bc.INK, muted=bc.MUTED, paper=bc.PAPER,
               hand=bc.HAND),
        grid_w=bc.GRID_W, grid_h=bc.GRID_H, mark=CROP_MARK_IN, info_margin=bc.INFO_MARGIN,
        head_top=round(margin / 2 - 0.06, 3), foot_top=round(paper.h - margin / 2 - 0.06, 3),
        sizes=bc.SIZES, designs=bc.DESIGNS, by_key=bc.BY_KEY,
        number={d.key: i for i, d in enumerate(bc.DESIGNS, start=1)},
        counts=dict(designs=len(bc.DESIGNS)), toc=toc(), stats=stats(), guide=guide(), back_tone=bc.TONES[0],
        show_keys=SHOW_KEYS, show_scale=SHOW_SCALE, show_w=round(180 * SHOW_SCALE, 2),
        show_h=round(360 * SHOW_SCALE, 2),
        due_entries=due_entries, log_entries=log_entries, lent_entries=lent_entries,
        tbr=bc.SAMPLE_TBR, review=bc.SAMPLE_REVIEW, club=bc.SAMPLE_CLUB, owner=bc.SAMPLE_OWNER,
    )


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


def card_box(paper: bc.Paper, size: bc.Size, slot: int) -> tuple[float, float, float, float]:
    """Where bookmark `slot` (0-based, reading order) sits on a sheet page, as page fractions (x0, y0, x1, y1)."""
    col, row = slot % size.cols, slot // size.cols
    x0, y0 = paper.left + col * size.w, paper.top + row * size.h
    return (x0 / paper.w, y0 / paper.h, (x0 + size.w) / paper.w, (y0 + size.h) / paper.h)


def find_card(key: str, size: bc.Size) -> tuple[str, int]:
    """(page key, slot) of a design's first appearance in a size."""
    for i, chunk in enumerate(bc.sheets(size), start=1):
        for slot, d in enumerate(chunk):
            if d.key == key:
                return f"{size.key}-front-{i}", slot
    raise KeyError(key)


class BookmarkBuilder:
    archetype = "library-card-bookmarks"
    format = "pdf"
    name = bc.PRODUCT_NAME
    convert_sample = False
    type_label = "Printable bookmarks: PDF sheets (US Letter + A4), 2 sizes, double-sided"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() == ".pdf" and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in bc.PAPERS:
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
        art = ba.prepare()
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in bc.PAPERS:
                for words, key, label in ((bc.BLANK, f"print_{paper.key}", ""),
                                          (bc.SAMPLE, f"sample_{paper.key}", " (example)")):
                    ctx = context(paper, words, f"Library Card Bookmarks{label}, {paper.label}", art)
                    html = env.get_template(TEMPLATE).render(**ctx)
                    errors += [f"{f[key].name}: {e}" for e in
                               print_pdf(renderer.browser, html, f[key], [(paper.w, paper.h)] * page_count())]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
                    errors += check_links(f[key])
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("wide-front-1"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The Etsy files: the print PDFs themselves."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for paper in bc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / f[f"print_{paper.key}"].name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.bookmark_listing import listing_content
        return listing_content()


register(Archetype("library-card-bookmarks", "pdf", "printable bookmarks (PDF sheets, 2 sizes, double-sided)",
                   lambda t: "bookmark" in t,
                   lambda keyword: BookmarkBuilder(),
                   core_words=frozenset({"bookmark"}),
                   vocabulary=frozenset({"bookmark", "bookmarks", "library", "card", "printable", "vintage", "retro",
                                         "funny", "reading", "book", "lover", "gift", "reader", "log", "tracker",
                                         "bookish", "teacher", "librarian", "aesthetic", "cute", "set", "pdf"}),
                   tag_ideas=("library card bookmark", "printable bookmark", "vintage bookmark", "retro bookmark",
                              "funny bookmark", "book lover gift", "bookish gift", "reading log bookmark",
                              "librarian gift", "book club gift", "bookmark set", "date due card",
                              "cute bookmarks")))
