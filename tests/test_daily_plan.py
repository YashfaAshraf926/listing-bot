"""Daily system: 9 PM plan (keyword check + art prompts) and 3 PM builds (art complete only)."""
import datetime as dt
import json

import pytest

import bot.daily as daily
import bot.daily_plan as dp
from bot.etsy import EtsyError

TODAY = dt.date(2026, 11, 27)
QUEUE = [{"keyword": "valentine bingo", "url": "https://www.etsy.com/listing/1/a", "model": "game", "art": ""},
         {"keyword": "crowded keyword", "url": "https://www.etsy.com/listing/2/b", "model": "planner", "art": ""},
         {"keyword": "budget planner", "url": "https://www.etsy.com/listing/3/c", "model": "planner", "art": ""},
         {"keyword": "gift tags", "url": "https://www.etsy.com/listing/4/d", "model": "tag", "art": ""}]


class FakeEtsy:
    def __init__(self, fail=False):
        self.fail = fail

    def get(self, path, keywords="", **params):
        if self.fail:
            raise EtsyError("Etsy API /listings/active: rate limited, try again later.")
        listing = {"views": 1000, "num_favorers": 30, "price": {"amount": 499, "divisor": 100, "currency_code": "USD"}}
        return {"count": 90_000 if keywords == "crowded keyword" else 12_000, "results": [listing] * 5}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(dp, "PLAN_MD", tmp_path / "next_day_plan.md")
    monkeypatch.setattr(dp, "PLAN_JSON", tmp_path / "next_day_plan.json")


def test_keyword_check_rule_7():
    ok = dp.keyword_check("budget planner", FakeEtsy(), TODAY)
    assert ok["ok"] and ok["numbers"] == {"competition": 12_000, "fav_rate": 0.03, "avg_views": 1000, "avg_price": 4.99,
                                          "season": "evergreen"}
    assert not dp.keyword_check("crowded keyword", FakeEtsy(), TODAY)["checks"]["competition"]
    assert not dp.keyword_check("christmas bingo", FakeEtsy(), TODAY)["checks"]["season"]      # 4 weeks away
    assert dp.keyword_check("valentine bingo", FakeEtsy(), TODAY)["checks"]["season"]          # 11 weeks away


def test_choose_takes_the_next_two_that_pass_and_marks_failures():
    failed = []
    plan, fails = dp.choose(FakeEtsy(), taken={"budget planner"}, today=TODAY, queue=QUEUE, on_fail=failed.append)
    assert [p.keyword for p in plan] == ["valentine bingo", "gift tags"]
    assert failed == ["crowded keyword"] and fails[0]["keyword"] == "crowded keyword"
    assert plan[0].product == "Valentine Bingo" and plan[0].slug == "valentine-bingo"


def test_plan_has_ready_prompts_with_file_names_ratios_and_folder(monkeypatch):
    monkeypatch.setattr(dp, "read_queue", lambda: QUEUE)
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    sent = []
    md = dp.plan_night(FakeEtsy(), TODAY, send=sent.append, mark_failed=lambda k: None).read_text(encoding="utf-8")
    assert sent == ["Tomorrow's art list is ready"]
    assert "Saturday, November 28, 2026" in md and "assets\\valentine-bingo\\" in md
    for name in ("m1.png", "m2.png", "m3.png", "m4.png", "a1.png", "a2.png"):        # photos + the game's art
        assert f"`{name}`" in md
    assert "Aspect ratio 1:1." in md
    assert " ai " not in md.lower()                                                  # Rule 5
    saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
    assert saved["for"] == "2026-11-28" and saved["listings"][0]["art"][:3] == ["m1", "m2", "m3"]


def test_plan_night_keeps_a_plan_the_owner_locked(monkeypatch):
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-28", "locked": True, "listings": [
        {"keyword": "gift tags"}]}), encoding="utf-8")
    dp.PLAN_MD.write_text("owner plan", encoding="utf-8")
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "choose", lambda *a, **k: pytest.fail("a locked plan must not be replaced"))
    sent = []
    assert dp.plan_night(FakeEtsy(), TODAY, send=sent.append).read_text(encoding="utf-8") == "owner plan"
    assert sent == ["Tomorrow's art list is ready (your plan is kept)"]
    saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
    assert saved["locked"] and saved["for"] == "2026-11-28"


