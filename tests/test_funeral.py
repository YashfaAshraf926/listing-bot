"""Funeral Planner: structure, page count, sample data, Etsy file names, form fields, listing content."""
from __future__ import annotations

import re
from pathlib import Path

import pymupdf as fitz
import pytest

from bot.generators.products import find_entry, match_archetype
from bot.generators.products import funeral as fu
from bot.generators.products import funeral_content as fc
from bot.generators.products.funeral_listing import listing_content
from bot.generators.products.funeral_sample import SAMPLE, SAMPLE_PAGES

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("keyword", ["funeral planner", "end of life planner", "final wishes planner",
                                     "funeral planner printable"])
def test_keywords_map_to_the_funeral_planner(keyword):
    archetype, fmt, _ = match_archetype(keyword)
    assert archetype is not None and archetype.key == "funeral-planner" and fmt == "pdf"
    assert find_entry(keyword).name == "Funeral Planner"


def test_page_count_is_195_and_matches_the_built_pages():
    assert fu.PAGES == 195
    assert fu.COVER_OPTIONS == 11
    assert len(fu.build_sheets()) == fu.PAGES
    assert len(fu.build_sheets(sample=True)) == fu.SAMPLE_PAGE_COUNT == 1 + len(SAMPLE_PAGES)


def test_all_benchmark_sections_and_extras_are_covered():
    keys = {s.key for s in fc.SECTIONS}
    benchmark = {"personal", "insurance", "medical", "household", "financial", "documents", "vehicles", "funeral",
                 "emergency", "passwords", "contacts", "property", "business", "employment", "notes"}
    extras = {"care", "digital", "pets", "letters", "family"}
    assert benchmark | extras <= keys
    ids = {p.id for s in fc.SECTIONS for p in s.pages}
    assert {"first-30-days", "who-to-notify", "social-media", "pet-guardian", "letter", "document-map",
            "care-wishes"} <= ids


def test_every_form_page_fills_to_its_footer():
    for section in fc.SECTIONS:
        for page in section.pages:
            assert any(fc.fills(b) for b in page.blocks), f"{page.id} has no block that fills the page"


def test_page_ids_and_anchors_are_unique():
    anchors = [s.anchor for s in fu.build_sheets()]
    assert len(anchors) == len(set(anchors))


def test_legal_note_on_welcome_and_legal_pages():
    assert "not a legal document and not legal advice" in fc.LEGAL_NOTE
    legal = {p.id for s in fc.SECTIONS for p in s.pages if p.legal}
    assert {"will", "poa", "trusts", "health-decisions", "business-succession"} <= legal


def test_password_section_is_hints_with_a_safety_note():
    section = next(s for s in fc.SECTIONS if s.key == "passwords")
    assert section.title == "Password Hints"
    first = section.pages[0]
    assert any(b["k"] == "note" and b["text"] == fc.PASSWORD_NOTE for b in first.blocks)


def test_sample_data_fits_the_pages():
    ids = {p.id for s in fc.SECTIONS for p in s.pages}
    assert set(SAMPLE_PAGES) <= ids
    fu.build_sheets(sample=True)              # raises if a sample row has more values than columns


def test_listed_rows_never_exceed_fixed_rows():
    with pytest.raises(ValueError):
        fu.table_rows(fc.T("A", "B", rows=2, pre=("x", "y", "z")), [])


def test_etsy_safe_file_names_and_five_files():
    names = [v.file_name for v in fu.VERSIONS.values()]
    assert len(names) == 5
    assert all(re.fullmatch(r"[A-Za-z0-9.-]+", n) for n in names)


def test_add_form_fields_makes_text_fields_and_checkboxes(tmp_path):
    path = tmp_path / "form.pdf"
    with fitz.open() as pdf:
        pdf.new_page(width=612, height=792)
        pdf.save(path)
    fields = [{"p": 0, "k": "text", "x": 100, "y": 100, "w": 200, "h": 24},
              {"p": 0, "k": "check", "x": 100, "y": 200, "w": 14, "h": 14},
              {"p": 0, "k": "area", "x": 100, "y": 300, "w": 300, "h": 200}]
    assert fu.add_form_fields(path, fields) == 3
    with fitz.open(path) as pdf:
        page = pdf[0]
        widgets = list(page.widgets())
        assert pdf.is_form_pdf == 3
        kinds = sorted(w.field_type for w in widgets)
        assert kinds == sorted([fitz.PDF_WIDGET_TYPE_TEXT, fitz.PDF_WIDGET_TYPE_CHECKBOX, fitz.PDF_WIDGET_TYPE_TEXT])
        check = next(w for w in widgets if w.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX)
        assert check.on_state() == "Yes"
        text = next(w for w in widgets if w.field_type == fitz.PDF_WIDGET_TYPE_TEXT and w.rect.height < 30)
        # CSS px -> pt, top-left origin -> PDF rect
        assert tuple(text.rect) == pytest.approx((75, 75, 225, 93), abs=0.05)


def test_listing_content_has_ten_unique_layouts_with_true_numbers():
    content = listing_content()
    assert len(content.slots) == 10
    assert len({s.template for s in content.slots}) == 10
    thumb = content.slots[0]
    assert thumb.headline == "Funeral Planner" and thumb.values["pages"] == str(fu.PAGES)
    slots = {s.name: s for s in content.slots}
    tiles = slots["Twenty_Sections"].values["tiles"]
    assert sum(n for _, _, n in tiles) + 4 + fu.COVER_OPTIONS == fu.PAGES
    for slot in content.slots:
        assert slot.render_names() <= content.render_names()


def test_cover_image_shows_every_real_cover():
    content = listing_content()
    slot = next(s for s in content.slots if s.name == "Cover_Options")
    covers = slot.values["cover_renders"]
    assert len(covers) == len(fc.COVER_TITLES) * len(fc.COVER_STYLES) == fu.COVER_OPTIONS + 1
    assert slot.headline == f"{len(covers)} Cover Options"
    markers = [t.marker for t in content.renders if t.name in covers]
    assert len(set(markers)) == len(covers)                       # one distinct cover page each
    thumb = content.slots[0].values
    assert set(thumb["fan_renders"]) <= set(covers)
    assert thumb["pills"] == ("Printable + Fillable PDF", f"{len(fc.SECTIONS)} Sections")


def test_device_mockups_in_at_least_four_images():
    devices = {"laptop_render", "tablet_render", "phone_render", "binder_render"}
    with_device = [s.name for s in listing_content().slots if devices & set(s.values)]
    assert len(with_device) >= 4


def test_print_and_image_icon_sets_are_identical():
    def macro(path: Path) -> str:
        text = path.read_text(encoding="utf-8")
        return text[text.index("{% macro icon(name)"):text.index("{%- endmacro %}", text.index("{% macro icon(name)"))]
    printed = macro(ROOT / "bot/generators/templates/printables/funeral.html")
    images = macro(ROOT / "bot/images/templates/funeral/_icons.html")
    assert printed == images


def test_no_device_or_card_shows_a_cropped_column_slice():
    """Device screens and page cards show the full page width (blank margins aside), never a side slice."""
    content = listing_content()
    renders = {t.name: t for t in content.renders}
    for slot in content.slots:
        for role, value in slot.values.items():
            names = value if isinstance(value, tuple) else (value,)
            for name in names:
                target = renders.get(name) if isinstance(name, str) else None
                if target is None or target.box is None:
                    continue
                left, _, right, _ = target.box
                assert left <= 0.05 and right >= 0.95, f"{slot.name}/{role}: {name} is a side slice {target.box}"
