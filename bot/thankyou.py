"""Pipeline stage 7: "Thank You For Purchase.pdf" with the product's link (PRD 8.2).

The owner's Canva master is copied and an invisible clickable area is placed
over the words "Click here to edit this file". Nothing visible changes: the
pages are not re-drawn, only a link annotation (no border) is added. The
existing shop link is kept. The result is re-opened and verified.

Products with several editable files (one Google file per size) add a second page,
drawn here: a clear labeled button for every /copy link (LinksPage). Page 1 then
gets one small line pointing to it, and its link still opens the first file.
"""
from __future__ import annotations

import logging
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz

log = logging.getLogger(__name__)

OUTPUT_NAME = "Thank-You-For-Purchase.pdf"           # Etsy-safe: letters, numbers, hyphens, periods
LINK_TEXT = "Click here to edit this file"
SHOP_URL_PART = "etsy.com"          # the shop link in your own Thank You master PDF
LINK_PADDING_PT = 4                       # PRD: text box plus ~4 pt
_URL = re.compile(r"^https://[^\s\"'<>]+$")

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
PAGE_2_HINT = "Every editable template has its own button on page 2"
_MARGIN = 26.0            # pt, page 2 margins
_GAP = 14.0               # pt, between columns
_TOP = 100.0              # pt, first button row (title, intro and column headings above)
_BUTTON_H = 36.0
_BUTTON_GAP = 8.0
_INK = (0.17, 0.15, 0.15)
_MUTED = (0.33, 0.30, 0.30)
_PAPER = (0.988, 0.973, 0.957)


class ThankYouError(Exception):
    """The Thank You PDF could not be made or failed verification."""


@dataclass(frozen=True)
class LinkButton:
    label: str            # bold first line, e.g. "Seating Chart + Sign"
    detail: str           # second line, e.g. "18 x 24 in"
    url: str


@dataclass(frozen=True)
class LinksPage:
    """Page 2: every editable file as a labeled button, in 1 or 2 columns."""

    title: str                                                  # script heading
    intro: str                                                  # one line under the title
    columns: tuple[tuple[str, tuple[LinkButton, ...]], ...]     # (heading, buttons) per column
    note: str = ""                                              # a soft card in a shorter column's free slot
    accent: tuple[float, float, float] = (0.43, 0.12, 0.18)
    link_text: str = LINK_TEXT      # page 1's link words; products with nothing to edit say what opens
    hint: str = PAGE_2_HINT         # page 1's small line pointing to page 2

    @property
    def buttons(self) -> list[LinkButton]:
        return [b for _heading, buttons in self.columns for b in buttons]


def _links(page: fitz.Page) -> list[str]:
    return [link.get("uri", "") for link in page.get_links() if link.get("kind") == fitz.LINK_URI]


