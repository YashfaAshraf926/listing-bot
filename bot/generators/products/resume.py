"""Resume & Cover Letter Template (docx), 3 color themes, US Letter + A4.

Pages (every file):
  1   1-page resume (sidebar layout)
  2-3 2-page resume (sidebar layout)
  4   ATS-friendly resume (single column, no tables)
  5   cover letter (business-letter spacing)
  6   references
  7   resume writing tips + action verbs (with /copy links to the other color
      themes once they are on Google Drive)
Blank = guidance text the buyer overwrites; Sample = a realistic fictional
person. Every version is printed through LibreOffice and must be exactly 7
pages (no overflow).
"""
from __future__ import annotations

import logging
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf as fitz
from docx.shared import Pt

from bot.config import AppConfig
from bot.generators.docx_gen import (
    A4, LETTER, DocPalette, DocStyle, add, add_bullet, add_hyperlink, borderless_table, bottom_rule, cell_margins,
    item_heading, min_row_height, new_document, save_docx, shade, start_new_page, usable_height_in, usable_width_in,
)
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.products import Archetype, register
from bot.generators.products.resume_content import ACTION_VERBS, BLANK, CHECKLIST, SAMPLE, TIPS, Reference, ResumeContent
from bot.generators.xlsx_gen import GeneratorError
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

PAGES = 7
PRODUCT_NAME = "Resume & Cover Letter Template"
GUIDE_TITLE = "Resume Writing Guide"
HEADER_IN = 1.08                 # height of the name/title/contact header (inches), measured in prints
SIDE_PAD_IN = 0.12               # sidebar top/bottom padding (added on top of the row height)
SAFETY_IN = 0.06                 # keeps full-height tables safely on their page
CARD_GAP_IN = 0.25               # space between the reference cards
CARD_PAD_SIDE_IN, CARD_PAD_TOP_IN, CARD_PAD_BOTTOM_IN = 0.28, 0.24, 0.2
REFERENCES_INTRO_IN = 0.95       # section heading + intro paragraph above the cards

THEMES = (
    DocPalette("Forest Green", "1F3D2B", "B7892F", "1E2A23", "6E6A60", "F6F1E7"),
    DocPalette("Navy", "1F2F4E", "B7892F", "1E2533", "626977", "EFF2F7"),
    DocPalette("Charcoal", "2E3236", "B7892F", "222426", "67676A", "F2F1EE"),
)
DEFAULT_THEME = THEMES[0]


NBSP = "\u00a0"


def one_line(text: str) -> str:
    """Keep a date range such as '2012 - 2016' on one line (non-breaking spaces around the dash)."""
    return text.replace(" \u2013 ", f"{NBSP}\u2013{NBSP}").replace(" - ", f"{NBSP}-{NBSP}")


@dataclass
class _Ctx:
    doc: object
    palette: DocPalette
    width: float
    body_h: float                      # height for a full-page table under the header


def _header(ctx: _Ctx, name: str, tagline: str, contact: str, *, new_page: bool) -> None:
    first = add(ctx.doc, name, DocStyle.NAME)
    if new_page:
        start_new_page(first)
    add(ctx.doc, tagline.upper(), DocStyle.TAGLINE)
    rule = add(ctx.doc, contact, DocStyle.CONTACT)
    bottom_rule(rule, ctx.palette.accent, size_eighths=12, space_pt=8)


def _section(container, title: str):
    return add(container, title.upper(), DocStyle.SECTION)


def _sidebar_table(ctx: _Ctx):
    """Full-height two-column layout: main column + shaded sidebar."""
    main_w, side_w = round(ctx.width * 0.64, 2), round(ctx.width * 0.36, 2)
    table = borderless_table(ctx.doc, [main_w, side_w])
    min_row_height(table.rows[0], ctx.body_h)
    main, side = table.rows[0].cells
    cell_margins(main, left=0, right=0.24, top=0.06)
    cell_margins(side, left=0.22, right=0.2, top=SIDE_PAD_IN, bottom=SIDE_PAD_IN)
    shade(side, ctx.palette.panel)
    return main, side, main_w - 0.24 - 0.06


def _jobs(cell, jobs, accent: str, tab_in: float) -> None:
    for job in jobs:
        item_heading(cell, job.title, one_line(job.dates), tab_in)
        add(cell, job.company, DocStyle.META)
        for bullet in job.bullets:
            add_bullet(cell, bullet, accent)


def _side_lists(cell, sections, accent: str) -> None:
    for title, items in sections:
        _section(cell, title)
        for item in items:
            add_bullet(cell, item, accent)


