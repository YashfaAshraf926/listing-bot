"""Cute Desk Calendar 2027: 82 pages in US Letter, A4, 5x7 and 4x6 (print PDFs) and an editable Google Slides deck
per size.

* Print PDFs (template printables/deskcal/calendar.html): Blank (the buyer's calendar) and Sample (a few typed plans,
  for the listing images). 3 styles x (cover + 12 months) x Sunday + Monday start, 2 year-at-a-glance pages,
  important dates and notes. Desk sizes print the card at its own size (5 x 7 or 4 x 6 in paper or card stock).
* Google Slides (.pptx, converted on upload; the buyer gets a /copy link per size): one slide per page, the page
  printed in "slides" mode as the slide's picture and every field (month names, the year, holidays, a box in every
  day for plans, the important dates and notes) a real text box at its measured position, font, size and color.

The calendar has Google files, so the Etsy download is the Thank You PDF (4 /copy buttons) + the 4 print PDFs.
"""
from __future__ import annotations

import io
import logging
import re
import shutil
from pathlib import Path

import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import deskcal_art as da
from bot.generators.products import deskcal_content as dc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TEMPLATE = "printables/deskcal/calendar.html"
LABELS = {"letter": "US-Letter", "a4": "A4", "5x7": "5x7", "4x6": "4x6"}
SLIDE_DPI = 150
FAMILIES = {"Script": "Pinyon Script", "Sans": "Jost"}
HERO_PAGE = "full-sun-jan"


def print_name(paper: dc.Paper, sample: bool = False) -> str:
    return f"{dc.STEM}-{'Sample-' if sample else ''}{LABELS[paper.key]}.pdf"


def slides_name(paper: dc.Paper) -> str:
    return f"{dc.STEM}-Google-Slides-{LABELS[paper.key]}.pptx"


def page_count() -> int:
    return len(dc.PAGES)


def marker(key: str) -> str:
    return dc.BY_KEY[key].marker


