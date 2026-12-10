"""Rule 15: the top 10 by relevance (Etsy Open API), the model board and the model-vs-mine sheet."""
import datetime as dt
import json

import pytest
from PIL import Image

from bot import model_pick as mp
from bot.images import brand


class FakeClient:
    def __init__(self, n=12):
        self.n = n

    def search(self, keywords, limit=25):
        return [{"listing_id": 100 + i, "shop_id": i + 1, "title": f"Game {i}", "views": 10 * i, "num_favorers": i,
                 "price": {"amount": 899, "divisor": 100, "currency_code": "USD"},
                 "original_creation_timestamp": 1_780_000_000} for i in range(self.n)][:limit]

    def shop(self, shop_id):
        return {"shop_name": f"Shop{shop_id}"}

    def images(self, listing_id):
        return [{"rank": 2, "url_fullxfull": "b"}, {"rank": 1, "url_fullxfull": "a"}]


class Resp:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass


def _jpg(tmp_path):
    path = tmp_path / "x.jpg"
    Image.new("RGB", (400, 320), "pink").save(path)
    return path.read_bytes()


@pytest.fixture
def roots(tmp_path, monkeypatch):
    monkeypatch.setattr(mp, "REFERENCES", tmp_path / "refs")
    monkeypatch.setattr(mp, "OUTPUT", tmp_path / "out")
    return tmp_path


def test_fetch_keeps_the_top_10_in_relevance_order_with_their_main_image(roots):
    asked = []
    jpg = _jpg(roots)
    data = mp.fetch("bridal shower games", FakeClient(), dt.date(2026, 12, 3),
                    get=lambda url, timeout: asked.append(url) or Resp(jpg))
    rows = data["listings"]
    assert [r["rank"] for r in rows] == list(range(1, 11)) and rows[0]["listing_id"] == 100
    assert asked[0] == "a" and rows[0]["shop"] == "Shop1" and rows[0]["price"] == 8.99
    assert all(r["sales_source"] == "" for r in rows) and mp.sales_text(rows[0]) == "Sales: UNVERIFIED"
    assert (mp.folder("bridal shower games") / "100.jpg").is_file()


def test_sales_need_a_source_and_survive_a_refetch(roots):
    jpg = _jpg(roots)
    get = lambda url, timeout: Resp(jpg)                                           # noqa: E731
    mp.fetch("k w", FakeClient(), get=get)
    with pytest.raises(ValueError):
        mp.set_sales("k w", 101, 5, 40, " ")
    mp.set_sales("k w", 101, 5, 40, "eHunt 2026-12-03")
    mp.fetch("k w", FakeClient(), get=get)
    row = mp.load("k w")["listings"][1]
    assert mp.sales_text(row) == "Sales: 5 in 7 days, 40 in 30 days"
    with pytest.raises(KeyError):
        mp.set_sales("k w", 999, 1, 1, "eHunt")


class ProvenClient(FakeClient):
    def listing(self, listing_id):
        return {"listing_id": listing_id, "shop_id": 7, "title": f"Game {listing_id}",
                "price": {"amount": 699, "divisor": 100, "currency_code": "USD"}}


def test_the_model_comes_only_from_proven_sellers(roots):
    jpg = _jpg(roots)
    get = lambda url, timeout: Resp(jpg)                                           # noqa: E731
    mp.fetch("k w", FakeClient(), get=get)                    # the relevance top 10 can never give the model
    with pytest.raises(FileNotFoundError):
        mp.board("k w", "P", 103, "most views")
    with pytest.raises(ValueError):
        mp.proven("k w", ProvenClient(), [], get=get)
    data = mp.proven("k w", ProvenClient(), [
        {"listing_id": 5, "sales_7d": 11, "sales_total": 76, "source": "eHunt"},
        {"listing_id": 6, "sales_7d": 22, "sales_total": 37, "source": "eHunt"},
        {"listing_id": 8, "sales_7d": 1, "sales_total": 4, "source": "eHunt"}], get=get)
    assert [r["listing_id"] for r in data["listings"]] == [6, 5, 8]               # by recent sales
    assert mp.sales_text(data["listings"][0]) == "Sales: 22 in 7 days, 37 total"
    assert [mp.is_proven(r) for r in data["listings"]] == [True, True, False]
    with pytest.raises(ValueError):
        mp.board("k w", "P", 8, "4 lifetime sales, 0 recent")                   # no Rule 10 proof
    with pytest.raises(ValueError):
        mp.compare("k w", "P")
    with pytest.raises(ValueError):
        mp.board("k w", "P", 6, "")
    out = mp.board("k w", "P", 6, "Highest recent proven sales.")
    assert out.name == "model_board.png" and out.parent.name == "06 Notes"
    assert json.loads(mp.data_file("k w", mp.PROVEN).read_text(encoding="utf-8"))["model"]["listing_id"] == 6
    ours = roots / "ours.png"
    Image.new("RGB", (1500, 1500), "white").save(ours)
    assert mp.compare("k w", "P", ours).name == "model_vs_mine.png"


def test_banner_layout_fans_2_to_4_pages_on_the_owner_photo(tmp_path):
    photo = tmp_path / "m.png"
    photo.write_bytes(b"x")
    pages = (("a", 0, 300, 640, -7), ("b", 430, 300, 640, -2), ("c", 830, 430, 640, 7))
    data = brand.banner(pages, photo, "F4D6DA")
    assert data["pages"] == pages and data["backdrop"].startswith("file:") and data["band_rgba"].startswith("rgba(244,")
    with pytest.raises(ValueError):
        brand.banner(pages[:1], photo, "F4D6DA")
    with pytest.raises(FileNotFoundError):
        brand.banner(pages, tmp_path / "none.png", "F4D6DA")


def test_cli_entries_take_30_day_proof():
    entries = mp.parse_entries(["7:-:100:owner-pasted Dec 4", "9:17:-:eHunt"], ["7=35"])
    assert entries[0] == {"listing_id": 7, "sales_7d": None, "sales_30d": 35, "sales_total": 100,
                          "source": "owner-pasted Dec 4"}
    assert entries[1]["sales_30d"] is None and entries[1]["sales_7d"] == 17
    assert mp.is_proven({**entries[0], "sales_source": entries[0]["source"]})      # 30-day >= 10 passes Rule 10
    with pytest.raises(ValueError):
        mp.parse_entries(["7:-:100:x"], ["8=35"])
    with pytest.raises(ValueError):
        mp.parse_entries(["7:-:100"])


def test_owner_override_passes_and_is_shown_without_invented_numbers():
    row = {"sales_source": "owner-pasted Dec 5", "sales_total": 21, "sales_7d": None, "sales_30d": None}
    assert not mp.is_proven(row)                                                 # a total alone is no Rule 10 proof
    row["owner_override"] = True
    assert mp.is_proven(row)
    assert mp.sales_text(row) == "Sales: 21 total, owner override"
    assert not mp.is_proven({"owner_override": True})                             # still needs a source
