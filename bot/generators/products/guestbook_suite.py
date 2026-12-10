"""Baby Shower Guest Book Printable (Baby's First ABC Book): 52 letter pages to color (26 color and write + 26
color and draw), cover, title page, host page, signs (8 x 10 and 5 x 7 in), 4 wishes pages and a closing page, in the
games bundle's 3 themes and 2 sizes, with an editable Google Slides deck per theme and size.

Same machinery as the games bundle (babyshower_suite): print PDFs, a Sample (Sage, example handwriting) for the
listing images, Google Slides decks with real text boxes, and one ZIP per theme for the Etsy download (+ the Thank
You PDF with the 6 /copy links, made at the Drive step).
"""
from __future__ import annotations

import logging
import shutil
import tempfile
import zipfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import babyshower_art as ba
from bot.generators.products import babyshower_suite as bs
from bot.generators.products import guestbook_content as gc
from bot.generators.products import guestbook_lineart as la
from bot.generators.products.recipe_suite import measure_fields, write_slides
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = gc.STEM
TEMPLATE = "printables/guestbook/book.html"
LABELS = {"letter": "US-Letter", "a4": "A4", "5x7": "5x7", "4x6": "4x6"}
ETSY_MAX_MB = 20
SAMPLE_THEME = gc.THEMES[0]
SAMPLE_LETTER = "A"
# the Sample's letters already colored and filled in by guests (listing images): word, wish (2 lines), guest
SAMPLES = {"A": ("Adventure", "May every day be full of adventure", "and every night end with a story.", "Aunt Rose"),
           "B": ("Bedtime stories", "Sweet dreams, little one,", "we love you already.", "Grandpa Joe"),
           "C": ("Cuddles", "Lots of cuddles and giggles", "from all of us!", "Mia, age 7"),
           "M": ("Moonlight", "Shine bright like the moon", "and dream big.", "Uncle Dave"),
           "D": ("Dreams", "May all your dreams", "be sweet and big.", "Nana Sue"),
           "F": ("Family", "You are loved by a big,", "happy family.", "Aunt Kate"),
           "H": ("Hugs", "Hugs and kisses", "every single day.", "Grandma Lou"),
           "L": ("Love", "You were loved", "before you were born.", "Mom and Dad"),
           "S": ("Sunshine", "You are our sunshine,", "little one.", "Uncle Ben"),
           "T": ("Teddy bears", "Soft teddy bears", "and sweet lullabies.", "Lily, age 5")}
SAMPLE_PREVIEWS = ("blush", "blue")      # colored sample pages in the other 2 themes (listing images only, _work)
MINI_HEIGHT = 9.5        # the mini sizes are laid out on a page this tall (in), then scaled down to the paper
HERO_PAGE = "write-A"
CARD_GAP = 0.3
CRAYONS = ("F4B6B9", "F9D9A0", "B9D8B0", "A9C6E4")   # the sample's colored-in letter (pink, butter, sage, blue)
SLIDES_FAMILIES = {"Script": "Playwrite US Trad", "Hand": "Playwrite US Trad", "Sans": "Jost", "Letter": "Rubik"}


def print_name(theme, paper, sample: bool = False) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}-{'Sample-' if sample else ''}{LABELS[paper.key]}.pdf"


def slides_name(theme, paper) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}-Google-Slides-{LABELS[paper.key]}.pptx"


def zip_name(theme) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}.zip"


def deck_label(theme, paper) -> str:
    return f"{theme.label}, {paper.label}"


def marker(key: str) -> str:
    return gc.BY_PAGE[key].marker


