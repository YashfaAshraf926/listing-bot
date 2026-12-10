"""Listing images for the Cursive Writing Worksheets ("Rainbow Copybook" identity, CLAUDE.md Rule 3).

Modeled on what sells for "cursive writing worksheets" (references/cursive writing worksheets/
analysis.md; benchmark: a top seller for the keyword): bright, kid-friendly images with a multicolor
title, a cartoon kid and the real pages shown large. Ours use the owner's art (assets/cursive)
on warm pastel backgrounds, Rubik + school cursive, and real renders of the PDFs. Every image has
its own layout and color; every number comes from the generator.
"""
from __future__ import annotations

from bot.generators.products import cursive as cu
from bot.generators.products import cursive_content as cc
from bot.generators.products.cursive_art import CursiveArt
from bot.generators.products.cursive_warmup import WARMUPS
from bot.generators.xlsx_gen import Variant
from bot.images.content import (
    DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, Shot, VideoDetail,
)

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK
PAGE, BIG, HUGE, SMALL = 2800, 3400, 5600, 1400     # render widths (>= 2x the CSS width they are shown at)
INK = "26313C"
# Plain (not letter-spaced) phrases found only on those pages
COVER_MARKER, CERT_MARKER = "of guided practice", "has practiced all 52"
BA_MARKER, FAQ_MARKER = "How did my writing grow?", "Which file should I print?"

IDENTITY = Identity(
    key="cursive",
    accent="EE5D5D",            # coral (brand chart palette, the lowercase section)
    accent_deep="B8302F",
    ink=INK,
    paper="FFF6E9",             # warm cream
    wash="FDEEDF",
    line="F1D9C2",
    display=(FontFace("Rubik-Regular.ttf", 400), FontFace("Rubik-Bold.ttf", 700)),
    sans=(FontFace("Rubik-Regular.ttf", 400), FontFace("Rubik-Bold.ttf", 700)),
    video_background="2368B0",
)


def _version(key: str) -> str:
    """Render source: one of the extra PDFs (by its file stem, see images.package)."""
    return f"{cu.PRODUCT_NAME} - {cu.VERSIONS[key].label}"


def _page_box(paper_h_in: float = 11.0, size: cu.LineSize = cu.LARGE) -> tuple[float, float, float, float]:
    """The writing rows of a US Letter practice page, as page fractions (x0, y0, x1, y1)."""
    h = paper_h_in * cu.PT
    top = (cu.TOP + cu.HEADER_H + cu.HEADER_GAP - 4) / h
    bottom = (cu.TOP + cu.HEADER_H + cu.HEADER_GAP + size.rows * cu.row_pitch(cu.LETTER, size) + 2) / h
    side = (cu.SIDE - 6) / (8.5 * cu.PT)
    return side, top, 1 - side, bottom


def row_labels(box: tuple[float, float, float, float]) -> list[tuple[str, float]]:
    """The letter-page method (Large Lines): label + vertical center of its rows, as crop fractions."""
    h = 11.0 * cu.PT
    pitch = cu.row_pitch(cu.LETTER, cu.LARGE)
    body = cu.TOP + cu.HEADER_H + cu.HEADER_GAP
    y0, y1 = box[1] * h, box[3] * h
    groups = (("Copy the solid model", 0, 1), ("Trace the dots", 1, 3), ("The dots fade away", 3, 4),
              ("Write it on your own", 4, 5), ("Use it in real words", 5, 7))
    return [(text, round((body + (a + b) / 2 * pitch - y0) / (y1 - y0), 4)) for text, a, b in groups]


def art_uris() -> dict:
    """The owner's art for the images: characters at full size, stickers for confetti."""
    art = CursiveArt()
    stickers = art.stickers(320)
    return dict(
        girl=art.character("girl").uri, boy=art.character("boy").uri, cat=art.character("cat").uri,
        rainbow=art.character("rainbow").uri,
        stickers=tuple(s.uri for s in stickers if 0.7 <= s.aspect <= 1.45),
        tall=tuple(s.uri for s in stickers if s.aspect < 0.7),
    )