def make_thank_you_pdf(template: Path, out_dir: Path, product_url: str, out_name: str = OUTPUT_NAME,
                       links_page: LinksPage | None = None) -> Path:
    """Copy the master, link "Click here to edit this file" to `product_url`, verify, return the path.

    out_name: the file name buyers download (some products need an Etsy-safe name with hyphens).
    links_page: adds page 2 with a button for every editable file (products sold as several files)."""
    if not _URL.match(product_url or ""):
        raise ThankYouError(f"Product link must be a full https:// address, got: {product_url!r}")
    if links_page:
        _check_links_page(links_page)
    if not template.is_file():
        raise ThankYouError(f"Thank You master not found: {template}. Put it in assets/ as the PRD says.")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / out_name

    with fitz.open(template) as doc:
        if len(doc) != 1:
            raise ThankYouError(f"The Thank You master should have 1 page, it has {len(doc)}.")
        page = doc[0]
        hits = page.search_for(LINK_TEXT)
        if len(hits) != 1:
            raise ThankYouError(f"Expected the text '{LINK_TEXT}' once in the master, found {len(hits)}.")
        if not any(SHOP_URL_PART in uri for uri in _links(page)):
            raise ThankYouError(f"The master has no {SHOP_URL_PART} link; check the template.")
        if any(uri == product_url for uri in _links(page)):
            raise ThankYouError("The master already contains this product link.")
        target = hits[0]
        if links_page and links_page.link_text != LINK_TEXT:      # before the link: redaction removes links
            target = _replace_link_text(page, hits[0], links_page.link_text)
        area = target + (-LINK_PADDING_PT, -LINK_PADDING_PT, LINK_PADDING_PT, LINK_PADDING_PT)
        page.insert_link({"kind": fitz.LINK_URI, "from": area & page.rect, "uri": product_url})
        if links_page:
            _add_hint(page, hits[0], links_page.hint)
            _draw_links_page(doc, links_page)
        # Write to a temp file first so a failure never leaves a half-written PDF behind
        with tempfile.NamedTemporaryFile(dir=out_dir, suffix=".pdf", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            doc.save(tmp_path, garbage=0 if not links_page else 3, deflate=bool(links_page))
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    try:
        verify_thank_you_pdf(tmp_path, product_url, links_page)
        shutil.move(str(tmp_path), out_path)
    except PermissionError as exc:
        tmp_path.unlink(missing_ok=True)
        raise ThankYouError(f"Could not write '{out_path.name}'. If it is open, close it and run again.") from exc
    finally:
        tmp_path.unlink(missing_ok=True)
    log.info("Thank You PDF %s -> %s%s", out_path, product_url,
             f" (+ page 2 with {len(links_page.buttons)} buttons)" if links_page else "")
    return out_path


def verify_thank_you_pdf(path: Path, product_url: str, links_page: LinksPage | None = None) -> None:
    """PRD 8.2 step 6: exactly one link to the product, and the shop link still there.

    With a links page: page 2 links each button once, and each link covers its button's label."""
    with fitz.open(path) as doc:
        if len(doc) != (2 if links_page else 1):
            raise ThankYouError(f"Thank You PDF should have {2 if links_page else 1} page(s), found {len(doc)}.")
        page = doc[0]
        uris = _links(page)
        product = [u for u in uris if u == product_url]
        shop = [u for u in uris if SHOP_URL_PART in u]
        if len(product) != 1:
            raise ThankYouError(f"Thank You PDF should link the product once, found {len(product)}.")
        if len(shop) != 1:
            raise ThankYouError(f"Thank You PDF should keep the shop link once, found {len(shop)}.")
        if len(uris) != 2:
            raise ThankYouError(f"Thank You PDF should have exactly 2 links, found {len(uris)}: {uris}")
        words = links_page.link_text if links_page else LINK_TEXT
        found = page.search_for(words)
        if len(found) != 1:
            raise ThankYouError(f"Page 1 should show '{words}' once, found {len(found)}.")
        target = found[0]
        link_area = next(fitz.Rect(l["from"]) for l in page.get_links() if l.get("uri") == product_url)
        if not link_area.contains(target):
            raise ThankYouError(f"The product link does not cover the '{words}' text.")
        if links_page:
            _verify_links_page(doc[1], links_page)


# --- page 2: the links page ------------------------------------------------------------------------------

def _fonts() -> dict[str, fitz.Font]:
    return {"script": fitz.Font(fontfile=str(FONTS / "PinyonScript-Regular.ttf")),
            "bold": fitz.Font(fontfile=str(FONTS / "Figtree-SemiBold.ttf")),
            "heavy": fitz.Font(fontfile=str(FONTS / "Figtree-ExtraBold.ttf")),
            "body": fitz.Font(fontfile=str(FONTS / "Figtree-Regular.ttf"))}


def _rows(spec: LinksPage) -> int:
    longest = max(len(buttons) for _h, buttons in spec.columns)
    has_room = any(len(buttons) < longest for _h, buttons in spec.columns)
    return longest + (1 if spec.note and not has_room else 0)


def layout(page_rect: fitz.Rect, spec: LinksPage) -> dict:
    """Every box on page 2 (pt). Shared by drawing and the checks, so they always agree.
    The block (title to last row) is centered vertically, so a short page has no empty bottom half."""
    ncols = len(spec.columns)
    col_w = (page_rect.width - 2 * _MARGIN - _GAP * (ncols - 1)) / ncols
    rows = _rows(spec)
    height = _TOP + rows * (_BUTTON_H + _BUTTON_GAP) - _BUTTON_GAP - _MARGIN
    shift = max(0.0, (page_rect.height - height) / 2 - _MARGIN)
    top = _TOP + shift
    bottom = top + rows * (_BUTTON_H + _BUTTON_GAP) - _BUTTON_GAP
    buttons, heads, note = [], [], None
    for c, (_heading, column) in enumerate(spec.columns):
        x0 = _MARGIN + c * (col_w + _GAP)
        heads.append(fitz.Rect(x0, top - 15, x0 + col_w, top - 4))
        for r, button in enumerate(column):
            y0 = top + r * (_BUTTON_H + _BUTTON_GAP)
            buttons.append((button, fitz.Rect(x0, y0, x0 + col_w, y0 + _BUTTON_H)))
        if spec.note and note is None and len(column) < rows:
            note = fitz.Rect(x0, top + len(column) * (_BUTTON_H + _BUTTON_GAP), x0 + col_w, bottom)
    return dict(col_w=col_w, buttons=buttons, heads=heads, note=note, bottom=bottom, shift=shift)


def _check_links_page(spec: LinksPage) -> None:
    if not spec.columns or len(spec.columns) > 2 or not all(b for _h, b in spec.columns):
        raise ThankYouError("The links page takes 1 or 2 columns, each with at least one button.")
    urls = [b.url for b in spec.buttons]
    bad = [u for u in urls if not _URL.match(u or "")]
    if bad:
        raise ThankYouError(f"Links page: every button needs a full https:// link, got {bad}")
    if len(set(urls)) != len(urls):
        raise ThankYouError("Links page: two buttons share the same link.")


def _centered(page: fitz.Page, font: fitz.Font, name: str, text: str, size: float, x0: float, x1: float,
              baseline: float, color) -> None:
    width = font.text_length(text, fontsize=size)
    if width > x1 - x0:
        raise ThankYouError(f"Links page: '{text}' is too wide for its box ({width:.0f} > {x1 - x0:.0f} pt).")
    page.insert_text(((x0 + x1 - width) / 2, baseline), text, fontname=name, fontsize=size, color=color)


def _replace_link_text(page: fitz.Page, rect: fitz.Rect, words: str) -> fitz.Rect:
    """Page 1: the master's link words removed (redacted, not just covered) and `words` drawn in their place,
    in the same size, weight, color and underline, centered on the same spot."""
    pix = page.get_pixmap(dpi=72, clip=fitz.Rect(2, rect.y0, 6, rect.y1))
    paper = tuple(c / 255 for c in pix.pixel(0, 0)[:3])
    page.add_redact_annot(rect + (-1, -1, 1, 2), fill=paper)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    font = _fonts()["heavy"]
    size = rect.height * 0.95
    while font.text_length(words, fontsize=size) > page.rect.width - 60:
        size -= 0.25
    width = font.text_length(words, fontsize=size)
    x0, baseline = (rect.x0 + rect.x1 - width) / 2, rect.y1 - rect.height * 0.22
    page.insert_font(fontname="zvheavy", fontbuffer=font.buffer)
    page.insert_text((x0, baseline), words, fontname="zvheavy", fontsize=size, color=(0, 0, 0))
    page.draw_line((x0, baseline + 2.2), (x0 + width, baseline + 2.2), color=(0, 0, 0), width=1.1)
    return fitz.Rect(x0, baseline - size * 0.8, x0 + width, baseline + 3)


def _add_hint(page: fitz.Page, link_text: fitz.Rect, hint: str = PAGE_2_HINT) -> None:
    """Page 1: one small centered line under the link words."""
    font, size = _fonts()["body"], 9.5
    baseline = link_text.y1 + 14
    band = fitz.Rect(0, baseline - size, page.rect.width, baseline + 4)
    # Thin rules of the master that start inside the hint's band (the column divider) start below it
    # instead: covered in the page's own background color, so the hint never touches a line.
    pix = page.get_pixmap(dpi=72, clip=fitz.Rect(2, band.y0, 6, band.y1))
    paper = tuple(c / 255 for c in pix.pixel(0, 0)[:3])
    for drawing in page.get_drawings():
        rule = drawing["rect"]
        if min(rule.width, rule.height) < 3 and rule.intersects(band):
            page.draw_rect((rule + (-1, -1, 1, 0)) & band, color=None, fill=paper)       # incl. line caps
    page.insert_font(fontname="zvbody", fontbuffer=font.buffer)
    _centered(page, font, "zvbody", hint, size, 0, page.rect.width, baseline, _MUTED)


def _draw_links_page(doc: fitz.Document, spec: LinksPage) -> None:
    first = doc[0].rect
    page = doc.new_page(width=first.width, height=first.height)
    fonts = _fonts()
    for name, font in fonts.items():
        page.insert_font(fontname=f"zv{name}", fontbuffer=font.buffer)
    box = layout(page.rect, spec)
    if box["bottom"] > page.rect.height - _MARGIN:
        raise ThankYouError("Links page: too many buttons for the page.")
    accent, width = spec.accent, page.rect.width
    page.draw_rect(page.rect, color=None, fill=_PAPER)
    page.draw_rect(fitz.Rect(page.rect) + (10, 10, -10, -10), color=accent, width=0.6)
    y = _MARGIN + box["shift"]
    _centered(page, fonts["script"], "zvscript", spec.title, 30, _MARGIN, width - _MARGIN, y + 30, accent)
    _centered(page, fonts["body"], "zvbody", spec.intro, 10, _MARGIN, width - _MARGIN, y + 50, _INK)
    for (heading, _b), rect in zip(spec.columns, box["heads"]):
        _centered(page, fonts["bold"], "zvbold", heading.upper(), 8.5, rect.x0, rect.x1, rect.y1, accent)
    for button, rect in box["buttons"]:
        page.draw_rect(rect, color=None, fill=accent, radius=0.2)
        _centered(page, fonts["bold"], "zvbold", button.label, 11, rect.x0 + 10, rect.x1 - 10,
                  rect.y0 + 16, (1, 1, 1))
        _centered(page, fonts["body"], "zvbody", button.detail, 9.5, rect.x0 + 10, rect.x1 - 10,
                  rect.y0 + 29, (1, 1, 1))
        page.insert_link({"kind": fitz.LINK_URI, "from": rect, "uri": button.url})
    if box["note"]:
        soft = tuple(1 - (1 - c) * 0.10 for c in accent)
        _note(page, fonts["body"], spec.note, box["note"], accent, soft)


def _note(page: fitz.Page, font: fitz.Font, text: str, rect: fitz.Rect, accent, soft) -> None:
    """A soft card with the note, wrapped and centered in it."""
    page.draw_rect(rect, color=accent, width=0.6, fill=soft, radius=0.16)
    size, lead, width = 9.5, 12.5, rect.width - 20
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.text_length(trial, fontsize=size) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    if len(lines) * lead > rect.height - 8:
        raise ThankYouError("Links page: the note is too long for its card.")
    first = rect.y0 + (rect.height - len(lines) * lead) / 2 + lead - 3
    for i, ln in enumerate(lines):
        _centered(page, font, "zvbody", ln, size, rect.x0 + 10, rect.x1 - 10, first + i * lead, _INK)


def _verify_links_page(page: fitz.Page, spec: LinksPage) -> None:
    links = [l for l in page.get_links() if l.get("kind") == fitz.LINK_URI]
    uris = [l["uri"] for l in links]
    if sorted(uris) != sorted(b.url for b in spec.buttons):
        raise ThankYouError(f"Links page should link each button once, found {uris}")
    for button in spec.buttons:
        area = fitz.Rect(next(l["from"] for l in links if l["uri"] == button.url))
        if not any(area.contains(h) for h in page.search_for(button.detail)):
            raise ThankYouError(f"Links page: the link for '{button.label}, {button.detail}' misses its button.")
