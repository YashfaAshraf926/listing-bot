"""AUTO MODE helpers: queue first, then the lowest-KD unused keyword; weak keywords are skipped."""
import bot.daily as daily


def test_queue_comes_first(tmp_path, monkeypatch):
    queue = tmp_path / "queue.md"
    queue.write_text("# q\n- [x] old job\n- [ ] Rebuild the calendar\n", encoding="utf-8")
    monkeypatch.setattr(daily, "QUEUE", queue)
    monkeypatch.setattr(daily, "NEXT_LISTING", tmp_path / "next_listing.txt")   # no owner input today
    assert daily.next_job(None) == {"type": "queue", "job": "Rebuild the calendar"}


def test_top_list_is_highest_searches_first_without_risk_flags():
    rows = daily.candidates()
    assert rows and all(r["kd"] <= 10 for r in rows)
    assert [r["searches"] for r in rows] == sorted((r["searches"] for r in rows), reverse=True)


class FakeEtsy:
    def get(self, path, **params):
        listing = {"listing_type": "download", "shop_id": 1, "views": 8000, "num_favorers": 160,
                   "price": {"amount": 499, "divisor": 100, "currency_code": "USD"}}
        return {"count": 1200, "results": [listing, {**listing, "price": {"amount": 90000, "divisor": 100,
                                                                         "currency_code": "INR"}}]}

    def shop(self, shop_id):
        return {"transaction_sold_count": 300}


def test_criteria_numbers_and_missing_values(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "CACHE", tmp_path)
    result = daily.validate({"keyword": "x", "kd": 4, "trend": None, "countries": "USA, UK"}, FakeEtsy())
    n = result["numbers"]
    assert (n["competition"], n["avg_views"], n["avg_price"], n["fav_rate"], n["top_shop_sales"]) == (1200, 8000, 4.99, 0.02, 300)
    assert result["ok"] and result["missing"] == ["trend"] and result["checks"]["countries"]
    lines = daily.criteria_lines(result)
    assert any("Avg price $4.99" in l and l.startswith("✔") for l in lines) and any("trend: missing" in l for l in lines)


def test_used_and_weak_keywords_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "QUEUE", tmp_path / "none.md")
    monkeypatch.setattr(daily, "NEXT_LISTING", tmp_path / "next_listing.txt")   # no owner input today
    monkeypatch.setattr(daily, "USED", tmp_path / "used.txt")
    monkeypatch.setattr(daily, "candidates", lambda: [{"keyword": "weak one", "kd": 1, "searches": 9},
                                                      {"keyword": "good one", "kd": 2, "searches": 9}])
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(daily, "validate", lambda row, c: {"keyword": row["keyword"], "ok": row["keyword"] == "good one",
                                                          "numbers": {}, "checks": {}, "missing": []})

    class DB:
        def is_finished(self, key):
            return False

    monkeypatch.setattr("bot.pipeline.open_db", lambda config: DB())
    job = daily.next_job(client=object())
    assert job["keyword"] == "good one"
    assert (tmp_path / "used.txt").read_text(encoding="utf-8").strip() == "weak one"   # never tried again


def test_drive_login_due_on_day_six(tmp_path):
    import datetime as dt
    from bot.auth_google import login_due, token_age_days
    date, token = tmp_path / "date.txt", tmp_path / "token.json"
    token.write_text("{}", encoding="utf-8")
    date.write_text("2026-11-10", encoding="utf-8")
    assert token_age_days(dt.date(2026, 11, 15), date) == 5
    assert not login_due(dt.date(2026, 11, 15), date, token)          # day 5: fine
    assert login_due(dt.date(2026, 11, 16), date, token)              # day 6: warn
    assert login_due(dt.date(2026, 11, 12), tmp_path / "none.txt", token)   # never recorded: warn


