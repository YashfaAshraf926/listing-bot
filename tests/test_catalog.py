"""Keyword sheet: grouping, format choice, product types, batch planning and status DB."""
from pathlib import Path

import pytest
from openpyxl import Workbook

from bot import pipeline
from bot.catalog import (
    FORMAT_DOCX, FORMAT_MANUAL, FORMAT_PDF, FORMAT_XLSX, KeywordRow, build_groups, canonical_words, classify,
    group_key, read_rows, related_rows,
)
from bot.db import ProductDB
from bot.generators.products import UnknownProductError, find_entry, match_archetype


def _row(keyword, searches=100, kd=5, batch="1 - KD 1-10", risk=""):
    return KeywordRow(keyword, kd, searches, "", risk, batch, None)


# --- spelling and grouping ---------------------------------------------------------------

@pytest.mark.parametrize("a, b", [
    ("printable calander", "calender printable"),
    ("resume template", "resume templates"),
    ("coverletter template", "cover letter template"),
    ("unicorn colouring pages", "unicorn coloring page"),
])
def test_near_duplicates_share_a_group(a, b):
    assert group_key(a) == group_key(b)


def test_real_words_are_not_merged():
    assert group_key("resume template") != group_key("cover letter template")
    assert group_key("calendar 2027") != group_key("printable calendar")


def test_group_lead_and_correct_spelling():
    groups = build_groups([_row("printable calander", 246000), _row("calender printable", 18100)])
    (group,) = groups
    assert group.keyword == "printable calendar"
    assert group.variants == ["printable calander", "calender printable"]
    assert group.searches == 264100


def test_batch_then_searches_order():
    groups = build_groups([_row("a planner", 10, batch="2 - x"), _row("b planner", 5), _row("c planner", 50),
                           _row("d planner", 999, batch="Skip - risk")])
    assert [g.keyword for g in groups] == ["c planner", "b planner", "a planner", "d planner"]


# --- format (PRD 7.1) ------------------------------------------------------------------------

@pytest.mark.parametrize("keyword, fmt", [
    ("gantt chart excel", FORMAT_XLSX), ("monthly budget spreadsheet", FORMAT_XLSX),
    ("google sheets budget", FORMAT_XLSX), ("pro resume template", FORMAT_DOCX),
    ("cover letter template", FORMAT_DOCX), ("rental agreement", FORMAT_DOCX),
    ("printable calander", FORMAT_PDF), ("budget worksheet", FORMAT_PDF), ("habit tracker printable", FORMAT_PDF),
    ("unicorn colouring pages", FORMAT_MANUAL), ("birthday invitation", FORMAT_MANUAL),
    ("thanksgiving svg", FORMAT_MANUAL), ("digital calendar", FORMAT_MANUAL), ("canva template", FORMAT_MANUAL),
    ("speech bubble png", FORMAT_MANUAL), ("whatsapp stickers", FORMAT_MANUAL), ("cute fonts", FORMAT_MANUAL),
    ("printable resume", FORMAT_DOCX), ("microsoft word pdf", FORMAT_MANUAL), ("pdf fill in form", FORMAT_MANUAL),
    ("rental agreement pdf", FORMAT_DOCX), ("lease agreement printable", FORMAT_DOCX),
])
def test_format_follows_prd(keyword, fmt):
    assert classify(set(canonical_words(keyword)))[0] == fmt


@pytest.mark.parametrize("keyword, archetype", [
    ("monthly budget spreadsheet", "monthly-budget"), ("gantt chart excel", "gantt-chart"),
    ("pro resume template", "resume"), ("coverletter template", "resume"), ("printable resume", "resume"),
    ("printable calander", "printable-calendar"), ("calender 2027", "printable-calendar"),
])
def test_product_types(keyword, archetype):
    assert match_archetype(keyword)[0].key == archetype


