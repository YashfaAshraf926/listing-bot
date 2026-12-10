"""Rule 8 nano keywords: 4-6 word buyer phrases, Etsy API check, main + 2 backups, SEO placement."""
import datetime as dt
import json
import time

import pytest

import bot.daily as daily
import bot.daily_plan as dp
import bot.keyword_variants as kv
from bot.models_taxonomy import season

TODAY = dt.date(2026, 11, 28)
NOW = time.time()
MONTH = 30.4 * 86_400
URL = "https://www.etsy.com/listing/77/recipe-template"
TITLE = "Recipe Template | Canva Editable Printable | Family Cookbook Binder | Minimalist Modern Sheet"
TAGS = ["cookbook template", "recipe sheet", "recipe canva", "recipe card template", "minimalist recipe",
        "simple recipe card", "editable recipe"]
SEEDS = ["watercolor recipe card 4x6 printable", "editable recipe template google docs", "recipe binder printable kit",
         "printable recipe cards 4x6", "recipe book template printable", "recipe card"]
# keyword: (competition, total views per top listing, favorites per 100 views, young shops in the top 10)
MARKET = {"watercolor recipe card 4x6 printable": (900, 1_200, 5, 4),     # passes, competition < 2,000
          "editable recipe template google docs": (3_000, 6_000, 4, 5),   # passes, more views but > 2,000
          "recipe binder printable kit": (1_500, 600, 4, 6),              # passes, < 2,000, fewer views
          "printable recipe cards 4x6": (4_000, 2_000, 0.5, 5),           # fails favorites/views
          "recipe book template printable": (6_000, 9_000, 4, 5)}         # fails competition


class FakeEtsy:
    def __init__(self):
        self.shop_calls = 0

    def get(self, path, keywords="", **params):
        if path.startswith("/shops/"):
            self.shop_calls += 1
            sid = int(path.rsplit("/", 1)[1])
            young = sid < 100
            return {"create_date": NOW - (2 if young else 40) * MONTH, "transaction_sold_count": 0}
        if path != "/listings/active":
            return {"title": TITLE, "tags": TAGS}
        count, views, favs, young = MARKET.get(keywords, (3_000, 100, 3, 0))
        results = [{"views": views, "num_favorers": views * favs / 100, "shop_id": i + 1 if i < young else 1000 + i,
                    "original_creation_timestamp": NOW - 12 * MONTH,
                    "price": {"amount": 599, "divisor": 100, "currency_code": "USD"}} for i in range(25)]
        return {"count": count, "results": results}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(daily, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(kv, "SHOPS", tmp_path / "shops")
    monkeypatch.setattr(kv, "SHOP_CACHE", tmp_path / "none")
    seeds = tmp_path / "seeds.json"
    seeds.write_text(json.dumps({URL: {"idea": "recipe template", "variants": SEEDS}}), encoding="utf-8")
    monkeypatch.setattr(kv, "SEEDS_JSON", seeds)


def test_nano_means_4_to_6_words():
    assert kv.is_nano("watercolor recipe card 4x6 printable")
    assert not kv.is_nano("simple recipe card") and not kv.is_nano("recipe card template 4x6 printable pdf editable")


def test_generated_variants_are_nano_buyer_phrases_without_other_platforms():
    found = kv.generate("recipe template", TITLE, TAGS)
    assert found and all(kv.is_nano(f) for f in found) and len(found) <= kv.MAX_VARIANTS
    assert not any("canva" in f for f in found)


def test_nano_check_numbers_and_proof():
    client = FakeEtsy()
    r = kv.nano_check("watercolor recipe card 4x6 printable", client, TODAY, now=NOW)
    n = r["numbers"]
    assert n["competition"] == 900 and n["views"] == 1_200      # average total views, no per-month scaling
    assert n["fav_rate"] == 0.05 and n["proof"] == 4 and r["ok"]
    calls = client.shop_calls
    weak = kv.nano_check("printable recipe cards 4x6", client, TODAY, now=NOW)
    assert not weak["ok"] and weak["numbers"]["proof"] is None and client.shop_calls == calls   # no shop calls


def test_compare_prefers_low_competition_then_views_with_two_backups():
    r = kv.compare("recipe template", URL, FakeEtsy(), TODAY)
    assert [row["keyword"] for row in r["rows"]] == SEEDS[:5]          # "recipe card" is not nano: never tested
    assert r["picked"] == "watercolor recipe card 4x6 printable"
    assert r["backups"] == ["recipe binder printable kit", "editable recipe template google docs"]
    table = "\n".join(kv.table(r))
    assert "✔ **main**" in table and "✔ backup 2" in table and "competition ≥ 5,000" in table and "favs ≤ 1%" in table


def test_seo_title_tags_and_first_line():
    r = kv.compare("recipe template", URL, FakeEtsy(), TODAY)
    s = kv.seo(r)
    assert s["title"].startswith("Watercolor Recipe Card 4x6 Printable | ")
    assert len(s["tags"]) == 13 and all(len(t) <= 20 for t in s["tags"]) and len(set(s["tags"])) == 13
    assert "google docs" in s["tags"] and "template google" not in s["tags"]      # compounds stay whole
    assert not any(t.split()[0] in kv.LONE - {"printable", "editable", "digital"} for t in s["tags"])
    assert "watercolor recipe card 4x6 printable" in s["first_line"]


def test_recheck_queue_rewrites_removes_and_keeps_planned_rows(monkeypatch, tmp_path):
    marked = []
    monkeypatch.setattr(daily, "mark_used", marked.append)
    other = "https://www.etsy.com/listing/88/church-flyer"
    planned = "https://www.etsy.com/listing/99/planned"
    dp.QUEUE_MD.write_text(
        "| # | Keyword | Competitor URL | Model | Art needed | Fav/day | Shop (sales) | Season | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"| 1 | done idea | {other} | planner | - | 1 | S (1) | - | ✔ done Nov 27 |\n"
        f"| 2 | recipe template | {URL} | planner | - | 1 | S (1) | - | - |\n"
        f"| 3 | church flyer | {other} | business | - | 1 | S (1) | - | - |\n"
        f"| 4 | planned idea | {planned} | planner | - | 1 | S (1) | - | - |\n", encoding="utf-8")
    results, removed = kv.recheck_queue(FakeEtsy(), keep={planned: "planned idea"}, today=TODAY)
    text = dp.QUEUE_MD.read_text(encoding="utf-8")
    assert "| 2 | watercolor recipe card 4x6 printable |" in text
    assert "church flyer" not in text and removed == ["church flyer"] and "church flyer" in marked
    assert "| 3 | planned idea |" in text                                  # no pass, but planned: kept


def test_remove_ideas_for_good(monkeypatch):
    marked = []
    monkeypatch.setattr(daily, "mark_used", marked.append)
    dp.QUEUE_MD.write_text(
        "| # | Keyword | Competitor URL | Model | Art needed | Fav/day | Shop (sales) | Season | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"| 1 | pink rescue pups | {URL} | decor | - | 1 | S (1) | - | - |\n"
        f"| 2 | recipe template | {URL} | planner | - | 1 | S (1) | - | - |\n", encoding="utf-8")
    assert kv.remove_ideas(["Pink Rescue Pups"]) == ["pink rescue pups"] and marked == ["pink rescue pups"]
    assert "| 1 | recipe template |" in dp.QUEUE_MD.read_text(encoding="utf-8")


def test_the_9_pm_plan_uses_rule_8(monkeypatch):
    monkeypatch.setattr(dp, "read_queue", lambda: [{"keyword": "recipe template", "url": URL, "model": "planner",
                                                    "art": "", "status": ""}])
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    md = dp.plan_night(FakeEtsy(), TODAY - dt.timedelta(days=1), send=lambda m: None, mark_failed=lambda k: None,
                       variants=True).read_text(encoding="utf-8")
    assert "- **Keyword:** watercolor recipe card 4x6 printable" in md and "**Nano keyword variants (Rule 8):**" in md
    assert "- **Title starts with:** Watercolor Recipe Card 4x6 Printable" in md and "- **13 tags:**" in md
    assert "avg views" in md and "proof it sells" in md
    saved = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))["listings"][0]
    assert saved["keyword"] == "watercolor recipe card 4x6 printable" and saved["check"]["ok"]


