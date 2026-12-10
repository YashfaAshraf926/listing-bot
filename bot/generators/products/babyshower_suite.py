"""Baby Shower Games Printable Bundle: 60 games + 12 signs, answer keys and a host guide, in 3 color themes and
2 paper sizes, with an editable Google Slides deck per theme and size.

* Print PDFs (template printables/babyshower/games.html), Blank (the buyer's file, every theme x size) and Sample
  (handwritten example answers, Sage, for the listing images).
* Google Slides (.pptx, converted on upload; the buyer gets a /copy link): one slide per page. The page is printed
  in "slides" mode (every editable text laid out, then hidden) as the slide's picture, and each text becomes a real
  text box at its measured position, font, size and color (the recipe binder's method, reused).
* Etsy download: Thank-You-For-Purchase.pdf (the 6 Google Slides links, made at the Drive step) + one ZIP per
  theme with its US Letter and A4 PDFs (4 files, each under 20 MB).
"""
from __future__ import annotations

import logging
import re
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
from bot.generators.products import babyshower_art as ba
from bot.generators.products import babyshower_content as bc
from bot.generators.products.recipe_suite import measure_fields, write_slides
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = bc.STEM
TEMPLATE = "printables/babyshower/games.html"
LABELS = {"letter": "US-Letter", "a4": "A4"}
ETSY_MAX_MB = 20
SAMPLE_THEME = bc.THEMES[0]
CARD_GAP = 0.3                    # between the two 5 x 7 in cards of a sheet (they fill it: no footer)
NO_FOOTER = ("cover", "sign", "sign57")   # page kinds without the footer link (and card-game pages)
HERO_PAGE = "mommy-best"
SLIDES_FAMILIES = {"Script": "Playwrite US Trad", "Hand": "Playwrite US Trad", "Sans": "Jost"}
SAMPLE = dict(sample_name="Aunt Rose", sample_event="Celebrating Baby Carter", sample_date="June 14, 2027")


def print_name(theme: bc.Theme, paper: bc.Paper, sample: bool = False) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}-{'Sample-' if sample else ''}{LABELS[paper.key]}.pdf"


def slides_name(theme: bc.Theme, paper: bc.Paper) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}-Google-Slides-{LABELS[paper.key]}.pptx"


def zip_name(theme: bc.Theme) -> str:
    return f"{STEM}-{theme.label.replace(' ', '-')}.zip"


def deck_label(theme: bc.Theme, paper: bc.Paper) -> str:
    return f"{theme.label}, {paper.label}"


def marker(key: str) -> str:
    return bc.BY_PAGE[key].marker


# ---------------------------------------------------------------- template helpers
CUE = re.compile(r"\{([LR])\}")


def cues(text: str) -> list[tuple[str, bool]]:
    """A passing-game verse as (text, is_cue) parts: {L} / {R} become LEFT / RIGHT."""
    out, pos = [], 0
    for m in CUE.finditer(text):
        out.append((text[pos:m.start()], False))
        out.append(("LEFT" if m.group(1) == "L" else "RIGHT", True))
        pos = m.end()
    out.append((text[pos:], False))
    return [p for p in out if p[0]]


def plain_cues(text: str) -> str:
    return "".join(part for part, _cue in cues(text))


def fill_story(story: str) -> str:
    """The fill-in story with a write-in line after each number: (1) becomes (1) ________."""
    return re.sub(r"\((\d+)\)", r"(\1) ____________", story)


def guide_games(part: int, ct=bc) -> tuple[bc.Game, ...]:
    return ct.GAMES[part * ct.GUIDE_PER_PAGE:(part + 1) * ct.GUIDE_PER_PAGE]


def toc_columns(ct=bc) -> list[list[tuple[str, list[dict]]]]:
    """The contents (every game + the signs and keys) in 2 columns, split between groups."""
    groups: dict[str, list[dict]] = {}
    for g in ct.GAMES:
        groups.setdefault(ct.BY_GROUP[g.group].title, []).append(dict(title=g.title, page=ct.first_page(g.key)))
    groups["Signs and answer keys"] = [
        dict(title="Host guide", page=ct.page_number("guide-1")),
        dict(title="Signs, 8 x 10 in", page=ct.page_number(f"sign-{ct.SIGNS[0].key}")),
        dict(title="Signs, 5 x 7 in", page=ct.page_number("signs57-1")),
        dict(title="Answer keys", page=ct.page_number("keys-1"))]
    items = list(groups.items())
    total = sum(len(rows) + 1.6 for _g, rows in items)
    left, count = [], 0.0
    for grp in items:
        if count + (len(grp[1]) + 1.6) / 2 > total / 2 and left:
            break
        left.append(grp)
        count += len(grp[1]) + 1.6
    return [left, items[len(left):]]


