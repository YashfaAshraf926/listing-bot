"""Recipe Binder Kit: content, layout numbers, Slides deck and listing (no browser needed)."""
from pathlib import Path

import pymupdf as fitz
import pytest
from PIL import Image

from bot.generators.products import find_entry
from bot.generators.products import recipe_content as rc
from bot.generators.products import recipe_suite as rs
from bot.language import ai_mentions

KEYWORD = "recipe binder printable kit"


def test_pages_sections_and_cards_are_one_source_of_truth():
    assert rs.page_count() == 42 and len({p.key for p in rc.PAGES}) == 42
    assert len(rc.SECTIONS) == 8 and rc.RECIPE_STYLES == 6 and rc.CARD_COUNT == 10 and len(rc.PAPERS) == 3
    assert {p.section for p in rc.PAGES if p.section} <= set(rc.BY_SECTION)
    assert set(rc.MOTIFS) >= {s.motif for s in rc.SECTIONS}


def test_kitchen_data_is_right():
    assert ("1 cup", "16 tablespoons", "240 ml") in rc.VOLUME
    assert ("350 °F", "175 °C") in rc.OVEN and ("1 pound", "454 g") in rc.WEIGHT
    assert ("Poultry, whole or ground", "165 °F", "74 °C") in rc.SAFE_TEMPS            # USDA
    assert ("Fish and shellfish", "145 °F", "63 °C") in rc.SAFE_TEMPS


def test_markers_are_unique_and_closed():
    markers = [p.marker for p in rc.PAGES]
    assert len(set(markers)) == len(markers)
    assert not any(a != b and a in b for a in markers for b in markers)


def test_contents_lists_every_page_but_itself():
    listed = [row["page"] for _g, rows in rs.toc() for row in rows]
    assert sorted(listed) == [n for n in range(1, 43) if n != rs.page_number("contents")]
    assert rs.toc_links() == 41 and sum(len(g) for col in rs.toc_columns() for g in col) == len(rs.toc()) * 2


@pytest.mark.parametrize("paper", rc.PAPERS, ids=lambda p: p.key)
def test_cards_fit_the_sheet_and_lines_fill_the_page(paper):
    n = rs.numbers(paper)
    for key, card in rc.CARD_OF.items():
        w, h = (card.h, card.w) if n["compact"] else (card.w, card.h)    # Half Letter: one upright card
        top = n["card_top"][key]
        bottom = top + n["per_sheet"] * h + (n["per_sheet"] - 1) * rs.CARD_GAP
        assert top >= 0.3 and paper.h - bottom >= 0.3 and w <= paper.w - 0.5, key
    assert n["index_rows"] >= 20 and n["classic_dir"] >= 9
    assert n["compact"] == (paper is rc.HALF)
    if paper is rc.A4:                              # A4 is taller: more lines, never an empty band
        letter = rs.numbers(rc.LETTER)
        assert n["index_rows"] > letter["index_rows"] and n["notes_lines"] > letter["notes_lines"]


def test_template_renders_every_mode_without_ai_words(tmp_path):
    fake = tmp_path / "x.png"
    Image.new("RGBA", (8, 8)).save(fake)
    art = {k: fake for k in ("cover", "frame", *rc.MOTIFS)}
    env = rs._env()
    out = {}
    for paper in rc.PAPERS:
        for mode in ("blank", "sample", "slides"):
            html = env.get_template(rs.TEMPLATE).render(**rs.context(paper, mode, "t", art))
            assert html.count('class="page"') == 42 and not ai_mentions(html)
            if paper is rc.LETTER:
                out[mode] = html
    assert "Lemon Herb Roast Chicken" in out["sample"] and "Lemon Herb Roast Chicken" not in out["blank"]
    assert "Recipe Name" in out["slides"] and "-webkit-text-fill-color: transparent" in out["slides"]
    assert "Recipe Template" not in out["sample"]                     # owner rule: it is a Recipe Binder


def test_slides_deck_puts_a_text_box_on_every_field(tmp_path):
    from pptx import Presentation
    pdf = tmp_path / "bg.pdf"
    with fitz.open() as doc:
        for _ in range(2):
            doc.new_page(width=rc.LETTER.w * 72, height=rc.LETTER.h * 72)
        doc.save(pdf)
    fields = [dict(page=0, x=1, y=1, w=3, h=0.4, text="Recipe Name", family='"Serif"', size=26, weight="600",
                   italic=False, align="left", line=0, rotate=0, color="rgb(142, 68, 41)"),
              dict(page=1, x=1, y=2, w=0.5, h=4, text="Family Recipes", family="Sans", size=19, weight="600",
                   italic=False, align="left", line=21, rotate=-90, color="rgb(47, 42, 37)")]
    out = tmp_path / "deck.pptx"
    assert rs.write_slides(out, rc.LETTER, pdf, fields) == 2
    deck = Presentation(out)
    assert round(deck.slide_width / 914400, 2) == 8.5
    boxes = [s for slide in deck.slides for s in slide.shapes if s.has_text_frame]
    assert [b.text_frame.text for b in boxes] == ["Recipe Name", "Family Recipes"]
    run = boxes[0].text_frame.paragraphs[0].runs[0]
    assert run.font.name == "Cormorant Garamond" and run.font.bold and str(run.font.color.rgb) == "8E4429"
    assert boxes[1].rotation == 270 and boxes[1].text_frame.paragraphs[0].runs[0].font.name == "Figtree"


def test_keyword_finds_the_builder_and_the_listing_has_10_true_slots():
    builder = find_entry(KEYWORD)
    assert isinstance(builder, rs.RecipeBuilder) and builder.format == "suite"
    assert list(builder.theme_blanks(Path("x"))) == ["US Letter", "A4", "Half Letter"]   # Letter first: Thank You
    assert [p.name for p in builder.buyer_files(Path("x"))] == [rs.print_name(p) for p in rc.PAPERS]  # + Thank You = 4
    content = builder.listing_content(2027)
    assert len(content.slots) == 10 and len({s.template for s in content.slots}) == 10
    cover = content.slots[0]
    assert cover.headline == "Recipe Binder Kit" and cover.values["seal"] == ("42", "Pages")
    renders = {r.name for r in content.renders} | {p.name for p in content.photos}
    for slot in content.slots:
        assert slot.render_names() <= renders, slot.name
