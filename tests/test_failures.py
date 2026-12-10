"""Error handling: clear failures for the owner, no half-written files."""
from pathlib import Path

import pymupdf
import pytest
from openpyxl import Workbook
from PIL import Image

from bot import libreoffice, run
from bot.generators import package as package_module
from bot.generators.hero import (
    HeroImage, HeroRenderError, crop_rect, find_marker_page, fit_zoom, place_on_canvas, trim_white_edges,
)
from bot.generators.xlsx_gen import GeneratorError, save_workbook
from bot.generators.xlsx_verify import find_errors
from bot.libreoffice import LibreOffice, LibreOfficeError, find_soffice


@pytest.fixture
def no_libreoffice(monkeypatch):
    monkeypatch.setenv("SOFFICE_PATH", "")
    monkeypatch.setattr(libreoffice.shutil, "which", lambda name: None)
    monkeypatch.setattr(libreoffice, "_STANDARD_LOCATIONS", ())


def test_missing_libreoffice_is_reported(no_libreoffice):
    with pytest.raises(LibreOfficeError, match="SOFFICE_PATH"):
        find_soffice("")


def test_pipeline_stops_before_writing_when_libreoffice_missing(no_libreoffice, config, tmp_path):
    with pytest.raises(LibreOfficeError):
        package_module.build_source_files("monthly budget spreadsheet", config, output_root=tmp_path)
    assert not any(tmp_path.rglob("*.xlsx"))


def test_convert_missing_source_file(tmp_path):
    with pytest.raises(LibreOfficeError, match="does not exist"):
        LibreOffice(Path("soffice"), tmp_path, 30).convert(tmp_path / "missing.xlsx", tmp_path, "xlsx")


def test_locked_output_file_gives_friendly_error(tmp_path, monkeypatch):
    def deny(*_args):
        raise PermissionError("in use")
    monkeypatch.setattr("bot.generators.xlsx_gen.os.replace", deny)
    with pytest.raises(GeneratorError, match="close it"):
        save_workbook(Workbook(), tmp_path / "file.xlsx")
    assert list(tmp_path.iterdir()) == []      # temp file cleaned up


def test_find_errors_flags_error_values():
    original, computed = Workbook(), Workbook()
    original.active["A1"] = "=1/0"
    original.active["A2"] = "=1+1"
    original.active["A3"] = "#DIV/0! typed as text is not a formula"
    computed.active["A1"] = "#DIV/0!"
    computed.active["A2"] = 2
    computed.active["A3"] = "#DIV/0!"
    errors = find_errors(original, computed)
    assert [(e.cell, e.value) for e in errors] == [("A1", "#DIV/0!")]


def _pdf_with_pages(*texts):
    doc = pymupdf.open()
    for text in texts:
        doc.new_page().insert_text((72, 72), text)
    return doc


def test_marker_page_found_once():
    assert find_marker_page(_pdf_with_pages("Intro", "Your year at a glance"), "Your year at a glance") == 1


@pytest.mark.parametrize("texts", [("Intro", "Other"), ("Marker", "Marker")])
def test_marker_page_missing_or_ambiguous(texts):
    with pytest.raises(HeroRenderError):
        find_marker_page(_pdf_with_pages(*texts), "Marker")


def test_trim_white_edges():
    image = Image.new("RGB", (100, 50), "#FFFFFF")
    image.paste(Image.new("RGB", (80, 40), "#F8F4EC"), (0, 0))
    assert trim_white_edges(image).size == (80, 40)


def test_place_on_canvas_centres_and_never_crops():
    small = place_on_canvas(Image.new("RGB", (80, 40), "#1F3D2B"), (100, 60), "F8F4EC")
    assert small.size == (100, 60)
    assert small.getpixel((0, 0)) == (248, 244, 236) and small.getpixel((50, 30)) == (31, 61, 43)
    big = place_on_canvas(Image.new("RGB", (300, 100), "#1F3D2B"), (100, 60), "F8F4EC")
    assert big.size == (100, 60) and big.getpixel((50, 30)) == (31, 61, 43)


def test_fit_zoom_respects_aspect_and_margins():
    # A tall clip in a 16:10 frame is limited by height
    zoom = fit_zoom(100, 100, 1600, 1.6, 0.0)
    assert zoom == pytest.approx(10.0)
    assert fit_zoom(100, 10, 1600, None, 0.05) == pytest.approx(14.4)


def test_crop_rect_finds_heading_or_fails():
    page = _pdf_with_pages("unused")[0]
    page.insert_text((72, 300), "CROP HERE")
    rect = crop_rect(page, "crop here")          # case-insensitive
    assert rect.y1 < 300 and rect.y0 == page.rect.y0
    assert crop_rect(page, None) == page.rect
    with pytest.raises(HeroRenderError, match="not found"):
        crop_rect(page, "missing heading")
    page.insert_text((72, 120), "TOP HEADING")
    middle = crop_rect(page, "crop here", crop_from="top heading")
    assert 100 < middle.y0 < 120 and middle.y1 < 300
    with pytest.raises(HeroRenderError, match="empty"):
        crop_rect(page, "top heading", crop_from="crop here")
    page.insert_text((72, 200), "LAST ROW")
    page.insert_text((72, 400), "LAST ROW")                       # crop_until uses the last occurrence
    until = crop_rect(page, None, crop_from="top heading", crop_until="last row", until_pad_pt=10)
    assert 400 < until.y1 < 415
    with pytest.raises(HeroRenderError, match="not both"):
        crop_rect(page, "crop here", crop_until="last row")


@pytest.mark.parametrize("kwargs", [{"width_px": 0}, {"width_px": 100, "aspect": 9.0}])
def test_invalid_hero_image_spec(kwargs, tmp_path):
    with pytest.raises(HeroRenderError):
        HeroImage(tmp_path / "x.png", **kwargs)


def test_cli_unknown_keyword_exits_with_message(caplog):
    assert run.main(["--keyword", "wedding planner"]) == 2
    assert "No product generator" in caplog.text


def test_cli_bad_keyword_exits_with_message(caplog):
    assert run.main(["--keyword", "../../etc"]) == 2
    assert "unsupported characters" in caplog.text


def test_cli_unexpected_error_is_logged(monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise RuntimeError("bug")
    monkeypatch.setattr(run, "build_product", boom)
    assert run.main(["--keyword", "monthly budget spreadsheet"]) == 1
    assert "bot.log" in capsys.readouterr().err