def test_a_chat_approved_plan_is_never_replaced_until_its_listings_are_done(monkeypatch):
    """Nov 29, 2026: the 9 PM task replaced the owner's plan dated the day before. A lock now holds on every later
    night (the plan rolls forward) until `done` has taken out every listing, even after both are built."""
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-29", "locked": True, "listings": [
        {"keyword": "cute desk calendar 2027"}, {"keyword": "junk journal illusion pockets printable"}]}),
        encoding="utf-8")
    dp.PLAN_MD.write_text("# Plan for Sunday, November 29, 2026: 2 listing(s)" + chr(10) + "owner plan", encoding="utf-8")
    monkeypatch.setattr(daily, "used", lambda: {"cute desk calendar 2027", "junk journal illusion pockets printable"})
    monkeypatch.setattr(dp, "choose", lambda *a, **k: pytest.fail("a locked plan must not be replaced"))
    for night in (dt.date(2026, 11, 29), dt.date(2026, 11, 30)):          # built (marked used) but not done
        dp.plan_night(FakeEtsy(), night, send=lambda m: None)
        saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
        assert saved["locked"] and saved["for"] == (night + dt.timedelta(days=1)).isoformat()
        assert len(saved["listings"]) == 2
    assert dp.PLAN_MD.read_text(encoding="utf-8").startswith("# Plan for Tuesday, December 01, 2026:")
    monkeypatch.setattr(daily, "mark_used", lambda k: None)
    dp.mark_done("cute desk calendar 2027", TODAY)
    assert dp.locked_for()
    dp.mark_done("junk journal illusion pockets printable", TODAY)
    assert not dp.locked_for()                                           # both done: the 9 PM task plans again


def test_plan_without_the_api_marks_the_check_pending():
    plan, fails = dp.choose(FakeEtsy(fail=True), taken=set(), today=TODAY, queue=QUEUE)
    assert len(plan) == 2 and not fails and plan[0].check["pending"]
    assert "pending" in dp.check_lines(plan[0].check)[0]


def _plan(tmp_path, listings, day="2026-11-27"):
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"for": day, "listings": listings}), encoding="utf-8")
    return path


def _entry(keyword, slug, check=None):
    return {"keyword": keyword, "url": "https://www.etsy.com/listing/1/a", "model": "game", "product": keyword.title(),
            "slug": slug, "art": ["m1", "m2", "a1"], "check": check or {"ok": True}}


def test_afternoon_builds_only_listings_with_complete_art(tmp_path):
    assets = tmp_path / "assets"
    (assets / "valentine-bingo").mkdir(parents=True)
    for name in ("m1.png.jpg", "m2.jpg", "a1.png"):                     # any image extension is accepted
        (assets / "valentine-bingo" / name).write_bytes(b"x")
    (assets / "gift-tags").mkdir()
    (assets / "gift-tags" / "m1.png").write_bytes(b"x")
    runs, sent = [], []
    lines = dp.afternoon(TODAY, run=lambda prompt, log: runs.append(prompt) or 0, send=sent.append,
                         plan_path=_plan(tmp_path, [_entry("valentine bingo", "valentine-bingo"),
                                                    _entry("gift tags", "gift-tags")]),
                         assets=assets, logs=tmp_path / "logs")
    assert len(runs) == 1 and "Daily listing: valentine bingo | https://www.etsy.com/listing/1/a" in runs[0]
    assert "STOP" in runs[0] and "01-03" in runs[0]
    assert sent == ["Not built, missing: gift tags: m2.png, a1.png", "1 preview ready"]
    assert lines[0].startswith("✔ valentine bingo") and lines[1].startswith("✘ gift tags")
    assert (tmp_path / "logs" / "afternoon_2026-11-27.txt").is_file()