def _education(cell, education) -> None:
    _section(cell, "Education")
    for degree, school, years in education:
        add(cell, degree, DocStyle.ITEM)
        add(cell, school, DocStyle.META).paragraph_format.space_after = 0
        add(cell, one_line(years), DocStyle.META)


def _one_page_resume(ctx: _Ctx, c: ResumeContent) -> None:
    _header(ctx, c.name, c.tagline, c.contact, new_page=False)
    main, side, tab = _sidebar_table(ctx)
    _section(main, "Profile")
    add(main, c.profile, DocStyle.BODY)
    _section(main, "Experience")
    _jobs(main, c.jobs, ctx.palette.accent, tab)
    _section(main, "Selected Achievements")
    for item in c.achievements:
        add_bullet(main, item, ctx.palette.accent)
    _side_lists(side, (("Skills", c.skills), ("Tools", c.tools)), ctx.palette.accent)
    _education(side, c.education)
    _side_lists(side, (("Certifications", c.certifications), ("Languages", c.languages),
                       ("Interests", c.interests)), ctx.palette.accent)


def _two_page_resume(ctx: _Ctx, c: ResumeContent) -> None:
    _header(ctx, c.name, c.tagline, c.contact, new_page=True)
    main, side, tab = _sidebar_table(ctx)
    _section(main, "Professional Summary")
    add(main, c.profile_long, DocStyle.BODY)
    _section(main, "Experience")
    _jobs(main, c.jobs_long[:2], ctx.palette.accent, tab)
    _side_lists(side, (("Core Skills", c.skills), ("Tools", c.tools), ("Languages", c.languages),
                       ("Strengths", c.strengths)), ctx.palette.accent)
    # Page 2 of the 2-page resume
    _header(ctx, c.name, c.tagline, c.contact, new_page=True)
    main, side, tab = _sidebar_table(ctx)
    _section(main, "Experience (continued)")
    _jobs(main, c.jobs_long[2:], ctx.palette.accent, tab)
    _section(main, "Projects")
    for title, meta, text in c.projects:
        add(main, title, DocStyle.ITEM)
        add(main, one_line(meta), DocStyle.META)
        add(main, text, DocStyle.BODY)
    _education(side, c.education)
    _side_lists(side, (("Certifications", c.certifications), ("Awards", c.awards),
                       ("Volunteering", c.volunteering), ("Interests", c.interests)), ctx.palette.accent)


def _ats_resume(ctx: _Ctx, c: ResumeContent) -> None:
    """Single column, standard headings, no tables or shading: reads cleanly in applicant tracking systems."""
    _header(ctx, c.name, c.tagline, c.contact, new_page=True)
    _section(ctx.doc, "Summary")
    add(ctx.doc, c.summary_ats, DocStyle.BODY)
    _section(ctx.doc, "Skills")
    add(ctx.doc, ", ".join(c.skills + c.tools) + ".", DocStyle.BODY)
    _section(ctx.doc, "Experience")
    _jobs(ctx.doc, c.jobs, ctx.palette.accent, ctx.width - 0.05)
    _section(ctx.doc, "Education")
    for degree, school, years in c.education:
        add(ctx.doc, f"{degree}, {school}, {one_line(years)}", DocStyle.BODY)
    _section(ctx.doc, "Certifications")
    add(ctx.doc, ", ".join(c.certifications) + ".", DocStyle.BODY)
    _section(ctx.doc, "Selected Achievements")
    for item in c.achievements:
        add_bullet(ctx.doc, item, ctx.palette.accent)


def _cover_letter(ctx: _Ctx, c: ResumeContent) -> None:
    _header(ctx, c.name, c.tagline, c.contact, new_page=True)

    def letter(text, *, before=0.0, after=None, bold=False):
        paragraph = add(ctx.doc, text, DocStyle.LETTER)
        fmt = paragraph.paragraph_format                     # same left edge as the name and header
        fmt.space_before = Pt(before)
        if after is not None:
            fmt.space_after = Pt(after)
        for run in paragraph.runs:
            run.bold = bold or None
        return paragraph

    letter(c.letter_date, before=26, after=22)
    for i, line in enumerate(c.recipient):
        letter(line, after=0 if i < len(c.recipient) - 1 else 22)
    letter(c.subject, after=16, bold=True)
    letter(c.greeting, after=12)
    for paragraph in c.letter:
        letter(paragraph)
    letter(c.closing, before=4, after=40)                    # room for a handwritten signature
    letter(c.name, after=0, bold=True)
    letter(c.tagline, after=0)


