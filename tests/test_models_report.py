"""Winning-models audit: winners, models, keywords and the idea queue."""
import datetime as dt

from bot.models_report import Listing, keyword_for, model_stats, queue, queue_markdown, read_queue
from bot.models_taxonomy import model_of, season

TODAY = dt.date(2026, 11, 27)


def _listing(title, tags, favs=200, age=20, price=4.0, shop="ShopA", url="https://www.etsy.com/listing/1/x"):
    return Listing(listing_id=1, shop=shop, shop_sales=900, shop_age_months=5, title=title, url=url, price=price,
                   currency="USD", favorites=favs, views=favs * 20, age_days=age, images=8, tags=tuple(tags),
                   model=model_of(title))


def test_models_skip_owner_rules_and_ip_and_find_buildable_ones():
    assert model_of("10000+ Amigurumi Crochet Patterns Bundle").make == "no"
    assert model_of("500,000+ Kids Educational Bundle PLR MRR").make == "no"
    assert model_of("Grinch Coloring Pages for Kids").key == "licensed"
    assert model_of("Lightning McQueen Birthday Invitation").key == "licensed"
    assert model_of("Valentine Bingo, 30 Printable Bingo Cards").key == "game"
    assert model_of("Editable Floral Bridal Shower Invitation, Edit with free fonts").key == "invitation"
    assert model_of("William Morris Patterns junk journal, 100 Papers").key == "paper"
    assert model_of("Custom Oversized Varsity PNG, School Mascot").key == "mascot"         # trademark risk
    assert model_of("Furry Monster Friends Cake Topper").key == "licensed"
    assert model_of("Retro Sunset Hibiscus PNG, Sublimation Design").make == "no"           # apparel: not ours


def test_winner_rate_counts_age_from_a_week():
    fresh = _listing("Valentine Bingo Cards", ["valentine bingo"], favs=21, age=2)
    assert round(fresh.rate, 2) == 3.0 and fresh.wins
    assert not _listing("Valentine Bingo Cards", ["valentine bingo"], favs=10, age=2).wins     # too few favorites


def test_keyword_is_the_title_lead_tag_never_a_generic_one():
    w = _listing("Valentine Classroom Bingo, 30 Printable Cards | Kids Party Game",
                 ["digital download", "canva template", "kids party game", "valentine bingo", "classroom bingo"])
    assert keyword_for(w, {}) == "valentine classroom bingo"                           # the lead phrase
    food = _listing("80+ Miniature Food Ideas with Polymer Clay | Guide", ["polymer clay", "miniature food"])
    assert keyword_for(food, {}) == "miniature food ideas"                              # cut at "with"
    assert len(keyword_for(_listing("Journal, 10 Themed Sets", ["journal"]), {}).split()) >= 2
    assert keyword_for(_listing("Library Card Bookmark, Funny Retro", ["digital download"]), {}) == "library card bookmark"


def test_season_window_and_queue_rules():
    assert season("thanksgiving bingo", TODAY)[1] == 52                 # just passed: a year away
    assert season("valentine bingo", TODAY)[1] == 11
    assert season("budget planner", TODAY) is None
    winners = [
        _listing("Thanksgiving Day Parade Bingo", ["thanksgiving bingo"], favs=400),               # season over
        _listing("Christmas Paper Chain Printable", ["christmas paper chain"], favs=390),          # 4 weeks away
        _listing("Valentine Bingo Cards, Classroom Game", ["valentine bingo"], favs=300),
        _listing("Amigurumi Crochet Bunny Pattern", ["crochet bunny"], favs=290),                   # owner rule
        _listing("Weihnachten Druckvorlage Tassen", ["druckvorlage tassen"], favs=280),             # not English
        _listing("Budget Planner Printable, Monthly Budget", ["budget planner"], favs=100),
        _listing("Budget Planner Printable, Paycheck Budget", ["budget planner"], favs=90, shop="ShopB"),  # duplicate
        _listing("Habit Tracker Printable, Daily Habits", ["habit tracker"], favs=85),       # same shop + model
        _listing("Cash Stuffing Tracker, Savings", ["cash stuffing", "resell rights mrr"], favs=80),  # resale tags
    ]
    ideas = queue(winners, used={"used keyword"}, today=TODAY)
    assert [i["keyword"] for i in ideas] == ["valentine bingo cards", "budget planner"]
    assert ideas[0]["season"] == "valentine in 11 wk"


def test_queue_markdown_round_trips(tmp_path):
    ideas = [dict(keyword="valentine bingo", url="https://www.etsy.com/listing/9/v", model="game", label="Games",
                  art="photo mockups (m1-m3)", rate=1.5, shop="ShopA", shop_sales=900, season="")]
    path = tmp_path / "q.md"
    path.write_text(queue_markdown(ideas, TODAY), encoding="utf-8")
    assert read_queue(path) == [{"keyword": "valentine bingo", "url": "https://www.etsy.com/listing/9/v",
                                 "model": "game", "art": "photo mockups (m1-m3)", "status": ""}]


def test_model_stats_best_two_from_different_shops():
    winners = [_listing("Valentine Bingo A", ["valentine bingo"], favs=300, shop="A", url="u1"),
               _listing("Valentine Bingo B", ["valentine bingo"], favs=250, shop="A", url="u2"),
               _listing("Valentine Bingo C", ["valentine bingo"], favs=200, shop="B", url="u3")]
    row = model_stats(winners)[0]
    assert [w.url for w in row["best"]] == ["u1", "u3"] and row["shops"] == ["A", "B"]
