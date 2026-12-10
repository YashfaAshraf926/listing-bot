"""Wedding Seating Chart Template Suite: luxury watercolor florals, rectangle + arch, 3 colors, 4 sizes.

One layout model (seating_design) draws every page, so the print PDFs and the Google Slides decks match.
* Per size (18x24, 24x36, A2, A1): 3 colors x (2 shapes x 8 layouts + the welcome sign) = 51 pages.
  Layouts: 6, 9, 12, 15, 20, 25, 30 tables (up to 10 guests) + an alphabetical A-Z chart.
* Extras: table numbers 1-30 (4x6 in, every color), escort cards (10 per sheet) and tent place cards
  (4 per sheet) on US Letter and A4, with crop and fold marks.
* Google Slides: 7 decks (one per page size: 4 chart sizes, table numbers, cards US Letter, cards A4),
  converted on upload; the buyer gets /copy links (Thank-You-For-Purchase.pdf + the guide's page 2).
* Seating-Chart-Guide.pdf: files, links, editing, choosing a size, printing, fonts and FAQ.
Blank (buyer): "Guest Name" lines and "Your Names". Sample: a fictional wedding, used for the decks'
starting text (realistic names show how full tables look) and for the listing images.

Etsy download (5 files, each under 20 MB): Thank-You-For-Purchase.pdf, the print PDFs in two ZIPs (US sizes,
A sizes), the extras PDF and the guide.
"""
from __future__ import annotations

import logging
import shutil
import zipfile
from pathlib import Path

import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig, load_config
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import seating_art as art
from bot.generators.products import seating_content as sc
from bot.generators.products import seating_design as sd
from bot.generators.products import seating_office as office
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice
from bot.thankyou import LinkButton, LinksPage

log = logging.getLogger(__name__)

PRODUCT_NAME = "Wedding Seating Chart Template Suite"
STEM = "Seating-Chart"
THANK_YOU_FILE = "Thank-You-For-Purchase.pdf"
EXTRAS = f"{STEM}-Extras.pdf"
EXTRAS_SAMPLE = f"{STEM}-Extras-Sample.pdf"
GUIDE = f"{STEM}-Guide.pdf"
GUIDE_PAGES = 5
ZIP_US = f"{STEM}-Print-18x24-24x36.zip"
ZIP_A = f"{STEM}-Print-A2-A1.zip"
BUYER_FILES = (THANK_YOU_FILE, ZIP_US, ZIP_A, EXTRAS, GUIDE)
ETSY_MAX_MB = 20
SLIDES_FONTS = ("Pinyon", "Cormorant")
HERO_MARKER = sd.chart("arch", 20, sc.SIZE_BY_KEY["18x24"], sc.THEMES[0], sc.SAMPLE).marker


def size_label(size: sc.Size) -> str:
    return size.key if "x" in size.key else size.key.upper()          # 18x24, 24x36, A2, A1


def print_name(size: sc.Size, sample: bool = False) -> str:
    return f"{STEM}-{'Sample' if sample else 'Print'}-{size_label(size)}.pdf"


def deck_pages() -> dict[str, tuple[str, list[sd.Chart]]]:
    """Google Slides decks: label -> (file name, pages). The first one is linked from the Thank You PDF."""
    out = {}
    for size in sc.SIZES:
        out[f"Seating charts + welcome sign, {size.label}"] = (
            f"{STEM}-Slides-{size_label(size)}.pptx", sd.size_pages(sc.SAMPLE, size))
    out["Table numbers 1-30, 4 x 6 in"] = (f"{STEM}-Slides-Table-Numbers-4x6.pptx",
                                            [sd.table_number(n, t) for t in sc.THEMES
                                             for n in range(1, sc.MAX_TABLES + 1)])
    for paper, label in ((sc.LETTER, "US-Letter"), (sc.A4, "A4")):
        out[f"Escort + place cards, {paper.label}"] = (
            f"{STEM}-Slides-Cards-{label}.pptx",
            [sd.card_sheet(kind, paper, t, sc.SAMPLE) for t in sc.THEMES for kind in ("escort", "place")])
    return out


def all_charts(words: sc.Words, size: sc.Size) -> list[sd.Chart]:
    """Every chart of one size and all colors (without the welcome signs)."""
    return [c for theme in sc.THEMES for c in sd.charts(words, size, theme)]


