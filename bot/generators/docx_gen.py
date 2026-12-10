"""Reusable Word (.docx) building blocks in the brand style (PRD 7.1 / 7.3).

Real paragraph styles (so buyers can restyle everything at once), editable
text only (no images of text), fonts that exist in Word and Google Docs
(Georgia + Arial), colors from a DocPalette (brand or a color theme).
Only features that survive conversion to Google Docs are used: headings are
typed in capitals (Docs ignores "all caps" and letter spacing), layouts are
borderless tables with cell shading, rules are paragraph borders.
"""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from bot.config import BrandConfig

LETTER, A4 = "letter", "a4"
PAGE_SIZES = {LETTER: (Inches(8.5), Inches(11)), A4: (Inches(8.27), Inches(11.69))}
HEADING_FONT, BODY_FONT = "Georgia", "Arial"


class DocxError(Exception):
    """A Word document could not be built or saved."""


def _rgb(hex_colour: str) -> RGBColor:
    return RGBColor.from_string(hex_colour.upper())


@dataclass(frozen=True)
class DocPalette:
    """Colors of one document theme."""

    name: str
    primary: str          # name, section headings
    accent: str           # tagline, rules, bullets
    ink: str              # body text
    muted: str            # meta text
    panel: str            # sidebar / card shading

    @classmethod
    def from_brand(cls, brand: BrandConfig, name: str = "Brand") -> "DocPalette":
        return cls(name, brand.primary, brand.accent, brand.ink, brand.muted, brand.canvas)


@dataclass(frozen=True)
class DocStyle:
    """Names of the paragraph styles every generated document gets."""

    NAME = "Doc Name"
    TAGLINE = "Doc Tagline"
    CONTACT = "Doc Contact"
    SECTION = "Doc Section"
    ITEM = "Doc Item Title"
    META = "Doc Item Meta"
    BODY = "Doc Body"
    BULLET = "Doc Bullet"
    SMALL = "Doc Small"
    LETTER = "Doc Letter"


def new_document(palette: DocPalette, page: str = LETTER, margin_in: float = 0.6) -> Document:
    """Empty document with the page size, margins and brand styles in `palette` colors."""
    if page not in PAGE_SIZES:
        raise DocxError(f"Unknown page size '{page}'")
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width, section.page_height = PAGE_SIZES[page]
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Inches(margin_in))
    _define_styles(doc, palette)
    return doc


def usable_height_in(doc) -> float:
    section = doc.sections[0]
    return (section.page_height - section.top_margin - section.bottom_margin) / 914400


def usable_width_in(doc) -> float:
    section = doc.sections[0]
    return (section.page_width - section.left_margin - section.right_margin) / 914400


def _paragraph_style(doc, name: str, *, font: str, size: float, colour: str, bold=False, italic=False,
                     space_before=0.0, space_after=4.0, line=1.15, caps=False, tracking=0):
    styles = doc.styles
    style = styles[name] if name in [s.name for s in styles] else styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = styles["Normal"]
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.all_caps = caps
    style.font.color.rgb = _rgb(colour)
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), font)
    if tracking:
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:val"), str(int(tracking * 20)))
        rpr.append(spacing)
    fmt = style.paragraph_format
    fmt.space_before, fmt.space_after, fmt.line_spacing = Pt(space_before), Pt(space_after), line
    return style


def _define_styles(doc, palette: DocPalette) -> None:
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = BODY_FONT, Pt(10)
    normal.font.color.rgb = _rgb(palette.ink)
    S, c = DocStyle, palette
    _paragraph_style(doc, S.NAME, font=HEADING_FONT, size=30, colour=c.primary, bold=True, space_after=2, line=1.0)
    _paragraph_style(doc, S.TAGLINE, font=BODY_FONT, size=10.5, colour=c.accent, bold=True, space_after=6)
    _paragraph_style(doc, S.CONTACT, font=BODY_FONT, size=9, colour=c.muted, space_after=0)
    _paragraph_style(doc, S.SECTION, font=BODY_FONT, size=10, colour=c.primary, bold=True,
                     space_before=14, space_after=6)
    _paragraph_style(doc, S.ITEM, font=HEADING_FONT, size=12, colour=c.ink, bold=True, space_before=7,
                     space_after=0)
    _paragraph_style(doc, S.META, font=BODY_FONT, size=9, colour=c.muted, italic=True, space_after=3)
    _paragraph_style(doc, S.BODY, font=BODY_FONT, size=10, colour=c.ink, space_after=5, line=1.25)
    bullet = _paragraph_style(doc, S.BULLET, font=BODY_FONT, size=10, colour=c.ink, space_after=3, line=1.2)
    bullet.paragraph_format.left_indent = Inches(0.18)
    bullet.paragraph_format.first_line_indent = Inches(-0.14)
    _paragraph_style(doc, S.SMALL, font=BODY_FONT, size=9, colour=c.muted, space_after=2)
    _paragraph_style(doc, S.LETTER, font=BODY_FONT, size=10.5, colour=c.ink, space_after=12, line=1.35)


