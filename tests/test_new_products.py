"""Gantt chart (xlsx), resume (docx) and printable calendar (pdf) products."""
import datetime as dt
from pathlib import Path

import pymupdf
import pytest
from docx import Document

from bot.generators.docx_gen import DocStyle
from bot.generators.package import build_source_files
from bot.generators.products import calendar as cl
from bot.generators.products import find_entry, gantt, resume
from bot.generators.xlsx_gen import Variant, make_context
from bot.images.plan import plan_images
from bot.images.renders import Render
from bot.language import british_spellings

# --- calendar logic (fast) ----------------------------------------------------------------------


def test_us_holidays_2027_are_correct():
    h = cl.us_federal_holidays(2027)
    expected = {dt.date(2027, 1, 1), dt.date(2027, 1, 18), dt.date(2027, 2, 15), dt.date(2027, 5, 31),
                dt.date(2027, 6, 19), dt.date(2027, 7, 4), dt.date(2027, 9, 6), dt.date(2027, 10, 11),
                dt.date(2027, 11, 11), dt.date(2027, 11, 25), dt.date(2027, 12, 25)}
    assert set(h) == expected and len(h) == 11
    assert h[dt.date(2027, 11, 25)] == "Thanksgiving"


@pytest.mark.parametrize("today, year", [(dt.date(2026, 11, 14), 2027), (dt.date(2027, 3, 1), 2027),
                                         (dt.date(2027, 9, 1), 2028)])
def test_calendar_year_for_shoppers(today, year):
    assert cl.calendar_year(today) == year


def test_month_grids_start_sunday_and_cover_each_month():
    pages = cl.month_pages(2027, sample=True)
    assert len(pages) == 12
    for page in pages:
        days = [d for w in page.weeks for d in w if d.in_month]
        assert len(days) == {2: 28}.get(page.number, len(days))
        assert all(len(w) == 7 for w in page.weeks)
        for week in page.weeks:
            assert week[0].weekend and week[6].weekend           # Sunday and Saturday shaded
        for day in days:
            assert not (day.holiday and day.plans)               # sample plans never cover a holiday
    january = pages[0]
    assert january.weeks[0][5].number == 1 and january.weeks[0][5].holiday == "New Year's Day"   # Friday


def test_monday_start_version_and_page_plan():
    pages = cl.month_pages(2027, sample=False, first=cl.MONDAY)
    assert cl.weekdays(cl.MONDAY) == ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    january = pages[0]
    assert january.weeks[0][4].number == 1 and january.weeks[0][4].in_month             # Friday in column 5
    assert all(week[5].weekend and week[6].weekend for page in pages for week in page.weeks)
    numbers = cl.page_numbers()
    assert cl.PAGES == 31 and numbers["m01"] == 6 and numbers["m12"] == 28 and numbers["Next Year at a Glance"] == 31
    assert pages[0].plan.goals == ["", "", ""] and len(pages[0].plan.todos) == cl.TODO_LINES   # blank planning page
    sample = cl.month_pages(2027, sample=True)[0].plan
    assert all(sample.goals) and any(done for _, done in sample.todos) and len(sample.habits) == cl.HABIT_ROWS


# --- printable calendar listing: its own identity (CLAUDE.md Rule 3) --------------------------------------


