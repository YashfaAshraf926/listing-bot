"""START HERE.txt: plain-English product guide in every product folder."""
import datetime as dt

from bot.catalog import KeywordGroup, KeywordRow
from bot.layout import ProductFolder
from bot.pipeline import keyword_facts
from bot.product_notes import KeywordFacts, render_start_here, write_start_here


def _layout(tmp_path):
    layout = ProductFolder(tmp_path / "Gantt Chart Template").create()
    (layout.blank_dir / "Gantt Chart Template - Blank.xlsx").write_bytes(b"x")
    (layout.images_dir / "01_Main_Thumbnail.png").write_bytes(b"x")
    return layout


def test_start_here_names_product_keyword_data_status_and_folders(tmp_path):
    layout = _layout(tmp_path)
    text = render_start_here(layout, product_name="Gantt Chart Template", fmt="xlsx",
                             facts=KeywordFacts("gantt chart excel", 23.0, 4400, related=3), status="done",
                             today=dt.date(2026, 11, 14))
    for expected in ("Product:          Gantt Chart Template", "Keyword:          gantt chart excel",
                     "KD:               23", "Monthly searches: 4,400", "3 more in the same group",
                     "Status:           done (finished", "Updated:          November 14, 2026",
                     "Excel (.xlsx) + Google Sheets"):
        assert expected in text
    for folder in ("01 Source Files\\Blank\\", "01 Source Files\\Sample\\", "02 Listing Images\\", "03 Video\\",
                   "04 Hero Images\\", "05 Buyer Download\\", "06 Notes\\"):
        assert folder in text
    assert "  - Gantt Chart Template - Blank.xlsx" in text and "  - 01_Main_Thumbnail.png" in text
    assert "(empty for now)" in text                                     # e.g. no video yet


def test_unknown_keyword_data_is_said_plainly(tmp_path):
    text = render_start_here(_layout(tmp_path), product_name="X", fmt="pdf",
                             facts=KeywordFacts("x", None, None), status="failed")
    assert "KD:               not in the keyword sheet" in text
    assert "stopped with an error" in text


def test_write_start_here_creates_the_file(tmp_path):
    layout = _layout(tmp_path)
    path = write_start_here(layout, product_name="Gantt Chart Template", fmt="xlsx",
                            facts=KeywordFacts("gantt chart excel", 23, 4400), status="done")
    assert path == layout.root / "START HERE.txt" and "GANTT CHART TEMPLATE" in path.read_text(encoding="utf-8")


def test_keyword_facts_use_the_lead_keyword():
    group = KeywordGroup("chart excel gantt", [
        KeywordRow("gantt chart excel", 23.0, 4400, "", "", "1", None),
        KeywordRow("excel gantt chart", 30.0, 900, "", "", "1", None),
    ])
    facts = keyword_facts("gantt chart excel", group)
    assert (facts.keyword, facts.kd, facts.searches, facts.related) == ("gantt chart excel", 23.0, 4400, 1)
    assert keyword_facts("anything", None) == KeywordFacts("anything", None, None)


def test_start_here_gives_the_real_image_size_and_every_buyer_file(tmp_path):
    from PIL import Image
    from bot.layout import ProductFolder
    from bot.product_notes import KeywordFacts, render_start_here
    layout = ProductFolder(tmp_path / "Debt Payoff Tracker").create()
    layout.images_dir.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (40, 30)).save(layout.images_dir / "01_Main_Thumbnail.png")
    layout.buyer_dir.mkdir(parents=True, exist_ok=True)
    for name in ("Thank-You-For-Purchase.pdf", "Spreadsheets.zip", "Trackers.zip"):
        (layout.buyer_dir / name).write_bytes(b"x")
    text = render_start_here(layout, product_name="Debt Payoff Tracker", fmt="xlsx",
                             facts=KeywordFacts("debt payoff tracker", None, None), status="done")
    assert "40 x 30 px" in text and "3000 x 3000" not in text
    assert "(3 files)" in text