@pytest.mark.parametrize("keyword, reason", [
    ("wedding budget spreadsheet", "no xlsx generator"),        # a different budget product
    ("keto diet planner", "no pdf generator"),
    ("advent calendar for teenagers", "no pdf generator"),
    ("editorial calendar", "no pdf generator"),                 # a content planner, not a printable calendar
    ("microsoft word pdf", "software tool"),
    ("pdf fill in form", "software tool"),
    ("rental agreement pdf", "no docx generator"),              # queued: Word template after the planners
    ("unicorn coloring pages", "Phase 2"),
])
def test_unsupported_keywords_are_explained(keyword, reason):
    archetype, _, why = match_archetype(keyword)
    assert archetype is None and reason in why
    with pytest.raises(UnknownProductError, match=reason):
        find_entry(keyword)


def test_calendar_year_comes_from_the_keyword():
    assert find_entry("calendar 2028").name == "Printable Calendar 2028"


def test_related_keywords_describe_the_same_product():
    group = build_groups([_row("printable calendar")])[0]
    archetype = match_archetype("printable calendar")[0]
    rows = [_row("minimalist calendar"), _row("calendar for elderly"), _row("digital calendar"),
            _row("monthly calendar", kd=2), _row("risky calendar", risk="IP")]
    related = related_rows(rows, group, core=archetype.core_words, vocabulary=archetype.vocabulary)
    assert [r.keyword for r in related] == ["monthly calendar", "minimalist calendar"]


# --- keyword sheet file -----------------------------------------------------------------------------

def _sheet(path: Path, rows, header=("Keyword", "KD (iSkills)", "Monthly Searches", "Digital Signal", "Risk Flag",
                                     "Check Batch")):
    wb = Workbook()
    ws = wb.active
    ws.title = "Keywords"
    ws.append(header)
    for row in rows:
        ws.append(row)
    wb.save(path)
    return path


def test_read_rows(tmp_path):
    path = _sheet(tmp_path / "k.xlsx", [("printable calander", 1, 246000, "printable", None, "1 - KD 1-10"),
                                        (None, None, None, None, None, None)])
    (row,) = read_rows(path)
    assert (row.keyword, row.kd, row.searches, row.batch) == ("printable calander", 1, 246000, "1 - KD 1-10")


def test_bad_sheets_are_explained(tmp_path):
    with pytest.raises(FileNotFoundError, match="data/"):
        read_rows(tmp_path / "missing.xlsx")
    with pytest.raises(ValueError, match="missing columns"):
        read_rows(_sheet(tmp_path / "bad.xlsx", [], header=("Keyword", "Searches")))


# --- status database and batch planning ------------------------------------------------------------

def test_db_records_and_updates(tmp_path):
    db = ProductDB(tmp_path / "bot.db")
    db.set_status("calendar printable", "files", keyword="printable calendar", variants=["printable calander"],
                  format="pdf", product="Printable Calendar 2027", slug="printable-calendar")
    db.set_status("calendar printable", "done", keyword="printable calendar")
    record = db.get("calendar printable")
    assert (record.status, record.format, record.variants) == ("done", "pdf", ["printable calander"])
    assert db.is_finished("calendar printable") and not db.is_finished("unknown")
    with pytest.raises(ValueError):
        db.set_status("x", "flying", keyword="x")


