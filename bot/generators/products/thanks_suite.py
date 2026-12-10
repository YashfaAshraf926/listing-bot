"""Wedding Thank You Card & Menu Template Suite: 3 styles x 6 items = 18 templates, no Canva needed.

Formats (all drawn from one layout model, thanks_design):
* Google Slides: Thank-You-Suite-Slides-US-Letter.pptx and -A4.pptx (converted to Google Slides on upload;
  the buyer gets a /copy link). Each slide is a print sheet; every word is an editable text box.
* Word: Thank-You-Suite-Word.zip, one .docx per card size with the 3 styles.
* Print-ready PDFs (US Letter + A4): ready to print as they are (no names: signature and guest lines to
  write on, guidance text on the menu), cards at exact size with crop marks, a clickable index.
* Thank-You-Wording-and-Guide.pdf: 30 wordings, editing + printing guide, etiquette timeline, gift tracker.

Sample (filled for a fictional couple): the same print sheets, used for the Slides/Word starting text and
the listing images.
"""
from __future__ import annotations

import logging
import shutil
import tempfile
import zipfile
from pathlib import Path

import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import thanks_art as art
from bot.generators.products import thanks_content as tc
from bot.generators.products import thanks_design as d
from bot.generators.products import thanks_office as office
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

PRODUCT_NAME = "Wedding Thank You Card & Menu Template Suite"
STEM = "Thank-You-Suite"
THANK_YOU_FILE = "Thank-You-For-Purchase.pdf"
WORD_ZIP = f"{STEM}-Word.zip"
GUIDE = "Thank-You-Wording-and-Guide.pdf"
GUIDE_PAGES = 8
TRACKER_ROWS = 22
CAPTION_MIN = 0.6                     # in: bottom margin needed for the sheet note


def print_name(paper: d.PaperSpec, sample: bool = False) -> str:
    label = "US-Letter" if paper.key == "letter" else "A4"
    return f"{STEM}-{'Sample-' if sample else 'Print-'}{label}.pdf"


def slides_name(paper: d.PaperSpec) -> str:
    return f"{STEM}-Slides-{'US-Letter' if paper.key == 'letter' else 'A4'}.pptx"


BUYER_FILES = (THANK_YOU_FILE, WORD_ZIP, print_name(d.LETTER), print_name(d.A4), GUIDE)


def caption_room(sheet: d.Sheet) -> float:
    """Bottom margin under the cards (in) if it has room for the sheet note, else 0."""
    bottom = sheet.h - max(t[1] + t[3] for t in sheet.trims)
    return round(bottom, 3) if bottom >= CAPTION_MIN else 0.0


def font_files() -> dict:
    return {key: (family, files) for key, (family, files) in tc.FONTS.items()}


