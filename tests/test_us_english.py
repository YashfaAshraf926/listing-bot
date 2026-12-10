"""Buyer-facing text (spreadsheet + listing images) uses US English."""
import dataclasses
import re
from pathlib import Path

import pytest

from bot.generators.products import find_entry
from bot.images.render import TEMPLATES_DIR

# British spellings (word stems) that must not appear; US forms in comments
BRITISH = re.compile(
    r"\b(\w*organis\w*|colour\w*|maths|\w*customis\w*|\w*personalis\w*|favourit\w*|centre\w*|behaviour\w*"
    r"|analys(e|ed|ing)|licence|catalogue|cheque|travell\w*|cancell(ed|ing)|labell(ed|ing)|modell(ed|ing)"
    r"|\w*prioritis\w*|\w*summaris\w*|\w*recognis\w*|\w*optimis\w*|\w*minimis\w*|\w*maximis\w*"
    r"|realis(e|ed|ing)|programme|grey|aluminium|instalment|enrolment|judgement)\b",
    re.IGNORECASE,
)


def _strings(value):
    """Every string inside a (possibly nested) dataclass / tuple / dict."""
    if isinstance(value, str):
        yield value
    elif dataclasses.is_dataclass(value):
        for f in dataclasses.fields(value):
            yield from _strings(getattr(value, f.name))
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)


def _assert_us(texts, where):
    hits = sorted({m.group(0) for text in texts for m in BRITISH.finditer(text)})
    assert hits == [], f"British spellings in {where}: {hits}"


@pytest.mark.parametrize("variant", ["blank_wb", "sample_wb"])
def test_workbook_text_is_us_english(variant, request):
    wb = request.getfixturevalue(variant)
    texts = [c.value for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str)]
    texts += [str(dv.error or "") + " " + str(dv.errorTitle or "") for ws in wb.worksheets
              for dv in ws.data_validations.dataValidation]
    _assert_us(texts, f"{variant} workbook")


def test_listing_wording_is_us_english():
    _assert_us(list(_strings(find_entry("monthly budget spreadsheet").listing_content(2026))), "listing content")


def test_image_templates_are_us_english():
    texts = [p.read_text(encoding="utf-8") for p in Path(TEMPLATES_DIR).rglob("*") if p.is_file()]
    _assert_us(texts, "image templates")


def test_the_check_itself_catches_british_spelling():
    assert BRITISH.search("Beautifully Organised") and BRITISH.search("colour-coded")
    assert not BRITISH.search("Beautifully Organized, color-coded, realistic")
