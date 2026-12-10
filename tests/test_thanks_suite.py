"""Wedding Thank You Card & Menu Template Suite: layout model, counts, file names and keyword match."""
import re

import pytest

from bot.generators.products import match_archetype
from bot.generators.products import thanks_content as tc
from bot.generators.products import thanks_design as d
from bot.generators.products import thanks_office as office
from bot.generators.products import thanks_suite as ts
from bot.generators.products.thanks_listing import headline_box, listing_content

ETSY_SAFE = re.compile(r"^[A-Za-z0-9.-]+$")


def test_counts_match_the_listing_claims():
    assert len(tc.STYLES) == 3
    assert tc.TEMPLATE_COUNT == 18
    assert tc.WORDING_COUNT == 30
    assert {w[0] for w in tc.WORDINGS} >= {"For a wedding gift", "For a money gift", "For attending",
                                            "For helping out", "For the bridal party", "For vendors"}


@pytest.mark.parametrize("words", [tc.SAMPLE, tc.BLANK])
@pytest.mark.parametrize("paper", d.PAPERS)
def test_every_sheet_fits_its_paper_with_crop_marks(words, paper):
    sheets = d.all_sheets(words, paper)
    assert len(sheets) == d.SHEETS_PER_STYLE * len(tc.STYLES) == d.PRINT_PAGES - 1
    for sh in sheets:
        assert (sh.w, sh.h) == (paper.w, paper.h)                     # one orientation: one Slides deck per paper
        for x, y, w, h in sh.trims:
            assert x >= 0.12 and y >= 0.12 and x + w <= sh.w - 0.12 and y + h <= sh.h - 0.12
        marks = d.crop_marks(sh)
        assert marks and all(0 <= v <= max(sh.w, sh.h) for m in marks for v in (m.x1, m.y1, m.x2, m.y2))


@pytest.mark.parametrize("words", [tc.SAMPLE, tc.BLANK])
def test_faces_stay_inside_their_cards(words):
    for style in tc.STYLES:
        for face in d.faces(style, words).values():
            for p in face.placed:
                assert p.x >= 0 and p.y >= 0 and p.x + p.w <= face.w + 1e-6 and p.y + p.h <= face.h + 1e-6


def test_blank_version_has_no_names_and_write_in_lines():
    for style in tc.STYLES:
        texts = " ".join(line for f in d.faces(style, tc.BLANK).values() for p in f.placed
                         if isinstance(p.el, d.Text) for line in p.el.lines)
        assert "Olivia" not in texts and "Margaret" not in texts
        assert any(isinstance(p.el, d.Rule) and p.el.write_in for p in d.faces(style, tc.BLANK)["card57"].placed)


def test_buyer_files_respect_etsy_limits():
    assert len(ts.BUYER_FILES) <= 5
    assert all(ETSY_SAFE.match(name) for name in ts.BUYER_FILES)
    for item in tc.ITEMS:
        assert ETSY_SAFE.match(office.docx_name(item.key))


def test_keyword_maps_to_the_suite():
    archetype, _fmt, _reason = match_archetype("thankyou note template")
    assert archetype is not None and archetype.key == "thank-you-suite"


def test_listing_images_use_true_numbers():
    content = listing_content()
    thumb = content.slots[0].values
    assert thumb["badge"][0] == str(tc.TEMPLATE_COUNT)
    assert content.slots[2].headline == f"{tc.WORDING_COUNT} Thank-You Wordings"
    assert len(content.slots[1].values["style_renders"]) == len(tc.STYLES)
    photos = {scene.name for scene in content.photos}
    used = {slot.values["photo_render"] for slot in content.slots if "photo_render" in slot.values}
    assert used == photos and len(used) == 6                          # bg1-bg6, each used once
    x0, y0, x1, y1 = headline_box()
    assert 0 < x0 < x1 < 0.5 and 0 < y0 < y1 < 0.5                     # the first menu's "Dinner", top left


def test_script_font_is_a_true_calligraphy_google_font():
    assert tc.FONTS[tc.STYLE_BY_KEY["minimal"].script][0] == "Pinyon Script"
    assert all("laywrite" not in family for family, _files in tc.FONTS.values())


def test_word_files_carry_their_fonts(tmp_path):
    import zipfile

    from docx import Document
    from fontTools.ttLib import TTFont
    import io

    path = tmp_path / "f.docx"
    Document().save(path)
    office.embed_fonts(path, ts.FONTS_DIR)
    with zipfile.ZipFile(path) as z:
        table = z.read("word/fontTable.xml").decode()
        assert 'w:name="Pinyon Script"' in table and "embedRegular" in table
        assert "embedTrueTypeFonts" in z.read("word/settings.xml").decode()
        guid = table.split('w:name="Pinyon Script"><w:embedRegular r:id="rIdF1" w:fontKey="')[1].split('"')[0]
        font = TTFont(io.BytesIO(office.obfuscate(z.read("word/fonts/font1.odttf"), guid)))   # XOR undoes itself
        assert font["name"].getDebugName(1) == "Pinyon Script" and "STAT" not in font


def test_suite_is_delivered_as_google_slides_with_an_etsy_safe_thank_you_pdf(tmp_path):
    from bot.drive import SLIDES_MIME, slides_copy_url, source_mime
    from bot.publish import FORMATS

    plan = FORMATS[ts.ThanksSuiteBuilder.format]
    assert plan.convert_to == SLIDES_MIME
    assert slides_copy_url("abc") == "https://docs.google.com/presentation/d/abc/copy"
    assert source_mime(tmp_path / "deck.pptx").endswith("presentationml.presentation")
    builder = ts.ThanksSuiteBuilder()
    assert ETSY_SAFE.match(builder.thank_you_name) and builder.convert_sample is False
    assert list(builder.theme_blanks(tmp_path)) == ["US Letter", "A4"]          # the Thank You PDF links to the first