def jpeg_art(path: Path, quality: int = 92) -> None:
    """Store the watercolor art in a PDF as JPEG (its transparency mask stays lossless): the browser embeds
    PNGs losslessly, which makes a 51-page chart PDF ~13 MB; this keeps two sizes in one ZIP under 20 MB."""
    import io

    from PIL import Image
    with fitz.open(path) as doc:
        done: set[int] = set()
        for page in doc:
            for im in page.get_images(full=True):
                xref, smask = im[0], im[1]
                if xref in done or not smask:
                    continue
                done.add(xref)
                pix = fitz.Pixmap(doc, xref)                    # the color part only
                if pix.n - pix.alpha != 3:
                    continue
                buf = io.BytesIO()
                Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(
                    buf, "JPEG", quality=quality, subsampling=0, optimize=True)
                doc.update_stream(xref, buf.getvalue(), new=False, compress=False)
                doc.xref_set_key(xref, "Filter", "/DCTDecode")
                doc.xref_set_key(xref, "DecodeParms", "null")
                doc.xref_set_key(xref, "ColorSpace", "/DeviceRGB")
        tmp = path.with_suffix(".tmp.pdf")
        doc.save(tmp, garbage=3, deflate=True)
    tmp.replace(path)


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def guide_context(links: dict[str, str] | None) -> dict:
    decks = deck_pages()
    link_rows = [(label, (links or {}).get(label, "In Thank-You-For-Purchase.pdf")) for label in decks]
    t = sc.THEMES[0]
    return dict(
        files=((THANK_YOU_FILE, "Your Google Slides links: edit everything free, no Canva needed"),
               (ZIP_US, "Print-ready PDFs, 18 x 24 and 24 x 36 in (every chart, color and welcome sign)"),
               (ZIP_A, "Print-ready PDFs, A2 and A1"),
               (EXTRAS, "Table numbers 1-30 (4 x 6 in), escort cards and tent place cards (US Letter + A4)"),
               (GUIDE, f"{GUIDE_PAGES} pages: this guide")),
        links=link_rows, n_themes=len(sc.THEMES), theme_names=", ".join(x.name.lower() for x in sc.THEMES),
        n_layouts=len(sd.LAYOUTS) * len(sc.SHAPES), max_names=sc.MAX_NAMES,
        size_rows=(("6-12", "up to 120", "18 x 24 in or A2"), ("15-20", "up to 200", "18 x 24 or 24 x 36 in, A2 or A1"),
                   ("25-30", "up to 300", "24 x 36 in or A1 (easiest to read)"),
                   ("A-Z list", "about 160 per chart", "18 x 24 in or larger")),
        size_list=", ".join(s.label for s in sc.SIZES),
        size_table=(("Seating chart 18 x 24", "18 x 24", "45.7 x 61"), ("Seating chart 24 x 36", "24 x 36", "61 x 91.4"),
                    ("Seating chart A2", "16.5 x 23.4", "42 x 59.4"), ("Seating chart A1", "23.4 x 33.1", "59.4 x 84.1"),
                    ("Table number", "4 x 6", "10.2 x 15.2"), ("Escort card", "3.5 x 2", "8.9 x 5.1"),
                    ("Tent place card (folded)", "3.5 x 2", "8.9 x 5.1")),
        tips=("Finish the chart after your RSVP deadline, about one week before the wedding.",
              "Seat couples and families together; put children near their parents.",
              "Seat older guests away from the speakers and close to the restrooms.",
              "Mix friend groups only where guests already know someone at the table.",
              "Number tables so the low numbers are nearest the head table.",
              "Print one spare escort card sheet for last-minute changes."),
        accent=t.accent, soft=t.soft, ink=sc.INK,
    )


