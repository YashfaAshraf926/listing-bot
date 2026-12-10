"""The self-review tool: measured page checks, image checks, benchmarks and the report."""
import json

import pymupdf as fitz
import pytest
from PIL import Image

from bot.generators.products import ARCHETYPES
from bot.layout import ProductFolder
from bot.qa import QaResult, check_images, check_pages, write_report
from bot.qa_benchmarks import BENCHMARKS


def _pdf(tmp_path, *, text_at=(72, 72), size=11, pages=1):
    doc = fitz.open()
    for _ in range(pages):
        page = doc.new_page(width=612, height=792)
        page.insert_text(text_at, "Hello planner", fontsize=size)
    path = tmp_path / "f.pdf"
    doc.save(path)
    return path


def test_every_product_type_has_a_top_seller_benchmark_with_nothing_missing():
    for archetype in ARCHETYPES:
        benchmark = BENCHMARKS.get(archetype.key)
        assert benchmark, f"no top-seller benchmark for {archetype.key}"
        assert not benchmark.missing, f"{archetype.key} lacks {[i.feature for i in benchmark.missing]}"


def test_text_too_close_to_the_paper_edge_is_flagged(tmp_path):
    result = QaResult("X")
    check_pages(result, "f", _pdf(tmp_path, text_at=(6, 400)), fmt="pdf", expected_pages=1)
    margins = next(c for c in result.checks if "margins" in c.name)
    assert not margins.passed and "p1" in margins.detail


def test_small_text_and_wrong_page_count_are_flagged(tmp_path):
    result = QaResult("X")
    check_pages(result, "f", _pdf(tmp_path, size=7, pages=2), fmt="docx", expected_pages=3)
    failed = {c.name.split(": ", 1)[1].split(" (")[0] for c in result.failed}
    assert {"page count", "text sizes"} <= failed


def test_good_page_passes(tmp_path):
    result = QaResult("X")
    check_pages(result, "f", _pdf(tmp_path), fmt="docx", expected_pages=1)
    assert not result.failed


def test_images_need_ten_square_3000px_files_and_good_headlines(tmp_path):
    layout = ProductFolder(tmp_path / "P").create()
    for n in range(1, 10):                                        # only 9 images
        Image.new("RGB", (3000, 3000), "white").save(layout.images_dir / f"{n:02d}_X.png")
    (layout.work / "listing_images.json").write_text(json.dumps([
        {"file": "01_X.png", "min_screen_ratio": 1.5,
         "headlines": [{"text": "Tiny", "font_px": 90, "contrast": 3.0}]}]), encoding="utf-8")
    result = QaResult("P")
    check_images(result, layout, layout.work / "qa")
    assert {c.name.split(":")[0] for c in result.failed} == {"Listing images"}
    assert len(result.failed) == 2
    assert (layout.work / "qa" / "images_300.png").is_file()


def test_report_lists_benchmark_checks_and_visual_review(tmp_path):
    layout = ProductFolder(tmp_path / "P").create()
    (layout.work / "qa").mkdir(parents=True)
    (layout.work / "qa" / "visual_review.md").write_text("- Page 1: fixed the margin.", encoding="utf-8")
    result = QaResult("Printable Calendar 2027")
    result.add("All files present", True, "ok")
    path = write_report(result, layout, BENCHMARKS["printable-calendar"])
    text = path.read_text(encoding="utf-8")
    assert path == layout.notes_dir / "qa_report.md"
    assert "**Result: PASS**" in text and "## Top-seller comparison" in text
    assert "| Feature | Typical top seller | Ours | Result |" in text
    assert "| Week start | Sunday and Monday start |" in text
    assert "- [x] All files present" in text and "fixed the margin" in text


def test_thumbnail_identity_check(tmp_path):
    from PIL import ImageDraw
    from bot.qa import compare_thumbnails
    def thumb(folder, colour, bars, scattered=False):
        layout = ProductFolder(tmp_path / folder).create()
        image = Image.new("RGB", (600, 600), colour)
        draw = ImageDraw.Draw(image)
        for i in range(bars):
            draw.rectangle((40 + i * 70, 120, 80 + i * 70, 560), fill="black")
        if scattered:                                    # an unrelated composition
            import random
            rng = random.Random(4)
            for _ in range(160):
                x, y = rng.randrange(0, 560), rng.randrange(0, 560)
                draw.ellipse((x, y, x + 40, y + 40), fill=(185, 113, 79) if rng.random() < .5 else (90, 60, 40))
        image.save(layout.images_dir / "01_Main_Thumbnail.png")
        return layout
    thumb("Monthly Budget Spreadsheet", (31, 61, 43), 7)
    thumb("Resume & Cover Letter Template", (31, 61, 43), 6)
    same = thumb("Copycat", (32, 60, 44), 7)
    own = thumb("Own Identity", (246, 239, 232), 0, scattered=True)
    for layout, passed in ((same, False), (own, True)):
        result = QaResult(layout.root.name)
        compare_thumbnails(result, layout, layout.work / "qa")
        assert [c.product for c in result.identity] == ["Monthly Budget Spreadsheet", "Resume & Cover Letter Template"]
        assert result.checks[-1].passed is passed
        assert (layout.work / "qa" / "thumbnail_comparison.png").is_file()
