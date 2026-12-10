"""Funeral Planner (PDF): a 195-page end of life planner, printable and fillable.

Design system "Sage Ledger" (CLAUDE.md Rule 4): calm, respectful and premium. Sage green with warm gray
rules on white pages, cream only on the cover, section dividers and note boxes; Cormorant Garamond titles
with Figtree labels; a thin line icon for each of the 20 sections. No illustrations.

Pages (funeral_content): cover, welcome (how to use + legal note), 2 contents pages, then 20 sections, each
opened by a divider page that lists its pages (clickable), and 11 cover options at the back (12 covers). Every form page fills to its footer: rows are
fitted per paper size in the browser, so US Letter, A4 and A5 have no empty areas and no overflow.

Files (Etsy-safe names, at most 5, see CLAUDE.md "Etsy file limits"):
  Blank:  Funeral-Planner-US-Letter.pdf, -A4.pdf, -A5.pdf, and Funeral-Planner-Fillable-Digital.pdf
          (US Letter + clickable side tabs; every line, cell and checkbox is a typeable form field)
  Sample: Funeral-Planner-Filled-Example.pdf (cover + 29 key pages filled in for a fictional person)
The same five files are copied to "05 Buyer Download" for upload to Etsy (no Thank You PDF: owner rule).
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf as fitz

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import A4, LETTER, PaperSize, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import funeral_content as fc
from bot.generators.products.funeral_sample import SAMPLE, SAMPLE_PAGES
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TEMPLATE = "printables/funeral.html"
PRODUCT_NAME = "Funeral Planner"
FILE_STEM = "Funeral-Planner"
A5 = PaperSize("a5", "A5", 5.83, 8.27)
EDITION = "2027 edition"
MAX_ROWS = 48                     # rows drawn in a box that fills; the browser keeps the ones that fit
CSS_PX_TO_PT = 0.75
RAIL_IN = 1.2                     # page width added for the digital side tabs (tabs 0.85 in + 0.35 in margin)


@dataclass(frozen=True)
class Version:
    key: str
    label: str                    # file name part (letters, numbers, hyphens only)
    paper: PaperSize
    k: float                      # text scale (1 rem = 10 pt x k)
    side: float                   # margins (in)
    top: float
    bottom: float
    digital: bool = False         # side tabs + form fields
    sample: bool = False

    @property
    def file_name(self) -> str:
        return f"{FILE_STEM}-{self.label}.pdf"


VERSIONS = {
    "blank": Version("blank", "US-Letter", LETTER, 1.0, 0.6, 0.55, 0.45),
    "a4": Version("a4", "A4", A4, 1.0, 0.6, 0.6, 0.5),
    "a5": Version("a5", "A5", A5, 0.8, 0.42, 0.42, 0.36),
    "digital": Version("digital", "Fillable-Digital", LETTER, 1.0, 0.6, 0.55, 0.45, digital=True),
    "sample": Version("sample", "Filled-Example", LETTER, 1.0, 0.6, 0.55, 0.45, sample=True),
}
ROW_REM = 2.05                    # table / writing row height (2.05 rem = 0.28 in in US Letter)


# --- pages -----------------------------------------------------------------------------------------

@dataclass
class Sheet:
    kind: str                     # cover | welcome | contents | divider | form
    anchor: str
    number: int = 0
    title: str = ""
    intro: str = ""
    kicker: str = ""
    copy: str = ""                # "1 of 2" for repeated pages
    legal: bool = False
    section: fc.Section | None = None
    index: int = 0                # section number (dividers)
    section_pages: int = 0
    blocks: list = field(default_factory=list)
    toc: list = field(default_factory=list)
    page_id: str = ""
    style: str = "cream"          # cover style (fc.COVER_STYLES)


def _value(values: dict, label: str, seen: dict) -> str:
    """Sample value for a label; a repeated label on one page is 'Label#2', 'Label#3'..."""
    seen[label] = seen.get(label, 0) + 1
    key = label if seen[label] == 1 else f"{label}#{seen[label]}"
    return values.get(key, "")


def resolve(blocks: tuple[dict, ...], data: dict | None) -> list[dict]:
    """Blocks ready for the template: rows built, sample values merged in, fill boxes marked."""
    data = data or {}
    fvals, seen = data.get("f", {}), {}
    tables, cards, texts = list(data.get("t", [])), list(data.get("cards", [])), list(data.get("l", []))
    checked = set(data.get("c", []))
    out = []
    for b in blocks:
        b = dict(b)
        b["grow"] = fc.fills(b)
        if b["k"] == "fields":
            b["items"] = [dict(it, value=_value(fvals, it["label"], seen)) for it in b["items"]]
        elif b["k"] == "table":
            b["rows"] = table_rows(b, tables.pop(0) if tables else [])
        elif b["k"] == "cards":
            b["cards"] = [{"items": [dict(it, value=(cards[i] if i < len(cards) else {}).get(it["label"], ""))
                                     for it in b["items"]]} for i in range(b["n"])]
            cards = cards[b["n"]:]
        elif b["k"] in ("choice", "checks"):
            key = "options" if b["k"] == "choice" else "items"
            b[key] = [{"text": o, "on": o in checked} for o in b[key]]
        elif b["k"] == "lines":
            b["n"] = b["rows"] or MAX_ROWS
            b["value"] = texts.pop(0) if texts else ""
        out.append(b)
    return out


def table_rows(b: dict, values: list[list[str]]) -> list[dict]:
    """Rows of cells. Fixed first-column text (pre) fills the first text column; sample values fill the rest."""
    cols = b["cols"]
    pre_col = next(i for i, c in enumerate(cols) if not c["check"])
    count = b["rows"] or (MAX_ROWS if not b["pre"] else max(len(b["pre"]), MAX_ROWS))
    if b["rows"] and b["pre"] and len(b["pre"]) > b["rows"]:
        raise ValueError(f"Table has {len(b['pre'])} listed rows but only {b['rows']} rows")
    rows = []
    for r in range(count):
        pre = b["pre"][r] if r < len(b["pre"]) else None
        vals = list(values[r]) if r < len(values) else []
        cells = []
        for i, c in enumerate(cols):
            if i == pre_col and pre is not None:
                cells.append({"check": False, "pre": pre, "value": ""})
            else:
                v = vals.pop(0) if vals else ""
                cells.append({"check": c["check"], "pre": "", "value": v.strip() if isinstance(v, str) else v})
        if vals:
            raise ValueError(f"Sample row {r + 1} has more values than columns: {values[r]}")
        rows.append({"keep": pre is not None or r < len(values), "cells": cells})
    return rows


def section_number(key: str) -> int:
    return next(i for i, s in enumerate(fc.SECTIONS, start=1) if s.key == key)


def build_sheets(sample: bool = False) -> list[Sheet]:
    """Every page of the planner (sample: the cover + the filled pages), numbered as in the planner."""
    cover_fields = (fc.F("This planner belongs to", "Started on", "Last reviewed", "The original will is kept at"),)
    main_title, main_line = fc.COVER_TITLES[0]
    sheets = [Sheet("cover", "cover", title=main_title, intro=main_line,
                    blocks=resolve(cover_fields, SAMPLE["cover"] if sample else None)),
              Sheet("welcome", "welcome", blocks=resolve(
                  (fc.F("This planner is kept at", "Trusted person who knows where it is"),
                   fc.L("Why I am writing this down")), None)),
              Sheet("contents", "contents-1", copy="1 of 2"), Sheet("contents", "contents-2", copy="2 of 2")]
    for index, sec in enumerate(fc.SECTIONS, start=1):
        divider = Sheet("divider", f"s-{sec.key}", section=sec, index=index, section_pages=sec.page_count + 1,
                        title=sec.title)
        sheets.append(divider)
        for page in sec.pages:
            for copy in range(1, page.copies + 1):
                anchor = page.id if copy == 1 else f"{page.id}-{copy}"
                data = SAMPLE.get(page.id) if sample and copy == 1 else None
                sheets.append(Sheet(
                    "form", anchor, title=page.title, intro=page.intro, legal=page.legal, section=sec,
                    kicker=f"Section {index:02d} · {sec.title}", page_id=page.id,
                    copy=f"{copy} of {page.copies}" if page.copies > 1 else "",
                    blocks=resolve(page.blocks, data)))
    covers = [(t, line, style) for style in fc.COVER_STYLES for t, line in fc.COVER_TITLES][1:]
    for i, (title, line, style) in enumerate(covers, start=1):
        sheets.append(Sheet("cover", f"cover-option-{i}", title=title, intro=line, style=style,
                            copy=f"Cover option {i} of {len(covers)}", blocks=resolve(cover_fields, None)))
    for number, sheet in enumerate(sheets, start=1):
        sheet.number = number
    for sheet in sheets:
        if sheet.kind == "divider":
            sheet.toc = [(s.title + (f" ({s.copy})" if s.copy else ""), s.number, s.anchor)
                         for s in sheets if s.kind == "form" and s.section is sheet.section]
    if sample:
        keep = {"cover"} | set(SAMPLE_PAGES)
        sheets = [s for s in sheets if s.anchor in keep]
        missing = set(SAMPLE_PAGES) - {s.anchor for s in sheets}
        if missing:
            raise ValueError(f"Sample data for unknown pages: {sorted(missing)}")
    return sheets


def section_toc(sheets: list[Sheet]) -> list[dict]:
    first = {s.section.key: s.number for s in sheets if s.kind == "divider"}
    return [dict(key=sec.key, index=i, title=sec.title, intro=sec.intro, icon=sec.icon, first=first[sec.key],
                 count=sec.page_count + 1) for i, sec in enumerate(fc.SECTIONS, start=1)]


COVER_OPTIONS = len(fc.COVER_TITLES) * len(fc.COVER_STYLES) - 1   # alternative covers at the back
PAGES = 4 + sum(s.page_count + 1 for s in fc.SECTIONS) + COVER_OPTIONS          # 195
SAMPLE_PAGE_COUNT = 1 + len(SAMPLE_PAGES)
SECTION_COUNT = len(fc.SECTIONS)
CHECKLIST_PAGES = ("emergency-kit", "go-list", "funeral-checklist", "first-30-days", "first-30-days-2",
                   "who-to-notify", "who-to-notify-2", "first-year", "document-map", "document-map-2")


def template_context(version: Version) -> dict:
    sheets = build_sheets(sample=version.sample)
    expected = SAMPLE_PAGE_COUNT if version.sample else PAGES
    if len(sheets) != expected:
        raise ValueError(f"Expected {expected} pages, built {len(sheets)}")
    toc = section_toc(build_sheets())
    half = (len(toc) + 1) // 2
    for sheet in sheets:
        if sheet.kind == "contents":
            sheet.toc = toc[:half] if sheet.anchor == "contents-1" else toc[half:]
    paper = version.paper
    return dict(
        sheets=sheets, sections=fc.SECTIONS, page_total=PAGES, product=PRODUCT_NAME, edition=EDITION,
        legal_note=fc.LEGAL_NOTE, how_to=fc.HOW_TO, checklist_pages=len(CHECKLIST_PAGES),
        k=version.k, side=version.side, top=version.top, bottom=version.bottom, row_rem=ROW_REM,
        paper_w=paper.width_in, rail_w=RAIL_IN, digital=version.digital, sample=version.sample,
        fields=version.digital, max_rows=MAX_ROWS, cover_options=COVER_OPTIONS,
        cover_options_page=next(s.number for s in build_sheets() if s.anchor == "cover-option-1"),
    )


def page_size(version: Version) -> tuple[float, float]:
    w, h = version.paper.width_in, version.paper.height_in
    return (round(w + RAIL_IN, 2), h) if version.digital else (w, h)


PREPARE_JS = "async () => { await document.fonts.ready; return window.zvPrepare(); }"


PEN_RGB = "0.137 0.290 0.478"            # typed text and check marks: the pen blue of the filled example
CHECK_ON = f"q {PEN_RGB} RG 1.3 w 1 J 1 j 2.2 5.4 m 4.3 3 l 8 7.6 l S Q".encode()


def _rect(f: dict, page_height: float) -> tuple[float, float, float, float]:
    """CSS px box (top-left origin) -> PDF rect (bottom-left origin) in points."""
    x0, w = f["x"] * CSS_PX_TO_PT, f["w"] * CSS_PX_TO_PT
    y_top, h = f["y"] * CSS_PX_TO_PT, f["h"] * CSS_PX_TO_PT
    return x0, page_height - y_top - h, x0 + w, page_height - y_top


def add_form_fields(pdf_path: Path, fields: list[dict]) -> int:
    """Turn the collected boxes into typeable text fields and checkboxes (an AcroForm).

    Written as plain PDF objects in one pass (pymupdf's add_widget slows down with every field it
    adds, which is far too slow for thousands of fields). Text fields use Helvetica 10 pt in pen blue
    and get their look from the viewer (NeedAppearances); checkboxes share one On / Off appearance.
    """
    with fitz.open(pdf_path) as pdf:
        helv = pdf.get_new_xref()
        pdf.update_object(helv, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        aps = {}
        for name, stream in (("on", CHECK_ON), ("off", b"")):
            xref = pdf.get_new_xref()
            pdf.update_object(xref, "<< /Type /XObject /Subtype /Form /BBox [0 0 10 10] /Resources << >> >>")
            pdf.update_stream(xref, stream)
            aps[name] = xref
        by_page: dict[int, list[int]] = {}
        refs = []
        for n, f in enumerate(fields):
            page = pdf[f["p"]]
            x0, y0, x1, y1 = _rect(f, page.rect.height)
            common = (f"/Type /Annot /Subtype /Widget /F 4 /P {page.xref} 0 R /T (f{n:05d}) "
                      f"/Rect [{x0:.2f} {y0:.2f} {x1:.2f} {y1:.2f}] /MK << >> /Border [0 0 0]")
            if f["k"] == "check":
                body = (f"<< {common} /FT /Btn /V /Off /AS /Off "
                        f"/AP << /N << /Yes {aps['on']} 0 R /Off {aps['off']} 0 R >> >> >>")
            else:
                size = 0 if f["k"] == "area" else round(min(10.5, max(7.0, (y1 - y0) * 0.6)), 1)
                flags = " /Ff 4096" if f["k"] == "area" else ""
                body = f"<< {common} /FT /Tx /DA (/Helv {size} Tf {PEN_RGB} rg){flags} >>"
            xref = pdf.get_new_xref()
            pdf.update_object(xref, body)
            by_page.setdefault(f["p"], []).append(xref)
            refs.append(xref)
        for number, xrefs in by_page.items():
            page = pdf[number]
            kind, value = pdf.xref_get_key(page.xref, "Annots")
            existing = ""
            if kind == "array":
                existing = value.strip()[1:-1]
            elif kind == "xref":
                existing = pdf.xref_object(int(value.split()[0])).strip()[1:-1]
            annots = existing + " " + " ".join(f"{x} 0 R" for x in xrefs)
            pdf.xref_set_key(page.xref, "Annots", f"[{annots.strip()}]")
        form = pdf.get_new_xref()
        pdf.update_object(form, f"<< /Fields [{' '.join(f'{x} 0 R' for x in refs)}] /NeedAppearances true "
                                f"/DA (/Helv 0 Tf 0 g) /DR << /Font << /Helv {helv} 0 R >> >> >>")
        pdf.xref_set_key(pdf.pdf_catalog(), "AcroForm", f"{form} 0 R")
        tmp = pdf_path.with_suffix(".tmp.pdf")
        pdf.save(tmp, garbage=3, deflate=True)
    tmp.replace(pdf_path)
    return len(fields)


def count_fields(pdf_path: Path) -> int:
    with fitz.open(pdf_path) as pdf:
        return sum(1 for page in pdf for _ in page.widgets())


class FuneralBuilder:
    archetype = "funeral-planner"
    format = "pdf"
    name = PRODUCT_NAME
    pages = PAGES
    direct_download = True        # the PDFs themselves are the Etsy files (no Thank You PDF)

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        return {key: (layout.sample_dir if v.sample else layout.blank_dir) / v.file_name for key, v in VERSIONS.items()}

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / v.file_name for v in VERSIONS.values()]

    def expected_pages(self, path: Path) -> int:
        return SAMPLE_PAGE_COUNT if path.name == VERSIONS["sample"].file_name else PAGES

    def expected(self, folder: Path) -> SourceFiles:
        files = self.files(folder)
        layout = ProductFolder(folder)
        return SourceFiles(folder, files["blank"], files["sample"], layout.hero, layout.hero_full,
                           extras=(files["a4"], files["a5"], files["digital"]))

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        layout = ProductFolder(folder).create()
        files = self.files(folder)
        with PdfRenderer(config.brand) as renderer:
            for key, version in VERSIONS.items():
                pages = SAMPLE_PAGE_COUNT if version.sample else PAGES
                renderer.render(TEMPLATE, files[key], paper=version.paper, landscape=False, pages=pages,
                                size_in=page_size(version), prepare=PREPARE_JS, **template_context(version))
                result = renderer.prepared or {}
                if result.get("errors"):
                    raise PdfError(f"{files[key].name}: " + "; ".join(result["errors"][:12]))
                if version.digital:
                    n = add_form_fields(files[key], result["fields"])
                    log.info("Added %d form fields to %s", n, files[key].name)
                log.info("Built %s", files[key].name)
        layout.buyer_dir.mkdir(parents=True, exist_ok=True)
        for stale in layout.buyer_dir.iterdir():               # only the five Etsy files live here
            if stale.is_file() and stale.name not in {v.file_name for v in VERSIONS.values()}:
                stale.unlink()
        for key in VERSIONS:
            shutil.copy2(files[key], layout.buyer_dir / files[key].name)
        source = self.expected(folder)
        render_pdf_images(files["sample"], marker="My Funeral Wishes", canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def listing_content(self, year: int):
        from bot.generators.products.funeral_listing import listing_content
        return listing_content()


register(Archetype("funeral-planner", "pdf", "funeral / end of life planner (PDF)",
                   lambda t: bool(t & {"funeral", "death", "estate"}) or {"end", "life"} <= t
                   or bool("final" in t and t & {"wish", "wishe"}) or bool(t & {"legacy"} and t & {"planner", "binder"}),
                   lambda keyword: FuneralBuilder(),
                   core_words=frozenset({"funeral", "life", "death", "wish", "legacy", "estate", "emergency"}),
                   vocabulary=frozenset({"funeral", "planner", "end", "of", "life", "final", "wish", "death",
                                         "binder", "estate", "legacy", "emergency", "just", "in", "case",
                                         "wishe", "organizer", "workbook", "checklist", "what", "if", "when", "i",
                                         "die", "gone", "plan", "planning", "memorial", "obituary", "printable"}),
                   tag_ideas=("funeral planner", "end of life planner", "final wishes planner", "estate planner",
                              "emergency binder", "just in case binder", "death planner", "legacy planner",
                              "funeral planning", "when i die binder", "obituary template", "memorial planner",
                              "fillable pdf planner")))
