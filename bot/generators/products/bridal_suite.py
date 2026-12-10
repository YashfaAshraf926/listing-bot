"""Bridal Shower Games Bundle on the shower games engine (babyshower_suite + games.html, content: bridal_content).

Rule 13 (design approval first): `build_draft` renders the draft pages (every page of bridal_content, one US Letter
file per color variant, Champagne Gold with handwritten example answers) into `_work/draft/`, then only listing
image 01 (the collage thumbnail) and `06 Notes/thumbnail_vs_benchmark.png`. The full bundle (60 games, 12 signs,
Google Slides decks, A4, images 02-10, video, Drive) is built only after the owner approves the thumbnail.

    .venv/Scripts/python -m bot.generators.products.bridal_suite draft
"""
from __future__ import annotations

import argparse
import io
import logging
from pathlib import Path

from bot.config import AppConfig, load_config
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import babyshower_suite as bs
from bot.generators.products import bridal_art as ra
from bot.generators.products.babyshower_art import _save_png
from bot.generators.products import bridal_content as rc
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

KEYWORD = "bridal shower games"
DRAFT_THEMES = ("champagne", "blush", "blue")
SAMPLE_THEME = rc.BY_THEME["champagne"]
SAMPLE_PREVIEWS = ("blush", "blue")              # filled pages of other variants (the Rule 15 thumbnail shows Blush Pink)


def render(theme, paper, mode: str, art: dict[str, Path], draft: bool = True) -> str:
    """One theme and paper of the bundle as HTML (games.html with the bridal content and wording). The draft shows
    the planned counts (60 games, 12 signs) on the cover."""
    label = {"blank": "", "sample": " (example)", "slides": ""}[mode]
    counts = (rc.PLANNED_GAMES, rc.PLANNED_SIGNS) if draft else None
    ctx = bs.context(theme, paper, mode, f"Bridal Shower Games{label}, {theme.label}, {paper.label}", art, ct=rc,
                     counts=counts)
    return bs._env().get_template(bs.TEMPLATE).render(**ctx)


FRAME_DPI = 220                 # the pre-rendered page frame (sharp in print; one image per theme and paper)


def frame_backgrounds(browser, art: dict[str, Path], papers=None) -> dict[str, Path]:
    """Each theme's page frame (the owner's frame art with its CSS filter, multiplied on the page color) rendered
    once per paper size as a JPEG: "<theme>:framebg:<paper>". The pages use it as their background, so a PDF holds
    one frame image instead of a full-page bitmap per page (about 10x smaller). Cached next to the prepared art."""
    import hashlib
    h = rc.COPY["hero"]
    out: dict[str, Path] = {}
    for paper in papers or rc.PAPERS:
        for theme in rc.THEMES:
            frame = art[f"{theme.key}:frame"]
            css = (f".pg {{ position: relative; width: {paper.w}in; height: {paper.h}in; background: "
                   f"#{h['colors'][theme.key][2]}; overflow: hidden; }}"
                   f".pg::before {{ content: ''; position: absolute; inset: {h['frame_inset']}in; border: "
                   f"{h['frame_width']}in solid transparent; border-image: url('{frame.resolve().as_uri()}') "
                   f"{h['frame_slice']} round; filter: {h['frame_filter'][theme.key]}; mix-blend-mode: multiply; }}")
            key = hashlib.sha1(f"{css}{FRAME_DPI}".encode()).hexdigest()[:10]
            path = frame.parent / f"framebg_{theme.key}_{paper.key}_{key}.jpg"
            if not path.is_file():
                page = browser.new_page(viewport={"width": round(paper.w * 96), "height": round(paper.h * 96)},
                                        device_scale_factor=FRAME_DPI / 96)
                html = path.with_suffix(".html")
                html.write_text(f"<html><body style='margin: 0;'><style>{css}</style><div class='pg'></div>"
                                "</body></html>", encoding="utf-8")
                try:
                    page.goto(html.resolve().as_uri(), wait_until="networkidle")
                    path.write_bytes(page.locator(".pg").screenshot(type="jpeg", quality=92))
                finally:
                    page.close()
                    html.unlink(missing_ok=True)
            out[f"{theme.key}:framebg:{paper.key}"] = path
    return {**out, **tinted_decor(browser, art)}


