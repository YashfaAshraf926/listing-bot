"""Product-type wording and icons come from the product type, never from the spreadsheet design."""
import dataclasses
import re

import pytest

from bot.generators.products import ARCHETYPES
from bot.images.content import Callout, Feature, ImageSlot, ListingContent, Shot

# "side tabs" are the clickable index of a digital (PDF) planner, not spreadsheet tabs
SPREADSHEET_WORDS = re.compile(r"\b(cells?|(?<!side )tabs?|spreadsheets?|formulas?|dashboards?|excel|sheets?|workbooks?)\b",
                               re.IGNORECASE)
SPREADSHEET_ICONS = {"sheet", "calculator", "chart"}
NOT_SHOWN = {"renders", "hero_render", "features_render", "zoom_render", "scene_laptop_render", "scene_phone_render",
             "steps_preview_render", "sample_render", "blank_render", "edit_render", "mockup", "device_renders",
             "edit_flow_icons", "app_icon", "edit_note_icon", "video_details", "identity"}


def _archetypes(fmt_is_xlsx: bool):
    """Spreadsheet products, or document products (bundles that also ship a spreadsheet may name it)."""
    return [a for a in ARCHETYPES if (a.format == "xlsx") == fmt_is_xlsx and not (not fmt_is_xlsx and a.includes_spreadsheet)]


def _content(archetype) -> ListingContent:
    return archetype.create(archetype.key).listing_content(2027)


def shown_text(content: ListingContent) -> list[str]:
    """Every text a buyer reads on the listing images (not file markers or render names)."""
    texts: list[str] = []
    for field in dataclasses.fields(content):
        if field.name in NOT_SHOWN:
            continue
        value = getattr(content, field.name)
        for item in value if isinstance(value, tuple) else (value,):
            if isinstance(item, str):
                texts.append(item)
            elif isinstance(item, Shot):
                texts += [item.title, item.caption]
            elif isinstance(item, Feature):
                texts += [item.title, item.text]
            elif isinstance(item, Callout):
                texts.append(item.text)
            elif isinstance(item, ImageSlot):                     # designed listings: headline, kicker, data
                texts += [item.headline, item.kicker]
                for key, data in item.data:
                    if key.endswith("render") or key.endswith("renders") or key.startswith("anchor"):
                        continue
                    for value in data if isinstance(data, tuple) else (data,):
                        if isinstance(value, Callout):
                            texts.append(value.text)
                        elif isinstance(value, tuple):
                            texts += [v for v in value if isinstance(v, str)]
                        elif isinstance(value, str):
                            texts.append(value)
    return texts


def test_document_products_exist():
    assert _archetypes(False), "expected Word / PDF product types"


@pytest.mark.parametrize("archetype", _archetypes(False), ids=lambda a: a.key)
def test_document_products_use_no_spreadsheet_words(archetype):
    offending = [t for t in shown_text(_content(archetype)) if SPREADSHEET_WORDS.search(t)]
    assert not offending, f"{archetype.key}: spreadsheet wording {offending}"


@pytest.mark.parametrize("archetype", _archetypes(False), ids=lambda a: a.key)
def test_document_products_use_document_icons(archetype):
    content = _content(archetype)
    icons = {f.icon for f in (*content.features, *content.steps)}
    if isinstance(content, ListingContent):          # classic templates also show these
        icons |= set(content.edit_flow_icons) | {content.app_icon}
        assert content.edit_note_icon is not None, "the input-cell swatch exists only in spreadsheets"
    assert not icons & SPREADSHEET_ICONS, f"{archetype.key}: spreadsheet icons {icons & SPREADSHEET_ICONS}"


@pytest.mark.parametrize("archetype", _archetypes(True), ids=lambda a: a.key)
def test_spreadsheets_keep_their_own_icons(archetype):
    content = _content(archetype)
    if isinstance(content, ListingContent):              # classic templates: the spreadsheet icons
        assert content.app_icon == "sheet" and content.edit_note_icon is None
    else:                                                # designed listings: their own templates, no shared icons
        assert content.identity.key and len(content.slots) == 10


def test_wording_check_catches_spreadsheet_text():
    content = _content(_archetypes(False)[0])
    leaked = dataclasses.replace(content, edit_render_note="Peach cells are for typing")
    assert any(SPREADSHEET_WORDS.search(t) for t in shown_text(leaked))


def test_bundles_that_mention_a_spreadsheet_really_ship_one(tmp_path):
    for archetype in (a for a in ARCHETYPES if a.includes_spreadsheet):
        builder = archetype.create(archetype.key)
        assert any(p.suffix == ".xlsx" for p in builder.files(tmp_path).values()), archetype.key