def letter_paths(text: str) -> tuple[str, float, float]:
    """`text` in Rubik Bold as one SVG path (font units, y down) with its advance width and cap height: the letters
    to color are drawn as vector outlines, not stroked text (a PDF would turn that into an unembedded Type3 font)."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    font = TTFont(FONTS_DIR / gc.FONTS["letter"])
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    pen = SVGPathPen(glyphs)
    x = 0.0
    for ch in text:
        name = cmap[ord(ch)]
        glyphs[name].draw(TransformPen(pen, (1, 0, 0, -1, x, 0)))
        x += glyphs[name].width
    return pen.getCommands(), x, float(font["OS/2"].sCapHeight)


def letter_svg(text: str, w: float, h: float, stroke: float, colored: tuple[str, ...] = ()) -> str:
    """An SVG (w x h in) with `text` as outline letters, centered, sized to fill the box. `colored` (sample file
    only): the letters filled with soft crayon colors, as a guest would color them."""
    d, adv, cap = letter_paths(text)
    pad = stroke * 4
    scale = min((w * 72 - 2 * pad) / adv, (h * 72 - 2 * pad) / (cap * 1.32))
    tx = (w * 72 - adv * scale) / 2
    ty = (h * 72 + cap * scale) / 2 - cap * 0.06 * scale
    fill, defs = "#fff", ""
    if colored:
        stops = "".join(f'<stop offset="{i / (len(colored) - 1):.2f}" stop-color="#{c}"/>' for i, c in enumerate(colored))
        defs, fill = f'<defs><linearGradient id="crayon" x1="0" y1="0" x2="1" y2="1">{stops}</linearGradient></defs>', "url(#crayon)"
    return (f'<svg style="flex: none; display: block;" width="{w}in" height="{h}in" viewBox="0 0 {w * 72:.2f} {h * 72:.2f}">'
            f'{defs}<path d="{d}" transform="translate({tx:.2f} {ty:.2f}) scale({scale:.5f})" fill="{fill}" '
            f'stroke="var(--accent)" stroke-width="{stroke / scale:.2f}" stroke-linejoin="round"/></svg>')


def layout_paper(paper) -> tuple:
    """(the page the layout is drawn on, its scale to the real paper): US Letter and A4 are drawn as they are; the
    mini books (5 x 7, 4 x 6 in) on a page MINI_HEIGHT tall with the paper's proportions, then scaled down."""
    if paper.key not in gc.SMALL:
        return paper, 1.0
    zoom = paper.h / MINI_HEIGHT
    return gc.bc.Paper(paper.key, paper.label, round(paper.w / zoom, 3), MINI_HEIGHT), round(zoom, 4)


def crayons_for(letter: str) -> tuple[str, ...]:
    i = gc.LETTERS.index(letter)
    return CRAYONS[i % 4:] + CRAYONS[:i % 4]


def numbers(paper) -> dict:
    """Sizes for this (layout) paper, inches. The big letter grows with the page height (A4 is taller); the picture
    to color sits beside it."""
    inner = paper.w - 1.24
    letter_w = round(inner * 0.62, 2)
    letter_h = round(min(paper.h * 0.42 - 0.25, letter_w * 0.66), 2)      # the row fits the letters' real height
    mini = paper.key in gc.SMALL
    return dict(letter_top=1.3, letter_h=letter_h, letter_w=letter_w, mini=mini,
                pic_size=round(min(letter_h - 0.4, inner * 0.34), 2), draw_letter_w=2.3 if mini else 3.0,
                draw_letter_h=2.5, stroke=3.2, cover_top=2.45 if mini else 3.0, cover_abc=38 if mini else 44,
                cover_motif_h=0.8 if mini else 1.1, draw_head_pt=17 if mini else 20,
                cards_top=round((paper.h - (2 * gc.CARD_H + CARD_GAP)) / 2, 3), card_gap=CARD_GAP,
                card_w=gc.CARD_W, card_h=gc.CARD_H, sign_w=gc.SIGN_W, sign_h=gc.SIGN_H)