def _references(ctx: _Ctx, c: ResumeContent) -> None:
    _header(ctx, c.name, c.tagline, c.contact, new_page=True)
    _section(ctx.doc, "Professional References")
    add(ctx.doc, c.references_intro, DocStyle.BODY)
    # 2x2 cards with a real gap: a 3x3 table whose middle column and row are empty spacers
    # (Google Docs ignores cell spacing, so the gap must be cells of its own)
    card_w = round((ctx.width - CARD_GAP_IN) / 2, 2)
    table = borderless_table(ctx.doc, [card_w, CARD_GAP_IN, card_w])
    spacer, bottom = table.add_row(), table.add_row()
    card_h = (ctx.body_h - REFERENCES_INTRO_IN - CARD_GAP_IN) / 2 - CARD_PAD_TOP_IN - CARD_PAD_BOTTOM_IN
    for row in (table.rows[0], bottom):
        min_row_height(row, card_h)
    min_row_height(spacer, CARD_GAP_IN)
    for row in table.rows:
        cell_margins(row.cells[1], left=0, right=0, top=0, bottom=0)
    for cell in spacer.cells:
        cell_margins(cell, left=0, right=0, top=0, bottom=0)
    cards = [table.rows[0].cells[0], table.rows[0].cells[2], bottom.cells[0], bottom.cells[2]]
    for cell, ref in zip(cards, c.references):
        cell_margins(cell, left=CARD_PAD_SIDE_IN, right=CARD_PAD_SIDE_IN, top=CARD_PAD_TOP_IN,
                     bottom=CARD_PAD_BOTTOM_IN)
        shade(cell, ctx.palette.panel)                       # every card the same
        for empty in [para for para in cell.paragraphs if not para.text]:
            empty._p.getparent().remove(empty._p)            # added rows start with one: text must start at the top
        _reference(cell, ref, ctx.palette.accent)


def _reference(cell, ref: Reference, accent: str) -> None:
    name = add(cell, ref.name, DocStyle.ITEM)
    name.paragraph_format.space_before = 0                   # text starts at the top of the card
    add(cell, ref.role, DocStyle.BODY).paragraph_format.space_after = 2
    add(cell, ref.relation, DocStyle.META)
    for label, value in (("Phone", ref.phone), ("Email", ref.email)):
        add(cell, value, DocStyle.BODY, bold_prefix=f"{label}:  ").paragraph_format.space_after = 2
    _section(cell, "Can speak to")
    for topic in ref.topics:
        add_bullet(cell, topic, accent)


def _guide(ctx: _Ctx, theme_links: dict[str, str]) -> None:
    _header(ctx, GUIDE_TITLE, "Tips & action verbs", "Read this page, then delete it before you send your resume.",
            new_page=True)
    main, side, _tab = _sidebar_table(ctx)
    _section(main, "Resume Writing Tips")
    for i, (title, text) in enumerate(TIPS, 1):
        add(main, text, DocStyle.BODY, bold_prefix=f"{i}. {title}:  ").paragraph_format.space_after = 7
    _section(main, "Before You Send")
    for item in CHECKLIST:
        add_bullet(main, item, ctx.palette.accent)
    if theme_links:
        _section(main, "More Color Themes")
        line = add(main, "Make your own copy of this template in ", DocStyle.BODY)
        for i, (theme, url) in enumerate(theme_links.items()):
            if i:
                line.add_run(" or ")
            add_hyperlink(line, theme, url, ctx.palette.primary)
        line.add_run(".")
    _section(side, "Action Verbs")
    for group, verbs in ACTION_VERBS:
        add(side, group, DocStyle.ITEM).paragraph_format.space_before = 6
        add(side, ", ".join(verbs), DocStyle.BODY)


def build_document(content: ResumeContent, palette: DocPalette, page: str, theme_links: dict[str, str] | None = None):
    doc = new_document(palette, page, margin_in=0.6)
    ctx = _Ctx(doc, palette, usable_width_in(doc), usable_height_in(doc) - HEADER_IN - 2 * SIDE_PAD_IN - SAFETY_IN)
    _one_page_resume(ctx, content)
    _two_page_resume(ctx, content)
    _ats_resume(ctx, content)
    _cover_letter(ctx, content)
    _references(ctx, content)
    _guide(ctx, theme_links or {})
    return doc


def pdf_page_count(path: Path) -> int:
    with fitz.open(path) as pdf:
        return len(pdf)


def theme_slug(theme: DocPalette) -> str:
    return theme.name.lower().replace(" ", "-")