def test_calendar_listing_has_its_own_identity_and_ten_unique_images():
    from bot.images.content import DesignedListing
    content = find_entry("printable calendar").listing_content(2027)
    assert isinstance(content, DesignedListing) and content.identity.key == "calendar"
    templates = Path(__file__).parents[1] / "bot/images/templates" / content.identity.key
    assert len(content.slots) == 10 and len({s.template for s in content.slots}) == 10
    for slot in content.slots:
        assert (templates / f"{slot.template}.html").is_file()
        assert slot.render_names() <= content.render_names()
    classic = {"WHY YOU'LL LOVE IT", "HOW IT WORKS", "WHAT'S INCLUDED"}
    assert not {s.headline.upper() for s in content.slots} & classic          # no shared headings
    fake = {t.name: Render(t.name, None, 3000, 2300, {a: (0.1, 0.1, 0.2, 0.15) for a in t.anchors})
            for t in content.renders}
    specs = plan_images(content, fake, 10)
    assert [spec.slot.template for spec in specs] == [f"calendar/{s.template}" for s in content.slots]
    assert [spec.file_name for spec in specs][0] == "01_All_12_Months.png"      # top sellers' thumbnail
    tap = next(spec.context for spec in specs if spec.slot.template == "calendar/tablet")
    assert tap["anchor_boxes"]["March"] == (0.1, 0.1, 0.2, 0.15)               # ring starts after the page number
    assert 0 < tap["d"]["tap_pad"][0] < 21.5 / 792                             # 7.5 pt dot + 7 pt gap + number box
    texts = [content.title, *content.highlights, *(s.headline + s.kicker for s in content.slots),
             *(f.title + f.text for f in content.features)]
    assert not british_spellings(" ".join(texts))


# --- Gantt workbook (fast, no LibreOffice) -----------------------------------------------------------


@pytest.fixture(scope="module")
def gantt_books(config):
    product = gantt.GanttProduct()
    return {v: product.build(make_context(config, v)) for v in Variant}


def test_gantt_structure(gantt_books):
    for wb in gantt_books.values():
        assert wb.sheetnames == list(gantt.TABS)
        ws = wb[gantt.GANTT]
        assert ws.freeze_panes == f"{gantt.WEEK_LETTERS[0]}{gantt.FIRST_TASK}"
        assert all(s.protection.sheet and not s.protection.password for s in wb.worksheets)
        rules = [r for cf in ws.conditional_formatting for r in cf.rules if r.type == "expression"]
        assert len(rules) == 6          # done, critical, planned, this week (body + header), early start flag
        sources = {str(dv.sqref): dv.formula1 for dv in ws.data_validations.dataValidation if dv.type == "list"}
        for col in ("C", "E", "F", "G"):                  # phase, owner, priority, type
            assert f"{col}{gantt.FIRST_TASK}:{col}{gantt.LAST_TASK}" in sources
        assert len(wb[gantt.DASHBOARD]._charts) == gantt.CHARTS >= 9
        assert gantt.TASK_ROWS >= 500 and wb[gantt.GANTT][f"D{gantt.LAST_TASK}"].protection.locked is False
        assert ws.column_dimensions[gantt.HELPER_MILESTONE].hidden and ws.column_dimensions[gantt.HELPER_LATE].hidden
        for tab in gantt.TABS:                            # clickable tab bar on every tab
            links = {c.hyperlink.location if c.hyperlink.location else c.hyperlink.target
                     for row in wb[tab].iter_rows(min_row=4, max_row=4) for c in row if c.hyperlink}
            assert {f"'{t}'!A1" for t in gantt.TABS} <= {link.lstrip("#") for link in links}, tab


def test_gantt_views_read_the_one_task_list(gantt_books):
    """Kanban, weekly, monthly and the critical chain only reference the Gantt task list (nothing typed twice)."""
    wb = gantt_books[Variant.BLANK]
    kanban = " ".join(str(c.value) for row in wb[gantt.KANBAN].iter_rows() for c in row if c.data_type == "f")
    assert f"'{gantt.GANTT}'!" in kanban and all(f"${h}$" in kanban for h in gantt.KANBAN_HELPERS.values())
    weekly = " ".join(str(c.value) for row in wb[gantt.WEEKLY].iter_rows() for c in row if c.data_type == "f")
    assert gantt.HELPER_WEEK in weekly and f"'{gantt.RECURRING}'!" in weekly
    ws = wb[gantt.GANTT]
    assert "MATCH(MAX(" in ws[f"{gantt.HELPER_CHAIN}{gantt.FIRST_TASK}"].value          # starts at the last-ending task
    assert "INDEX(" in ws[f"{gantt.HELPER_CHAIN}{gantt.FIRST_TASK + 1}"].value            # then walks "Waits for #"
    assert f"${gantt.HELPER_CHAIN}$" in ws[f"{gantt.COLS['critical']}{gantt.FIRST_TASK}"].value