def test_pending_uploads_retry_until_done(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "PENDING_DRIVE", tmp_path / "pending.txt")
    daily.pending_add("gantt chart excel")
    daily.pending_add("printable calendar")
    daily.pending_add("gantt chart excel")                               # no duplicates

    def run(keyword):
        if keyword == "printable calendar":
            raise RuntimeError("Google sign-in needed")

    results = daily.pending_upload(run)
    assert results["gantt chart excel"] == "uploaded" and results["printable calendar"].startswith("still pending")
    assert daily.pending_list() == ["printable calendar"]


def test_unattended_runs_never_open_a_browser(monkeypatch):
    from bot import publish
    seen = {}
    monkeypatch.setenv("LISTING_BOT_UNATTENDED", "1")
    monkeypatch.setattr(publish, "get_credentials", lambda interactive: seen.setdefault("interactive", interactive))
    monkeypatch.setattr(publish, "Drive", lambda provider: provider(False))
    publish.drive_from_config()
    assert seen["interactive"] is False


# --- Owner input (data/next_listing.txt), benchmark URL, Etsy file limits, thumbnail comparison ---

def test_owner_file_comes_before_queue_and_sheet(tmp_path, monkeypatch):
    queue = tmp_path / "queue.md"
    queue.write_text("- [ ] queued job\n", encoding="utf-8")
    monkeypatch.setattr(daily, "QUEUE", queue)
    monkeypatch.setattr(daily, "NEXT_LISTING", tmp_path / "next_listing.txt")
    daily.NEXT_LISTING.write_text("christmas planner\nhttps://www.etsy.com/listing/123456/some-title?ref=x\n",
                                  encoding="utf-8")
    job = daily.next_job(None)
    assert (job["type"], job["keyword"], job["listing_id"]) == ("owner", "christmas planner", 123456)
    assert "next_listing.txt" in job["source"]
    daily.clear_input()
    assert daily.next_job(None) == {"type": "queue", "job": "queued job"}      # empty file: back to normal


def test_owner_file_keyword_only_and_chat_form(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "NEXT_LISTING", tmp_path / "next_listing.txt")
    daily.NEXT_LISTING.write_text("\n  budget planner  \n", encoding="utf-8")
    assert daily.owner_input() == {"type": "owner", "keyword": "budget planner",
                                   "source": "owner file data/next_listing.txt"}
    daily.set_input("Daily listing: wedding planner | https://www.etsy.com/uk/listing/987/x")
    assert daily.NEXT_LISTING.read_text(encoding="utf-8") == "wedding planner\nhttps://www.etsy.com/uk/listing/987/x\n"
    assert daily.owner_input()["listing_id"] == 987


def test_bad_listing_url_is_rejected_or_flagged(tmp_path, monkeypatch):
    import pytest
    monkeypatch.setattr(daily, "NEXT_LISTING", tmp_path / "next_listing.txt")
    with pytest.raises(ValueError):
        daily.set_input("x", "https://example.com/listing/1")
    daily.NEXT_LISTING.write_text("x\nnot a url\n", encoding="utf-8")
    job = daily.owner_input()
    assert "listing_id" not in job and "top 3 by sales" in job["warning"]


def test_etsy_file_limits(tmp_path):
    small = [tmp_path / f"f{i}.pdf" for i in range(5)]
    for f in small:
        f.write_bytes(b"x" * 1000)
    ok, lines = daily.etsy_files(small)
    assert ok and lines[0].startswith("✔ 5 file(s)")
    extra = tmp_path / "f5.pdf"
    extra.write_bytes(b"x")
    assert not daily.etsy_files(small + [extra])[0]
    big = tmp_path / "big.zip"
    with big.open("wb") as fh:
        fh.truncate(21 * 1_048_576)
    ok, lines = daily.etsy_files([big])
    assert not ok and lines[1].startswith("✘ big.zip: 21.00 MB")


