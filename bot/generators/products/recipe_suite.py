"""Recipe Binder Kit: a 42-page printable recipe binder in 3 sizes (US Letter, A4, Half Letter) and its editable
Google Slides decks.

* Print PDFs (template printables/recipe/binder.html), Blank (empty ruled fields, the buyer's file) and Sample
  (typed example recipes, for the listing images): cover, clickable contents, recipe index, 8 section
  dividers, 4 recipe page styles, 4 recipe card sheets (4 x 6 and 5 x 7 in, 2 per sheet), kitchen
  conversions, swaps and safe temperatures, meal planner, grocery list, pantry, recipes to try, party menu,
  notes, binder spine and divider labels.
* Google Slides (.pptx, converted on upload; the buyer gets a /copy link): one slide per page. The page is
  printed in "slides" mode (every editable field laid out with its placeholder, then hidden) as the slide's
  picture, and each field becomes a real text box at its measured position, font, size, color and line
  spacing, so typed text sits on the printed lines.

Products with a Google file keep the Thank You PDF (it carries the /copy links): made at the Drive step.
"""
from __future__ import annotations

import io
import logging
import re
from pathlib import Path

import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import recipe_art as ra
from bot.generators.products import recipe_content as rc
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = rc.STEM
TEMPLATE = "printables/recipe/binder.html"
LH = 0.29                    # ruled line height (in), as --lh in the template
BODY_TOP, BODY_BOTTOM = 1.55, 0.62
CARD_GAP = 0.3
SLIDE_DPI = 150
FAMILIES = {"Serif": "Cormorant Garamond", "Sans": "Figtree"}


LABELS = {"letter": "US-Letter", "a4": "A4", "half": "Half-Letter"}