def numbers(paper: dc.Paper) -> dict:
    """Every size (inches) and font size (pt) of one paper. Letter = 1.0; the others scale with the paper."""
    w, h = paper.w, paper.h
    s = min(w / 8.5, h / 11)
    m = round(max(0.24, 0.5 * s), 3)
    num, dow, ev, hol = max(7.0, 12 * s), max(5.5, 8 * s), max(5.5, 7.5 * s), max(5.5, 6.8 * s)
    lst = max(5.8, 7 * s)
    list_h = round(lst * 1.3 * 3 / 72 + 0.02, 3) if paper.desk else 0.0
    year = max(7.0, 11 * s)
    full_title = 54 * s
    full_title_h = round((full_title * 1.3 + year * 1.6) / 72, 3)          # the year above the month name
    full_title_top = round(0.405 * h - year * 1.6 / 72, 3)
    full_grid_top = round(full_title_top + full_title_h + 0.01 * h, 3)
    full_grid_h = round(h - m - (list_h + 0.06 if paper.desk else 0) - full_grid_top, 3)
    min_title, min_year = 30 * s, 32 * s
    min_head = (min_title * 1.2 + min_year * 1.4) / 72
    min_art_h = round(0.16 * h, 3)
    note_lh = round(max(0.2, 0.3 * s), 3)
    min_note_lines = 0 if paper.desk else 3
    min_notes_block = 0.0 if paper.desk else dow * 1.9 / 72 + min_note_lines * note_lh
    min_grid_top = round(m * 0.8 + max(min_art_h, min_head) + 0.025 * h, 3)
    min_grid_h = round(h - m - (list_h + 0.06 if paper.desk else min_notes_block + 0.18) - min_grid_top, 3)
    fl_x, fl_top, fl_bottom = round(m * 1.35, 3), round(0.13 * h, 3), round(0.06 * h, 3)
    fl_pad = round(0.3 * s + 0.04, 3)
    fl_title = 46 * s
    fl_title_block = (fl_title * 1.3 + year * 1.45) / 72
    fl_grid_top = round(fl_top + fl_pad + fl_title_block + 0.012 * h, 3)
    fl_grid_h = round(h - fl_bottom - fl_pad - (list_h + 0.04 if paper.desk else 0) - fl_grid_top, 3)
    page_title = 36 * s
    head = m * 0.8 + page_title * 1.35 / 72
    mini_name = max(6.0, 9 * s)
    box_lh = round(max(0.17, 0.27 * s), 3)
    return dict(
        s=s, m=m, num=num, dow=dow, ev=ev, hol=hol, list=lst, list_h=list_h, year=year,
        cell_pad=max(2.5, 5 * s), ev_h=round(ev * 2.4 / 72, 3), radius=8 * s, grid_pad=4 * s,
        full_title=full_title, full_title_top=full_title_top, full_title_h=full_title_h,
        full_grid_top=full_grid_top, full_grid_h=full_grid_h,
        min_title=min_title, min_year=min_year, min_title_top=round(m * 0.8, 3), min_art_h=min_art_h,
        min_grid_top=min_grid_top, min_grid_h=min_grid_h, min_note_lines=min_note_lines, note_lh=note_lh,
        min_notes_top=round(min_grid_top + min_grid_h + 0.18, 3),
        fl_x=fl_x, fl_top=fl_top, fl_bottom=fl_bottom, fl_pad=fl_pad, fl_title=fl_title,
        fl_grid_top=fl_grid_top, fl_grid_h=fl_grid_h,
        cv_top=round(0.07 * h, 3), cv_kick=max(6.5, 10 * s), cv_year=64 * s, cv_script=34 * s, cv_gap=round(0.03 * h, 3),
        rule=round(1.2 * s, 3), page_title=page_title, head=round(head, 3),
        mini_name=mini_name, mini_num=max(5.5, 8.5 * s), mini_pad=round(0.1 * s + 0.03, 3),
        box_head=round(mini_name * 2.1 / 72, 3), box_lh=box_lh,
        notes_top=round(head + 0.15, 3), notes_lines=int((h - m - head - 0.15) / note_lh))


def fit(ratio: float, x: float, y: float, w: float, h: float, align: str = "center") -> dict:
    """The largest box of `ratio` (w / h) inside x, y, w, h: centered (or right-aligned, top)."""
    bw = min(w, h * ratio)
    bh = bw / ratio
    bx = x + (w - bw) if align == "right" else x + (w - bw) / 2
    by = y if align == "right" else y + (h - bh) / 2
    return dict(x=round(bx, 3), y=round(by, 3), w=round(bw, 3), h=round(bh, 3))


def page_data(paper: dc.Paper, mode: str, ratios: dict[str, float]) -> list[dict]:
    g = numbers(paper)
    w, h, m = paper.w, paper.h, g["m"]
    sample = mode == "sample"
    out = []
    for p in dc.PAGES:
        tone = p.tone
        r = ratios[tone.key]
        d = dict(key=p.key, kind=p.kind, style=p.style, marker=p.marker, tint=tone.tint, deep=tone.deep,
                 name=tone.name, art=tone.key, dows=dc.weekdays(p.first),
                 week_label=next(lab for f, _k, lab in dc.WEEK_STARTS if f == p.first), notes="")
        if p.kind == "month":
            d["weeks"] = dc.month_weeks(p.month, p.first, sample)
            d["hols"] = dc.month_holidays(p.month)
            d["art_box_full"] = fit(r, m, m * 0.7, w - 2 * m, g["full_title_top"] - m * 0.7 - 0.01 * h)
            d["art_box_min"] = fit(r, m, m * 0.8, 0.42 * (w - 2 * m), g["min_art_h"], align="right")
            d["art_box_min"]["x"] = round(w - m - d["art_box_min"]["w"], 3)
        elif p.kind == "cover":
            text_h = (g["cv_kick"] * 1.6 + g["cv_year"] * 1.45 + g["cv_script"] * 1.35) / 72
            top = g["cv_top"] + text_h + 0.02 * h
            d["art_box_full"] = fit(r, m, top, w - 2 * m, h - m * 1.7 - top)
            block = 0.42 * h + g["cv_gap"] + (g["cv_year"] * 1.4 + g["cv_kick"] * 3.2) / 72   # art + title, centered
            d["art_box_min"] = fit(r, m, (h - block) / 2, w - 2 * m, 0.42 * h)
        if p.kind in ("month", "cover"):
            fw = 0.6 * w
            d["art_box_floral"] = dict(x=round(-0.07 * w, 3), y=round(-0.03 * h, 3), w=round(fw, 3), h=round(fw / r, 3))
        if p.kind == "yag":
            d["minis"] = minis(paper, g, p.first)
        if p.kind == "dates":
            d["boxes"] = date_boxes(paper, g, sample)
        if p.kind == "notes":
            ah = g["page_title"] * 1.35 / 72
            d["art_box_notes"] = fit(r, w - m - 0.3 * w, m * 0.55, 0.3 * w, ah + 0.1, align="right")
            d["art_box_notes"]["x"] = round(w - m - d["art_box_notes"]["w"], 3)
        out.append(d)
    return out