def tinted_decor(browser, art: dict[str, Path]) -> dict[str, Path]:
    """The bow and pearl decor of the game pages with each theme's CSS tint baked in (transparent PNGs):
    "<theme>:dk:<motif>". A CSS filter in the page would turn the decor into a new bitmap on every page."""
    import hashlib
    from PIL import Image
    d = rc.COPY["hero"]["decor"]
    out: dict[str, Path] = {}
    for theme in rc.THEMES:
        for motif in (d["bow"], d["pearls"]):
            src = art[f"{theme.key}:{motif}"]
            key = hashlib.sha1(f"{d['tint'][theme.key]}".encode()).hexdigest()[:10]
            path = src.parent / f"dk_{theme.key}_{motif}_{key}.png"
            if not path.is_file():
                with Image.open(src) as im:
                    w, h = im.size
                html = path.with_suffix(".html")
                html.write_text(f"<html><body style='margin: 0; background: transparent;'><img src='"
                                f"{src.resolve().as_uri()}' style='display: block; width: {w}px; height: {h}px; "
                                f"filter: {d['tint'][theme.key]};'></body></html>", encoding="utf-8")
                page = browser.new_page(viewport={"width": w, "height": h})
                try:
                    page.goto(html.resolve().as_uri(), wait_until="networkidle")
                    shot = page.locator("img").screenshot(type="png", omit_background=True)
                    with Image.open(io.BytesIO(shot)) as im:
                        _save_png(im.convert("RGBA"), path)          # 256 colors + alpha, like the other cut-outs
                finally:
                    page.close()
                    html.unlink(missing_ok=True)
            out[f"{theme.key}:dk:{motif}"] = path
    return out


def draft_name(theme_key: str, sample: bool = False) -> str:
    return f"draft_{theme_key}{'_sample' if sample else ''}.pdf"


def build_draft_pages(config: AppConfig, folder: Path) -> SourceFiles:
    """The draft pages (US Letter): Champagne Gold sample + blank, Blush Pink and Dusty Blue blank."""
    from bot.generators.products.thanks_suite import print_pdf
    missing = ra.missing()
    if missing:
        raise PdfError(f"Art missing in assets/{rc.ART_FOLDER}: {', '.join(missing)}")
    layout = ProductFolder(folder)
    layout.create()
    out = layout.work / "draft"
    art = ra.prepare()
    paper = rc.LETTER
    sizes = [(paper.w, paper.h)] * rc.PAGE_COUNT
    files: dict[str, Path] = {}
    errors: list[str] = []
    with PdfRenderer(config.brand) as renderer:
        art = {**art, **frame_backgrounds(renderer.browser, art, (paper,))}
        for key in DRAFT_THEMES:
            theme = rc.BY_THEME[key]
            for sample in ((False, True) if theme is SAMPLE_THEME or key in SAMPLE_PREVIEWS else (False,)):
                path = out / draft_name(key, sample)
                html = render(theme, paper, "sample" if sample else "blank", art)
                errors += [f"{path.name}: {e}" for e in print_pdf(renderer.browser, html, path, sizes)]
                files[draft_name(key, sample)] = path
                log.info("Draft %s (%d pages)", path.name, rc.PAGE_COUNT)
    if errors:
        raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:30]))
    return SourceFiles(folder, files[draft_name("champagne")], files[draft_name("champagne", True)],
                       layout.hero, layout.hero_full,
                       previews={"blush": files[draft_name("blush")], "blue": files[draft_name("blue")],
                                 **{f"{k}_sample": files[draft_name(k, True)] for k in SAMPLE_PREVIEWS}})


def existing_draft_pages(folder: Path) -> SourceFiles | None:
    """The draft pages already built (R3: never rebuild what passes), or None when any is missing or older than
    the content or the art."""
    out = ProductFolder(folder).work / "draft"
    files = {key: out / draft_name(key) for key in DRAFT_THEMES}
    sample = out / draft_name("champagne", True)
    extra = {f"{k}_sample": out / draft_name(k, True) for k in SAMPLE_PREVIEWS}
    paths = [*files.values(), sample, *extra.values()]
    if not all(f.is_file() for f in paths):
        return None
    inputs = [Path(rc.__file__), Path(bs.__file__), *(ra.source(n, ra.ASSETS) for n in ra.ALL_ART)]
    if max(f.stat().st_mtime for f in inputs) > min(f.stat().st_mtime for f in paths):
        return None
    layout = ProductFolder(folder)
    return SourceFiles(folder, files["champagne"], sample, layout.hero, layout.hero_full,
                       previews={"blush": files["blush"], "blue": files["blue"], **extra})