def test_afternoon_two_previews_and_old_plan(tmp_path):
    assets = tmp_path / "assets"
    for slug in ("a", "b"):
        (assets / slug).mkdir(parents=True)
        for name in ("m1", "m2", "a1"):
            (assets / slug / f"{name}.png").write_bytes(b"x")
    sent = []
    plan = _plan(tmp_path, [_entry("one", "a"), _entry("two", "b")])
    dp.afternoon(TODAY, run=lambda p, l: 0, send=sent.append, plan_path=plan, assets=assets, logs=tmp_path)
    assert sent == ["2 previews ready"]
    sent.clear()
    dp.afternoon(TODAY + dt.timedelta(days=1), run=lambda p, l: 0, send=sent.append, plan_path=plan,
                 assets=assets, logs=tmp_path)
    assert sent == ["No plan for today (the plan is for 2026-11-27)"]


def test_afternoon_checks_a_pending_keyword_before_building(tmp_path):
    assets = tmp_path / "assets"
    (assets / "crowd").mkdir(parents=True)
    for name in ("m1", "m2", "a1"):
        (assets / "crowd" / f"{name}.png").write_bytes(b"x")
    runs = []
    lines = dp.afternoon(TODAY, run=lambda p, l: runs.append(p) or 0, send=lambda m: None,
                         plan_path=_plan(tmp_path, [_entry("crowded keyword", "crowd", {"pending": "x", "ok": None})]),
                         assets=assets, logs=tmp_path, client=FakeEtsy())
    assert not runs and "failed the keyword check" in lines[0]


QUEUE_TABLE = """# Listing queue

| # | Keyword | Competitor URL | Model | Art needed | Fav/day | Shop (sales) | Season |
|---|---|---|---|---|---|---|---|
| 1 | gift tags | https://www.etsy.com/listing/4/d | tag | photo mockups | 2.0 | Shop (10) | - |
| 2 | budget planner | https://www.etsy.com/listing/3/c | planner | photo mockups | 1.0 | Shop (5) | - |
"""


def test_a_lock_with_every_listing_done_never_blocks_the_9_pm_plan(monkeypatch):
    """Every locked listing is done (taken out of the plan): the 9 PM task plans new ideas."""
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-28", "locked": True, "listings": []}), encoding="utf-8")
    assert not dp.locked_for()
    monkeypatch.setattr(dp, "read_queue", lambda: QUEUE)
    monkeypatch.setattr(daily, "used", lambda: {"gift tags", "budget planner"})
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    dp.plan_night(FakeEtsy(), TODAY, send=lambda m: None, mark_failed=lambda k: None)
    saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
    assert "locked" not in saved and [l["keyword"] for l in saved["listings"]] == ["valentine bingo"]


def test_mark_done_marks_the_queue_and_clears_the_lock(monkeypatch, tmp_path):
    marked = []
    monkeypatch.setattr(daily, "used", lambda: set(marked))
    monkeypatch.setattr(daily, "mark_used", marked.append)
    dp.QUEUE_MD.write_text(QUEUE_TABLE, encoding="utf-8")
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-28", "locked": True, "listings": [
        {"keyword": "gift tags"}, {"keyword": "budget planner"}]}), encoding="utf-8")

    dp.mark_done("Gift Tags", TODAY)
    saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
    assert marked == ["Gift Tags"] and saved["locked"] and [l["keyword"] for l in saved["listings"]] == ["budget planner"]
    lines = dp.mark_done("budget planner", TODAY)
    assert "locked" not in json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))
    assert any("lock cleared" in l for l in lines)

    from bot.models_report import read_queue
    rows = read_queue(dp.QUEUE_MD)
    assert [r["status"] for r in rows] == ["✔ done Nov 27", "✔ done Nov 27"]
    assert "| Season | Status |" in dp.QUEUE_MD.read_text(encoding="utf-8")
    assert dp.mark_done("budget planner", TODAY) == ["budget planner: already done"]       # safe to repeat


def test_done_queue_rows_are_never_planned():
    queue = [dict(QUEUE[0], status="✔ done Nov 27"), QUEUE[2]]
    plan, _ = dp.choose(FakeEtsy(), taken=set(), today=TODAY, queue=queue)
    assert [p.keyword for p in plan] == ["budget planner"]


def test_plan_night_creates_the_empty_art_folders(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "ASSETS", tmp_path / "assets")
    monkeypatch.setattr(dp, "read_queue", lambda: QUEUE)
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    dp.plan_night(FakeEtsy(), TODAY, send=lambda m: None, mark_failed=lambda k: None)
    assert (tmp_path / "assets" / "valentine-bingo").is_dir() and (tmp_path / "assets" / "budget-planner").is_dir()