def print_name(paper: rc.Paper, sample: bool = False) -> str:
    label = LABELS[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


def slides_name(paper: rc.Paper) -> str:
    label = LABELS[paper.key]
    return f"{STEM}-Google-Slides-{label}.pptx"


def pages() -> tuple[rc.Page, ...]:
    return rc.PAGES


def page_count() -> int:
    return len(rc.PAGES)


def marker(key: str) -> str:
    return rc.BY_PAGE[key].marker


def page_number(key: str) -> int:
    return next(i for i, p in enumerate(rc.PAGES, start=1) if p.key == key)


def toc() -> list[tuple[str, list[dict]]]:
    groups: dict[str, list[dict]] = {}
    for n, p in enumerate(rc.PAGES, start=1):
        if p.key == "contents":
            continue
        groups.setdefault(p.group, []).append(dict(title=p.title, page=n))
    return list(groups.items())


def toc_links() -> int:
    """Links on the contents page: every other page."""
    return sum(len(rows) for _g, rows in toc())


HOW = (("1", "Print what you need", "Print at 100% on US Letter, A4 or Half Letter, on 24 to 32 lb paper (cardstock "
                                     "for the cards and dividers). Hole-punch the pages for a 3-ring binder."),
       ("2", "Type or write", "Open your Google Slides copy (link in the Thank You PDF) to type your recipes, "
                              "then print. Or write by hand on the printed pages."),
       ("3", "Build your binder", "Slide the cover and spine label into a clear-view binder and file each recipe "
                                  "behind its section divider."),
       ("4", "Add as you cook", "Reprint any page as often as you like: the index, planners and cards are made "
                                "to be used every week."))


def steps(r: rc.Recipe | None) -> str:
    return "\n".join(f"{i}. {s}" for i, s in enumerate(r.steps, start=1)) if r else ""


def toc_columns() -> list[list[tuple[str, list[dict]]]]:
    """The contents in 2 columns, split between groups so the columns are about even."""
    groups = toc()
    total = sum(len(rows) + 1 for _g, rows in groups)
    left, count = [], 0
    for g in groups:
        if count + len(g[1]) / 2 > total / 2 and left:
            break
        left.append(g)
        count += len(g[1]) + 1
    return [left, groups[len(left):]]


def tag_designs() -> list[dict]:
    return [dict(line=line, motif=m, tint=s.tint, deep=s.deep)
            for line, m, s in zip(rc.TAG_LINES, rc.TAG_MOTIFS, rc.SECTIONS[2:] + rc.SECTIONS[:2])]


def numbers(paper: rc.Paper) -> dict:
    """Every size, row and line count, from this paper's real size (inches). US Letter and A4 share one layout;
    Half Letter (compact) has tighter margins, a smaller band and stacked columns. Counts fill each page."""
    compact = paper.w < 6
    lh = 0.27 if compact else LH
    mx = 0.45 if compact else rc.MARGIN_X
    band_h = 0.95 if compact else 1.28
    body_top, body_bottom = band_h + (0.22 if compact else 0.27), (0.55 if compact else BODY_BOTTOM)
    body_h, body_w = paper.h - body_top - body_bottom, paper.w - 2 * mx

    def lines(space: float) -> int:
        return max(0, int(space / lh))

    lab, pad, gap = 0.16, 0.22, 0.11
    note_lines = 1 if compact else 2
    meta = lh + 0.26                                              # one row of 4 boxes (both layouts)
    notes = gap + pad + lab + note_lines * lh
    room = body_h - meta - 0.14 - notes - 0.06                    # the recipe area of a recipe page
    photo_w, photo_h = (1.7, 2 * (lh + 0.26) + 0.1) if compact else (2.85, 2.15)
    if compact:                                                   # ingredients run in 2 columns
        photo_room = body_h - photo_h - 0.1 - notes - 0.06
        photo_ing = 5
        photo_dir = lines(photo_room - 0.11 - lab - photo_ing * lh - 0.08 - lab)
        classic_ing = 5
        classic_dir = lines(room - 0.11 - lab - classic_ing * lh - 0.08 - lab)
        family_ing = 4
        family_dir = lines(room - (0.125 + pad + lab + 3 * lh) - 0.11 - lab - family_ing * lh - 0.08 - lab)
    else:
        photo_ing, photo_dir = lines(room - photo_h - 0.125 - lab), lines(room - lab)
        classic_ing = classic_dir = lines(room - 0.125 - lab)
        family_ing = family_dir = lines(room - (0.125 + pad + lab + 3 * lh) - 0.125 - lab)
    two_box = (body_h - 0.14) / 2
    if compact:
        two_ing = 4
        two_dir = lines(two_box - pad - 0.42 - 0.11 - lab - two_ing * lh - 0.08 - lab - 0.02)
    else:
        two_ing = two_dir = lines(two_box - pad - 0.42 - 0.3)
    story_w, story_h = (1.6, 3 * (lab + lh) + 0.2) if compact else (2.2, 3 * (lab + lh) + 0.2)
    baking_n = 3 if compact else 4
    baking_box = (body_h - (baking_n - 1) * gap) / baking_n
    holiday_box = (body_h - (lh + 0.26) - 5 * 0.1) / 5
    card_top, card_foot, card_band = {}, {}, {}
    for key, card in rc.CARD_OF.items():
        cw, ch = (card.h, card.w) if compact else (card.w, card.h)
        per = 1 if compact else rc.CARDS_PER_SHEET
        block = per * ch + (per - 1) * CARD_GAP
        band = block + band_h + 0.7 <= paper.h
        card_band[key] = band
        top = band_h + ((paper.h - 0.5 - band_h) - block) / 2 if band else (paper.h - block) / 2
        card_top[key] = round(top, 3)
        card_foot[key] = round(top + ch + (0.18 if per == 1 else CARD_GAP / 2 - 0.06), 3)
    tag = rc.GIFT_TAG_SMALL if compact else rc.GIFT_TAG
    tag_cols = 2 if compact else 3
    tags_h = 2 * tag.h + 0.32
    spines = rc.LABEL_SIZES[:2] if compact else rc.LABEL_SIZES
    tab_w = 1.85 if compact else 2.0
    staple_rows = (len(rc.STAPLES) + 1) // 2
    return dict(
        compact=compact, lh=lh, mx=mx, band_h=band_h, band_k=0.22 if compact else 0.34, band_t=0.36 if compact else 0.5,
        band_motif=0.95 if compact else 1.25, h1=21 if compact else 29, h2=14 if compact else 17,
        body_top=round(body_top, 3), body_bottom=body_bottom, foot_b=0.24 if compact else 0.3,
        box_pad=7 if compact else 8, meta_cols=4, star=11 if compact else 13, note_lines=note_lines,
        data_row=0.195 if compact else 0.27, cover_top=0.85 if compact else 1.2, cover_h1=36 if compact else 50,
        div_inset=0.3 if compact else 0.42, div_h1=32 if compact else 44,
        toc_cols=toc_columns(), toc_size=10, toc_pad=1.5 if compact else 4.6,
        index_rows=lines(body_h - 0.38), to_try_rows=lines(body_h - 0.38), log_rows=lines(body_h - 0.38),
        notes_lines=lines(body_h - pad - 0.04),
        divider_rows=lines((0.895 - 0.5) * paper.h - 0.25 - lab - 0.24),
        photo_w=photo_w, photo_h=photo_h, photo_ing=photo_ing, photo_dir=photo_dir,
        classic_ing=classic_ing, classic_dir=classic_dir, family_ing=family_ing, family_dir=family_dir,
        lined_lines=lines(room - 0.125 - lab), two_ing=two_ing, two_dir=two_dir,
        story_photo_w=story_w, story_photo_h=round(story_h, 3),
        story_lines=lines(body_h - story_h - 0.14 - pad - lab - gap - (pad + lab + 3 * lh) - 0.1),
        card_top=card_top, card_foot=card_foot, card_band=card_band, card_gap=CARD_GAP,
        per_sheet=1 if compact else rc.CARDS_PER_SHEET,
        tag=tag, tag_cols=tag_cols, tag_count=tag_cols * 2, tag_designs=tag_designs(),
        tags_top=round(band_h + ((paper.h - 0.5 - band_h) - tags_h) / 2, 3),
        swaps_lines=0 if compact else lines(body_h - (0.3 + 0.22 + 8 * 0.4 + 0.17 + 0.3 + 0.22 + 6 * 0.33 + 0.14 + 0.62
                                                    + gap + pad + lab + 0.1)),
        meal_box=2 if compact else 3,
        meal_row=round((body_h - 0.5 - 0.25 - (pad + lab + (2 if compact else 3) * lh) - 0.16) / 7, 3),
        grocery_lines=lines((body_h - 3 * gap) / 4 - pad - lab - 0.03),
        pantry_rows=lines((body_h - 2 * gap) / 3 - pad - lab - 0.24),
        staple_cols=2, staple_columns=[rc.STAPLES[:staple_rows], rc.STAPLES[staple_rows:]],
        staple_extra=lines(body_h - staple_rows * lh - 0.14 - pad - lab - 0.05),
        spice_rows=rc.SPICES, spice_row=round(min(lh, (body_h - 0.3) / len(rc.SPICES)), 3),
        baking_entries=baking_n,
        baking_lines=lines(baking_box - pad - ((2 * (lab + lh) + 0.1) if compact else (lab + lh)) - 0.06 - lab - 0.04),
        party_rows=8, party_box=lines(body_h - (lh + 0.26) - 0.3 - 0.22 - 8 * lh - 0.14 - pad - lab - 0.1),
        holiday_steps=rc.HOLIDAY_STEPS,
        holiday_lines=lines(holiday_box - pad - (0.25 if compact else 0) - 0.02),
        spines=spines, spine_h=round(body_h - 0.5, 2), tab_w=tab_w, tab_left=round(body_w - tab_w, 3),
        tab_step=round((body_h - 0.5) / 8, 3), tab_h=round(min(0.8, (body_h - 0.5) / 8 - 0.1), 3),
        tab_size=10 if compact else 11.5,
        back_motifs=rc.BACK_MOTIFS, back_motif_h=1.0 if compact else 1.45,
        divider_page={s.key: page_number(f"divider-{s.key}") for s in rc.SECTIONS},
        measuring_tips=rc.MEASURING_TIPS, binder_tips=rc.BINDER_TIPS)


def context(paper: rc.Paper, mode: str, title: str, art: dict[str, Path]) -> dict:
    return dict(
        title=title, mode=mode, paper=paper, pages=pages(), fonts=FONTS_DIR.resolve().as_uri(), font_files=rc.FONTS,
        art={k: v.resolve().as_uri() for k, v in art.items()},
        c=dict(ink=rc.INK, muted=rc.MUTED, cream=rc.CREAM, line=rc.LINE, accent=rc.ACCENT),
        sections=rc.BY_SECTION, sections_list=rc.SECTIONS, cards=rc.CARD_OF,
        samples=rc.SAMPLE_RECIPES, steps=steps, how=HOW,
        sample_index=rc.SAMPLE_INDEX, sample_meals=rc.SAMPLE_MEALS, sample_grocery=rc.SAMPLE_GROCERY,
        sample_to_try=rc.SAMPLE_TO_TRY, sample_party=rc.SAMPLE_PARTY, sample_story=rc.SAMPLE_STORY,
        sample_baking=rc.SAMPLE_BAKING, sample_freezer=rc.SAMPLE_FREEZER, sample_guests=rc.SAMPLE_GUESTS,
        volume=rc.VOLUME, weight=rc.WEIGHT, oven=rc.OVEN, cup_weights=rc.CUP_WEIGHTS, abbreviations=rc.ABBREVIATIONS,
        substitutions=rc.SUBSTITUTIONS, safe_temps=rc.SAFE_TEMPS, weekdays=rc.WEEKDAYS, aisles=rc.GROCERY_AISLES,
        pantry=rc.PANTRY_GROUPS, **numbers(paper))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to every page; every other page links back to the contents (page 2)."""
    with fitz.open(pdf_path) as pdf:
        targets = [link.get("page") for link in pdf[1].get_links() if link.get("page") != 1]   # not its own footer
        no_back = [n + 1 for n in range(len(pdf)) if n != 1 and 1 not in [link.get("page") for link in pdf[n].get_links()]]
    errors = []
    if len(targets) != toc_links() or any(t is None or t < 0 for t in targets):
        errors.append(f"{pdf_path.name}: contents page has {len(targets)} working links, expected {toc_links()}")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back}")
    return errors


# ---------------------------------------------------------------- Google Slides deck
def _rgb(css: str) -> tuple[int, int, int]:
    m = re.findall(r"[\d.]+", css)
    return tuple(int(float(v)) for v in m[:3]) if len(m) >= 3 else (47, 42, 37)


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


def write_slides(path: Path, paper: rc.Paper, background_pdf: Path, fields: list[dict]) -> int:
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
    with fitz.open(background_pdf) as pdf:
        for i, pg in enumerate(pdf):
            slide = deck.slides.add_slide(blank)
            jpg = io.BytesIO(pg.get_pixmap(dpi=SLIDE_DPI).tobytes("jpeg", jpg_quality=84))
            slide.shapes.add_picture(jpg, 0, 0, deck.slide_width, deck.slide_height)
            for fld in (f for f in fields if f["page"] == i):
                x, y, w, h = fld["x"], fld["y"], fld["w"], fld["h"]
                if fld["rotate"]:
                    x, y, w, h = x + (w - h) / 2, y + (h - w) / 2, h, w
                box = slide.shapes.add_textbox(Emu(round(x * emu)), Emu(round(y * emu)), Emu(round(w * emu)),
                                               Emu(round(h * emu)))
                box.rotation = fld["rotate"] % 360
                tf = box.text_frame
                tf.word_wrap = True
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.vertical_anchor = MSO_ANCHOR.TOP
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                family = FAMILIES.get(fld["family"].split(",")[0].strip().strip('"'), "Figtree")
                for k, line in enumerate((fld["text"] or "").split("\n")):
                    para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                    para.alignment = align.get(fld["align"], PP_ALIGN.LEFT)
                    if fld["line"]:
                        para.line_spacing = Pt(fld["line"])
                    run = para.add_run()
                    run.text = line
                    run.font.name = family
                    run.font.size = Pt(round(fld["size"] * 2) / 2)
                    run.font.bold = int(fld["weight"]) >= 600
                    run.font.italic = bool(fld["italic"])
                    run.font.color.rgb = RGBColor(*_rgb(fld["color"]))
                if not fld["text"]:                       # an empty box still needs the font for typing
                    run = tf.paragraphs[0].add_run()
                    run.text = ""
                    run.font.name, run.font.size = family, Pt(round(fld["size"] * 2) / 2)
                    run.font.color.rgb = RGBColor(*_rgb(fld["color"]))
            n = i + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    deck.save(path)
    return n


class RecipeBuilder:
    archetype = "recipe-binder-kit"
    format = "suite"                           # the decks become Google Slides at the Drive step
    name = rc.PRODUCT_NAME
    convert_sample = False                     # the Sample is a print PDF: uploaded as-is
    thank_you_name = "Thank-You-For-Purchase.pdf"
    slides_fonts = rc.SLIDES_FONTS
    type_label = "Recipe binder: printable PDF (US Letter + A4) + editable Google Slides"

    @property
    def pages(self) -> int:
        return page_count()

    def expected_pages(self, path: Path) -> int | None:
        return page_count() if path.suffix.lower() in (".pdf", ".pptx") and path.name.startswith(STEM) else None

    def buyer_files(self, folder: Path) -> list[Path]:
        """The Etsy download after the Thank You PDF: the 3 print PDFs (4 files in all)."""
        layout = ProductFolder(folder)
        return [layout.buyer_dir / print_name(p) for p in rc.PAPERS]

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in rc.PAPERS:
            out[f"print_{paper.key}"] = layout.blank_dir / print_name(paper)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, sample=True)
            out[f"slides_{paper.key}"] = layout.blank_dir / slides_name(paper)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The files that become Google Slides for buyers (US Letter first: the Thank You PDF links to it)."""
        f = self.files(folder)
        return {"US Letter": f["slides_letter"], "A4": f["slides_a4"], "Half Letter": f["slides_half"]}

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_letter", "sample_letter"))
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full, extras=extras)

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        import tempfile

        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = ra.prepare()
        env = _env()
        errors: list[str] = []
        work = ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        with PdfRenderer(config.brand) as renderer, tempfile.TemporaryDirectory(dir=work, prefix=".slides_") as tmp:
            for paper in rc.PAPERS:
                sizes = [(paper.w, paper.h)] * page_count()
                for mode, key, label in (("blank", f"print_{paper.key}", ""), ("sample", f"sample_{paper.key}", " (example)")):
                    html = env.get_template(TEMPLATE).render(**context(paper, mode, f"Recipe Binder Kit{label}, {paper.label}", art))
                    errors += [f"{f[key].name}: {e}" for e in print_pdf(renderer.browser, html, f[key], sizes)]
                    errors += check_links(f[key])
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, page_count(), f[key].stat().st_size / 1e6)
                html = env.get_template(TEMPLATE).render(**context(paper, "slides", f"Recipe Binder Kit, {paper.label}", art))
                background = Path(tmp) / f"slides_{paper.key}.pdf"
                errors += [f"slides {paper.label}: {e}" for e in print_pdf(renderer.browser, html, background, sizes)]
                fields = measure_fields(renderer.browser, html, Path(tmp))
                count = write_slides(f[f"slides_{paper.key}"], paper, background, fields)
                log.info("Built %s (%d slides, %d text boxes)", f[f"slides_{paper.key}"].name, count, len(fields))
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker("recipe-photo"), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The print PDFs go to the Etsy download (the Drive step adds the Thank You PDF: 4 files)."""
        import shutil
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        keep = {print_name(p) for p in rc.PAPERS} | {self.thank_you_name}
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in keep:
                stale.unlink()
        for paper in rc.PAPERS:
            shutil.copy2(f[f"print_{paper.key}"], buyer / print_name(paper))

    def thank_you_page(self, copy_links: dict[str, str]) -> "LinksPage":
        """Page 2 of the Thank You PDF: one Google Slides button per size (keys of theme_blanks)."""
        from bot.thankyou import LinkButton, LinksPage
        missing = [p.label for p in rc.PAPERS if p.label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        details = {"letter": "8.5 x 11 in", "a4": "210 x 297 mm", "half": "5.5 x 8.5 in, mini binder"}
        buttons = tuple(LinkButton(f"Google Slides, {p.label}", details[p.key], copy_links[p.label]) for p in rc.PAPERS)
        return LinksPage(title="Your Recipe Binder",
                         intro="Click a button, then \u201cMake a copy\u201d: your copy opens in Google Slides.",
                         columns=(("Google Slides", buttons),),
                         note=f"The print-ready PDFs ({page_count()} pages, 3 sizes) are in your Etsy download.",
                         accent=tuple(int(rc.ACCENT[i:i + 2], 16) / 255 for i in (0, 2, 4)))

    def listing_content(self, year: int):
        from bot.generators.products.recipe_listing import listing_content
        return listing_content()


register(Archetype("recipe-binder-kit", "pdf", "recipe binder (printable PDF + Google Slides)",
                   lambda t: "recipe" in t and ("binder" in t or "template" in t or "card" in t),
                   lambda keyword: RecipeBuilder(),
                   core_words=frozenset({"recipe"}),
                   vocabulary=frozenset({"recipe", "binder", "printable", "kit", "template", "card", "cards", "book",
                                         "cookbook", "family", "editable", "google", "slides", "kitchen", "pages",
                                         "4x6", "5x7", "meal", "planner", "watercolor"}),
                   tag_ideas=("recipe binder", "recipe binder kit", "recipe template", "recipe card 4x6",
                              "recipe cards", "printable recipe", "family cookbook", "recipe book template",
                              "editable recipe", "meal planner", "kitchen printable", "recipe pages",
                              "google slides recipe")))