def toc_link_count(ct=bc) -> int:
    return sum(len(rows) for col in toc_columns(ct) for _g, rows in col)


def sign_font(title: str, base: int) -> float:
    """The sign title's size: long titles step down so they stay on one line."""
    return round(base * min(1.0, 12 / max(len(title), 1)) if len(title) > 12 else base, 1)


def numbers(paper: bc.Paper, ct=bc) -> dict:
    """Every size and position for this paper (inches unless noted). US Letter and A4 share one layout; A4's
    extra height goes to the body, so rows stay evenly spread."""
    body_top, body_bottom = 2.72, 0.66
    body_h = paper.h - body_top - body_bottom
    cards_top = (paper.h - (2 * bc.CARD_H + CARD_GAP)) / 2
    pb_cell = min((paper.w - 2 * 0.62 - 0.3) / 10 - 0.01, (body_h + 0.32 - 2 * (0.36 + 0.28) - 0.25) / 10)
    groups_index = {g.title: i for i, g in enumerate(ct.GROUPS)}
    groups_index["Signs and answer keys"] = 0
    return dict(
        mx=0.62, head_h=1.55, title_top=0.95, title_h=1.25, h1=27, name_top=2.28, body_top=body_top,
        body_bottom=body_bottom, foot_b=0.32, q_w=56, cards_top=round(cards_top, 3), card_gap=CARD_GAP,
        card_w=bc.CARD_W, card_h=bc.CARD_H, cover_top=3.0 if paper is bc.LETTER else 3.2, cover_art_h=2.9, cover_motifs_b=1.05,
        cover_motif_h=1.15, cover_motifs=(5, 0, 10, 6), toc_cols=toc_columns(ct), grp_index=groups_index,
        toc_size=10, toc_lh=1.3 if paper is bc.LETTER else 1.45, emoji_h=0.82,
        ws_cell=lambda size: round(min(0.42, 5.9 / size), 3), ws_font=lambda size: 14 if size <= 12 else 12.5,
        story_size=11.5, fill_row=0.3, story_fill_size=15, pin_d=1.75, pb_w=round(pb_cell * 5, 3),
        pb_cell=round(pb_cell, 3), key_cell=0.22, sign_w=bc.SIGN_W, sign_h=bc.SIGN_H)


FRAME_ZOOM = 0.9            # the layout scaled inside the owner's frame: 11 pt body text prints at 9.9 pt


def frame_numbers(paper) -> dict:
    """Where the content sits inside the owner's watercolor frame (inches): the scaled layout, centered, and the
    soft wash panel behind it (the frame's flowers stay visible on all 4 edges and in the corners)."""
    return dict(fz=FRAME_ZOOM, fx=round(paper.w * (1 - FRAME_ZOOM) / 2, 3), fy=round(paper.h * (1 - FRAME_ZOOM) / 2, 3),
                panel_x=round(paper.w * 0.1, 3), panel_t=round(paper.h * 0.11, 3), panel_b=round(paper.h * 0.07, 3))


COPY = dict(footer="Baby Shower Games", cover_lines=("Baby Shower", "Games"), cover_event="Celebrating baby",
            dont_say="BABY", letter_to="Dear Baby,",
            cover_box="left: 22%; right: 22%; top: 50%; transform: translateY(-50%);", cover_size=38, cover_lh=1.95)