def test_season_words_match_at_a_word_start():
    assert season("self care journal printable bundle", TODAY) is None           # not "elf"
    assert season("christmas elf printable", TODAY)[0] == "christmas"


def test_owner_notes_reach_the_plan_and_the_3_pm_build(monkeypatch):
    seeds = json.loads(kv.SEEDS_JSON.read_text(encoding="utf-8"))
    seeds[URL]["notes"] = "No team names, league logos or real player references (trademark)."
    kv.SEEDS_JSON.write_text(json.dumps(seeds), encoding="utf-8")
    monkeypatch.setattr(dp, "read_queue", lambda: [{"keyword": "recipe template", "url": URL, "model": "planner",
                                                    "art": "", "status": ""}])
    monkeypatch.setattr(daily, "used", lambda: set())
    monkeypatch.setattr(dp, "built_keywords", lambda output=None: set())
    md = dp.plan_night(FakeEtsy(), TODAY - dt.timedelta(days=1), send=lambda m: None, mark_failed=lambda k: None,
                       variants=True).read_text(encoding="utf-8")
    assert "- **Owner's rules:** No team names" in md
    listing = json.loads(dp.PLAN_JSON.read_text(encoding="utf-8"))["listings"][0]
    assert "league logos" in dp.build_prompt(listing)


def test_views_match_rankkw_within_25_percent():
    """The owner's 4 RankKW rows (Nov 29, 2026): our views must land within +-25% on every one."""
    from pathlib import Path
    import pytest
    path = Path(__file__).parent / "data" / "rankkw_calibration.json"
    if not path.exists():
        pytest.skip("private calibration data (your own RankKW numbers) not included")
    data = json.loads((Path(__file__).parent / "data" / "rankkw_calibration.json").read_text(encoding="utf-8"))
    assert len(data["rows"]) == 4
    for row in data["rows"]:
        ours = kv.average_views([{"views": v} for v in row["views"]])
        assert abs(ours / row["rankkw_views"] - 1) <= 0.25, (row["keyword"], ours, row["rankkw_views"])
        if row["rankkw_competition"]:
            assert row["api_count"] == row["rankkw_competition"]


def test_one_viral_listing_cannot_decide_the_views():
    listings = [{"views": 100}] * 99 + [{"views": 1_000_000}]
    assert kv.average_views(listings) == round((99 * 100 + kv.VIEW_CAP) / 100)