def context(theme, paper, mode: str, title: str, art: dict[str, Path]) -> dict:
    layout, zoom = layout_paper(paper)
    return dict(title=title, mode=mode, theme=theme, paper=layout, real=paper, zoom=zoom, pages=gc.pages_for(paper),
                fonts=FONTS_DIR.resolve().as_uri(),
                font_files=gc.FONTS, art={k: v.resolve().as_uri() for k, v in art.items()},
                c=dict(ink=gc.INK, muted=gc.MUTED), how=gc.HOW_TO, examples=gc.EXAMPLES, sample=gc.SAMPLE,
                sample_wishes=gc.SAMPLE_WISHES, sample_letter=SAMPLE_LETTER, wish_pages=gc.WISH_PAGES,
                letter_svg=letter_svg, crayons_for=crayons_for, samples=SAMPLES, picture=la.picture_svg, word=la.word,
                theme_accent=f"#{theme.accent}", **numbers(layout), **bs.frame_numbers(layout))


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def render(theme, paper, mode: str, art: dict[str, Path]) -> str:
    label = " (example)" if mode == "sample" else ""
    return _env().get_template(TEMPLATE).render(
        **context(theme, paper, mode, f"Baby's First ABC Book{label}, {theme.label}, {paper.label}", art))


def _families(fields: list[dict]) -> list[dict]:
    for f in fields:
        f["family"] = SLIDES_FAMILIES.get(f["family"].split(",")[0].strip().strip('"'), "Jost")
    return fields