def build_draft(config: AppConfig, folder: Path) -> tuple[Path, Path, Path]:
    """Rules 13 + 15: the draft pages (reused when current), listing image 01 on the model's layout, the comparison
    with the model (`model_vs_mine.png`) and with the benchmark (`thumbnail_vs_benchmark.png`)."""
    from bot import model_pick
    from bot.daily import benchmark_thumb, thumb_compare
    from bot.generators.products.bridal_listing import draft_listing
    from bot.images.package import build_listing_images
    from bot.libreoffice import LibreOffice
    source = existing_draft_pages(folder) or build_draft_pages(config, folder)
    images = build_listing_images(draft_listing(), source, config, LibreOffice.from_config(config), only=1)
    thumb = images.paths[0]
    notes = ProductFolder(folder).notes_dir
    (notes / "asset_usage.md").write_text(ra.asset_usage_md(), encoding="utf-8")
    compare = notes / "thumbnail_vs_benchmark.png"
    thumb_compare(thumb, benchmark_thumb(KEYWORD), compare)
    return thumb, compare, model_pick.compare(KEYWORD, folder.name, thumb)


# ---------------------------------------------------------------- the full bundle (after the owner's OK, Dec 3)
HERO_PAGE = "bride-or-groom"
SLIDES_FAMILIES = {"Script": "Pinyon Script", "Hand": "Pinyon Script"}     # everything else: Playfair Display
LABELS = {"letter": "US-Letter", "a4": "A4"}


def print_name(theme, paper, sample: bool = False) -> str:
    return f"{rc.STEM}-{theme.label.replace(' ', '-')}-{'Sample-' if sample else ''}{LABELS[paper.key]}.pdf"


def slides_name(theme, paper) -> str:
    return f"{rc.STEM}-{theme.label.replace(' ', '-')}-Google-Slides-{LABELS[paper.key]}.pptx"


def zip_name(theme) -> str:
    return f"{rc.STEM}-{theme.label.replace(' ', '-')}.zip"


def deck_label(theme, paper) -> str:
    return f"{theme.label}, {paper.label}"


def _families(fields: list[dict]) -> list[dict]:
    """Field font families as the Google Fonts the deck uses (Pinyon Script + Playfair Display)."""
    for f in fields:
        css = f["family"].split(",")[0].strip().strip('"')
        f["family"] = SLIDES_FAMILIES.get(css, "Playfair Display")
    return fields


# render-only copies for the listing images (in _work: never deliverables), from these files
PREVIEWS = {"blush": "print_blush_letter", "blue": "print_blue_letter", "champagne": "print_champagne_letter",
            "champagne_a4": "print_champagne_a4", "blush_sample": "sample_blush", "blue_sample": "sample_blue"}