def listing_content() -> DesignedListing:
    pages = cu.PAGES
    box = _page_box()
    art = art_uris()
    standard = _version("standard")
    files = tuple(f"{cu.PRODUCT_NAME} - {v.label}.pdf" for v in cu.VERSIONS.values())
    rainbow = tuple(cu.THEMES[k].colour.lstrip("#") for k in cu.RAINBOW)

    renders = (
        RenderTarget("thumb_cover", BLANK, COVER_MARKER, PAGE, trim=False),
        RenderTarget("thumb_a", SAMPLE, cu.letter_marker("a"), PAGE, trim=False),
        RenderTarget("method_g", SAMPLE, cu.letter_marker("g"), 3800, trim=False, box=box),
        RenderTarget("chart", BLANK, "CURSIVE ALPHABET CHART", PAGE, trim=False),
        *(RenderTarget(f"mini_{ch}", SAMPLE, cu.letter_marker(ch), SMALL, trim=False) for ch in ("b", "k", "s", "M", "R", "W")),
        RenderTarget("strip", BLANK, cu.letter_marker("h"), HUGE, trim=False,
                     box=(box[0], box[1], box[2], box[1] + (box[3] - box[1]) * 3 / 7)),
        *(RenderTarget(f"warm{i}", BLANK, f"WARM-UP {i} OF {len(WARMUPS)}", PAGE, trim=False)
          for i in range(1, len(WARMUPS) + 1)),
        RenderTarget("joins", BLANK, "LETTER JOINS 3 OF 6", SMALL, trim=False),
        RenderTarget("words", BLANK, "WORD PRACTICE 1 OF 14", SMALL, trim=False),
        RenderTarget("sentences", BLANK, "SENTENCE PRACTICE 1 OF 14", SMALL, trim=False),
        RenderTarget("copy", BLANK, "COPYWORK 2 OF 8", SMALL, trim=False),
        RenderTarget("upper_s", SAMPLE, cu.letter_marker("D"), SMALL, trim=False),
        RenderTarget("faq_s", BLANK, FAQ_MARKER, SMALL, trim=False),
        RenderTarget("warm_s", SAMPLE, "WARM-UP 2 OF 3", SMALL, trim=False),
        RenderTarget("cert_s", SAMPLE, CERT_MARKER, SMALL, trim=False),
        RenderTarget("ba_sample", SAMPLE, BA_MARKER, BIG, trim=False),
        RenderTarget("ba_blank", BLANK, BA_MARKER, BIG, trim=False),
        RenderTarget("large_b", BLANK, cu.letter_marker("b"), PAGE, trim=False),
        RenderTarget("standard_b", standard, cu.letter_marker("b"), PAGE, trim=False),
        RenderTarget("tracker", SAMPLE, "PROGRESS TRACKER", PAGE, trim=False),
        RenderTarget("certificate", SAMPLE, CERT_MARKER, PAGE, trim=False),
        RenderTarget("faq", BLANK, FAQ_MARKER, PAGE, trim=False),
        RenderTarget("cover_s", SAMPLE, COVER_MARKER, SMALL * 2, trim=False),
    )
    inside = (("joins", "Letter joins", f"{len(cc.JOINS)} pages", "amber"),
              ("words", "Themed words", f"{len(cc.WORD_THEMES)} pages", "green"),
              ("sentences", "Sentences", f"{len(cc.SENTENCES)} pages", "teal"),
              ("copy", "Copywork", f"{len(cc.COPYWORK)} pages", "pink"),
              ("warm_s", "Warm-ups", f"{len(WARMUPS)} pages", "orange"),
              ("upper_s", "Uppercase A-Z", "26 pages", "violet"),
              ("faq_s", "Parent FAQ", "1 page", "blue"),
              ("cert_s", "Certificate", "1 page", "coral"))
    themes = {k: (t.colour.lstrip("#"), t.deep.lstrip("#"), t.tint.lstrip("#")) for k, t in cu.THEMES.items()}
    slots = (
        ImageSlot("Cursive_Worksheets", "thumb", "Cursive Writing Worksheets", "Printable PDF",
                  (("front_render", "thumb_a"), ("back_render", "thumb_cover"), ("pages", str(pages)),
                   ("rainbow", rainbow), ("boy", art["boy"]), ("stickers", art["stickers"]),
                   ("ribbon", "Large + Standard Lines · US Letter & A4"))),
        ImageSlot("Letter_Method", "method", "Trace, Fade, Then Write", "Every letter page",
                  (("render", "method_g"), ("labels", tuple(row_labels(box))), ("rainbow", rainbow),
                   ("cat", art["cat"]))),
        ImageSlot("Every_Letter", "alphabet", "A Page for Every Letter", "52 letter pages",
                  (("render", "chart"), ("mini_renders", tuple(f"mini_{ch}" for ch in ("b", "k", "s", "M", "R", "W"))),
                   ("stickers", art["stickers"]), ("note", "Tap a letter on the chart to jump to its page"))),
        ImageSlot("Light_Dots", "closeup", "Light Dots, Easy to Trace", "Up close",
                  (("render", "strip"), ("boy", art["boy"]),
                   ("points", (("Light gray dots", "Easy to see, easy to write over in pencil."),
                               ("Real joined cursive", "Dots follow the pen's path, letter to letter."),
                               ("Dark model letter", "A solid letter starts every first row."))))),
        ImageSlot("Warm_Ups", "warmups", "Warm Up the Hand First", f"{len(WARMUPS)} pre-writing pages",
                  (("renders", tuple(f"warm{i}" for i in range(1, len(WARMUPS) + 1))),
                   ("captions", tuple(title for title, _, _ in WARMUPS)), ("cat", art["cat"]),
                   ("strokes", tuple(p.name.capitalize() for _, _, patterns in WARMUPS for p in patterns)))),
        ImageSlot("Whats_Inside", "inside", f"{pages} Pages of Practice", "What's inside",
                  (("renders", tuple(r for r, _, _, _ in inside)),
                   ("captions", tuple((t, c, themes[k][0], themes[k][1]) for _, t, c, k in inside)))),
        ImageSlot("Before_After", "growth", "See Their Writing Grow", "Before and after page",
                  (("render", "ba_sample"), ("back_render", "ba_blank"), ("girl", art["girl"]),
                   ("notes", (("Before", f"First try in print, {cc.SAMPLE_DATE}"),
                              ("After", f"Joined cursive, {cc.SAMPLE_AFTER_DATE}"))),
                   ("stickers", art["stickers"]))),
        ImageSlot("Two_Line_Sizes", "sizes", "Two Line Sizes Included", "Grow with your writer",
                  (("left_render", "large_b"), ("right_render", "standard_b"),
                   ("labels", ((cu.LARGE.label, f"{cu.LARGE.rows} rows a page · {cu.LARGE.audience}"),
                               (cu.STANDARD.label, f"{cu.STANDARD.rows} rows a page · {cu.STANDARD.audience}"))),
                   ("note", "Both sizes in US Letter and A4"))),
        ImageSlot("Stars_Certificate", "reward", "Earn Stars and a Certificate", "Motivation built in",
                  (("left_render", "tracker"), ("right_render", "certificate"), ("rainbow_art", art["rainbow"]),
                   ("stickers", art["stickers"]),
                   ("notes", ("A star for every page", "Certificate of completion")))),
        ImageSlot("Five_PDFs", "files", "Five PDFs, Ready to Print", "Instant download",
                  (("render", "faq"), ("back_render", "cover_s"), ("files", files), ("girl", art["girl"]),
                   ("steps", ("Download the PDF on Etsy", "Open it on your computer or tablet", "Print the pages you need")),
                   ("facts", (f"{pages} pages in every file", "Parent FAQ inside", "Print as often as you like")))),
    )
    return DesignedListing(
        title=cu.PRODUCT_NAME,
        format_kicker="Printable PDF Worksheets",
        renders=renders,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("method_g", "zoom", (0.3, 0.3)), VideoDetail("chart", "zoom", (0.5, 0.35))),
        highlights=(f"{pages} pages", "Large + Standard lines", "US Letter & A4"),
        features=(
            Feature("pages", "52 letter pages", "Lowercase a-z and uppercase A-Z, each on its own page."),
            Feature("check", "Trace, fade, write", "Solid model, light dotted tracing, fading dots, then writing alone."),
            Feature("target", "Warm-ups to copywork", f"{len(WARMUPS)} warm-up pages, {len(cc.JOINS)} join pages, "
                    f"{len(cc.WORD_THEMES)} word pages, {len(cc.SENTENCES)} sentence pages and "
                    f"{len(cc.COPYWORK)} copywork pages."),
            Feature("link", "Clickable on a tablet", "Tap the contents, the alphabet chart or the A-Z bar."),
        ),
        included=(
            Shot("thumb_cover", "Cover", "Name page included"),
            Shot("faq", "Parent FAQ", "Ages, line sizes, printing"),
            Shot("chart", "Cursive alphabet chart", "Upper and lowercase"),
            Shot("warm1", "Warm-ups", "Lines, curves, loops"),
            Shot("large_b", "52 letter pages", "a-z and A-Z"),
            Shot("ba_sample", "Before and after", "See the progress"),
            Shot("tracker", "Progress tracker + certificate", "Stars for every page"),
        ),
        steps=(
            Feature("download", "Download", "Instant digital download after purchase."),
            Feature("pages", "Pick your version", "Large or Standard Lines, US Letter or A4."),
            Feature("printer", "Print and practice", "Print at home as often as you like."),
        ),
        apps=("US Letter", "A4", "Any PDF reader"),
        compat_note=f"Printable PDF  ·  {pages} portrait pages  ·  Instant download",
    )