def test_thumbnail_comparison_at_300px(tmp_path):
    from PIL import Image
    Image.new("RGB", (2000, 1600), "red").save(tmp_path / "ours.png")
    Image.new("RGB", (1000, 1000), "blue").save(tmp_path / "theirs.png")
    out = daily.thumb_compare(tmp_path / "ours.png", tmp_path / "theirs.png", tmp_path / "notes" / "cmp.png")
    img = Image.open(out)
    assert img.width == 2 * 300 + 60
    assert img.getpixel((20 + 150, 20 + 34 + 100)) == (255, 0, 0)               # ours on the left, 300 px wide
    assert img.getpixel((20 + 300 + 20 + 150, 20 + 34 + 100)) == (0, 0, 255)    # benchmark on the right


class FakeShopEtsy:
    """Listings with shop sales; the owner's benchmark is not in the search results."""
    def search(self, keywords, limit=25):
        return [{"listing_id": i, "listing_type": "download", "shop_id": i, "title": f"L{i}", "url": f"u{i}",
                 "views": 100 * i, "num_favorers": i, "price": {"amount": 500, "divisor": 100, "currency_code": "USD"}}
                for i in (1, 2, 3, 4)]

    def listing(self, listing_id):
        return {**self.search("")[0], "listing_id": listing_id, "shop_id": 99}

    def shop(self, shop_id):
        return {"shop_name": f"Shop{shop_id}", "transaction_sold_count": {1: 50, 2: 900, 3: 10, 4: 400, 99: 5}[shop_id]}

    def images(self, listing_id):
        return [{"rank": 2, "url_570xN": "second"}, {"rank": 1, "url_570xN": "thumb"}]


def test_research_benchmark_url_and_top3_by_sales(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(daily, "REFERENCES", tmp_path)
    monkeypatch.setattr(daily, "download_photos", lambda c, folder: [])
    analysis = daily.run_research("kw", FakeShopEtsy(), "https://www.etsy.com/listing/555/x")
    data = json.loads((tmp_path / "kw" / "competitors.json").read_text(encoding="utf-8"))
    assert data["picked"] == [2, 4, 1]                                  # by shop sales, highest first
    assert data["benchmark_id"] == 555 and data["benchmark_source"] == "owner URL"
    assert data["benchmark"]["photos"][0] == "thumb"                     # photo 01 = the thumbnail (rank 1)
    text = analysis.read_text(encoding="utf-8")
    assert "benchmark (owner URL)" in text and "BEAT LIST: visual appeal" in text


def test_check_marks_print_on_a_code_page_console(monkeypatch):
    """Unattended runs log to a file in the Windows code page: ✔/✘ must not crash the report commands."""
    import io
    import sys

    from bot import daily as dl
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    dl._utf8_output()
    print("✔ ok ✘")
    sys.stdout.flush()
    assert "✔ ok ✘" in raw.getvalue().decode("utf-8")


def test_remind_only_when_nothing_was_built_today(tmp_path):
    import datetime as dt
    import os
    sent = []
    report = tmp_path / "Some Product" / "DAILY_REPORT.md"
    report.parent.mkdir()
    report.write_text("x", encoding="utf-8")
    today = dt.date.today()
    assert daily.built_today(today, tmp_path) == ["Some Product"]
    assert "No reminder" in daily.remind(today, tmp_path, send=sent.append) and not sent
    old = (dt.datetime.now() - dt.timedelta(days=2)).timestamp()
    os.utime(report, (old, old))
    assert daily.built_today(today, tmp_path) == []
    daily.remind(today, tmp_path, send=sent.append)
    assert sent == ["Send today's keyword + competitor link in Claude Code"]


def test_scheduled_tasks_run_the_daily_system():
    """Owner rule (daily system): 9 PM plans, 3 PM runs `afternoon`, which builds only planned listings whose art
    is complete (bot.daily_plan); neither script calls the pipeline or Claude Code directly."""
    for name, command in (("run_night.ps1", "bot.daily plan-night"), ("run_daily.ps1", "bot.daily afternoon")):
        script = (daily.PROJECT_ROOT / "auto" / name).read_text(encoding="utf-8")
        code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
        assert command in code
        assert "claude" not in code.lower() and "bot.run" not in code
