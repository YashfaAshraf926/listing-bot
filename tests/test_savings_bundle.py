"""Savings Challenge Printable Bundle: content math, page fit on every paper, tracker structure, brand style."""
from openpyxl import load_workbook

from bot.generators.products import match_archetype
from bot.generators.products import savings_content as sc
from bot.generators.products import savings_design as sd
from bot.generators.products import savings_sheets as sh
from bot.generators.products import savings_suite as ss
from bot.images import brand


def test_every_challenge_adds_up_and_the_bundle_has_what_buyers_expect():
    assert sc.CHALLENGE_COUNT >= 25
    keys = {c.key for c in sc.CHALLENGES}
    assert {"env100", "week52", "week26", "day365", "save1k", "save5k", "save10k", "emergency", "vacation", "house",
            "christmas", "debt", "low100", "low250", "lowenv", "low52"} <= keys
    goals = {"env100": 505000, "week52": 137800, "day365": 66795, "save1k": 100000, "save5k": 500000,
             "save10k": 1000000, "emergency": 300000, "house": 2000000, "christmas": 100000}
    for key, cents in goals.items():
        assert sc.BY_KEY[key].goal == cents, key
    assert len({c.title for c in sc.CHALLENGES}) == len(sc.CHALLENGES)


def test_grids_fit_every_paper_with_readable_amounts():
    for paper in sc.PAPERS:
        pages = sd.pages(paper, sc.BLANK)
        for p in pages:
            if p.grid:
                assert p.grid.cell_w >= paper.min_cell, (paper.key, p.key)
                assert p.challenge.custom or p.grid.font >= sc.MIN_AMOUNT_PT, (paper.key, p.key)
                assert p.grid.cols * p.grid.rows >= len(p.cells)
                assert p.grid.width <= sd.grid_area(paper)[0] + 0.5 and p.grid.height <= sd.grid_area(paper)[1] + 0.5
        for c in sc.CHALLENGES:                       # every amount appears exactly once across its parts
            cells = [i for p in pages if p.challenge is c for i, _a, _on in p.cells]
            assert cells == list(range(c.cells)), (paper.key, c.key)


def test_contents_numbers_point_at_their_pages_and_label_pages_are_full():
    for paper in sc.PAPERS:
        pages = sd.pages(paper, sc.SAMPLE)
        assert [p.number for p in pages] == list(range(1, len(pages) + 1))
        contents = pages[2].data
        listed = [q for _g, items in contents["groups"] for q in items]
        assert len(listed) == sc.CHALLENGE_COUNT
        for q in listed + contents["planning"]:
            assert pages[q.number - 1] is q
        labels = [p for p in pages if p.kind == "labels"]
        assert all(len(p.data["names"]) == sd.LABELS_PER_PAGE for p in labels)
        assert sum(1 for p in labels for n in p.data["names"] if n) == len(sc.ENVELOPE_CATEGORIES)


def test_sample_marks_about_forty_percent():
    c = sc.BY_KEY["env100"]
    assert len(sc.sample_done(c)) == 40
    assert 0 < ss.saved(c) < c.goal


def test_keyword_routes_to_the_bundle_and_buyer_files_fit_etsy():
    archetype, fmt, _ = match_archetype("savings challenge printable")
    assert archetype.key == "savings-challenge-bundle" and fmt == "pdf"
    assert len(ss.BUYER_FILES) <= 5 and ss.BUYER_FILES[0] == ss.THANK_YOU_FILE


def test_tracker_colors_in_and_adds_up(tmp_path):
    path = sh.build(tmp_path / "t.xlsx", sample=True)
    wb = load_workbook(path)
    assert wb.sheetnames[:2] == ["Start Here", "Dashboard"]
    assert set(name for name, _k, _c in sh.TABS) | {sh.CUSTOM_TAB} <= set(wb.sheetnames)
    ws = wb["100 Envelope"]
    assert ws.data_validations.dataValidation, "tick boxes need a dropdown"
    rules = [r for rng in ws.conditional_formatting for r in rng.rules]
    assert rules and sh.TICK in rules[0].formula[0]
    first = sh._Tab("x", sc.BY_KEY["env100"].amounts, 10, "x").amount_row(0)
    assert ws.cell(row=first, column=sh.FIRST_COL).value == 1                     # $1 envelope
    ticks = sum(1 for row in ws.iter_rows() for cell in row if cell.value == sh.TICK)
    assert ticks == len(sc.sample_done(sc.BY_KEY["env100"]))
    dash = wb["Dashboard"]
    assert dash._charts and len(dash._charts) == 2


def test_listing_follows_the_brand_sequence_and_claims_are_true():
    from bot.generators.products.savings_listing import listing_content
    content = listing_content()
    assert [s.template for s in content.slots] == [s.template for s in brand.SEQUENCE]
    assert content.identity.key == brand.TEMPLATE_DIR and content.identity.paper == brand.PAPER
    cover = content.slots[0].values
    assert cover["seal"][0] == str(sc.CHALLENGE_COUNT)
    assert all(p.label in cover["badges"][0] for p in sc.PAPERS)
    included = content.slots[1].values
    assert included["chip"].startswith(f"{ss.page_count(sc.LETTER)} pages")


def test_brand_identity_changes_only_the_accent():
    a, b = brand.identity("6F8B71", "3E5A46"), brand.identity("B86F52", "7A4030")
    assert (a.key, a.paper, a.ink, a.display, a.sans) == (b.key, b.paper, b.ink, b.display, b.sans)
    assert a.accent != b.accent and a.wash != b.wash
    assert len({s.template for s in brand.SEQUENCE}) == 10