class BridalBuilder:
    """60 games + 12 signs, answer keys and a host guide; 3 color variants x 2 paper sizes; a print PDF and an
    editable Google Slides deck of each; filled samples of every variant (US Letter) for the listing images."""
    archetype = "bridal-shower-games"
    format = "suite"                           # the decks become Google Slides at the Drive step
    name = rc.PRODUCT_NAME
    convert_sample = False
    thank_you_name = "Thank-You-For-Purchase.pdf"
    slides_fonts = rc.SLIDES_FONTS
    type_label = "Bridal shower games: printable PDF (US Letter + A4, 3 color variants) + editable Google Slides"
    pages = rc.PAGE_COUNT

    def expected_pages(self, path: Path) -> int | None:
        return rc.PAGE_COUNT if path.suffix.lower() in (".pdf", ".pptx") and path.name.startswith(rc.STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for t in rc.THEMES:
            for p in rc.PAPERS:
                out[f"print_{t.key}_{p.key}"] = layout.blank_dir / print_name(t, p)
                out[f"slides_{t.key}_{p.key}"] = layout.blank_dir / slides_name(t, p)
            out[f"sample_{t.key}"] = layout.sample_dir / print_name(t, rc.LETTER, sample=True)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The decks that become Google Slides (Champagne Gold, US Letter first: the default link)."""
        f = self.files(folder)
        return {deck_label(t, p): f[f"slides_{t.key}_{p.key}"] for t in rc.THEMES for p in rc.PAPERS}

    def deck_slide_counts(self) -> dict[str, int]:
        return {deck_label(t, p): rc.PAGE_COUNT for t in rc.THEMES for p in rc.PAPERS}

    def buyer_files(self, folder: Path) -> list[Path]:
        buyer = ProductFolder(folder).buyer_dir
        return [buyer / zip_name(t) for t in rc.THEMES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        main, sample = f["print_champagne_letter"], f["sample_champagne"]
        extras = tuple(p for p in f.values() if p not in (main, sample))
        return SourceFiles(folder, main, sample, layout.hero, layout.hero_full, extras=extras,
                           previews={k: layout.work / f"preview_{k}.pdf" for k in PREVIEWS})

    def art_paths(self) -> dict[str, Path]:
        missing = ra.missing()
        if missing:
            raise PdfError(f"Art missing in assets/{rc.ART_FOLDER}: {', '.join(missing)}")
        return ra.prepare()

    def build(self, config: AppConfig, folder: Path, office_app) -> SourceFiles:
        import tempfile
        from bot.generators.hero import HeroImage, render_pdf_images
        from bot.generators.products.recipe_suite import measure_fields, write_slides
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = self.art_paths()
        errors: list[str] = []
        work = ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        with PdfRenderer(config.brand) as renderer, tempfile.TemporaryDirectory(dir=work, prefix=".slides_") as tmp:
            art = {**art, **frame_backgrounds(renderer.browser, art)}
            for t in rc.THEMES:
                sizes = [(rc.LETTER.w, rc.LETTER.h)] * rc.PAGE_COUNT
                out = f[f"sample_{t.key}"]
                errors += [f"{out.name}: {e}" for e in
                           print_pdf(renderer.browser, render(t, rc.LETTER, "sample", art, draft=False), out, sizes)]
            for p in rc.PAPERS:
                sizes = [(p.w, p.h)] * rc.PAGE_COUNT
                for t in rc.THEMES:
                    out = f[f"print_{t.key}_{p.key}"]
                    errors += [f"{out.name}: {e}" for e in
                               print_pdf(renderer.browser, render(t, p, "blank", art, draft=False), out, sizes)]
                    errors += bs.check_links(out, rc)
                    log.info("Built %s (%d pages, %.1f MB)", out.name, rc.PAGE_COUNT, out.stat().st_size / 1e6)
                    html = render(t, p, "slides", art, draft=False)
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
        self.copy_previews(folder)
        source = self.expected(folder)
        render_pdf_images(f["sample_blush"], marker=rc.BY_PAGE[HERO_PAGE].marker, canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def copy_previews(self, folder: Path) -> None:
        import shutil
        f, work = self.files(folder), ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        for key, src in PREVIEWS.items():
            shutil.copy2(f[src], work / f"preview_{key}.pdf")

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """One ZIP per color variant (its US Letter + A4 PDFs and its filled sample, so image 14's "filled sample"
        is in the buyer's download); the Drive step adds the Thank You PDF: 4 files."""
        import zipfile
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        keep = {zip_name(t) for t in rc.THEMES} | {self.thank_you_name}
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in keep:
                stale.unlink()
        for t in rc.THEMES:
            with zipfile.ZipFile(buyer / zip_name(t), "w", zipfile.ZIP_DEFLATED) as z:
                for p in rc.PAPERS:
                    src = f[f"print_{t.key}_{p.key}"]
                    z.write(src, src.name)
                z.write(f[f"sample_{t.key}"], f[f"sample_{t.key}"].name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size >= bs.ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {bs.ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def thank_you_page(self, copy_links: dict[str, str]):
        """Page 2 of the Thank You PDF: a Google Slides button per color variant and size."""
        from bot.thankyou import LinkButton, LinksPage
        missing = [label for label in self.deck_slide_counts() if label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        columns = tuple((p.label, tuple(LinkButton(t.label, f"{rc.PAGE_COUNT} pages", copy_links[deck_label(t, p)])
                                        for t in rc.THEMES)) for p in rc.PAPERS)
        accent = tuple(int(rc.BY_THEME["blush"].accent[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return LinksPage(title="Your Bridal Shower Games",
                         intro="Click a button, then \u201cMake a copy\u201d: your copy opens in Google Slides.",
                         columns=columns,
                         note="Print-ready PDFs: in the ZIPs of your Etsy download.",
                         accent=accent)

    def listing_content(self, year: int):
        from bot.generators.products.bridal_listing import listing_content
        return listing_content()


register(Archetype("bridal-shower-games", "pdf", "bridal shower games (printable PDF + Google Slides, 3 colors)",
                   lambda t: "shower" in t and "game" in t and "bridal" in t,
                   lambda keyword: BridalBuilder(),
                   core_words=frozenset({"bridal", "shower", "game"}),
                   vocabulary=frozenset({"bridal", "shower", "game", "games", "printable", "bundle", "bingo", "trivia",
                                         "bride", "groom", "wedding", "editable", "coquette", "bow", "pearl",
                                         "activity", "party", "who", "knows", "best", "said", "she", "he"}),
                   tag_ideas=("bridal shower games", "bridal shower bundle", "bridal shower game", "bride or groom",
                              "bridal shower bingo", "who knows the bride", "bridal shower trivia", "he said she said",
                              "coquette bridal", "wedding shower game", "bridal party games", "printable games",
                              "shower game bundle")))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bridal Shower Games Bundle (Rule 13 draft)")
    parser.add_argument("stage", choices=("draft",))
    parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = load_config()
    folder = config.resolve(config.paths.output_dir) / rc.PRODUCT_NAME
    for path in build_draft(config, folder):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
