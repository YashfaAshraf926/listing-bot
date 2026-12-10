"""Real renders of the product's sheets, for use on screens and in zooms.

Each workbook variant is exported to PDF once by LibreOffice. Every render
target is cut from its sheet's page between headings found in the PDF, so
crops follow the layout automatically. Positions of named anchor texts are
recorded (in render pixels) so callouts can point at real elements.
"""
from __future__ import annotations

import json
import logging
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping, Sequence

import pymupdf as fitz
from PIL import Image

from bot.generators.hero import (
    SEARCH_FLAGS, SINGLE_PAGE_PDF, HeroRenderError, content_box, crop_rect, find_marker_page, find_text,
)
from bot.generators.xlsx_gen import Variant
from bot.images.content import RenderTarget
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Render:
    name: str
    path: Path
    width: int
    height: int
    anchors: dict[str, tuple[float, float, float, float]]   # x0, y0, x1, y1 as fractions

    @property
    def aspect(self) -> float:
        return self.width / self.height

    def anchor_centre(self, text: str) -> tuple[float, float]:
        """Centre of an anchor as fractions of the render (0..1, 0..1)."""
        if text not in self.anchors:
            raise HeroRenderError(f"Render '{self.name}' has no anchor '{text}'.")
        x0, y0, x1, y1 = self.anchors[text]
        return (x0 + x1) / 2, (y0 + y1) / 2


_EDGE_GAP_PT = 1.5


def _text_lines(page: fitz.Page) -> list[fitz.Rect]:
    lines = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", ()):
            if any(span["text"].strip() for span in line["spans"]):
                lines.append(fitz.Rect(line["bbox"]))
    return lines


def _free_y(lines: list[fitz.Rect], target: float, low: float, high: float) -> float:
    """The y nearest to `target` (within low..high) that runs between text lines, never through one.

    With two columns (main text + sidebar) the lines interleave, so the nearest
    shared gap can be above or below the target.
    """
    candidates = {target} | {ln.y1 + _EDGE_GAP_PT for ln in lines} | {ln.y0 - _EDGE_GAP_PT for ln in lines}
    free = [y for y in candidates if low <= y <= high and not any(ln.y0 < y < ln.y1 for ln in lines)]
    if not free:
        raise HeroRenderError("No gap between text lines near the crop edge.")
    return min(free, key=lambda y: (abs(y - target), y))


def _snap_edges(clip: fitz.Rect, lines: list[fitz.Rect], keep: fitz.Rect | None = None) -> fitz.Rect:
    """Move the top and bottom edges to the nearest gaps between text lines (no line is cut).
    With `keep`, the edges never move into that area (the content being shown)."""
    across = [ln for ln in lines if ln.x1 > clip.x0 and ln.x0 < clip.x1]
    inf = float("inf")
    top = _free_y(across, clip.y0, -inf, keep.y0 if keep else inf)
    bottom = _free_y(across, clip.y1, keep.y1 if keep else -inf, inf)
    if bottom - top < 20:
        raise HeroRenderError("Crop has no whole text lines left after snapping to line gaps.")
    return fitz.Rect(clip.x0, top, clip.x1, bottom)


def clean_crop(page: fitz.Page, clip: fitz.Rect, pad_pt: float | None,
               pad_bottom_pt: float | None = None) -> fitz.Rect:
    """Crop that never cuts a text line; with pad_pt, fitted to its content plus even padding.

    Horizontal extent: text lines and filled shapes (e.g. a shaded sidebar) inside the crop.
    Vertical extent: the whole text lines inside the crop.
    """
    lines = _text_lines(page)
    clip = _snap_edges(clip, lines)
    if pad_pt is None:
        return clip
    inside = [ln for ln in lines if clip.contains(ln)]
    if not inside:
        raise HeroRenderError("Crop contains no text to fit.")
    x0, x1 = min(ln.x0 for ln in inside), max(ln.x1 for ln in inside)
    for drawing in page.get_drawings():
        rect = drawing["rect"]
        if drawing.get("fill") and rect.width < page.rect.width * 0.95 and rect.intersects(clip):
            x0, x1 = min(x0, rect.x0), max(x1, rect.x1)
    content = fitz.Rect(x0, min(ln.y0 for ln in inside), x1, max(ln.y1 for ln in inside))
    padded = fitz.Rect(max(page.rect.x0, x0 - pad_pt), max(page.rect.y0, content.y0 - pad_pt),
                       min(page.rect.x1, x1 + pad_pt), min(page.rect.y1, content.y1 + (pad_pt if pad_bottom_pt is None else pad_bottom_pt)))
    snapped = _snap_edges(padded, lines, keep=content)
    return snapped & page.rect