def test_gantt_uses_its_own_design_system(gantt_books, config):
    from bot.generators.products import gantt_style as gs
    ws = gantt_books[Variant.SAMPLE][gantt.GANTT]
    assert ws["B2"].font.name == gs.HEADING_FONT and ws[f"D{gantt.FIRST_TASK}"].font.name == gs.BODY_FONT
    header_fill = ws[f"D{gantt.HEADER_ROW}"].fill.start_color.rgb[-6:]
    assert header_fill == gs.SLATE and header_fill != config.brand.primary   # not the Budget's green
    assert ws[f"C{gantt.FIRST_TASK}"].fill.start_color.rgb[-6:] == gs.INPUT


def test_gantt_formulas_need_no_arrays_or_macros(gantt_books):
    for wb in gantt_books.values():
        formulas = [str(c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row
                    if isinstance(c.value, str) and c.value.startswith("=")]
        assert formulas and not any(f.startswith("={") or "FILTER(" in f or "AGGREGATE(" in f for f in formulas)


def test_gantt_sample_dates_dependencies_and_blank(gantt_books):
    from bot.generators.products.gantt_data import SAMPLE_TASKS, sample_start
    sample, blank = gantt_books[Variant.SAMPLE][gantt.GANTT], gantt_books[Variant.BLANK][gantt.GANTT]
    start = sample_start()
    assert start.weekday() == 0 and start < dt.date.today()
    first, c = gantt.FIRST_TASK, gantt.COLS
    assert sample[f"{c['task']}{first}"].value == SAMPLE_TASKS[0].name
    assert sample[f"{c['start']}{first}"].value == start
    assert blank[f"{c['task']}{first}"].value is None and blank[f"{c['start']}{first}"].value is None
    for i, task in enumerate(SAMPLE_TASKS):              # realistic plan: no task starts before its predecessor ends
        if task.depends_on:
            before = SAMPLE_TASKS[task.depends_on - 1]
            assert task.start_day > before.start_day + before.days - 1, task.name
    settings = gantt_books[Variant.BLANK][gantt.SETTINGS]
    assert settings[f"B{gantt.LIST_PHASE_FIRST}"].value == gantt.BLANK_PHASES[0]   # blank: starter phases


def test_gantt_listing_has_its_own_identity():
    from bot.images.content import DesignedListing
    content = find_entry("gantt chart excel").listing_content(2027)
    assert isinstance(content, DesignedListing) and content.identity.key == "gantt"
    templates = Path(__file__).parents[1] / "bot/images/templates" / content.identity.key
    assert len({s.template for s in content.slots}) == 10
    assert all((templates / f"{s.template}.html").is_file() for s in content.slots)
    calendar = find_entry("printable calendar").listing_content(2027)
    assert content.identity.accent != calendar.identity.accent                       # each product its own look
    assert not {s.headline for s in content.slots} & {s.headline for s in calendar.slots}
    fake = {t.name: Render(t.name, None, 3000, 1600, {a: (0.1, 0.1, 0.2, 0.15) for a in t.anchors})
            for t in content.renders}
    assert len(plan_images(content, fake, 10)) == 10
    texts = [s.headline + s.kicker for s in content.slots] + [f.title + f.text for f in content.features]
    assert not british_spellings(" ".join(texts))


# --- listing content of every product type ----------------------------------------------------------


@pytest.mark.parametrize("keyword", ["cover letter template", "monthly budget spreadsheet"])
def test_listing_content_is_complete_and_us_english(keyword):
    content = find_entry(keyword).listing_content(2027)
    names = content.render_names()
    used = {content.hero_render, content.zoom_render, content.sample_render, content.blank_render,
            content.edit_render, content.features_render, content.scene_laptop_render, content.scene_phone_render,
            content.steps_preview_render, *content.device_renders, *(s.render for s in content.included),
            *(s.render for s in content.details), *(d.render for d in content.video_details)}
    assert used <= names
    fake = {t.name: Render(t.name, None, 3000, 800 if t.name in {s.render for s in content.details} else 1900,
                           {a: (0.1, 0.1, 0.2, 0.15) for a in t.anchors}) for t in content.renders}
    assert len(plan_images(content, fake, 10)) == 10
    texts = [content.title, content.scene_headline, content.zoom_headline, *content.highlights, *content.editable,
             *(f.title + f.text for f in content.features), *(c.text for c in content.callouts)]
    assert not british_spellings(" ".join(texts))


# --- real builds (LibreOffice / Chromium) --------------------------------------------------------------


@pytest.fixture(scope="module")
def built(config, tmp_path_factory):
    root = tmp_path_factory.mktemp("products")
    return {kw: build_source_files(kw, config, output_root=root)
            for kw in ("gantt chart excel", "cover letter template", "printable calendar")}


@pytest.mark.integration
def test_gantt_files_have_zero_formula_errors(built):
    files = built["gantt chart excel"]          # build_source_files already refused any formula error
    assert files.blank.name == "Gantt Chart Template - Blank.xlsx" and files.sample.is_file()


@pytest.fixture(scope="module")
def resume_pdfs(built, office, tmp_path_factory):
    """Every resume deliverable printed once by LibreOffice: {file name: pdf path}."""
    out = tmp_path_factory.mktemp("resume_pdfs")
    files = built["cover letter template"]
    return {p.name: office.convert(p, out / f"f{i}", "pdf") for i, p in enumerate(files.deliverables)}


@pytest.mark.integration
def test_resume_documents(built, resume_pdfs):
    files = built["cover letter template"]
    assert files.folder.name == "Resume & Cover Letter Template"
    assert {p.parent.name for p in files.extras} == {"Blank"} and files.sample.parent.name == "Sample"
    names = {p.name for p in files.deliverables}
    assert len(names) == 2 * len(resume.THEMES) + 1          # 3 themes x (US Letter, A4) blanks + the sample
    for theme in resume.THEMES:
        for size in ("US Letter", "A4"):
            assert f"{resume.PRODUCT_NAME} - {theme.name} - Blank ({size}).docx" in names
    assert len(files.previews) == len(resume.THEMES) - 1 and all(p.is_file() for p in files.previews.values())
    for path in files.deliverables:
        doc = Document(path)
        styles = {s.name for s in doc.styles}
        assert {DocStyle.NAME, DocStyle.SECTION, DocStyle.BODY, DocStyle.BULLET, DocStyle.LETTER} <= styles
        assert not doc.inline_shapes                           # no images of text
        with pymupdf.open(resume_pdfs[path.name]) as rendered:
            assert len(rendered) == resume.PAGES
        assert round(doc.sections[0].page_width.inches, 2) == (8.27 if "(A4)" in path.name else 8.5)
    sample_text = "\n".join(p.text for p in Document(files.sample).paragraphs)
    assert resume.SAMPLE.name in sample_text and not british_spellings(sample_text)


def _panels(page):
    """Shaded rectangles (sidebar, cards) on a printed page: (top, bottom) as page-height fractions."""
    h = page.rect.height
    return [(d["rect"].y0 / h, d["rect"].y1 / h) for d in page.get_drawings()
            if d.get("fill") and min(d["fill"]) < 0.99 and d["rect"].width > 50 and d["rect"].height > 50]


@pytest.mark.integration
def test_resume_layout_fills_every_page(resume_pdfs):
    for name, pdf_path in resume_pdfs.items():
        with pymupdf.open(pdf_path) as pdf:
            for index in (0, 1, 2, 6):                       # sidebar pages: sidebar reaches the bottom margin
                panels = _panels(pdf[index])
                assert panels and max(y1 for _, y1 in panels) > 0.9, (name, index + 1)
            assert not _panels(pdf[3]), name                 # the ATS page is one plain column
            for page in pdf:                                 # no page is left mostly empty
                bottom = max(b[3] for b in page.get_text("blocks") if b[4].strip())
                assert bottom / page.rect.height > 0.6, (name, page.number + 1)


def _lines(page):
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", ()):
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text:
                found.append((pymupdf.Rect(line["bbox"]), text))
    return sorted(found, key=lambda item: item[0].y0)


@pytest.mark.integration
def test_cover_letter_uses_business_letter_spacing(built, resume_pdfs):
    s = resume.SAMPLE
    with pymupdf.open(resume_pdfs[built["cover letter template"].sample.name]) as pdf:
        lines = _lines(pdf[4])

    def box(start):
        return next(rect for rect, text in lines if text.startswith(start))

    def gap(above, below):
        return box(below).y0 - box(above).y1

    line_gap = gap(s.recipient[0], s.recipient[1])             # inside the recipient block
    assert gap(s.letter_date, s.recipient[0]) > 2.5 * line_gap   # date, gap, recipient
    assert gap(s.recipient[-1], s.subject) > 2.5 * line_gap      # recipient, gap, subject line
    assert gap(s.greeting, s.letter[0][:25]) > 1.5 * line_gap    # salutation, gap, first paragraph
    assert gap(s.letter[1][:25], s.letter[2][:25]) > 0           # paragraphs in order
    first_par_last_line = max((r for r, t in lines if r.y0 < box(s.letter[1][:25]).y0
                               and r.y0 > box(s.letter[0][:25]).y0), key=lambda r: r.y0)
    assert box(s.letter[1][:25]).y0 - first_par_last_line.y1 > 1.5 * line_gap   # space between paragraphs
    signature = [rect for rect, text in lines if text == s.name][-1]   # the first one is the page header
    assert signature.y0 - box(s.closing).y1 > 3 * line_gap       # room for a signature
    header_left = box(s.name).x0                                 # the name in the page header
    for start in (s.letter_date, s.recipient[0], s.greeting, s.letter[0][:25], s.closing):
        assert box(start).x0 == pytest.approx(header_left, abs=1.5), start   # one left edge for the letter


@pytest.mark.integration
def test_reference_cards_are_an_aligned_2x2_grid(resume_pdfs):
    for name, pdf_path in resume_pdfs.items():
        with pymupdf.open(pdf_path) as pdf:
            page = pdf[5]
            rects = {tuple(round(v, 1) for v in d["rect"]) for d in page.get_drawings()
                     if d.get("fill") and d["rect"].width > 100}
            cards = sorted(rects)
            assert len(cards) == 4, name

            def spread(values):
                return max(values) - min(values)

            assert spread([x1 - x0 for x0, _, x1, _ in cards]) < 1.5, name    # 4 equal cards (sub-point rounding)
            assert spread([y1 - y0 for _, y0, _, y1 in cards]) < 1.5, name
            lefts, tops = sorted(c[0] for c in cards), sorted(c[1] for c in cards)
            assert spread(lefts[:2]) < 1.5 and spread(lefts[2:]) < 1.5 and lefts[2] - lefts[0] > 100  # 2 columns
            assert spread(tops[:2]) < 1.5 and spread(tops[2:]) < 1.5 and tops[2] - tops[0] > 100      # 2 rows
            blocks = [pymupdf.Rect(b[:4]) for b in page.get_text("blocks") if b[4].strip()]
            for x0, y0, x1, y1 in cards:
                card = pymupdf.Rect(x0, y0, x1, y1)
                inside = [b for b in blocks if card.intersects(b)]
                assert inside and all(card.contains(b) for b in inside), name   # no text crosses a card edge
                top_pad = min(b.y0 for b in inside) - y0
                assert 10 < top_pad < 25, (name, top_pad)                # text starts at the top, with padding


def test_date_ranges_never_wrap():
    from bot.generators.products.resume import NBSP, one_line
    assert one_line("2012 – 2016") == f"2012{NBSP}–{NBSP}2016"
    doc = resume.build_document(resume.SAMPLE, resume.DEFAULT_THEME, "letter")
    texts = [p.text for p in doc.paragraphs] + [p.text for t in doc.tables for c in t._cells for p in c.paragraphs]
    ranges = [t for t in texts if "–" in t and any(ch.isdigit() for ch in t)]
    assert ranges and all(" – " not in t for t in ranges)


@pytest.mark.integration
def test_resume_themes_and_links(built, office, tmp_path):
    files = built["cover letter template"]
    builder = find_entry("cover letter template")
    blanks = builder.theme_blanks(files.folder)
    for theme in resume.THEMES:
        assert str(Document(blanks[theme.name]).styles[DocStyle.NAME].font.color.rgb) == theme.primary
    links = {t.name: f"https://docs.google.com/document/d/{t.name[:4]}/copy" for t in resume.THEMES}
    builder.relink(files.folder, links, office)
    with pymupdf.open(office.convert(blanks["Navy"], tmp_path, "pdf")) as pdf:
        uris = {link.get("uri") for link in pdf[resume.PAGES - 1].get_links()}
    assert uris == {links["Forest Green"], links["Charcoal"]}   # the other themes, never itself


@pytest.mark.integration
def test_calendar_pdfs(built):
    files = built["printable calendar"]
    expected = {"US Letter": (792, 612), "A4": (842, 595)}
    year = int(files.blank.name.split()[2])
    january = cl.page_numbers()["m01"] - 1
    assert len(files.deliverables) == 5                                          # 4 blanks + the sample
    for path in files.deliverables:
        size = "A4" if "(A4)" in path.name else "US Letter"
        with pymupdf.open(path) as pdf:
            assert len(pdf) == cl.PAGES
            w, h = expected[size]
            assert abs(pdf[0].rect.width - w) < 2 and abs(pdf[0].rect.height - h) < 2
            fonts = {(font[1], font[2], font[3]) for page in pdf for font in page.get_fonts()}
            assert all(ext != "n/a" and kind != "Type3" and name for ext, kind, name in fonts)   # real, named fonts
            assert cl.month_marker(1, year) in pdf[january].get_text()
            weekday_row = pdf[january].get_text().replace(" ", "")      # tracked capitals come out as "M O N"
            assert ("MON\nTUE" in weekday_row) if "Monday" in path.name else ("SUN\nMON" in weekday_row)
    with pymupdf.open(files.sample) as pdf:
        assert "Book club" in pdf[january].get_text()
        links = pdf[1].get_links()                                               # contents page
        assert len(links) >= 15 and all(link["kind"] == fitz_link_named() for link in links)
        targets = {link["page"] for link in pdf[january].get_links()}            # month bar on a month page
        assert {1, 2, january} <= targets
    with pymupdf.open(files.blank) as pdf:
        assert "Book club" not in pdf[january].get_text()


def fitz_link_named() -> int:
    return pymupdf.LINK_NAMED


@pytest.mark.integration
def test_heroes_for_new_products(built, config):
    from PIL import Image
    for files in built.values():
        with Image.open(files.hero) as hero:
            assert hero.size == (config.hero.width_px, round(config.hero.width_px / config.hero.aspect))


def test_theme_pills_use_each_themes_own_color():
    content = find_entry("cover letter template").listing_content(2027)
    assert [(s.title, s.color) for s in content.details] == [(t.name, t.primary) for t in resume.THEMES]
    template = (Path(__file__).parents[1] / "bot/images/templates/detail_stack.html").read_text(encoding="utf-8")
    assert "item.shot.color" in template
