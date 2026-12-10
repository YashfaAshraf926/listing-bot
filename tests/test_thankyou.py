"""Thank You For Purchase.pdf (PRD 8.2)."""
from pathlib import Path

import pymupdf
import pytest

from bot.config import PROJECT_ROOT
from bot.thankyou import (
    LINK_TEXT, OUTPUT_NAME, ThankYouError, make_thank_you_pdf, verify_thank_you_pdf,
)

MASTER = PROJECT_ROOT / "assets" / "Thank_You_For_Purchase.pdf"
URL = "https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789abcdEFG/copy"


def _render(path: Path) -> bytes:
    with pymupdf.open(path) as doc:
        return doc[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).samples


def test_link_added_and_shop_link_kept(tmp_path):
    out = make_thank_you_pdf(MASTER, tmp_path, URL)
    assert out.name == OUTPUT_NAME
    with pymupdf.open(out) as doc:
        page = doc[0]
        uris = sorted(link["uri"] for link in page.get_links())
        assert uris == sorted([URL, "https://yourshop.etsy.com"])
        product = next(pymupdf.Rect(l["from"]) for l in page.get_links() if l["uri"] == URL)
        assert product.contains(page.search_for(LINK_TEXT)[0])


def test_design_is_unchanged(tmp_path):
    """Same page size, same text, identical pixels: only an invisible link was added."""
    out = make_thank_you_pdf(MASTER, tmp_path, URL)
    with pymupdf.open(MASTER) as a, pymupdf.open(out) as b:
        assert a[0].rect == b[0].rect and len(b) == 1
        assert a[0].get_text() == b[0].get_text()
    assert _render(MASTER) == _render(out)


def test_master_file_is_not_modified(tmp_path):
    before = MASTER.read_bytes()
    make_thank_you_pdf(MASTER, tmp_path, URL)
    assert MASTER.read_bytes() == before


def test_rerun_replaces_the_pdf(tmp_path):
    make_thank_you_pdf(MASTER, tmp_path, URL)
    other = URL.replace("1AbC", "9XyZ")
    out = make_thank_you_pdf(MASTER, tmp_path, other)
    verify_thank_you_pdf(out, other)
    assert [p.name for p in tmp_path.iterdir()] == [OUTPUT_NAME]       # no temp files left


@pytest.mark.parametrize("url", ["", "docs.google.com/x", "http://insecure.example/copy", "https://a b"])
def test_bad_links_rejected(tmp_path, url):
    with pytest.raises(ThankYouError, match="https://"):
        make_thank_you_pdf(MASTER, tmp_path, url)


def test_missing_master(tmp_path):
    with pytest.raises(ThankYouError, match="not found"):
        make_thank_you_pdf(tmp_path / "missing.pdf", tmp_path, URL)


def test_master_without_link_text(tmp_path):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Something else")
    path = tmp_path / "other.pdf"
    doc.save(path)
    with pytest.raises(ThankYouError, match="Click here to edit this file"):
        make_thank_you_pdf(path, tmp_path / "out", URL)


def test_verify_catches_missing_product_link(tmp_path):
    with pytest.raises(ThankYouError, match="product once"):
        verify_thank_you_pdf(MASTER, URL)


# --- page 2: one button per editable file (products sold as several Google files) ---------------------

from bot.thankyou import PAGE_2_HINT, LinkButton, LinksPage, layout  # noqa: E402


def _links_page(n_left=4, n_right=3, note="Print files are in your download.") -> LinksPage:
    def button(i):
        return LinkButton("Template", f"Size {i}", f"https://docs.google.com/presentation/d/id{i}/copy")
    return LinksPage("Your Templates", "Click a button, then Make a copy.",
                     (("Left", tuple(button(i) for i in range(n_left))),
                      ("Right", tuple(button(10 + i) for i in range(n_right)))), note=note)