class GuestBookBuilder:
    archetype = "baby-shower-guest-book"
    format = "suite"
    name = gc.PRODUCT_NAME
    convert_sample = False
    thank_you_name = "Thank-You-For-Purchase.pdf"
    slides_fonts = gc.SLIDES_FONTS
    type_label = ("ABC coloring guest book: printable PDF (US Letter, A4, 5x7, 4x6; 3 themes) + editable Google Slides "
                  "(US Letter, A4)")
    pages = gc.PAGE_COUNT

    def expected_pages(self, path: Path) -> int | None:
        if path.suffix.lower() not in (".pdf", ".pptx") or not path.name.startswith(STEM):
            return None
        mini = next((p for p in gc.PRINT_PAPERS if p.key in gc.SMALL and path.stem.endswith(LABELS[p.key])), None)
        return len(gc.pages_for(mini)) if mini else gc.PAGE_COUNT

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for t in gc.THEMES:
            for p in gc.PRINT_PAPERS:
                out[f"print_{t.key}_{p.key}"] = layout.blank_dir / print_name(t, p)
            for p in gc.PAPERS:
                out[f"slides_{t.key}_{p.key}"] = layout.blank_dir / slides_name(t, p)
        for p in gc.PAPERS:
            out[f"sample_{p.key}"] = layout.sample_dir / print_name(SAMPLE_THEME, p, sample=True)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        f = self.files(folder)
        return {deck_label(t, p): f[f"slides_{t.key}_{p.key}"] for t in gc.THEMES for p in gc.PAPERS}

    def deck_slide_counts(self) -> dict[str, int]:
        return {deck_label(t, p): gc.PAGE_COUNT for t in gc.THEMES for p in gc.PAPERS}

    def buyer_files(self, folder: Path) -> list[Path]:
        buyer = ProductFolder(folder).buyer_dir
        return [buyer / zip_name(t) for t in gc.THEMES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        main, sample = f["print_sage_letter"], f["sample_letter"]
        extras = tuple(p for p in f.values() if p not in (main, sample))
        return SourceFiles(folder, main, sample, layout.hero, layout.hero_full, extras=extras,
                           previews={**{k: layout.work / f"theme_{k}.pdf" for k in ("blush", "blue")},
                                     **{f"sample_{k}": layout.work / f"sample_{k}.pdf" for k in SAMPLE_PREVIEWS}})

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = ba.prepare()
        errors: list[str] = []
        work = ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        with PdfRenderer(config.brand) as renderer, tempfile.TemporaryDirectory(dir=work, prefix=".slides_") as tmp:
            for p in gc.PRINT_PAPERS:
                sizes = [(p.w, p.h)] * len(gc.pages_for(p))
                for t in gc.THEMES:
                    if p.key in gc.SMALL:             # the mini books: print PDFs only
                        out = f[f"print_{t.key}_{p.key}"]
                        errors += [f"{out.name}: {e}" for e in print_pdf(renderer.browser, render(t, p, "blank", art),
                                                                         out, sizes)]
                        log.info("Built %s (%d pages, %.1f MB)", out.name, len(sizes), out.stat().st_size / 1e6)
                if p.key in gc.SMALL:
                    continue
                errors += [f"{f[f'sample_{p.key}'].name}: {e}" for e in
                           print_pdf(renderer.browser, render(SAMPLE_THEME, p, "sample", art), f[f"sample_{p.key}"],
                                     sizes)]
                if p is gc.LETTER:
                    for k in SAMPLE_PREVIEWS:
                        out = work / f"sample_{k}.pdf"
                        errors += [f"{out.name}: {e}" for e in
                                   print_pdf(renderer.browser, render(gc.BY_THEME[k], p, "sample", art), out, sizes)]
                for t in gc.THEMES:
                    out = f[f"print_{t.key}_{p.key}"]
                    errors += [f"{out.name}: {e}" for e in print_pdf(renderer.browser, render(t, p, "blank", art),
                                                                     out, sizes)]
                    log.info("Built %s (%d pages, %.1f MB)", out.name, len(sizes), out.stat().st_size / 1e6)
                    html = render(t, p, "slides", art)
                    background = Path(tmp) / f"slides_{t.key}_{p.key}.pdf"
                    errors += [f"slides {t.label} {p.label}: {e}" for e in
                               print_pdf(renderer.browser, html, background, sizes)]
                    fields = _families(measure_fields(renderer.browser, html, Path(tmp)))
                    count = write_slides(f[f"slides_{t.key}_{p.key}"], p, background, fields)
                    log.info("Built %s (%d slides, %d text boxes)", f[f"slides_{t.key}_{p.key}"].name, count,
                             len(fields))
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:30]))
        self._buyer_folder(folder, f)
        for k in ("blush", "blue"):                       # render-only copies for the listing images (_work)
            shutil.copy2(f[f"print_{k}_letter"], ProductFolder(folder).work / f"theme_{k}.pdf")
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=marker(HERO_PAGE), canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """One ZIP per theme (US Letter + A4 PDFs); the Drive step adds the Thank You PDF: 4 Etsy files."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        keep = {zip_name(t) for t in gc.THEMES} | {self.thank_you_name}
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in keep:
                stale.unlink()
        for t in gc.THEMES:
            with zipfile.ZipFile(buyer / zip_name(t), "w", zipfile.ZIP_DEFLATED) as z:
                for p in gc.PRINT_PAPERS:
                    src = f[f"print_{t.key}_{p.key}"]
                    z.write(src, src.name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size >= ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def thank_you_page(self, copy_links: dict[str, str]):
        from bot.thankyou import LinkButton, LinksPage
        missing = [label for label in self.deck_slide_counts() if label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        columns = tuple((p.label, tuple(LinkButton(t.label, f"{gc.PAGE_COUNT} pages", copy_links[deck_label(t, p)])
                                        for t in gc.THEMES)) for p in gc.PAPERS)
        accent = tuple(int(SAMPLE_THEME.accent[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return LinksPage(title="Your Baby Shower Guest Book",
                         intro="Click a button, then “Make a copy”: your copy opens in Google Slides.",
                         columns=columns,
                         note="Print-ready PDFs (4 sizes): in your Etsy download ZIPs.",
                         accent=accent)

    def listing_content(self, year: int):
        from bot.generators.products.guestbook_listing import listing_content
        return listing_content()


register(Archetype("baby-shower-guest-book", "pdf", "ABC coloring guest book (printable PDF + Google Slides, 3 themes)",
                   lambda t: "guest" in t and "book" in t and bool(t & {"baby", "shower", "abc"}),
                   lambda keyword: GuestBookBuilder(),
                   core_words=frozenset({"guest", "book", "abc"}),
                   vocabulary=frozenset({"baby", "shower", "guest", "book", "abc", "coloring", "printable", "first",
                                         "alphabet", "keepsake", "alternative", "sign", "activity", "editable"}),
                   tag_ideas=("baby shower guest book", "abc coloring book", "baby's first abc", "guest book sign",
                              "baby shower activity", "alphabet coloring", "baby shower keepsake",
                              "guestbook alternative", "abc baby shower", "baby shower coloring",
                              "printable guest book", "baby book abc", "shower guest book")))