def svg_map(words_list) -> dict:
    """Every (art, color, color2) the faces use -> its SVG."""
    out = {}
    for words in words_list:
        for style in tc.STYLES:
            for face in d.faces(style, words).values():
                for p in face.placed:
                    if isinstance(p.el, d.Art):
                        key = (p.el.name, p.el.color, p.el.color2)
                        out[key] = art.svg(*key)
    return out


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def print_pdf(browser, html: str, out: Path, sizes: list[tuple[float, float]]) -> list[str]:
    """Print `html` to `out` with Chromium; check page count, every page size and embedded fonts.
    Returns the page's own layout errors (zvCheck), which the caller raises."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".pdf_") as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(html, encoding="utf-8")
        tmp_pdf = Path(tmp) / "out.pdf"
        page = browser.new_page()
        try:
            page.goto(src.resolve().as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")
            errors = page.evaluate("window.zvCheck ? window.zvCheck().errors : []")
            page.pdf(path=str(tmp_pdf), print_background=True, prefer_css_page_size=True,
                     margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        finally:
            page.close()
        with fitz.open(tmp_pdf) as pdf:
            if len(pdf) != len(sizes):
                raise PdfError(f"{out.name} has {len(pdf)} pages instead of {len(sizes)} (content overflowed).")
            for n, (pg, (w, h)) in enumerate(zip(pdf, sizes), start=1):
                if abs(pg.rect.width - w * 72) > 1 or abs(pg.rect.height - h * 72) > 1:
                    raise PdfError(f"{out.name} page {n} is {pg.rect.width:.0f}x{pg.rect.height:.0f} pt, "
                                   f"expected {w * 72:.0f}x{h * 72:.0f}.")
                for font in pg.get_fonts():
                    if font[1] == "n/a":
                        raise PdfError(f"{out.name} uses a font that is not embedded: {font[3]}")
        shutil.move(str(tmp_pdf), out)
    return errors


def guide_context(links: dict[str, str] | None) -> dict:
    starts, n = {}, 1
    for group, _tip, lines in tc.WORDINGS:
        starts[group] = n
        n += len(lines)
    per_sheet = [("Dinner Menu + Thank You Back", "4 x 9 in", "2", "Double-sided"),
                 ("Thank You Card", "5 x 7 in", "1", "One side"),
                 ("Flat Thank You Note", "4 x 6 in", "2", "One side"),
                 ("Folded Thank You Card (A2)", "5.5 x 4.25 in folded", "1", "Double-sided"),
                 ("Place Card (tent)", "3.5 x 2 in folded", "4", "One side"),
                 ("Thank You Table Sign", "8 x 10 in", "1", "One side")]
    link_rows = list((links or {}).items()) or [
        ("Google Slides, US Letter", "The link is in Thank-You-For-Purchase.pdf"),
        ("Google Slides, A4", "The link is in Thank-You-For-Purchase.pdf")]
    fonts = (("Pinyon Script", "Style 1 script words", "https://fonts.google.com/specimen/Pinyon+Script"),
             ("Jost", "Style 1 text", "https://fonts.google.com/specimen/Jost"),
             ("Cormorant Garamond", "Style 2", "https://fonts.google.com/specimen/Cormorant+Garamond"),
             ("Playfair Display", "Style 3", "https://fonts.google.com/specimen/Playfair+Display"))
    return dict(
        toc=(("30 ready-to-use wordings", 2), ("Edit free in Google Slides (or Word)", 4), ("Printing guide", 5),
             ("Thank-you etiquette", 6), ("Gift & thank-you tracker", 7)),
        files=((THANK_YOU_FILE, "Your Google Slides links (no Canva needed)"),
               (WORD_ZIP, "6 Word files, one per card size, 3 styles in each"),
               (print_name(d.LETTER), f"{d.PRINT_PAGES} pages: print sheets with crop marks"),
               (print_name(d.A4), f"{d.PRINT_PAGES} pages: the same sheets on A4"),
               (GUIDE, f"{GUIDE_PAGES} pages: this guide")),
        wording_pages=(tc.WORDINGS[:3], tc.WORDINGS[3:]), wording_count=tc.WORDING_COUNT, start=starts,
        slides_steps=tc.SLIDES_STEPS, word_steps=tc.WORD_STEPS, links=link_rows, font_rows=fonts,
        paper_tips=tc.PAPER_TIPS, per_sheet=per_sheet, envelopes=tc.ENVELOPES, etiquette=tc.ETIQUETTE,
        etiquette_tips=tc.ETIQUETTE_TIPS,
        formula=(("Greeting", "Dear Aunt Ruth,"), ("The gift", "Thank you for the lovely vase"),
                 ("How you use it", "It holds our wedding flowers"), ("A memory", "We loved dancing with you"),
                 ("Closing", "With love, Olivia & James")),
        example=("Dear Aunt Ruth, thank you so much for the lovely crystal vase. It is holding the last of our "
                 "wedding flowers on the kitchen table. Dancing with you was one of our favorite moments of "
                 "the night. With love, Olivia & James"),
        tracker_rows=TRACKER_ROWS,
    )


class ThanksSuiteBuilder:
    archetype = "thank-you-suite"
    format = "suite"
    name = PRODUCT_NAME
    pages = d.PRINT_PAGES
    thank_you_name = THANK_YOU_FILE        # Etsy-safe name of the Thank You PDF (letters, numbers, hyphens)
    convert_sample = False                 # the Sample is a print PDF: uploaded as-is, never converted

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The files that become Google Slides for buyers (US Letter first: the Thank You PDF links to it)."""
        f = self.files(folder)
        return {"US Letter": f["slides_letter"], "A4": f["slides_a4"]}

    def relink(self, folder: Path, copy_links: dict[str, str], office_app: LibreOffice) -> list[Path]:
        """Rebuild the Wording & Guide PDF with both Google Slides /copy links (page 4) and refresh its Etsy copy.
        The decks themselves do not change (returned so the caller can re-upload them in place)."""
        links = {f"Google Slides, {paper}": url for paper, url in copy_links.items()}
        f = self.files(folder)
        env = _env()
        base = dict(fonts=FONTS_DIR.resolve().as_uri(), font_files=font_files(), svgs={})
        html = env.get_template("printables/thanks/guide.html").render(
            swag=art.svg("swag", "9C7B57", "D9A89C"), **guide_context(links), **base)
        from bot.config import load_config
        with PdfRenderer(load_config().brand) as renderer:
            errors = print_pdf(renderer.browser, html, f["guide"], [(8.5, 11)] * GUIDE_PAGES)
        if errors:
            raise PdfError(f"{GUIDE}: " + "; ".join(errors))
        with fitz.open(f["guide"]) as pdf:
            found = {link.get("uri") for page in pdf for link in page.get_links()}
        missing = [url for url in copy_links.values() if url not in found]
        if missing:
            raise PdfError(f"{GUIDE} is missing the links {missing}")
        shutil.copy2(f["guide"], ProductFolder(folder).buyer_dir / GUIDE)
        log.info("Guide relinked to %d Google Slides decks", len(copy_links))
        return list(self.theme_blanks(folder).values())

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        b, s = layout.blank_dir, layout.sample_dir
        return {
            "print_letter": b / print_name(d.LETTER), "print_a4": b / print_name(d.A4),
            "slides_letter": b / slides_name(d.LETTER), "slides_a4": b / slides_name(d.A4),
            "word": b / WORD_ZIP, "guide": b / GUIDE,
            "sample_letter": s / print_name(d.LETTER, sample=True), "sample_a4": s / print_name(d.A4, sample=True),
        }

    def proofs(self, folder: Path) -> dict[str, Path]:
        work = ProductFolder(folder).work
        return {"proofs-sample": work / "proofs-sample.pdf", "proofs-blank": work / "proofs-blank.pdf"}

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full,
                           extras=(f["print_a4"], f["slides_letter"], f["slides_a4"], f["word"], f["guide"],
                                   f["sample_a4"]),
                           previews=self.proofs(folder))

    # --- build -------------------------------------------------------------------------------------

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        layout = ProductFolder(folder).create()
        f = self.files(folder)
        env = _env()
        svgs = svg_map(tc.VERSION_WORDS.values())
        base = dict(fonts=FONTS_DIR.resolve().as_uri(), font_files=font_files(), svgs=svgs)
        with PdfRenderer(config.brand) as renderer:
            browser = renderer.browser
            errors: list[str] = []
            # 1. print sheets: Blank (buyer) and Sample, US Letter and A4
            for key, words, paper in (("print_letter", tc.BLANK, d.LETTER), ("print_a4", tc.BLANK, d.A4),
                                      ("sample_letter", tc.SAMPLE, d.LETTER), ("sample_a4", tc.SAMPLE, d.A4)):
                sheets = d.all_sheets(words, paper)
                html = env.get_template("printables/thanks/sheets.html").render(
                    title=f"Wedding Thank You Suite: Print Sheets ({paper.label})", paper=paper, sheets=sheets,
                    styles=tc.STYLES, marks={sh.anchor: d.crop_marks(sh) for sh in sheets},
                    caption_room=caption_room, tips=tc.PAPER_TIPS, markers=not words.write_in, template_count=tc.TEMPLATE_COUNT,
                    lead_note=("Ready to print as they are: sign by hand and write guest names on the lines, "
                               "or edit every word in Google Slides or Word first." if words.write_in else
                               "Filled example: edit these words in Google Slides or Word."),
                    **base)
                sizes = [(paper.w, paper.h)] + [(sh.w, sh.h) for sh in sheets]
                errors += [f"{f[key].name}: {e}" for e in print_pdf(browser, html, f[key], sizes)]
                log.info("Built %s", f[key].name)
            # 2. proofs: every face on its own page (listing images only)
            for key, words in (("proofs-sample", tc.SAMPLE), ("proofs-blank", tc.BLANK)):
                proofs = [face for style in tc.STYLES for face in d.faces(style, words).values()]
                html = env.get_template("printables/thanks/proofs.html").render(proofs=proofs, **base)
                print_pdf(browser, html, self.proofs(folder)[key], [(p.w, p.h) for p in proofs])
            # 3. guide
            html = env.get_template("printables/thanks/guide.html").render(
                swag=art.svg("swag", "9C7B57", "D9A89C"), **guide_context(None), **base)
            errors += [f"{GUIDE}: {e}" for e in print_pdf(browser, html, f["guide"], [(8.5, 11)] * GUIDE_PAGES)]
            if errors:
                raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:20]))
            # 4. Google Slides decks and Word files (art as PNG)
            pngs = office.PngArt(browser, layout.work / "art", art.svg)
            for key, paper in (("slides_letter", d.LETTER), ("slides_a4", d.A4)):
                n = office.write_slides(f[key], tc.SAMPLE, paper, pngs, caption_room)
                log.info("Built %s (%d slides)", f[key].name, n)
            word_dir = layout.work / "word"
            if word_dir.exists():
                shutil.rmtree(word_dir)
            docs = office.write_word(word_dir, tc.SAMPLE, pngs)
            with zipfile.ZipFile(f["word"], "w", zipfile.ZIP_DEFLATED) as z:
                for path in docs:
                    z.write(path, path.name)
        self.check_office(f, word_dir, office_app, layout.work / "office_check")
        # 5. the Etsy download files (the Thank You PDF is added by the Drive stage)
        layout.buyer_dir.mkdir(parents=True, exist_ok=True)
        for stale in layout.buyer_dir.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for key in ("word", "print_letter", "print_a4", "guide"):
            shutil.copy2(f[key], layout.buyer_dir / f[key].name)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker="Soft Botanical · Dinner Menu, front",
                          canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def check_office(self, f: dict[str, Path], word_dir: Path, office_app: LibreOffice, out: Path) -> None:
        """Open every Word file and both decks in LibreOffice: page counts must match (nothing spills over)."""
        out.mkdir(parents=True, exist_ok=True)
        expected = office.docx_page_count()
        problems = []
        for item in tc.ITEMS:
            path = word_dir / office.docx_name(item.key)
            pdf = office_app.convert(path, out, "pdf")
            with fitz.open(pdf) as doc:
                if len(doc) != expected[item.key]:
                    problems.append(f"{path.name}: {len(doc)} pages, expected {expected[item.key]}")
        for key in ("slides_letter", "slides_a4"):
            pdf = office_app.convert(f[key], out, "pdf")
            with fitz.open(pdf) as doc:
                if len(doc) != d.PRINT_PAGES:
                    problems.append(f"{f[key].name}: {len(doc)} slides, expected {d.PRINT_PAGES}")
        if problems:
            raise PdfError("Office files: " + "; ".join(problems))

    def listing_content(self, year: int):
        from bot.generators.products.thanks_listing import listing_content
        return listing_content()


register(Archetype("thank-you-suite", "docx", "wedding thank you card & menu suite (Slides, Word, PDF)",
                   lambda t: "thankyou" in t or {"thank", "you"} <= t,
                   lambda keyword: ThanksSuiteBuilder(),
                   core_words=frozenset({"thankyou", "thank", "menu", "wedding", "note"}),
                   vocabulary=frozenset({"thankyou", "thank", "you", "note", "card", "template", "wedding", "menu",
                                         "editable", "printable", "minimalist", "modern", "elegant", "place",
                                         "sign", "suite", "folded", "flat", "custom", "personalized"}),
                   tag_ideas=("thank you card", "wedding thank you", "thankyou note template", "wedding menu template",
                              "thank you note card", "wedding menu card", "place card template", "thank you sign",
                              "minimalist wedding", "google slides template", "editable thank you", "printable menu",
                              "wedding stationery")))