def test_batch_plan_skips_risky_done_and_duplicates(tmp_path, monkeypatch, config):
    rows = [_row("printable calander", 9000), _row("calender 2027", 8000), _row("pro resume template", 7000),
            _row("basic resume template", 6000), _row("unicorn coloring pages", 5000),
            _row("gantt chart excel", 4000), _row("disney planner", 8500, risk="trademark"),
            _row("monthly budget spreadsheet", 2000), _row("weekly planner", 100, batch="2 - x")]
    monkeypatch.setattr(pipeline, "load_sheet", lambda config: (rows, build_groups(rows)))
    db = ProductDB(tmp_path / "bot.db")
    db.set_status(group_key("monthly budget spreadsheet"), "done", keyword="monthly budget spreadsheet",
                  product="Monthly Budget Spreadsheet")
    plan = pipeline.plan_batch(config, 1, 3, db)
    builds = [p.group.keyword for p in plan if p.status == "build"]
    manual = {p.group.keyword: p.reason for p in plan if p.status == "manual"}
    assert builds == ["printable calendar", "pro resume template", "gantt chart excel"]
    assert "same product" in manual["calendar 2027"] and "same product" in manual["basic resume template"]
    assert "Phase 2" in manual["unicorn coloring pages"]
    assert db.get(group_key("disney planner")).status == "skipped"
    assert all(p.group.keyword != "weekly planner" for p in plan)             # other batch
    assert all(p.group.keyword != "monthly budget spreadsheet" for p in plan)  # already done


def test_batch_plan_respects_limit(tmp_path, monkeypatch, config):
    rows = [_row("printable calander", 9000), _row("pro resume template", 7000), _row("gantt chart excel", 4000)]
    monkeypatch.setattr(pipeline, "load_sheet", lambda config: (rows, build_groups(rows)))
    plan = pipeline.plan_batch(config, 1, 1, ProductDB(tmp_path / "bot.db"))
    assert [p.group.keyword for p in plan if p.status == "build"] == ["printable calendar"]
    with pytest.raises(ValueError):
        pipeline.plan_batch(config, 1, 0, ProductDB(tmp_path / "bot.db"))


def test_partial_rerun_keeps_a_finished_product_done(tmp_path, monkeypatch, config):
    db = ProductDB(tmp_path / "bot.db")
    key = group_key("gantt chart excel")
    db.set_status(key, "done", keyword="gantt chart excel")
    rows = [_row("gantt chart excel")]
    monkeypatch.setattr(pipeline, "load_sheet", lambda config: (rows, build_groups(rows)))
    monkeypatch.setattr(pipeline, "existing_source_files", lambda *a, **k: _FakeFiles(tmp_path))
    monkeypatch.setattr(pipeline, "publish_package", lambda *a, **k: _FakePublished(tmp_path))
    monkeypatch.setattr(pipeline, "write_listing_ideas", lambda folder, **k: tmp_path / "listing_ideas.md")
    pipeline.build_product("gantt chart excel", config, stage="drive", db=db)
    assert db.get(key).status == "done"


def test_failures_are_recorded_with_the_reason(tmp_path, monkeypatch, config):
    db = ProductDB(tmp_path / "bot.db")
    rows = [_row("gantt chart excel")]
    monkeypatch.setattr(pipeline, "load_sheet", lambda config: (rows, build_groups(rows)))

    def broken(*_a, **_k):
        raise RuntimeError("disk full")
    monkeypatch.setattr(pipeline, "build_source_files", broken)
    with pytest.raises(RuntimeError):
        pipeline.build_product("gantt chart excel", config, db=db)
    record = db.get(group_key("gantt chart excel"))
    assert record.status == "failed" and "disk full" in record.reason


class _FakeFiles:
    def __init__(self, folder):
        self.folder, self.blank, self.sample = folder, folder / "b.xlsx", folder / "s.xlsx"
        self.hero, self.hero_full, self.extras = folder / "h.png", folder / "hf.png", ()

    @property
    def deliverables(self):
        return (self.blank, self.sample)


class _FakePublished:
    def __init__(self, folder):
        self.thank_you_pdf, self.links_file = folder / "ty.pdf", folder / "links.txt"
        self.copy_url, self.folder_url = "https://x/copy", "https://x/folder"


def test_manual_groups_are_rechecked_so_new_designs_pick_them_up(tmp_path):
    db = ProductDB(tmp_path / "bot.db")
    db.set_status("planner wedding", "manual", keyword="wedding planner", reason="no pdf generator yet")
    db.set_status("x", "skipped", keyword="x", reason="risk flag")
    assert not db.is_finished("planner wedding")
    assert db.is_finished("x")