def _render_one(page: fitz.Page, target: RenderTarget, out_dir: Path) -> Render:
    clip = crop_rect(page, target.crop_above, crop_from=target.crop_from, crop_x_from=target.crop_x_from,
                     crop_until=target.crop_until, until_pad_pt=target.until_pad_pt,
                     from_gap_pt=target.from_gap_pt)
    if target.crop_x_until:
        right = find_text(page, target.crop_x_until).x1 + target.x_until_pad_pt
        clip = fitz.Rect(clip.x0, clip.y0, min(clip.x1, right), clip.y1)
    if target.box:
        x0, y0, x1, y1 = target.box
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise HeroRenderError(f"Render '{target.name}' has an invalid box {target.box}.")
        clip = fitz.Rect(clip.x0 + clip.width * x0, clip.y0 + clip.height * y0,
                         clip.x0 + clip.width * x1, clip.y0 + clip.height * y1)
    if target.clean_edges or target.pad_pt is not None:
        clip = clean_crop(page, clip, target.pad_pt, target.pad_bottom_pt)
    if target.aspect and clip.width / clip.height < target.aspect:
        # Screen-shaped view of a tall sheet: its top part, like an open window
        clip = fitz.Rect(clip.x0, clip.y0, clip.x1, clip.y0 + clip.width / target.aspect)
    zoom = target.width_px / clip.width
    pixmap = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    left, top, right, bottom = content_box(image) if target.trim else (0, 0, image.width, image.height)
    image = image.crop((left, top, right, bottom))
    anchors: dict[str, tuple[float, float, float, float]] = {}
    for text in target.anchors:
        hits = [h for h in page.search_for(text, flags=SEARCH_FLAGS) if clip.contains(h)]
        if not hits:
            raise HeroRenderError(f"Anchor '{text}' is not inside render '{target.name}'.")
        hit = min(hits, key=lambda r: (r.y0, r.x0))
        x0 = ((hit.x0 - clip.x0) * zoom - left) / image.width
        y0 = ((hit.y0 - clip.y0) * zoom - top) / image.height
        x1 = ((hit.x1 - clip.x0) * zoom - left) / image.width
        y1 = ((hit.y1 - clip.y0) * zoom - top) / image.height
        anchors[text] = (round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4))
    path = out_dir / f"{target.name}.png"
    image.save(path, format="PNG", optimize=True)
    return Render(target.name, path, image.width, image.height, anchors)


def as_pdf(source: Path, out_dir: Path, office: LibreOffice) -> Path:
    """PDF of a deliverable: spreadsheets one page per sheet, documents as printed, PDFs as they are."""
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        return source
    return office.convert(source, out_dir, SINGLE_PAGE_PDF if suffix == ".xlsx" else "pdf")


def make_renders(files: Mapping[Variant | str, Path], targets: Sequence[RenderTarget], office: LibreOffice,
                 out_dir: Path) -> dict[str, Render]:
    """Render every target; one LibreOffice export per workbook variant."""
    names = [t.name for t in targets]
    if len(set(names)) != len(names):
        raise HeroRenderError("Render target names must be unique.")
    out_dir.mkdir(parents=True, exist_ok=True)
    renders: dict[str, Render] = {}
    with tempfile.TemporaryDirectory(dir=out_dir, prefix=".pdf_") as tmp:
        for variant in {t.variant for t in targets}:
            if variant not in files:
                raise HeroRenderError(f"No source file for render variant '{variant}'.")
            key = variant.value if isinstance(variant, Variant) else str(variant)
            pdf_path = as_pdf(files[variant], Path(tmp) / key, office)
            with fitz.open(pdf_path) as pdf:
                for target in (t for t in targets if t.variant == variant):
                    page = pdf[find_marker_page(pdf, target.marker)]
                    renders[target.name] = _render_one(page, target, out_dir)
                    log.debug("Render %s: %dx%d", target.name, renders[target.name].width,
                              renders[target.name].height)
    manifest = {name: {**asdict(r), "path": r.path.name} for name, r in renders.items()}
    (out_dir / "renders.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return renders