def context(theme: bc.Theme, paper: bc.Paper, mode: str, title: str, art: dict[str, Path], ct=bc,
            counts: tuple[int, int] | None = None) -> dict:
    """The template's data for one theme, paper and mode. `ct` is the content module (babyshower_content, or
    bridal_content: the same names); `counts` (games, signs) overrides the printed counts (the bridal draft)."""
    games, signs = counts or (ct.GAME_COUNT, ct.SIGN_COUNT)
    return dict(
        title=title, mode=mode, theme=theme, paper=paper, pages=ct.PAGES, games=ct.BY_KEY,
        groups=ct.BY_GROUP, groups_list=ct.GROUPS, fonts=FONTS_DIR.resolve().as_uri(), font_files=ct.FONTS,
        art={k: v.resolve().as_uri() for k, v in art.items()}, c=dict(ink=ct.INK, muted=ct.MUTED),
        game_count=games, sign_count=signs, key_games=len(ct.KEYED),
        picture_card_count=ct.PICTURE_BINGO_CARDS, picture_cards=ct.picture_cards(), word_cards=ct.word_cards(),
        word_card_count=ct.WORD_BINGO_CARDS, guide_pages=ct.GUIDE_PAGES, key_pages=ct.KEY_PAGES,
        guide_games=lambda part: guide_games(part, ct), first_page=ct.first_page, icons=getattr(ct, "PICTURE_ICONS", ct.ICONS),
        bingo_words=ct.BINGO_WORDS, how=ct.HOW_TO, match_letters=ct.match_letters, search_of=ct.search_of,
        seek_layout=ct.seek_layout, cues=cues, plain_cues=plain_cues, fill_story=fill_story, signs=ct.SIGNS,
        sign_font=sign_font, list_keys=ct.LIST_KEYS, key_answers=ct.key_answers, searches=ct.SEARCHES,
        card_games=ct.CARD_GAMES, copy=getattr(ct, "COPY", COPY), **getattr(ct, "SAMPLE", SAMPLE),
        **{**numbers(paper, ct), **frame_numbers(paper), **getattr(ct, "NUMBERS", {})})


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]))


def render(theme: bc.Theme, paper: bc.Paper, mode: str, art: dict[str, Path]) -> str:
    label = {"blank": "", "sample": " (example)", "slides": ""}[mode]
    return _env().get_template(TEMPLATE).render(
        **context(theme, paper, mode, f"Baby Shower Games{label}, {theme.label}, {paper.label}", art))


def check_links(pdf_path: Path, ct=bc) -> list[str]:
    """The contents page links to every game, the signs and the keys; every page with a footer links back."""
    errors = []
    with fitz.open(pdf_path) as pdf:
        targets = [link.get("page") for link in pdf[1].get_links() if link.get("page") != 1]
        no_back = [n + 1 for n in range(2, len(pdf)) if has_footer(ct.PAGES[n], ct)
                   and 1 not in [lk.get("page") for lk in pdf[n].get_links()]]
    if len(targets) != toc_link_count(ct) or any(t is None or t < 0 for t in targets):
        errors.append(f"{pdf_path.name}: contents page has {len(targets)} working links, expected {toc_link_count(ct)}")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


def has_footer(page: bc.Page, ct=bc) -> bool:
    """Pages with the footer (and its link back to the contents): not the cover, signs or 5 x 7 card sheets."""
    return page.kind not in NO_FOOTER and not (page.game and ct.BY_KEY[page.game].kind in ct.CARD_GAMES)


def _families(fields: list[dict]) -> list[dict]:
    """Field font families as the Google Fonts the deck uses."""
    for f in fields:
        css = f["family"].split(",")[0].strip().strip('"')
        f["family"] = SLIDES_FAMILIES.get(css, "Jost")
    return fields