def _grid_boxes(paper: dc.Paper, g: dict, cols: int, rows: int, top: float, bottom: float) -> list[tuple]:
    gap = round(0.1 * g["s"] + 0.05, 3)
    bw = (paper.w - 2 * g["m"] - (cols - 1) * gap) / cols
    bh = (paper.h - top - bottom - (rows - 1) * gap) / rows
    return [(round(g["m"] + c * (bw + gap), 3), round(top + r * (bh + gap), 3), round(bw, 3), round(bh, 3))
            for r in range(rows) for c in range(cols)]


def minis(paper: dc.Paper, g: dict, first: int) -> list[dict]:
    import calendar as pycal
    fed = {(d.month, d.day) for d, (_n, f) in dc.holidays().items() if f}
    boxes = _grid_boxes(paper, g, 3, 4, g["head"] + 0.15, g["m"] + 0.28)
    out = []
    for (x, y, bw, bh), t in zip(boxes, dc.MONTHS):
        month = dc.MONTHS.index(t) + 1
        weeks = pycal.Calendar(firstweekday=first).monthdayscalendar(dc.YEAR, month)
        weeks += [[0] * 7] * (6 - len(weeks))
        out.append(dict(x=x, y=y, w=bw, h=bh, name=t.name, tint=t.tint, deep=t.deep,
                        weeks=[[(d, (month, d) in fed) for d in wk] for wk in weeks]))
    return out


def date_boxes(paper: dc.Paper, g: dict, sample: bool) -> list[dict]:
    cols, rows = (2, 6) if paper.desk else (3, 4)
    out = []
    for (x, y, bw, bh), t in zip(_grid_boxes(paper, g, cols, rows, g["head"] + 0.15, g["m"]), dc.MONTHS):
        month = dc.MONTHS.index(t) + 1
        lines = max(1, int((bh - g["box_head"] - 0.06) / g["box_lh"]))
        text = "\n".join(dc.SAMPLE_DATES.get(month, ())) if sample else ""
        out.append(dict(x=x, y=y, w=bw, h=bh, name=t.name, tint=t.tint, deep=t.deep, lines=lines, text=text))
    return out


def context(paper: dc.Paper, mode: str, title: str, art: dict[str, Path]) -> dict:
    return dict(title=title, mode=mode, paper=paper, year=dc.YEAR, fonts=FONTS_DIR.resolve().as_uri(),
                font_files=dc.FONTS, art={k: v.resolve().as_uri() for k, v in art.items()},
                c=dict(ink=dc.INK, muted=dc.MUTED, white=dc.PAPER_WHITE, line=dc.LINE), cover=dc.COVER,
                g=numbers(paper), pages=page_data(paper, mode, da.ratios(art)))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def render_html(paper: dc.Paper, mode: str, art: dict[str, Path]) -> str:
    label = {"blank": "", "sample": " (example)", "slides": ""}[mode]
    return _env().get_template(TEMPLATE).render(**context(paper, mode, f"{dc.PRODUCT_NAME}{label}, {paper.label}", art))