def test_links_page_has_a_working_button_for_every_file(tmp_path):
    spec = _links_page()
    out = make_thank_you_pdf(MASTER, tmp_path, spec.buttons[0].url, links_page=spec)
    verify_thank_you_pdf(out, spec.buttons[0].url, spec)
    with pymupdf.open(out) as doc:
        assert len(doc) == 2 and doc[1].rect == doc[0].rect
        assert doc[0].search_for(PAGE_2_HINT)
        page = doc[1]
        links = {l["uri"]: pymupdf.Rect(l["from"]) for l in page.get_links()}
        assert set(links) == {b.url for b in spec.buttons}
        for button in spec.buttons:            # each link covers its own label and nothing else's
            hits = [h for h in page.search_for(button.detail) if links[button.url].contains(h)]
            assert len(hits) == 1
        fonts = {f[3] for f in page.get_fonts()}
        assert any("Figtree" in f for f in fonts) and any("Pinyon" in f for f in fonts)


def test_links_page_boxes_stay_inside_the_margins():
    spec = _links_page()
    with pymupdf.open(MASTER) as doc:
        rect = doc[0].rect
    box = layout(rect, spec)
    inner = rect + (20, 20, -20, -20)
    for _b, r in box["buttons"]:
        assert inner.contains(r)
    assert box["note"] is not None and inner.contains(box["note"])      # the shorter column's free slot
    rects = [r for _b, r in box["buttons"]] + [box["note"]]
    assert not any(a.intersects(b) for i, a in enumerate(rects) for b in rects[i + 1:])


def test_page_one_hint_touches_no_line(tmp_path):
    spec = _links_page()
    out = make_thank_you_pdf(MASTER, tmp_path, spec.buttons[0].url, links_page=spec)
    with pymupdf.open(out) as doc:
        page = doc[0]
        hint = page.search_for(PAGE_2_HINT)[0]
        clip = page.get_pixmap(dpi=300, clip=hint + (-2, -2, 2, 2), colorspace=pymupdf.csGRAY)
        # a vertical rule would leave a dark column through the whole band; text alone does not
        rows, cols = clip.height, clip.width
        dark = [sum(clip.pixel(x, y)[0] < 120 for y in range(rows)) for x in range(cols)]
        assert max(dark) < rows * 0.8


def test_links_page_without_it_stays_one_page(tmp_path):
    out = make_thank_you_pdf(MASTER, tmp_path, URL)
    with pymupdf.open(out) as doc:
        assert len(doc) == 1 and not doc[0].search_for(PAGE_2_HINT)


@pytest.mark.parametrize("spec", [
    _links_page(n_left=6, n_right=6),                                       # too many rows
    LinksPage("T", "i", (("A", (LinkButton("x", "1", "https://a.com/1"), LinkButton("x", "2", "https://a.com/1"))),)),
    LinksPage("T", "i", (("A", (LinkButton("x", "1", "http://a.com/1"),)),)),
    _links_page(note="word " * 60),                                         # note too long
])
def test_links_page_rejects_bad_specs(tmp_path, spec):
    with pytest.raises(ThankYouError):
        make_thank_you_pdf(MASTER, tmp_path, "https://docs.google.com/presentation/d/first/copy", links_page=spec)


def test_folder_product_says_open_not_edit_on_page_1(tmp_path):
    from dataclasses import replace
    spec = replace(LinksPage("Your Papers", "Click the button.",
                             (("The papers", (LinkButton("All Papers", "JPG", URL),)),), note="ZIPs are in your download."),
                   link_text="Click here to open your papers", hint="All papers are in one folder: see page 2")
    out = make_thank_you_pdf(MASTER, tmp_path, URL, links_page=spec)
    with pymupdf.open(out) as doc:
        text = doc[0].get_text()
        assert "Click here to open your papers" in text
        assert "edit this file" not in text and "editable" not in text
        assert "All papers are in one folder" in text


def test_short_links_page_is_centered_vertically():
    rect = pymupdf.Rect(0, 0, 420, 298)
    spec = LinksPage("Your Papers", "Intro", (("Papers", (LinkButton("All", "JPG", URL),)),), note="Note")
    box = layout(rect, spec)
    title_top = 26 + box["shift"]
    assert abs(title_top - (rect.height - box["bottom"])) < 2       # same space above the title and below
