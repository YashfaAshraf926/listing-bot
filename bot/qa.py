"""Quality review of one product (CLAUDE.md "Mandatory self-review").

Renders every page/tab of every source file and all listing images (full size
and 300 px) into _work/qa/ for the visual review, runs the checks that can be
measured, and writes 06 Notes/qa_report.md. The visual review itself is done by
looking at the renders; its findings are recorded in _work/qa/visual_review.md
and copied into the report.

Usage:
    python -m bot.qa --keyword "printable calendar"
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf as fitz
from PIL import Image

from bot.config import AppConfig, load_config
from bot.generators.hero import SINGLE_PAGE_PDF
from bot.generators.package import SourceFiles, product_root
from bot.generators.products import find_entry
from bot.images import brand
from bot.images.package import listing_year
from bot.images.content import MAX_HEADLINE_WORDS
from bot.colours import delta_e
from bot.images.similarity import distance, dhash
from bot.layout import QA_REPORT_NAME, ProductFolder
from bot.libreoffice import LibreOffice
from bot.qa_benchmarks import BENCHMARKS, Benchmark

log = logging.getLogger(__name__)

QA_DIR = "qa"
VISUAL_REVIEW = "visual_review.md"
THUMB_PX = 300
PAGE_PX = 1400                       # page renders for the review (long side)
MIN_EDGE_PT = 18                     # nothing printed closer than 0.25 in to the paper edge
MIN_BODY_PT = 10                     # body text in documents
MIN_SECONDARY_PT = 8.5               # labels, captions, contact lines
IMAGE_PX = 3000
MIN_HEADLINE_PX = 140                # at 3000 px: 14 px when the image is shown 300 px wide
MIN_CONTRAST = 4.5
REFERENCE_PRODUCTS = ("Monthly Budget Spreadsheet", "Resume & Cover Letter Template")   # CLAUDE.md Rule 3
# Calibrated on our thumbnails: one shared template still gives 72-107 bits apart but only dE 0.6-2.4;
# a product with its own identity must differ in both composition and color.
MIN_LAYOUT_BITS, MIN_COLOUR_DE = 115, 10.0


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class ThumbnailComparison:
    product: str
    layout_bits: int              # dHash distance (0 = same composition)
    colour_de: float              # OKLab difference of the average colors

    @property
    def different(self) -> bool:
        return self.layout_bits >= MIN_LAYOUT_BITS and self.colour_de >= MIN_COLOUR_DE


@dataclass
class QaResult:
    product: str
    checks: list[Check] = field(default_factory=list)
    identity: list[ThumbnailComparison] = field(default_factory=list)
    page_renders: dict[str, list[Path]] = field(default_factory=dict)
    image_renders: list[Path] = field(default_factory=list)

    @property
    def failed(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]

    def add(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append(Check(name, passed, detail))


# --- page renders + checks ---------------------------------------------------------------

def as_pdf(path: Path, out_dir: Path, office: LibreOffice) -> Path:
    if path.suffix.lower() == ".pdf":
        return path
    return office.convert(path, out_dir, SINGLE_PAGE_PDF if path.suffix.lower() == ".xlsx" else "pdf")


def render_pages(pdf_path: Path, out_dir: Path, long_side: int = PAGE_PX) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    with fitz.open(pdf_path) as pdf:
        for page in pdf:
            zoom = long_side / max(page.rect.width, page.rect.height)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            path = out_dir / f"page_{page.number + 1:02d}.png"
            pixmap.save(path)
            paths.append(path)
    return paths


def contact_sheet(images: list[Path], out: Path, *, cols: int = 4, cell: int = 700) -> Path:
    thumbs = []
    for path in images:
        with Image.open(path) as image:
            image = image.convert("RGB")
            image.thumbnail((cell, cell))
            thumbs.append(image)
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell + 12), rows * (cell + 12)), "#8A8A8A")
    for i, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((i % cols) * (cell + 12), (i // cols) * (cell + 12)))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def _spans(page: fitz.Page):
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", ()):
            for span in line["spans"]:
                if span["text"].strip() and span["size"] >= 2:      # < 2 pt: invisible page markers
                    yield span


def check_pages(result: QaResult, label: str, pdf_path: Path, *, fmt: str, expected_pages: int | None) -> None:
    """Margins, text sizes, fonts and page count of one printed file."""
    with fitz.open(pdf_path) as pdf:
        if expected_pages:
            result.add(f"{label}: page count", len(pdf) == expected_pages, f"{len(pdf)} of {expected_pages}")
        too_close, small, empty = [], [], []
        for page in pdf:
            spans = list(_spans(page))
            if not spans:
                empty.append(page.number + 1)
                continue
            r = page.rect
            edge = min(min(s["bbox"][0] - r.x0, r.x1 - s["bbox"][2], s["bbox"][1] - r.y0, r.y1 - s["bbox"][3])
                       for s in spans)
            if fmt != "xlsx" and edge < MIN_EDGE_PT:
                too_close.append(f"p{page.number + 1} ({edge:.0f} pt)")
            if fmt == "docx":
                sizes = [round(s["size"], 1) for s in spans]
                if min(sizes) < MIN_SECONDARY_PT:
                    small.append(f"p{page.number + 1} ({min(sizes)} pt)")
        if fmt != "xlsx":
            result.add(f"{label}: print-safe margins (>= 0.25 in)", not too_close, ", ".join(too_close) or "all pages")
        if fmt == "docx":
            result.add(f"{label}: text sizes (body >= {MIN_BODY_PT} pt, labels >= {MIN_SECONDARY_PT} pt)",
                       not small, ", ".join(small) or "all pages")
        result.add(f"{label}: no empty pages", not empty, ", ".join(f"p{n}" for n in empty) or "none empty")
        if fmt == "pdf":
            fonts = {f[3]: f[1] for page in pdf for f in page.get_fonts(full=True)}
            not_embedded = [name for name, ext in fonts.items() if ext in ("", "n/a")]
            result.add(f"{label}: fonts embedded", not not_embedded, ", ".join(not_embedded) or
                       f"{len(fonts)} fonts embedded")


def body_text_sizes(pdf_path: Path) -> dict[float, int]:
    """Characters per font size (for the report)."""
    sizes: dict[float, int] = {}
    with fitz.open(pdf_path) as pdf:
        for page in pdf:
            for span in _spans(page):
                size = round(span["size"], 1)
                sizes[size] = sizes.get(size, 0) + len(span["text"].strip())
    return dict(sorted(sizes.items()))


# --- listing images ----------------------------------------------------------------------

def check_images(result: QaResult, layout: ProductFolder, out_dir: Path) -> None:
    images = layout.listing_images()
    result.add("Listing images: 10 (up to 20 with extras)", 10 <= len(images) <= 20, f"{len(images)} found")
    thumbs = []
    for path in images:
        with Image.open(path) as image:
            if image.size != (IMAGE_PX, IMAGE_PX):
                result.add(f"{path.name}: size", False, f"{image.size}")
            thumb = image.convert("RGB")
            thumb.thumbnail((THUMB_PX, THUMB_PX), Image.LANCZOS)
            target = out_dir / "thumbs_300" / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            thumb.save(target)
            thumbs.append(target)
    result.image_renders = images
    contact_sheet(images, out_dir / "images_full.png", cols=5, cell=900)
    contact_sheet(thumbs, out_dir / "images_300.png", cols=5, cell=THUMB_PX)
    manifest = layout.work / "listing_images.json"
    if not manifest.is_file():
        result.add("Listing images: headline metrics", False, "no listing_images.json; re-run the media stage")
        return
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    problems = []
    for entry in entries:
        for headline in entry.get("headlines", []):
            words = len(headline["text"].split())
            if headline["font_px"] < MIN_HEADLINE_PX or headline["contrast"] < MIN_CONTRAST \
                    or words > MAX_HEADLINE_WORDS:
                problems.append(f"{entry['file']}: '{headline['text']}'")
        if entry.get("min_screen_ratio") is not None and entry["min_screen_ratio"] < 2:
            problems.append(f"{entry['file']}: product render below 2x ({entry['min_screen_ratio']})")
    result.add(f"Listing images: headlines >= {MIN_HEADLINE_PX} px, contrast >= {MIN_CONTRAST}, "
               f"<= {MAX_HEADLINE_WORDS} words; renders >= 2x", not problems, "; ".join(problems) or "all 10")


# --- unique listing identity (CLAUDE.md Rule 3) -----------------------------------------

def _average_hex(image: Image.Image) -> str:
    r, g, b = image.convert("RGB").resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    return f"{r:02X}{g:02X}{b:02X}"


def compare_thumbnails(result: QaResult, layout: ProductFolder, out_dir: Path) -> None:
    """Our thumbnail next to the Budget's and Resume's: they must not look like one template."""
    ours = layout.listing_images()[:1]
    if not ours:
        return
    others = []
    for name in REFERENCE_PRODUCTS:
        if name == layout.root.name:
            continue
        theirs = ProductFolder(layout.root.parent / name).listing_images()[:1]
        if theirs:
            others.append((name, theirs[0]))
    if not others:
        return
    with Image.open(ours[0]) as own:
        own_hash, own_colour = dhash(own), _average_hex(own)
    for name, path in others:
        with Image.open(path) as image:
            result.identity.append(ThumbnailComparison(name, distance(own_hash, dhash(image)),
                                                       delta_e(own_colour, _average_hex(image))))
    contact_sheet([ours[0], *(p for _, p in others)], out_dir / "thumbnail_comparison.png", cols=3, cell=900)
    similar = [c.product for c in result.identity if not c.different]
    result.add("Thumbnail looks different from " + " and ".join(n for n, _ in others), not similar,
               ", ".join(similar) or "different layout and colors")


# --- the run ----------------------------------------------------------------------------

def run_qa(keyword: str, config: AppConfig, output_root: Path | None = None) -> QaResult:
    builder = find_entry(keyword)
    layout = ProductFolder(product_root(keyword, config, output_root))
    source: SourceFiles = builder.expected(layout.root)
    office = LibreOffice.from_config(config)
    out_dir = layout.work / QA_DIR
    result = QaResult(builder.name)
    expected_pages = getattr(builder, "pages", None)
    missing = [p for p in (*source.deliverables, source.hero, source.hero_full, layout.video) if not p.is_file()]
    result.add("All files present", not missing, ", ".join(p.name for p in missing) or "source files, heroes, video")
    with tempfile.TemporaryDirectory(dir=layout.work, prefix=".qa_") as tmp:
        for i, path in enumerate(p for p in source.deliverables if p.is_file()):
            pdf = as_pdf(path, Path(tmp) / str(i), office)
            label = path.stem.replace(builder.name, "").strip(" -") or path.stem
            pages_for = getattr(builder, "expected_pages", None)        # products whose files differ in length
            check_pages(result, label, pdf, fmt="xlsx" if path.suffix == ".xlsx" else builder.format,
                        expected_pages=pages_for(path) if pages_for else expected_pages)
            pages = render_pages(pdf, out_dir / "pages" / path.stem)
            result.page_renders[path.name] = pages
            contact_sheet(pages, out_dir / f"sheet - {path.stem}.png")
    check_images(result, layout, out_dir)
    content = builder.listing_content(listing_year(config))
    if getattr(getattr(content, "identity", None), "key", None) == brand.TEMPLATE_DIR:
        check_brand_style(result, content)
    else:                                                # products built before the brand style
        compare_thumbnails(result, layout, out_dir)
    return result


def check_brand_style(result: QaResult, content) -> None:
    """CLAUDE.md Rule 3: the shared brand templates, in the fixed order, with the fixed base and fonts."""
    identity = content.identity
    order = [s.template for s in content.slots] == [s.template for s in brand.SEQUENCE]
    fixed = (identity.paper, identity.ink, identity.display, identity.sans) == (brand.PAPER, brand.INK, brand.DISPLAY,
                                                                                  brand.SANS)
    result.add("Brand style: shared templates, fixed 10-image order, cream base and fonts (Rule 3)", order and fixed,
               f"accent #{identity.accent}" if order and fixed else "differs from bot/images/brand.py")


def write_report(result: QaResult, layout: ProductFolder, benchmark: Benchmark | None,
                 today: dt.date | None = None) -> Path:
    today = today or dt.date.today()
    lines = [f"# QA report: {result.product}", "",
             f"Reviewed {today:%B} {today.day}, {today.year}, against the quality standard in CLAUDE.md.", ""]
    status = "PASS" if not result.failed else f"{len(result.failed)} OPEN ISSUE(S)"
    lines += [f"**Result: {status}**", ""]
    if benchmark:
        lines += ["## Top-seller comparison", "", "| Feature | Typical top seller | Ours | Result |",
                  "|---|---|---|---|"]
        for item in benchmark.items:
            lines.append(f"| {item.feature} | {item.typical} | {item.ours} | {item.verdict} |")
        lines.append("")
    if result.identity:
        lines += ["## Unique listing identity", "",
                  f"Our thumbnail side by side with: {', '.join(c.product for c in result.identity)} "
                  "(`_work/qa/thumbnail_comparison.png`).", "",
                  "| Compared with | Layout difference (dHash bits, of 256) | Color difference (OKLab dE) | |",
                  "|---|---|---|---|"]
        for c in result.identity:
            lines.append(f"| {c.product} | {c.layout_bits} | {c.colour_de:.1f} | "
                         f"{'different' if c.different else 'TOO SIMILAR'} |")
        lines.append("")
    lines += ["## Measured checks", ""]
    for check in result.checks:
        lines.append(f"- [{'x' if check.passed else ' '}] {check.name}: {check.detail}")
    review = layout.work / QA_DIR / VISUAL_REVIEW
    lines += ["", "## Visual review", ""]
    if review.is_file():
        lines.append(review.read_text(encoding="utf-8").strip())
    else:
        lines.append("Not recorded yet.")
    lines += ["", "## Renders looked at", "",
              f"- Every page or tab of {len(result.page_renders)} source files: `_work/qa/pages/`, "
              "contact sheets `_work/qa/sheet - *.png`",
              "- All 10 listing images at full size (`_work/qa/images_full.png`) and at 300 px "
              "(`_work/qa/images_300.png`)", ""]
    layout.notes_dir.mkdir(parents=True, exist_ok=True)
    path = layout.notes_dir / QA_REPORT_NAME
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quality review of one product (writes 06 Notes/qa_report.md).")
    parser.add_argument("--keyword", required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    config = load_config()
    builder = find_entry(args.keyword)
    result = run_qa(args.keyword, config)
    layout = ProductFolder(product_root(args.keyword, config))
    report = write_report(result, layout, BENCHMARKS.get(builder.archetype))
    for check in result.failed:
        print(f"OPEN: {check.name}: {check.detail}")
    print(f"{len(result.checks) - len(result.failed)}/{len(result.checks)} checks passed. Report: {report}")
    print(f"Renders for the visual review: {layout.work / QA_DIR}")
    return 0 if not result.failed else 1


if __name__ == "__main__":
    sys.exit(main())
