"""Render hero images: real, high-resolution renders of one sheet (e.g. the Dashboard).

LibreOffice exports the workbook to PDF with one page per sheet; we pick the
page that contains the sheet's unique marker text and rasterise it, either
whole or cropped above a heading. What the buyer sees in a hero image is
exactly what the file draws, never a redraw. The render is only placed on an
even page-coloured canvas (framing), never altered.
"""
from __future__ import annotations

import logging
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pymupdf as fitz
from PIL import Image, ImageChops

from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

# One PDF page per sheet, sized to the sheet's content (no page breaks)
SINGLE_PAGE_PDF = 'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}'
HERO_DPI = 300
_CROP_GAP_PT = 8        # space kept above the crop heading's text (inside the spacer row)
# Literal text search: PyMuPDF's default de-hyphenation joins a trailing "-"
# (our zero cells) with the next line and returns false matches.
SEARCH_FLAGS = fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_PRESERVE_LIGATURES | fitz.TEXT_MEDIABOX_CLIP


class HeroRenderError(Exception):
    """The hero image could not be rendered."""


@dataclass(frozen=True)
class HeroImage:
    """One image to produce from the sheet."""

    path: Path
    width_px: int
    crop_above: str | None = None     # keep only what is above this text (case-insensitive)
    aspect: float | None = None       # final width / height; None = natural height
    trim: bool = True                 # remove white page margins (keep them for printed pages)
    marker: str | None = None         # page to render (defaults to the call's marker)

    def __post_init__(self) -> None:
        if self.width_px < 1:
            raise HeroRenderError("Hero width must be positive.")
        if self.aspect is not None and not 0.2 <= self.aspect <= 5:
            raise HeroRenderError(f"Unsupported hero aspect ratio {self.aspect}.")


def find_marker_page(pdf: fitz.Document, marker: str) -> int:
    """Index of the single page containing `marker`; error if none or several."""
    pages = [i for i, page in enumerate(pdf) if marker in page.get_text()]
    if len(pages) != 1:
        raise HeroRenderError(
            f"Expected exactly one sheet containing '{marker}', found {len(pages)}."
        )
    return pages[0]


def find_text(page: fitz.Page, text: str) -> fitz.Rect:
    """Position of the first (top-most) occurrence of `text` (case-insensitive)."""
    hits = page.search_for(text, flags=SEARCH_FLAGS)
    if not hits:
        raise HeroRenderError(f"Text '{text}' not found on the sheet.")
    return min(hits, key=lambda r: (r.y0, r.x0))


def find_last_text(page: fitz.Page, text: str) -> fitz.Rect:
    """Position of the bottom-most occurrence of `text` (case-insensitive)."""
    hits = page.search_for(text, flags=SEARCH_FLAGS)
    if not hits:
        raise HeroRenderError(f"Text '{text}' not found on the sheet.")
    return max(hits, key=lambda r: (r.y1, r.x0))


def crop_rect(page: fitz.Page, crop_above: str | None, *, crop_from: str | None = None,
              crop_x_from: str | None = None, crop_until: str | None = None,
              until_pad_pt: float = 6, from_gap_pt: float = _CROP_GAP_PT) -> fitz.Rect:
    """Page area to render, bounded by texts found on the page.

    crop_above:  bottom edge just above this text (first occurrence)
    crop_until:  bottom edge just below this text (last occurrence) + until_pad_pt,
                 e.g. the last filled row of a table
    crop_from:   top edge just above this text, leaving from_gap_pt
    crop_x_from: left edge just left of this text
    """
    if crop_above and crop_until:
        raise HeroRenderError("Use crop_above or crop_until, not both.")
    full = page.rect
    top = find_text(page, crop_from).y0 - from_gap_pt if crop_from else full.y0
    left = find_text(page, crop_x_from).x0 - _CROP_GAP_PT if crop_x_from else full.x0
    if crop_above:
        bottom = find_text(page, crop_above).y0 - _CROP_GAP_PT
    elif crop_until:
        bottom = find_last_text(page, crop_until).y1 + until_pad_pt
    else:
        bottom = full.y1
    rect = fitz.Rect(max(full.x0, left), max(full.y0, top), full.x1, min(full.y1, bottom))
    if rect.is_empty or rect.height < 20 or rect.width < 20:
        raise HeroRenderError(f"Crop between headings is empty ({crop_from!r} .. {crop_above!r}).")
    return rect