# ---------------------------------------------------------------- Google Slides deck
def _rgb(css: str) -> tuple[int, int, int]:
    m = re.findall(r"[\d.]+", css)
    return tuple(int(float(v)) for v in m[:3]) if len(m) >= 3 else (58, 52, 51)


def measure_fields(browser, html: str, tmp: Path) -> list[dict]:
    src = tmp / "measure.html"
    src.write_text(html, encoding="utf-8")
    page = browser.new_page()
    try:
        page.goto(src.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        return page.evaluate("window.zvFields()")
    finally:
        page.close()


def write_slides(path: Path, paper: dc.Paper, background_pdf: Path, fields: list[dict]) -> int:
    """One slide per page: the page picture, then a text box on every editable field."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.util import Emu, Pt

    emu = 914400
    deck = Presentation()
    deck.slide_width, deck.slide_height = Emu(round(paper.w * emu)), Emu(round(paper.h * emu))
    blank = deck.slide_layouts[6]
    align = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "end": PP_ALIGN.RIGHT}
    n = 0
    with fitz.open(background_pdf) as pdf:
        for i, pg in enumerate(pdf):
            slide = deck.slides.add_slide(blank)
            jpg = io.BytesIO(pg.get_pixmap(dpi=SLIDE_DPI).tobytes("jpeg", jpg_quality=84))
            slide.shapes.add_picture(jpg, 0, 0, deck.slide_width, deck.slide_height)
            for fld in (f for f in fields if f["page"] == i):
                box = slide.shapes.add_textbox(Emu(round(fld["x"] * emu)), Emu(round(fld["y"] * emu)),
                                               Emu(round(fld["w"] * emu)), Emu(round(fld["h"] * emu)))
                tf = box.text_frame
                tf.word_wrap = True
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.vertical_anchor = MSO_ANCHOR.TOP
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                family = FAMILIES.get(fld["family"].split(",")[0].strip().strip('"'), "Jost")
                text = (fld["text"] or "").upper() if fld.get("upper") else (fld["text"] or "")
                for k, line in enumerate(text.split("\n")):
                    para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                    para.alignment = align.get(fld["align"], PP_ALIGN.LEFT)
                    if fld["line"]:
                        para.line_spacing = Pt(fld["line"])
                    run = para.add_run()
                    run.text = line
                    run.font.name = family
                    run.font.size = Pt(round(fld["size"] * 2) / 2)
                    run.font.bold = int(fld["weight"]) >= 600
                    run.font.color.rgb = RGBColor(*_rgb(fld["color"]))
                    if fld.get("spacing"):                     # letter spacing, in 1/100 pt
                        run.font._element.set("spc", str(round(fld["spacing"] * 0.75 * 100)))
            n = i + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    deck.save(path)
    return n


class DeskCalendarBuilder:
    archetype = "cute-desk-calendar"
    format = "suite"                           # the decks become Google Slides at the Drive step
    name = dc.PRODUCT_NAME
    convert_sample = False
    thank_you_name = "Thank-You-For-Purchase.pdf"
    slides_fonts = dc.SLIDES_FONTS
    type_label = "Desk calendar: printable PDF (US Letter, A4, 5x7, 4x6) + editable Google Slides"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() in (".pdf", ".pptx") and path.name.startswith(dc.STEM) else None

    def buyer_files(self, folder: Path) -> list[Path]:
        layout = ProductFolder(folder)
        return [layout.buyer_dir / print_name(p) for p in dc.PAPERS]

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in dc.PAPERS:
            out[f"print_{paper.key}"] = layout.blank_dir / print_name(paper)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, sample=True)
            out[f"slides_{paper.key}"] = layout.blank_dir / slides_name(paper)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        f = self.files(folder)
        return {p.label: f[f"slides_{p.key}"] for p in dc.PAPERS}

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_letter", "sample_letter"))
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full, extras=extras,
                           previews={f"sample_{k}": self.preview_file(folder, k) for k in ("5x7", "4x6")})

    def preview_file(self, folder: Path, key: str) -> Path:
        """Render-only copy of a desk-size Sample (the listing images show the desk cards)."""
        return ProductFolder(folder).work / "previews" / f"sample-{key}.pdf"

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        import tempfile

        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = da.prepare()
        errors: list[str] = []
        work = ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        with PdfRenderer(config.brand) as renderer, tempfile.TemporaryDirectory(dir=work, prefix=".slides_") as tmp:
            for paper in dc.PAPERS:
                sizes = [(paper.w, paper.h)] * page_count()
                for mode, key in (("blank", f"print_{paper.key}"), ("sample", f"sample_{paper.key}")):
                    errors += [f"{f[key].name}: {e}" for e in print_pdf(renderer.browser, render_html(paper, mode, art),
                                                                       f[key], sizes)]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
                html = render_html(paper, "slides", art)
                background = Path(tmp) / f"slides_{paper.key}.pdf"
                errors += [f"slides {paper.label}: {e}" for e in print_pdf(renderer.browser, html, background, sizes)]
                fields = measure_fields(renderer.browser, html, Path(tmp))
                count = write_slides(f[f"slides_{paper.key}"], paper, background, fields)
                log.info("Built %s (%d slides, %d text boxes)", f[f"slides_{paper.key}"].name, count, len(fields))
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._buyer_folder(folder, f)
        for k in ("5x7", "4x6"):
            preview = self.preview_file(folder, k)
            preview.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f[f"sample_{k}"], preview)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker(HERO_PAGE), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The 4 print PDFs go to the Etsy download (the Drive step adds the Thank You PDF: 5 files)."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        keep = {print_name(p) for p in dc.PAPERS} | {self.thank_you_name}
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in keep:
                stale.unlink()
        for paper in dc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))

    def thank_you_page(self, copy_links: dict[str, str]):
        """Page 2 of the Thank You PDF: one Google Slides button per size (keys of theme_blanks)."""
        from bot.thankyou import LinkButton, LinksPage
        missing = [p.label for p in dc.PAPERS if p.label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        details = {"letter": "8.5 x 11 in", "a4": "210 x 297 mm", "5x7": "5 x 7 in desk card",
                   "4x6": "4 x 6 in desk card"}
        buttons = tuple(LinkButton(f"Google Slides, {p.label}", details[p.key], copy_links[p.label]) for p in dc.PAPERS)
        return LinksPage(title="Your 2027 Calendar",
                         intro="Click a button, then “Make a copy”: your copy opens in Google Slides.",
                         columns=(("Full page", buttons[:2]), ("Desk size", buttons[2:])),
                         note=f"The print-ready PDFs ({page_count()} pages, 4 sizes) are in your Etsy download.",
                         accent=tuple(int(dc.COVER.deep[i:i + 2], 16) / 255 for i in (0, 2, 4)))

    def listing_content(self, year: int):
        from bot.generators.products.deskcal_listing import listing_content
        return listing_content()


register(Archetype("cute-desk-calendar", "pdf", "desk calendar (printable PDF + Google Slides, 3 styles)",
                   lambda t: "calendar" in t and "desk" in t,
                   lambda keyword: DeskCalendarBuilder(),
                   core_words=frozenset({"calendar"}),
                   vocabulary=frozenset({"cute", "desk", "calendar", "2027", "printable", "pastel", "monthly",
                                         "watercolor", "floral", "editable", "google", "slides", "5x7", "4x6",
                                         "mini", "minimal", "aesthetic"}),
                   tag_ideas=("desk calendar 2027", "cute desk calendar", "2027 calendar", "pastel calendar",
                              "printable calendar", "floral calendar", "watercolor calendar", "mini calendar",
                              "5x7 calendar", "monthly calendar", "editable calendar", "calendar 2027")))