def test_the_build_prompt_carries_the_owners_product_spec():
    listing = {"keyword": "simple recipe card", "url": "https://www.etsy.com/listing/5/r", "model": "planner",
               "slug": "recipe-template", "art": ["m1"], "product": "Recipe Template & Recipe Cards"}
    assert "Owner's product spec" not in dp.build_prompt(listing)
    prompt = dp.build_prompt(dict(listing, owner_spec="recipe cards 4x6 + 5x7"))
    assert "Owner's product spec (build exactly this): recipe cards 4x6 + 5x7" in prompt
    assert '"Recipe Template & Recipe Cards"' in prompt


def test_a_rule_8_exception_is_not_built_without_the_owners_ok(tmp_path):
    listing = {"keyword": "recipe binder printable kit", "url": "https://www.etsy.com/listing/5/r", "model": "planner",
               "slug": "recipe-template", "art": [], "product": "Recipe", "check": {"ok": False},
               "rule8_exception": "views 486 < 500"}
    plan = tmp_path / "plan.json"
    runs, sent = [], []
    plan.write_text(json.dumps({"for": "2026-11-28", "listings": [listing]}), encoding="utf-8")
    lines = dp.afternoon(dt.date(2026, 11, 28), run=lambda *a: runs.append(a) or 0, send=sent.append,
                         plan_path=plan, assets=tmp_path, logs=tmp_path)
    assert not runs and "waiting for the owner's OK" in lines[0] and "your OK" in sent[0]
    plan.write_text(json.dumps({"for": "2026-11-28", "listings": [dict(listing, owner_ok=True)]}), encoding="utf-8")
    dp.afternoon(dt.date(2026, 11, 28), run=lambda *a: runs.append(a) or 0, send=sent.append,
                 plan_path=plan, assets=tmp_path, logs=tmp_path)
    assert len(runs) == 1


def test_a_late_night_run_after_midnight_keeps_todays_plan(monkeypatch):
    """The 9 PM run started at 01:00 (PC asleep at 9 PM): today's plan must survive for the 3 PM build."""
    assert dp.plan_day(dt.datetime(2026, 11, 28, 1, 0)) == dt.date(2026, 11, 28)
    assert dp.plan_day(dt.datetime(2026, 11, 27, 21, 0)) == dt.date(2026, 11, 28)
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-28", "listings": [{"keyword": "gift tags"}]}),
                            encoding="utf-8")
    dp.PLAN_MD.write_text("today's plan", encoding="utf-8")
    monkeypatch.setattr(dp, "choose", lambda *a, **k: pytest.fail("today's plan must not be replaced"))
    sent = []
    dp.plan_night(FakeEtsy(), send=sent.append, now=dt.datetime(2026, 11, 28, 1, 0))
    assert dp.PLAN_MD.read_text(encoding="utf-8") == "today's plan"
    assert json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))["for"] == "2026-11-28"
    assert sent == ["Today's art list is kept (the night plan ran late)"]


def test_a_late_run_with_no_plan_for_today_plans_today(monkeypatch):
    monkeypatch.setattr(dp, "read_queue", lambda: QUEUE)
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    dp.PLAN_JSON.write_text(json.dumps({"for": "2026-11-27", "listings": [{"keyword": "old"}]}), encoding="utf-8")
    dp.plan_night(FakeEtsy(), send=lambda m: None, mark_failed=lambda k: None, now=dt.datetime(2026, 11, 28, 1, 0))
    assert json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))["for"] == "2026-11-28"


def test_the_3_pm_run_skips_a_listing_already_built_in_chat(monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "used", lambda: {"gift tags"})
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"for": "2026-11-28", "listings": [
        {"keyword": "gift tags", "url": "u", "model": "tag", "slug": "gift-tags", "art": [], "product": "Gift Tags",
         "check": {"ok": True}}]}), encoding="utf-8")
    runs = []
    lines = dp.afternoon(dt.date(2026, 11, 28), run=lambda *a: runs.append(a) or 0, send=lambda m: None,
                         plan_path=plan, assets=tmp_path, logs=tmp_path)
    assert not runs and "already built or in progress" in lines[0]