def content_box(image: Image.Image) -> tuple[int, int, int, int]:
    """Bounding box of everything that is not the pure-white padding LibreOffice
    adds past the sheet's painted area."""
    white = Image.new("RGB", image.size, "#FFFFFF")
    return ImageChops.difference(image, white).getbbox() or (0, 0, image.width, image.height)


def trim_white_edges(image: Image.Image) -> Image.Image:
    """Remove the pure-white strips around a sheet render."""
    return image.crop(content_box(image))


def fit_zoom(clip_w: float, clip_h: float, width_px: int, aspect: float | None, margin_ratio: float) -> float:
    """Largest zoom at which the clip fits inside the final canvas's margins."""
    margin = width_px * margin_ratio
    zoom = (width_px - 2 * margin) / clip_w
    if aspect is not None:
        zoom = min(zoom, (width_px / aspect - 2 * margin) / clip_h)
    if zoom <= 0:
        raise HeroRenderError("Hero margins leave no room for the render.")
    return zoom


def place_on_canvas(image: Image.Image, size: tuple[int, int], colour: str) -> Image.Image:
    """Centre `image` on a canvas of `size` filled with `colour` (hex, no #)."""
    if image.width > size[0] or image.height > size[1]:
        scale = min(size[0] / image.width, size[1] / image.height)
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", size, f"#{colour}")
    canvas.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return canvas


def _compose(page: fitz.Page, spec: HeroImage, canvas_colour: str, margin_ratio: float) -> Image.Image:
    clip = crop_rect(page, spec.crop_above)
    zoom = fit_zoom(clip.width, clip.height, spec.width_px, spec.aspect, margin_ratio)
    pixmap = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
    render = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    if spec.trim:
        render = trim_white_edges(render)
    margin = round(spec.width_px * margin_ratio)
    height = round(spec.width_px / spec.aspect) if spec.aspect else render.height + 2 * margin
    return place_on_canvas(render, (spec.width_px, height), canvas_colour)


def render_sheet_images(xlsx_path: Path, *, marker: str, images: Sequence[HeroImage], office: LibreOffice,
                        canvas_colour: str, margin_ratio: float = 0.03) -> list[Path]:
    """Render the sheet containing `marker` once and save each requested image."""
    if not images:
        raise HeroRenderError("No hero images requested.")
    if not 0 <= margin_ratio < 0.25:
        raise HeroRenderError("Margin ratio must be between 0 and 0.25.")
    out_dir = images[0].path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_dir, prefix=".hero_") as tmp:
        pdf_path = office.convert(xlsx_path, Path(tmp), SINGLE_PAGE_PDF)
        return render_pdf_images(pdf_path, marker=marker, images=images, canvas_colour=canvas_colour,
                                 margin_ratio=margin_ratio)


def render_pdf_images(pdf_path: Path, *, marker: str, images: Sequence[HeroImage], canvas_colour: str,
                      margin_ratio: float = 0.03) -> list[Path]:
    """Render pages of a PDF (each image's own marker, else `marker`) to framed PNGs."""
    if not images:
        raise HeroRenderError("No hero images requested.")
    saved: list[Path] = []
    with fitz.open(pdf_path) as pdf:
        for spec in images:
            page = pdf[find_marker_page(pdf, spec.marker or marker)]
            image = _compose(page, spec, canvas_colour, margin_ratio)
            spec.path.parent.mkdir(parents=True, exist_ok=True)
            image.save(spec.path, format="PNG", dpi=(HERO_DPI, HERO_DPI), optimize=True)
            log.info("Hero image %s (%dx%d)", spec.path, image.width, image.height)
            saved.append(spec.path)
    return saved
