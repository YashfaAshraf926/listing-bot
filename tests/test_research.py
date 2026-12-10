"""Etsy competitor research: only digital listings, momentum score, keys never needed in tests."""
import datetime as dt

from bot.research import Competitor, research, score, shop_top

DAY = 86400
NOW = dt.datetime(2026, 11, 15, tzinfo=dt.timezone.utc).timestamp()


class FakeEtsy:
    def search(self, keywords, limit=25):
        return [
            {"listing_id": 1, "listing_type": "download", "shop_id": 9, "title": "Gantt A", "url": "u1",
             "price": {"amount": 399, "divisor": 100, "currency_code": "USD"}, "views": 90, "num_favorers": 2,
             "original_creation_timestamp": NOW - 60 * DAY},
            {"listing_id": 2, "listing_type": "physical", "shop_id": 9, "title": "Poster", "url": "u2",
             "price": {"amount": 2000, "divisor": 100}, "views": 5, "num_favorers": 0},
        ]

    def shop(self, shop_id):
        return {"shop_name": "S", "create_date": NOW - 100 * DAY, "transaction_sold_count": 200}

    def images(self, listing_id):
        return [{"url_fullxfull": "https://img/1.jpg"}]


def test_research_keeps_digital_listings_with_facts():
    found = research(["gantt chart excel", "gantt chart template"], FakeEtsy(), today=dt.date(2026, 11, 15))
    assert [c.listing_id for c in found] == [1]                       # physical and duplicate results dropped
    c = found[0]
    assert (c.price, c.currency, c.listing_age_days, c.shop_age_days, c.shop_sales) == (3.99, "USD", 60, 100, 200)
    assert c.photos == ["https://img/1.jpg"] and c.score > 0


def test_score_prefers_momentum():
    young = Competitor(1, "", "", 1, "USD", 100, 5, 30, "", 100, 300, [])
    old = Competitor(2, "", "", 1, "USD", 100, 5, 900, "", 2000, 300, [])
    assert score(young) > score(old)


class FakeShop(FakeEtsy):
    def shop_by_name(self, name):
        return {"shop_id": 9, "shop_name": name}

    def shop_listings(self, shop_id, limit=100, offset=0):
        return [{"listing_id": i, "shop_id": 9, "title": f"L{i}", "url": "u", "num_favorers": fav, "views": 1,
                 "price": {"amount": 500, "divisor": 100, "currency_code": "USD"}}
                for i, fav in ((1, 5), (2, 50), (3, 20))] if offset == 0 else []


def test_shop_top_sorts_by_favorites():
    best = shop_top("Shop", FakeShop(), top=2, today=dt.date(2026, 11, 15))
    assert [c.listing_id for c in best] == [2, 3] and best[0].photos == ["https://img/1.jpg"]