class BabyShowerBuilder:
    archetype = "baby-shower-games"
    format = "suite"                           # the decks become Google Slides at the Drive step
    name = bc.PRODUCT_NAME
    convert_sample = False
    thank_you_name = "Thank-You-For-Purchase.pdf"
    slides_fonts = bc.SLIDES_FONTS
    type_label = "Baby shower games: printable PDF (US Letter + A4, 3 themes) + editable Google Slides"
    pages = bc.PAGE_COUNT

    def expected_pages(self, path: Path) -> int | None:
        return bc.PAGE_COUNT if path.suffix.lower() in (".pdf", ".pptx") and path.name.startswith(STEM) else None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for t in bc.THEMES:
            for p in bc.PAPERS:
                out[f"print_{t.key}_{p.key}"] = layout.blank_dir / print_name(t, p)
                out[f"slides_{t.key}_{p.key}"] = layout.blank_dir / slides_name(t, p)
        for p in bc.PAPERS:
            out[f"sample_{p.key}"] = layout.sample_dir / print_name(SAMPLE_THEME, p, sample=True)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The decks that become Google Slides (Sage, US Letter first: the default link)."""
        f = self.files(folder)
        return {deck_label(t, p): f[f"slides_{t.key}_{p.key}"] for t in bc.THEMES for p in bc.PAPERS}

    def deck_slide_counts(self) -> dict[str, int]:
        return {deck_label(t, p): bc.PAGE_COUNT for t in bc.THEMES for p in bc.PAPERS}

    def buyer_files(self, folder: Path) -> list[Path]:
        buyer = ProductFolder(folder).buyer_dir
        return [buyer / zip_name(t) for t in bc.THEMES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        main, sample = f["print_sage_letter"], f["sample_letter"]
        extras = tuple(p for p in f.values() if p not in (main, sample))
        return SourceFiles(folder, main, sample, layout.hero, layout.hero_full, extras=extras,
                           previews={k: layout.work / f"theme_{k}.pdf" for k in ("blush", "blue")})

    def art_paths(self) -> dict[str, Path]:
        return ba.prepare()

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products.thanks_suite import print_pdf
        ProductFolder(folder).create()
        f = self.files(folder)
        art = self.art_paths()
        errors: list[str] = []
        work = ProductFolder(folder).work
        work.mkdir(parents=True, exist_ok=True)
        with PdfRenderer(config.brand) as renderer, tempfile.TemporaryDirectory(dir=work, prefix=".slides_") as tmp:
            for p in bc.PAPERS:
                sizes = [(p.w, p.h)] * bc.PAGE_COUNT
                html = render(SAMPLE_THEME, p, "sample", art)
                errors += [f"{f[f'sample_{p.key}'].name}: {e}" for e in
                           print_pdf(renderer.browser, html, f[f"sample_{p.key}"], sizes)]
                for t in bc.THEMES:
                    out = f[f"print_{t.key}_{p.key}"]
                    errors += [f"{out.name}: {e}" for e in print_pdf(renderer.browser, render(t, p, "blank", art),
                                                                     out, sizes)]
                    errors += check_links(out)
                    log.info("Built %s (%d pages, %.1f MB)", out.name, bc.PAGE_COUNT, out.stat().st_size / 1e6)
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
        """One ZIP per theme (its US Letter + A4 PDFs); the Drive step adds the Thank You PDF: 4 Etsy files."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        keep = {zip_name(t) for t in bc.THEMES} | {self.thank_you_name}
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in keep:
                stale.unlink()
        for t in bc.THEMES:
            with zipfile.ZipFile(buyer / zip_name(t), "w", zipfile.ZIP_DEFLATED) as z:
                for p in bc.PAPERS:
                    src = f[f"print_{t.key}_{p.key}"]
                    z.write(src, src.name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size >= ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def thank_you_page(self, copy_links: dict[str, str]):
        """Page 2 of the Thank You PDF: a Google Slides button per theme and size (keys of theme_blanks)."""
        from bot.thankyou import LinkButton, LinksPage
        missing = [label for label in self.deck_slide_counts() if label not in copy_links]
        if missing:
            raise PdfError(f"No Google Slides link for: {', '.join(missing)}")
        columns = tuple((p.label, tuple(LinkButton(t.label, f"{bc.PAGE_COUNT} pages", copy_links[deck_label(t, p)])
                                        for t in bc.THEMES)) for p in bc.PAPERS)
        accent = tuple(int(SAMPLE_THEME.accent[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return LinksPage(title="Your Baby Shower Games",
                         intro="Click a button, then “Make a copy”: your copy opens in Google Slides.",
                         columns=columns,
                         note="Print-ready PDFs: in the ZIPs of your Etsy download.",
                         accent=accent)

    def listing_content(self, year: int):
        from bot.generators.products.babyshower_listing import listing_content
        return listing_content()


register(Archetype("baby-shower-games", "pdf", "baby shower games (printable PDF + Google Slides, 3 themes)",
                   lambda t: "shower" in t and "game" in t and "baby" in t,
                   lambda keyword: BabyShowerBuilder(),
                   core_words=frozenset({"baby", "shower", "game"}),
                   vocabulary=frozenset({"baby", "shower", "game", "games", "printable", "bundle", "bingo", "trivia",
                                         "gender", "neutral", "editable", "sprinkle", "activity", "party", "pass",
                                         "bottle", "predictions", "advice", "who", "knows", "mommy", "best"}),
                   tag_ideas=("baby shower games", "baby shower bundle", "baby shower game", "pass the bottle",
                              "baby shower bingo", "who knows mommy", "baby shower trivia", "baby predictions",
                              "baby sprinkle game", "gender neutral game", "baby shower activity",
                              "printable games", "shower game bundle")))
