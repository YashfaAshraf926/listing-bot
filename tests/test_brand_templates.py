"""Brand Style: every slot of the fixed 10-image sequence has its shared template (CLAUDE.md Rule 3)."""
from bot.images import brand
from bot.images.render import TEMPLATES_DIR


def test_every_sequence_slot_has_a_brand_template():
    folder = TEMPLATES_DIR / brand.TEMPLATE_DIR
    missing = [s.template for s in brand.SEQUENCE if not (folder / f"{s.template}.html").is_file()]
    assert not missing, f"brand templates missing: {missing}"
    assert [s.template for s in brand.SEQUENCE] == ["cover", "included", "signature", "device", "showcase",
                                                    "versions", "steps", "closeup", "specs", "files"]


def test_brand_templates_extend_the_one_base():
    folder = TEMPLATES_DIR / brand.TEMPLATE_DIR
    for s in brand.SEQUENCE:
        text = (folder / f"{s.template}.html").read_text(encoding="utf-8")
        assert '{% extends "brand/_base.html" %}' in text, s.template


def test_savings_listing_uses_the_brand_sequence_in_order():
    from bot.generators.products.savings_listing import listing_content
    assert [s.template for s in listing_content().slots] == [s.template for s in brand.SEQUENCE]
