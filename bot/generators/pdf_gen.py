"""Reusable printable-PDF generator: Jinja HTML/CSS -> Chromium PDF (PRD 7.1, 7.3).

* Exact paper sizes (US Letter, A4; portrait or landscape) via CSS @page.
* Vector text and shapes, fonts embedded by Chromium (sharp at any print size).
* Each PDF is checked after printing: page count, page size, embedded fonts.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from bot.config import PROJECT_ROOT, BrandConfig

TEMPLATES_DIR = Path(__file__).parent / "templates"
FONTS_DIR = PROJECT_ROOT / "assets" / "fonts"
PT_PER_IN = 72


class PdfError(Exception):
    """A printable PDF could not be made or failed its checks."""


@dataclass(frozen=True)
class PaperSize:
    key: str
    label: str                 # e.g. "US Letter"
    width_in: float            # portrait width
    height_in: float

    def oriented(self, landscape: bool) -> tuple[float, float]:
        return (self.height_in, self.width_in) if landscape else (self.width_in, self.height_in)


LETTER = PaperSize("letter", "US Letter", 8.5, 11)
A4 = PaperSize("a4", "A4", 8.27, 11.69)


class PdfRenderer:
    """Renders templates to PDF with one shared headless browser (use as a context manager)."""

    def __init__(self, brand: BrandConfig):
        self.brand = brand
        self.env = BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                               autoescape=select_autoescape(["html"]))
        self._pw = self._browser = None

    def __enter__(self) -> "PdfRenderer":
        try:
            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch()
        except PlaywrightError as exc:
            self.__exit__()
            raise PdfError(f"Could not start the headless browser for PDFs: {exc}") from exc
        return self

    def __exit__(self, *_exc) -> None:
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()
        self._browser = self._pw = None

    @property
    def browser(self):
        """The shared headless browser (for helpers that need their own pages, e.g. cursive traces)."""
        if self._browser is None:
            raise PdfError("PdfRenderer must be used as a context manager.")
        return self._browser

    def render(self, template: str, out_path: Path, *, paper: PaperSize, landscape: bool, pages: int,
               size_in: tuple[float, float] | None = None, prepare: str | None = None, **context: Any) -> Path:
        """Render `template` to `out_path` and verify it (page count, size, fonts).

        size_in overrides the page size (e.g. a digital page with a tab rail). `prepare` is a JS
        function run after the fonts load and before printing (e.g. to fit rows to the page); its
        return value is kept in `self.prepared`.
        """
        width_in, height_in = size_in or paper.oriented(landscape)
        self.prepared = None
        html = self.env.get_template(template).render(
            brand=self.brand, fonts=FONTS_DIR.resolve().as_uri(), page_w=width_in, page_h=height_in,
            paper=paper, **context)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out_path.parent, prefix=".pdf_") as tmp:
            html_path = Path(tmp) / "page.html"
            html_path.write_text(html, encoding="utf-8")
            tmp_pdf = Path(tmp) / "out.pdf"
            page = self._browser.new_page()
            try:
                page.goto(html_path.resolve().as_uri(), wait_until="load")
                page.evaluate("document.fonts.ready")
                if prepare:
                    self.prepared = page.evaluate(prepare)
                page.pdf(path=str(tmp_pdf), width=f"{width_in}in", height=f"{height_in}in",
                         print_background=True, prefer_css_page_size=True,
                         margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
            except PlaywrightError as exc:
                raise PdfError(f"Could not print {out_path.name}: {exc}") from exc
            finally:
                page.close()
            verify_pdf(tmp_pdf, pages=pages, width_in=width_in, height_in=height_in)
            try:
                os.replace(tmp_pdf, out_path)
            except PermissionError as exc:
                raise PdfError(f"Could not write '{out_path.name}'. If it is open, close it and run again.") from exc
        return out_path


def verify_pdf(path: Path, *, pages: int, width_in: float, height_in: float) -> None:
    """Page count, page size (within 1 pt) and that every font is embedded."""
    with fitz.open(path) as pdf:
        if len(pdf) != pages:
            raise PdfError(f"{path.name} has {len(pdf)} pages instead of {pages} (content overflowed).")
        for number, page in enumerate(pdf, start=1):
            if abs(page.rect.width - width_in * PT_PER_IN) > 1 or abs(page.rect.height - height_in * PT_PER_IN) > 1:
                raise PdfError(f"{path.name} page {number} is {page.rect.width:.0f}x{page.rect.height:.0f} pt, "
                               f"expected {width_in * PT_PER_IN:.0f}x{height_in * PT_PER_IN:.0f}.")
            for font in page.get_fonts():
                if font[1] == "n/a":
                    raise PdfError(f"{path.name} uses a font that is not embedded: {font[3]}")
