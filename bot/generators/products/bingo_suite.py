"""Christmas Bingo: 100 picture bingo cards with 48 labeled pictures, colored + black-and-white coloring version.

* Four print PDFs (bingo_pages.page_list, 160 pages each): US Letter and A4, each colored and black and white. Start page
  with clickable contents, how to play, 100 unique cards one per page, the same cards two per page (landscape),
  4 calling-card sheets, the caller's checklist, blank make-your-own cards (one and two per page), 48 markers.
* Blank = the buyer's files. A bingo game has nothing to fill in, so there is no separate Sample file.

Etsy download (owner, Dec 5): one ZIP per paper size (colored + B&W PDF), each under 20 MB. A printable-only product
gets no Thank You PDF (owner rule, bot.publish.is_direct_download).

    python -m bot.generators.products.bingo_suite "output/Christmas Bingo"
"""
from __future__ import annotations

import argparse
import logging
import sys
import zipfile
from pathlib import Path

from bot.generators.pdf_gen import PdfError
from bot.generators.products import bingo_art as ba
from bot.generators.products import bingo_content as bc
from bot.generators.products import bingo_pages as bp
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

STEM = bc.STEM
ETSY_MAX_MB = 20
HERO_MARKER = "ZVXB card1 001"


def _size_label(paper: bc.Paper) -> str:
    return {"letter": "US-Letter", "a4": "A4"}[paper.key]


def print_name(paper: bc.Paper, bw: bool) -> str:
    return f"{STEM}-{'Black-And-White' if bw else 'Colored'}-{_size_label(paper)}.pdf"


def zip_name(paper: bc.Paper) -> str:
    return f"{STEM}-{_size_label(paper)}.zip"


BUYER_FILES = tuple(zip_name(p) for p in bc.PAPERS)         # printable-only: no Thank You PDF (owner rule)


def check_links(pdf_path: Path) -> list[str]:
    """The start page links to every section."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = {link.get("page") for link in pdf[0].get_links()}
    want = {t["page"] - 1 for t in bp.toc()}
    return [] if want <= targets else [f"{pdf_path.name}: the contents misses links to pages "
                                       f"{sorted(p + 1 for p in want - targets)}"]


def build_pdfs(folder: Path) -> dict[str, Path]:
    """The 4 print PDFs in 01 Source Files/Blank. Raises PdfError on any layout, size, font or link problem."""
    from playwright.sync_api import sync_playwright

    from bot.generators.products.thanks_suite import print_pdf
    layout = ProductFolder(folder).create()
    ba.build_pieces()
    out: dict[str, Path] = {}
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for paper in bc.PAPERS:
                for bw in (False, True):
                    pages = bp.page_list(bw)
                    path = layout.blank_dir / print_name(paper, bw)
                    title = f"{bc.PRODUCT_NAME}, {'black and white' if bw else 'colored'}, {paper.label}"
                    html = bp.html(paper, pages, bw, title)
                    errors += [f"{path.name}: {e}" for e in
                               print_pdf(browser, html, path, [bp.page_size(paper, pg) for pg in pages])]
                    errors += check_links(path)
                    out[f"{paper.key}{'_bw' if bw else ''}"] = path
                    log.info("Built %s (%d pages, %.1f MB)", path.name, len(pages), path.stat().st_size / 1e6)
        finally:
            browser.close()
    if errors:
        raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
    return out


def buyer_zips(folder: Path) -> list[Path]:
    """05 Buyer Download: one ZIP per paper size (colored + B&W PDF), Etsy-safe names, each under 20 MB."""
    layout = ProductFolder(folder)
    buyer = layout.buyer_dir
    buyer.mkdir(parents=True, exist_ok=True)
    for stale in buyer.iterdir():
        if stale.is_file() and stale.name not in BUYER_FILES:
            stale.unlink()
    zips = []
    for paper in bc.PAPERS:
        z = buyer / zip_name(paper)
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for bw in (False, True):
                pdf = layout.blank_dir / print_name(paper, bw)
                if not pdf.is_file():
                    raise FileNotFoundError(f"Build the PDFs first: {pdf}")
                zf.write(pdf, pdf.name)
        zips.append(z)
    too_big = [z.name for z in zips if z.stat().st_size > ETSY_MAX_MB * 1e6]
    if too_big:
        raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")
    return zips


def hero_images(folder: Path, config) -> None:
    from bot.generators.hero import HeroImage, render_pdf_images
    layout = ProductFolder(folder)
    render_pdf_images(layout.blank_dir / print_name(bc.PAPERS[0], False), marker=HERO_MARKER,
                      canvas_colour=config.brand.canvas,
                      images=[HeroImage(layout.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                              HeroImage(layout.hero_full, config.hero.full_width_px, trim=False)])


def main(argv: list[str] | None = None) -> int:
    from bot.config import load_config
    parser = argparse.ArgumentParser(description="Christmas Bingo: build the 4 print PDFs, the buyer ZIPs, the hero")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    config = load_config()
    for key, path in build_pdfs(args.folder).items():
        print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB")
    for z in buyer_zips(args.folder):
        print(f"{z.name}: {z.stat().st_size / 1e6:.1f} MB")
    hero_images(args.folder, config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