class SeatingSuiteBuilder:
    archetype = "seating-chart-suite"
    format = "suite"
    name = PRODUCT_NAME
    pages = len(sc.THEMES) * (len(sc.SHAPES) * len(sd.LAYOUTS) + 1)      # slides in each chart deck
    thank_you_name = THANK_YOU_FILE
    convert_sample = False
    slides_fonts = SLIDES_FONTS
    type_label = ("Seating chart suite: 7 Google Slides decks + print-ready PDFs (18x24, 24x36, A2, A1; "
                  "extras on US Letter + A4)")

    # --- files ---------------------------------------------------------------------------------------

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        b, s = layout.blank_dir, layout.sample_dir
        out = {}
        for size in sc.SIZES:
            out[f"print_{size.key}"] = b / print_name(size)
            out[f"sample_{size.key}"] = s / print_name(size, sample=True)
        out.update(extras=b / EXTRAS, extras_sample=s / EXTRAS_SAMPLE, guide=b / GUIDE)
        for label, (name, _pages) in deck_pages().items():
            out[f"deck:{label}"] = b / name
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The decks that become Google Slides (the 18x24 deck first: the Thank You PDF links to it)."""
        f = self.files(folder)
        return {label: f[f"deck:{label}"] for label in deck_pages()}

    def deck_slide_counts(self) -> dict[str, int]:
        return {label: len(pages) for label, (_name, pages) in deck_pages().items()}

    def thank_you_page(self, copy_links: dict[str, str]) -> LinksPage:
        """Page 2 of the Thank You PDF: one labeled button per Google Slides deck (keys of deck_pages)."""
        missing = [label for label in deck_pages() if label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        details = {"18x24": "18 x 24 in", "24x36": "24 x 36 in", "a2": "A2  ·  42 x 59.4 cm",
                   "a1": "A1  ·  59.4 x 84.1 cm"}
        charts = tuple(LinkButton("Seating Chart + Welcome Sign", details[size.key],
                                  copy_links[f"Seating charts + welcome sign, {size.label}"])
                       for size in sc.SIZES)
        extras = (LinkButton("Table Numbers 1-30", "4 x 6 in", copy_links["Table numbers 1-30, 4 x 6 in"]),
                  LinkButton("Escort + Place Cards", "US Letter",
                             copy_links[f"Escort + place cards, {sc.LETTER.label}"]),
                  LinkButton("Escort + Place Cards", "A4", copy_links[f"Escort + place cards, {sc.A4.label}"]))
        accent = tuple(int(sc.THEMES[0].accent.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return LinksPage(title="Your Editable Templates",
                         intro="Click a button, then “Make a copy”: your copy opens in Google Slides.",
                         columns=(("Seating charts", charts), ("Matching extras", extras)),
                         note="Print-ready PDFs and the guide are in your Etsy download.",
                         accent=accent)

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_18x24", "sample_18x24"))
        return SourceFiles(folder, f["print_18x24"], f["sample_18x24"], layout.hero, layout.hero_full, extras=extras,
                           previews={"proofs": layout.work / "proofs.pdf"})

    def art_paths(self, config: AppConfig, folder: Path) -> dict[str, Path]:
        return art.prepare(config.resolve(config.paths.assets_dir) / "seating", ProductFolder(folder).work / "art")

    # --- build ---------------------------------------------------------------------------------------

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        layout = ProductFolder(folder).create()
        f = self.files(folder)
        env = _env()
        pieces = self.art_paths(config, folder)
        base = dict(art={k: p.resolve().as_uri() for k, p in pieces.items()}, paper=sc.PAPER,
                    fonts=FONTS_DIR.resolve().as_uri(), font_files=sc.FONTS)
        jobs = [(f"print_{z.key}", sd.size_pages(sc.BLANK, z), f"Wedding Seating Chart, {z.label}") for z in sc.SIZES]
        jobs += [(f"sample_{z.key}", sd.size_pages(sc.SAMPLE, z), f"Wedding Seating Chart (example), {z.label}")
                 for z in sc.SIZES]
        jobs += [("extras", sd.extras(sc.BLANK), "Table Numbers, Escort and Place Cards"),
                 ("extras_sample", sd.extras(sc.SAMPLE), "Table Numbers, Escort and Place Cards (example)")]
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for key, pages, title in jobs:
                html = env.get_template("printables/seating/charts.html").render(title=title, charts=pages, **base)
                errors += [f"{f[key].name}: {e}" for e in
                           print_pdf(renderer.browser, html, f[key], [(p.w, p.h) for p in pages])]
                jpeg_art(f[key])
                log.info("Built %s (%d pages, %.1f MB)", f[key].name, len(pages), f[key].stat().st_size / 1e6)
            errors += self._guide(renderer.browser, f["guide"], None, base)
            proofs = sd.proofs()                               # listing images only
            html = env.get_template("printables/seating/charts.html").render(title="Proofs", charts=proofs, **base)
            print_pdf(renderer.browser, html, layout.work / "proofs.pdf", [(p.w, p.h) for p in proofs])
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:20]))
        for label, (name, pages) in deck_pages().items():
            n = office.write_deck(f[f"deck:{label}"], pages, pieces)
            log.info("Built %s (%d slides)", name, n)
        self.check_decks(f, office_app, layout.work / "office_check")
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_18x24"], marker=HERO_MARKER, canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _guide(self, browser, out: Path, links: dict[str, str] | None, base: dict) -> list[str]:
        from bot.generators.products.thanks_suite import print_pdf
        html = _env().get_template("printables/seating/guide.html").render(**guide_context(links), **base)
        errors = [f"{GUIDE}: {e}" for e in print_pdf(browser, html, out, [(8.5, 11)] * GUIDE_PAGES)]
        jpeg_art(out)
        return errors

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The Etsy files: print PDFs zipped by size family, the extras and the guide (each under 20 MB)."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for name, keys in ((ZIP_US, ("print_18x24", "print_24x36")), (ZIP_A, ("print_a2", "print_a1"))):
            with zipfile.ZipFile(buyer / name, "w", zipfile.ZIP_DEFLATED) as z:
                for key in keys:
                    z.write(f[key], f[key].name)
        for key in ("extras", "guide"):
            shutil.copy2(f[key], buyer / f[key].name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def check_decks(self, f: dict[str, Path], office_app: LibreOffice, out: Path) -> None:
        """Open every deck in LibreOffice: the slide count must match (a broken deck fails here)."""
        out.mkdir(parents=True, exist_ok=True)
        problems = []
        for label, count in self.deck_slide_counts().items():
            pdf = office_app.convert(f[f"deck:{label}"], out, "pdf")
            with fitz.open(pdf) as doc:
                if len(doc) != count:
                    problems.append(f"{f[f'deck:{label}'].name}: {len(doc)} slides, expected {count}")
        if problems:
            raise PdfError("Slides decks: " + "; ".join(problems))

    def relink(self, folder: Path, copy_links: dict[str, str], office_app: LibreOffice) -> list[Path]:
        """Rebuild the guide with every deck's /copy link (page 2) and refresh its Etsy copy."""
        f = self.files(folder)
        pieces = self.art_paths(load_config(), folder)
        base = dict(art={k: p.resolve().as_uri() for k, p in pieces.items()}, paper=sc.PAPER,
                    fonts=FONTS_DIR.resolve().as_uri(), font_files=sc.FONTS)
        with PdfRenderer(load_config().brand) as renderer:
            errors = self._guide(renderer.browser, f["guide"], copy_links, base)
        if errors:
            raise PdfError("; ".join(errors))
        with fitz.open(f["guide"]) as pdf:
            found = {link.get("uri") for page in pdf for link in page.get_links()}
        missing = [url for url in copy_links.values() if url not in found]
        if missing:
            raise PdfError(f"{GUIDE} is missing the links {missing}")
        shutil.copy2(f["guide"], ProductFolder(folder).buyer_dir / GUIDE)
        log.info("Guide relinked to %d Google Slides decks", len(copy_links))
        return list(self.theme_blanks(folder).values())

    def listing_content(self, year: int):
        from bot.generators.products.seating_listing import listing_content
        return listing_content()


register(Archetype("seating-chart-suite", "pdf", "wedding seating chart suite (Google Slides + print PDFs)",
                   lambda t: "seating" in t,
                   lambda keyword: SeatingSuiteBuilder(),
                   core_words=frozenset({"seating"}),             # "chart" alone pulls in size charts
                   vocabulary=frozenset({"seating", "chart", "plan", "template", "wedding", "editable", "printable",
                                         "sign", "arch", "burgundy", "floral", "find", "your", "seat", "table",
                                         "elegant", "alphabetical", "poster", "large"}),
                   tag_ideas=("seating chart", "wedding seating", "seating chart sign", "seating plan",
                              "find your seat sign", "burgundy wedding", "floral seating chart", "arch seating chart",
                              "seating chart poster", "wedding sign", "no canva template", "google slides",
                              "printable seating")))