@dataclass
class ResumeBuilder:
    archetype: str = "resume"
    format: str = "docx"
    name: str = PRODUCT_NAME
    themes: tuple[DocPalette, ...] = field(default=THEMES)
    pages: int = PAGES               # also checked in Google Docs' own PDF after upload

    def _file(self, folder: Path, theme: DocPalette, kind: str, size: str) -> Path:
        layout = ProductFolder(folder)
        base = layout.sample_dir if kind == "Sample" else layout.blank_dir
        return base / f"{self.name} - {theme.name} - {kind} ({size}).docx"

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The buyer files that become Google Docs (US Letter, one per theme), default theme first."""
        return {t.name: self._file(folder, t, "Blank", "US Letter") for t in self.themes}

    def preview(self, folder: Path, theme: DocPalette) -> Path:
        """Sample in another theme, for listing images only (not a deliverable)."""
        return ProductFolder(folder).work / "previews" / f"Sample - {theme.name}.docx"

    def expected(self, folder: Path) -> SourceFiles:
        default = DEFAULT_THEME
        extras = [self._file(folder, t, "Blank", "US Letter") for t in self.themes if t != default]
        extras += [self._file(folder, t, "Blank", "A4") for t in self.themes]
        previews = {f"sample_{theme_slug(t)}": self.preview(folder, t) for t in self.themes if t != default}
        layout = ProductFolder(folder)
        return SourceFiles(folder, self._file(folder, default, "Blank", "US Letter"),
                           self._file(folder, default, "Sample", "US Letter"), layout.hero,
                           layout.hero_full, extras=tuple(extras), previews=previews)

    def _write_blanks(self, folder: Path, links: dict[str, dict[str, str]]) -> list[Path]:
        written = []
        for theme in self.themes:
            for page, size in ((LETTER, "US Letter"), (A4, "A4")):
                path = self._file(folder, theme, "Blank", size)
                save_docx(build_document(BLANK, theme, page, links.get(theme.name)), path)
                written.append(path)
        return written

    def relink(self, folder: Path, copy_links: dict[str, str], office: LibreOffice) -> list[Path]:
        """Rewrite the blank files so each guide page links to the other themes' /copy pages."""
        links = {t.name: {o.name: copy_links[o.name] for o in self.themes if o != t and o.name in copy_links}
                 for t in self.themes}
        written = self._write_blanks(folder, links)
        self._verify(written, office, folder)
        return written

    def _verify(self, paths, office: LibreOffice, folder: Path) -> dict[Path, bytes]:
        pdfs = {}
        with tempfile.TemporaryDirectory(dir=folder, prefix=".pdf_") as tmp:
            for i, path in enumerate(paths):
                pdf = office.convert(path, Path(tmp) / str(i), "pdf")
                pages = pdf_page_count(pdf)
                if pages != PAGES:
                    raise GeneratorError(f"{path.name} prints on {pages} pages instead of {PAGES}; "
                                         "a page overflows. Shorten the content.")
                pdfs[path] = pdf.read_bytes()
        return pdfs

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        ProductFolder(folder).create()
        source = self.expected(folder)
        written = self._write_blanks(folder, {})
        save_docx(build_document(SAMPLE, DEFAULT_THEME, LETTER), source.sample)
        for theme in self.themes:
            if theme != DEFAULT_THEME:
                save_docx(build_document(SAMPLE, theme, LETTER), self.preview(folder, theme))
        log.info("Built %s (%d themes, Blank + Sample, US Letter + A4)", self.name, len(self.themes))
        pdfs = self._verify([*written, source.sample, *source.previews.values()], office, folder)
        sample_pdf = ProductFolder(folder).work / "sample.pdf"
        sample_pdf.parent.mkdir(parents=True, exist_ok=True)
        sample_pdf.write_bytes(pdfs[source.sample])
        render_pdf_images(sample_pdf, marker=SAMPLE.profile[:40], canvas_colour=config.brand.canvas, images=[
            HeroImage(source.hero, config.hero.full_width_px, trim=False, aspect=config.hero.aspect),
            HeroImage(source.hero_full, config.hero.full_width_px, trim=False),
        ])
        return source

    def listing_content(self, year: int):
        from bot.generators.products.resume_listing import listing_content
        return listing_content(year)


register(Archetype("resume", "docx", "resume / CV / cover letter (Word)",
                   lambda t: bool(t & {"resume", "cv"}) or {"cover", "letter"} <= t,
                   lambda keyword: ResumeBuilder(),
                   core_words=frozenset({"resume", "cv", "cover"}),
                   vocabulary=frozenset({"resume", "cv", "cover", "letter", "reference", "ats", "creative",
                                         "elegant", "job", "application"}),
                   tag_ideas=("resume template", "cover letter", "cv template", "modern resume", "word resume",
                              "google docs resume", "references page", "resume and cover", "job application",
                              "professional resume", "simple resume", "one page resume", "resume word",
                              "two page resume", "ats resume")))