def bottom_rule(paragraph, colour: str, size_eighths: int = 8, space_pt: int = 4) -> None:
    """A colored line under a paragraph (paragraph border, editable in Word and Docs)."""
    ppr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("w:val", "single"), ("w:sz", str(size_eighths)), ("w:space", str(space_pt)),
                       ("w:color", colour)):
        bottom.set(qn(key), value)
    borders.append(bottom)
    ppr.append(borders)


def add(container, text: str, style: str, *, bold_prefix: str | None = None):
    """Paragraph in `style`; an optional bold lead-in (e.g. 'Skills: ')."""
    paragraph = container.add_paragraph(style=style)
    if bold_prefix:
        lead = paragraph.add_run(bold_prefix)
        lead.bold = True
    paragraph.add_run(text)
    return paragraph


def add_bullet(container, text: str, colour: str):
    """Bullet as a real paragraph with a gold dot (survives Google Docs conversion)."""
    paragraph = container.add_paragraph(style=DocStyle.BULLET)
    dot = paragraph.add_run("•  ")
    dot.font.color.rgb = _rgb(colour)
    dot.bold = True
    paragraph.add_run(text)
    return paragraph


def item_heading(container, title: str, right_text: str, width_in: float):
    """Bold item title with right-aligned text (e.g. job title ... dates) on one line."""
    paragraph = container.add_paragraph(style=DocStyle.ITEM)
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(width_in), WD_TAB_ALIGNMENT.RIGHT)
    paragraph.add_run(title)
    if right_text:
        right = paragraph.add_run("\t" + right_text)
        right.font.name, right.font.size, right.bold = BODY_FONT, Pt(9), False
    return paragraph


def min_row_height(row, height_in: float) -> None:
    """Row at least `height_in` tall (lets a shaded sidebar run to the bottom of the page)."""
    tr_pr = row._tr.get_or_add_trPr()
    height = OxmlElement("w:trHeight")
    height.set(qn("w:val"), str(int(height_in * 1440)))
    height.set(qn("w:hRule"), "atLeast")
    tr_pr.append(height)


def start_new_page(paragraph) -> None:
    """Start this paragraph on a new page (no empty page-break paragraph that could spill)."""
    paragraph.paragraph_format.page_break_before = True


def add_hyperlink(paragraph, text: str, url: str, colour: str, *, bold: bool = True):
    """Clickable link (kept by Word, Google Docs and PDF export)."""
    part = paragraph.part
    rel_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                            is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    for tag, attrs in (("w:color", {"w:val": colour}), ("w:u", {"w:val": "single"})):
        element = OxmlElement(tag)
        for key, value in attrs.items():
            element.set(qn(key), value)
        props.append(element)
    if bold:
        props.append(OxmlElement("w:b"))
    run.append(props)
    text_el = OxmlElement("w:t")
    text_el.text = text
    run.append(text_el)
    link.append(run)
    paragraph._p.append(link)
    return paragraph


def borderless_table(doc, widths_in: list[float]):
    """Layout table without borders (columns for a sidebar/main layout)."""
    table = doc.add_table(rows=1, cols=len(widths_in))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)
    # Widths at grid and cell level: Word reads cells, LibreOffice and Google Docs read the grid
    for column, width in zip(table.columns, widths_in):
        column.width = Inches(width)
    for cell, width in zip(table.rows[0].cells, widths_in):
        cell.width = Inches(width)
        cell.paragraphs[0]._p.getparent().remove(cell.paragraphs[0]._p)   # start empty
    return table


def shade(cell, colour: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    fill = OxmlElement("w:shd")
    for key, value in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", colour)):
        fill.set(qn(key), value)
    tc_pr.append(fill)


def cell_valign(cell, value: str = "center") -> None:
    """Vertical alignment of a table cell's content: top, center or bottom."""
    tc_pr = cell._tc.get_or_add_tcPr()
    align = OxmlElement("w:vAlign")
    align.set(qn("w:val"), value)
    tc_pr.append(align)


def cell_margins(cell, *, left: float, right: float, top: float = 0.1, bottom: float = 0.1) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = OxmlElement("w:tcMar")
    for edge, value in (("left", left), ("right", right), ("top", top), ("bottom", bottom)):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:w"), str(int(value * 1440)))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tc_pr.append(margins)


def page_break(doc) -> None:
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def fill_empty_cells(doc) -> int:
    """Give every table cell at least one paragraph (required by the Word format; without it
    LibreOffice and Google Docs can lay a row out wrongly, e.g. an empty spacer cell)."""
    added = 0
    for tc in doc.element.body.iter(qn("w:tc")):
        if tc.find(qn("w:p")) is None:
            tc.append(OxmlElement("w:p"))
            added += 1
    return added


def save_docx(doc, path: Path) -> Path:
    """Atomic save: a crash never leaves a half-written file."""
    fill_empty_cells(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=".docx")
    os.close(fd)
    try:
        doc.save(tmp)
        os.replace(tmp, path)
    except PermissionError as exc:
        raise DocxError(f"Could not write '{path.name}'. If it is open in Word, close it and run again.") from exc
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path
