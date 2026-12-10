from pathlib import Path

import pytest
import yaml

from bot.config import DEFAULT_CONFIG_PATH, ConfigError, load_config
from bot.generators.products import UnknownProductError, find_product, supported_keywords
from bot.keywords import KeywordError, normalise_keyword, slugify


def _write_config(tmp_path: Path, mutate) -> Path:
    raw = yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    mutate(raw)
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    return path


def test_project_config_is_valid_and_uses_brand_colours():
    config = load_config()
    assert config.brand.primary == "1F3D2B"
    assert config.brand.accent == "B7892F"
    assert config.brand.background == "F3EBDD"
    assert config.brand.soft_accent == "F4D9C6"
    assert config.hero.width_px >= 3000


def test_missing_config_file_is_reported(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")


def test_invalid_yaml_is_reported(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("brand: [unclosed", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid YAML"):
        load_config(path)


@pytest.mark.parametrize("bad", ["green", "#1F3D2B", "12345", "GGGGGG"])
def test_invalid_colour_is_rejected(tmp_path, bad):
    path = _write_config(tmp_path, lambda raw: raw["brand"].__setitem__("primary", bad))
    with pytest.raises(ConfigError, match="hex color"):
        load_config(path)


def test_hero_width_below_3000_is_rejected(tmp_path):
    path = _write_config(tmp_path, lambda raw: raw["hero"].__setitem__("width_px", 1200))
    with pytest.raises(ConfigError):
        load_config(path)


def test_hero_aspect_ratio_parsing(tmp_path):
    assert load_config().hero.aspect == pytest.approx(1.6)
    for bad in ("16x10", "0:10", "wide"):
        path = _write_config(tmp_path, lambda raw: raw["hero"].__setitem__("aspect_ratio", bad))
        with pytest.raises(ConfigError):
            load_config(path)


def test_default_currency_must_be_a_choice(tmp_path):
    path = _write_config(tmp_path, lambda raw: raw["spreadsheet"].__setitem__("default_currency", "XYZ"))
    with pytest.raises(ConfigError, match="default_currency"):
        load_config(path)


def test_currency_choice_with_comma_is_rejected(tmp_path):
    path = _write_config(tmp_path, lambda raw: raw["spreadsheet"]["currency_choices"].append("a,b"))
    with pytest.raises(ConfigError):
        load_config(path)


def test_keyword_normalisation_and_slug():
    assert normalise_keyword("  Monthly   Budget Spreadsheet ") == "monthly budget spreadsheet"
    assert slugify("Monthly Budget Spreadsheet") == "monthly-budget-spreadsheet"
    assert slugify("mom & baby tracker") == "mom-baby-tracker"


@pytest.mark.parametrize("bad", ["", "   ", "../etc/passwd", "budget<script>", "a" * 101, None])
def test_bad_keywords_are_rejected(bad):
    with pytest.raises(KeywordError):
        normalise_keyword(bad)


def test_product_lookup_is_case_and_space_insensitive():
    product = find_product("  MONTHLY budget   spreadsheet")
    assert product.name == "Monthly Budget Spreadsheet"
    assert "personal monthly budget spreadsheet" in supported_keywords()


def test_unknown_product_gives_clear_error():
    with pytest.raises(UnknownProductError, match="Supported"):
        find_product("wedding planner")
