"""What top Etsy sellers include per product type, and what ours includes (CLAUDE.md, source files rule 5).

Each item is checked against the real file when the QA report is written; keep
"ours" factual. Verdicts: "match", "beat" (we include more), "missing".
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkItem:
    feature: str          # the feature, e.g. "Week start"
    typical: str          # what a typical top seller of this type includes
    ours: str             # what our product includes (facts from the file)
    verdict: str          # match | beat | missing


@dataclass(frozen=True)
class Benchmark:
    items: tuple[BenchmarkItem, ...]

    @property
    def missing(self) -> list[BenchmarkItem]:
        return [i for i in self.items if i.verdict == "missing"]


BENCHMARKS: dict[str, Benchmark] = {}


def register(archetype: str, *items: tuple[str, ...]) -> None:
    """Items are (feature, typical, ours, verdict); older 3-part items use the feature as 'typical'."""
    BENCHMARKS[archetype] = Benchmark(tuple(
        BenchmarkItem(*item) if len(item) == 4 else BenchmarkItem(item[0], item[0], item[1], item[2])
        for item in items))


# Best-selling Etsy listings of each type, reviewed November 2026.
register(
    "monthly-budget",
    ("12 monthly budget tabs", "12 month tabs: income, budget vs actual, 60-row expense log, chart, notes", "match"),
    ("Yearly overview dashboard with charts", "Dashboard: 4 KPIs, 4 live charts, monthly + category summary", "match"),
    ("Customizable income and expense categories", "Categories tab: 6 income sources, 15 expense categories",
     "match"),
    ("Savings goals / sinking funds", "Savings Goals: 8 goals, progress bars, target date, amount per month",
     "match"),
    ("Debt payoff (snowball / avalanche)", "Debt Payoff: 10 debts, both strategies, debt-free date", "match"),
    ("Bill tracker", "Bill Tracker: 15 bills, due day, paid tick for all 12 months", "match"),
    ("Net worth tracker", "Net Worth: 8 assets, 6 debts, month by month, trend chart", "match"),
    ("Instructions tab", "Start Here: settings, how to use, what's inside, tips", "match"),
    ("Currency choice", "Currency symbol picker used on every tab", "match"),
    ("Works in Excel and Google Sheets", "Tested: zero formula errors; converts to Google Sheets", "match"),
    ("Filled example to learn from", "Sample file with a full year of realistic data", "beat"),
)
register(
    "gantt-chart",
    ("Task rows", "Top seller: 400; others 50-100", "500 rows, one list feeds every view", "beat"),
    ("Tabs", "Top seller: 14", "10 connected tabs with a clickable tab bar", "match"),
    ("Kanban board", "Top seller: yes", "Kanban built from status, nothing retyped", "match"),
    ("Recurring tasks", "Top seller: yes", "Daily, weekly, monthly with next due date and this-week list", "match"),
    ("Week / month / day views", "Top seller: daily, weekly, monthly", "Weekly view, monthly calendar, 12-week daily view",
     "match"),
    ("Critical path", "Top seller: yes", "Critical-path flag and coral bars (chain that sets the end date)", "match"),
    ("Baseline vs actual", "Top sellers: yes", "Base start/end, variance per task and per phase", "match"),
    ("Dashboard charts", "Top seller: 9", "9 charts + 8 KPIs + late tasks + next milestones", "match"),
    ("Dependencies + milestones", "Common", "Waits-for links, early-start flag, Waiting status, gold diamonds", "match"),
    ("RAID log", "Rare", "30-row RAID log with impact x likelihood score", "beat"),
    ("Compatibility", "Excel and Google Sheets", "Excel, Google Sheets, LibreOffice; no macros, no array formulas", "match"),
    ("Filled example", "Often blank only", "Blank file plus a filled sample project", "beat"),
)
register(
    "resume",
    ("1-page resume", "1-page resume with full-height sidebar", "match"),
    ("2-page resume", "2-page resume (summary, experience, projects, awards)", "match"),
    ("ATS-friendly version", "Single-column ATS resume, no tables", "match"),
    ("Matching cover letter", "Business-format cover letter", "match"),
    ("References page", "4 reference cards", "match"),
    ("Several color options", "3 color themes: forest green, navy, charcoal", "match"),
    ("US Letter and A4", "Every theme in US Letter and A4", "match"),
    ("Word and Google Docs", ".docx + Google Docs (/copy link), checked in Google's own PDF", "match"),
    ("Writing guide / tips", "Tips page with 43 action verbs and a send checklist", "beat"),
)
register(
    "printable-calendar",
    ("Monthly pages", "12 dated monthly pages", "12 dated monthly calendars with large day boxes", "match"),
    ("Seasonal design", "Illustrated seasonal border on each month", "The owner's full-page watercolor frame "
                                                                    "on all 24 month and plan pages and the inner pages", "match"),
    ("Observances", "Some mark DST, Valentine's, season starts", "17 observances and season starts, "
                                                               "plus a full list page", "beat"),
    ("Planner pages", "Some add 12 monthly planner pages", "12 planning pages: top 3 goals, to-do list, "
                                                          "habit tracker, important dates, notes", "beat"),
    ("Year overview", "Year at a glance", "Year at a glance with holidays, plus next year at a glance", "beat"),
    ("US holidays", "Federal holidays marked", "11 federal holidays on the months, the year page and a list",
     "match"),
    ("Week start", "Sunday and Monday start", "Sunday and Monday start, each in US Letter and A4", "match"),
    ("Paper sizes", "US Letter and A4", "US Letter and A4", "match"),
    ("Orientation", "Landscape", "Landscape", "match"),
    ("Cover page", "Often included", "Cover page", "match"),
    ("Navigation", "Some are hyperlinked for tablets", "Clickable contents and a month bar on every page", "match"),
    ("Instructions", "Short how-to, sometimes", "Contents and how-to page", "match"),
    ("Extras", "A notes page, sometimes", "Important dates, yearly goals and notes pages", "beat"),
    ("Filled example", "Usually blank only", "Blank versions plus a filled sample", "beat"),
    ("Page count", "About 13 to 27 pages", "31 pages", "beat"),
    ("Print quality", "Print-ready PDF", "PDF, fonts embedded, text 0.98 in from the edges", "match"),
)

register(
    "cursive-worksheets",
    # Benchmark (owner URL): 50 pages, $2.49, cartoon kid art
    ("Kid-friendly art", "Cartoon kids, a cat, rainbows, stars and hearts", "Owner's art: 2 kids, a cat, a rainbow, "
                                                                          "stickers on every letter page, a sticker-frame cover", "match"),
    ("Warm-ups", "Pre-writing strokes (lines, curves, loops)", "3 warm-up pages: lines and slants, curves and waves, "
                                                              "loops and zigzags", "match"),
    ("Before and after", "My handwriting before / after page", "Before-and-after page with dates and a "
                                                               "4-point self-check", "beat"),
    ("Parent FAQ", "FAQ image (shipping, refunds, sizes)", "Parent FAQ page inside the PDF: ages, line sizes, "
                                                          "left-handers, printing, tablets", "beat"),
    ("Alphabet chart", "One cursive alphabet chart", "Upper and lowercase chart on school ruling, each letter links "
                                                      "to its page", "beat"),
    ("Letter pages", "26 pages (upper and lower case together)", "52 pages: lowercase a-z and uppercase A-Z apart",
     "beat"),
    ("Practice method", "Model letter + dotted tracing rows", "Solid model, dotted rows, fading dots, writing alone, "
                                                             "the letter in 3 words", "beat"),
    ("Tracing quality", "Dotted letters (buyers say too dark for pencil)", "Light gray dots along each stroke's center "
                                                                           "line, joined like handwriting", "beat"),
    ("Joins", "Rarely included", "6 join pages (baseline, bridge, pairs, endings)", "beat"),
    ("Words", "A few themed word pages", "14 themed word pages", "beat"),
    ("Sentences", "Phrase and sentence pages", "14 sentence pages", "beat"),
    ("Paragraphs / copywork", "Rarely included", "8 copywork pages (public-domain quotations)", "beat"),
    ("Blank practice paper", "Sometimes", "2 practice-paper pages + a write-your-name page", "match"),
    ("Line sizes", "One size", "Large Lines and Standard Lines", "beat"),
    ("Paper sizes", "US Letter", "US Letter and A4", "beat"),
    ("Motivation", "\"Great job\" badges", "Progress tracker with stars and a certificate of completion", "beat"),
    ("Navigation", "None", "Clickable contents, alphabet chart and A-Z bar", "beat"),
    ("Filled example", "Blank only", "Blank versions plus a completed example", "beat"),
    ("Page count", "50 pages", "107 pages", "beat"),
    ("Print quality", "Print-ready PDF", "Vector PDF, fonts embedded, 0.6 in side margins", "match"),
)
register(
    "funeral-planner",
    ("Pages", "Benchmark: 180+; Top seller: 180+; Top seller: 20",
     "195 pages, every one fills to its footer", "beat"),
    ("Sections", "Benchmark: 15; Top seller: 13",
     "20: all 15 benchmark sections + care preferences, digital legacy, pet care, letters, for my family", "beat"),
    ("Sizes", "US Letter, A4, A5 (+ Half Letter in Canva)", "US Letter, A4, A5 printable + fillable digital", "match"),
    ("Editing", "Canva template (free Canva account)", "Fillable PDF: 12,000+ typeable fields and boxes, no account",
     "match"),
    ("Navigation", "Not hyperlinked", "Clickable contents, section dividers, side tabs in the digital PDF", "beat"),
    ("Covers", "Benchmark: 12 cover designs; Top seller: 16", "12 covers: 4 titles x 3 styles", "match"),
    ("Family checklists", "Funeral checklist only", "First 30 Days, Who to Notify, First Year, funeral checklist",
     "beat"),
    ("Emergency wallet card", "Top seller bonus", "6 wallet cards to cut out", "match"),
    ("Filled example", "None", "30-page filled example for a fictional person", "beat"),
    ("Legal and password care", "Full password pages, legal will templates",
     "Password hints with a safety note; not-legal-advice note on intro and legal pages", "match"),
)
register(
    "thank-you-suite",
    ("Design styles", "Benchmark: 1; Top sellers: 1",
     "3 styles: Modern Minimalist, Old Money Elegance, Soft Botanical", "beat"),
    ("Templates", "Benchmark: 4x9 menu + thank-you back; others: 1 card front + back",
     "18: 6 items x 3 styles", "beat"),
    ("Sizes", "Benchmark: 4x9 only", "4x9 menu, 5x7, 4x6, A2 folded, tent place card, 8x10 sign", "beat"),
    ("Editing", "Canva (account needed)", "Google Slides (free) + Word / Google Docs, every word editable", "beat"),
    ("Print layout", "Benchmark: 2 per page", "US Letter + A4 print sheets with crop marks, 1-4 per sheet", "match"),
    ("Wording help", "One sample message", "30 ready-to-use wordings in 6 groups", "beat"),
    ("Instructions", "Canva how-to", "Wording & Guide PDF: editing, printing, envelopes, etiquette", "beat"),
    ("Extras", "Custom-editing upsell", "Gift & thank-you tracker, etiquette timeline", "beat"),
    ("Ready to print", "No (edit first)", "Print PDFs with no names: signature and guest lines to write on", "beat"),
)
register(
    "seating-chart-suite",
    ("Table layouts", "Benchmark: 9/12/15/20; Top sellers: 1-2 fixed",
     "7 layouts: 6, 9, 12, 15, 20, 25, 30 tables (up to 10 guests) + an A-Z guest list", "beat"),
    ("Shapes", "Rectangle only (all four)", "Rectangle + arch (concentric with an arch-cut board)", "beat"),
    ("Sizes", "18x24 + 24x36", "18x24, 24x36, A2, A1", "beat"),
    ("Colors", "1 per listing", "3: burgundy, sage, dusty blue", "beat"),
    ("Art", "Benchmark: none; BlackBow: tropical leaves", "Owner's watercolor florals (corners, swag, arch crown)", "beat"),
    ("Print-ready files", "Export from Canva yourself", "Print PDFs for every size, blank + filled example", "beat"),
)
register(
    "savings-challenge-bundle",
    ("Challenges", "Benchmark: 1; Top seller: about 12; Top sellers: 1 set",
     "30: classics, $500-$10K, 10 life-goal funds, 4 low-income versions, debt payoff, no-spend, create your own", "beat"),
    ("Paper sizes", "A4 + US Letter (top sellers also print A6 cards 3 per page)",
     "US Letter, A4 and A5 (cash binder size); no A6 card version yet", "match"),
    ("How to play", "One 'how to play' listing image", "Guide page, challenge picker by budget, clickable contents", "beat"),
    ("Planning pages", "None", "Goal planner, yearly overview, sinking funds, savings log", "beat"),
    ("Cash envelope labels", "None", "24 category labels + 12 blank, with cut lines", "beat"),
    ("Digital tracker", "None", "Google Sheets / Excel tracker: tick an amount and it colors in; dashboard + charts", "beat"),
    ("Filled example", "None", "Sample version of every page and of the tracker", "beat"),
)

register(
    "library-card-bookmarks",
    ("Designs", "Benchmark: one library-card design per listing; bookmark sets: 4-50",
     "30: 24 quote cards with 12 painted motifs + 6 useful cards", "beat"),
    ("Sizes", "One (often 2 x 6 in)", "Wide 2.5 x 5 in and Slim 1.5 x 5 in", "beat"),
    ("Paper", "US Letter sheet or PNG files", "US Letter + A4 PDFs with crop marks", "match"),
    ("Backs", "None", "Ex Libris back with book-stack art, double-sided alignment", "beat"),
    ("Instructions", "Rarely", "Print-and-cut guide + clickable contents", "beat"),
    ("Filled example", "None", "Sample version with stamped dates and handwriting", "beat"),
)

register(
    "gift-box-templates",
    ("Templates", "Benchmark: 375 Canva-editable templates",
     "78 print-ready, true-size templates (6 styles x 12 patterns + plain); no Canva needed", "match"),
    ("Box styles", "Several shapes", "Cube, mini cube, tall, pillow, gable with handle, two-piece lid box", "match"),
    ("Cut / fold marks", "Yes", "Solid cut, dashed fold, marked glue areas, legend on every page", "match"),
    ("Cut files", "None", "6 SVG cut files (Cricut / Silhouette, cut + score layers)", "beat"),
    ("Gift tags", "None", "12-tag sheet + matching tags beside the dielines, a gift label on every box", "beat"),
    ("Instructions", "None", "How-to guide, sizes table, clickable swatch contents", "beat"),
)

register(
    "paper-roll-craft",
    ("Characters", "Model: 6; best of the top 10: 9-10",
     "12 Christmas characters, head topper + body wrap each", "beat"),
    ("Versions", "Colored + black & white", "Colored + black & white for all 12", "match"),
    ("Design your own", "None", "A blank head + body wrap page", "beat"),
    ("Paper sizes", "US Letter", "US Letter + A4", "beat"),
    ("Cut marks", "Cut lines, glue area", "Dashed head cut line, solid wrap outline, marked glue strip, legend", "match"),
    ("Instructions", "Short notes", "Illustrated how-to page, supplies, tips, a finished-look preview per character",
     "beat"),
    ("Navigation", "None", "Clickable contents with color and black & white buttons", "beat"),
)

register(
    "william-morris-junk-journal",
    ("Papers", "Benchmark: 100 JPG; Top seller: 120",
     "128 JPG, 300 dpi: 8 patterns x original, 6 colorways, large in 4 color sets, aged, faded + 16 solids + 8 textures",
     "beat"),
    ("Ephemera", "None", "64 pieces: journaling cards, pocket cards, tags, bookmarks, belly bands, labels, pockets", "beat"),
    ("Colorways", "One palette per paper", "8 colorways, 7 color sets per pattern", "beat"),
    ("Resolution", "300 dpi", "300 dpi, 8.5 x 11 in", "match"),
    ("Paper sizes", "One JPG size", "JPG papers + ephemera PDF in US Letter and A4, crop marks", "beat"),
    ("License", "Commercial use", "Personal + commercial use for handmade items (no file resale)", "match"),
    ("Instructions", "None", "How-to guide, numbered paper index, clickable contents", "beat"),
)

register(
    "recipe-binder-kit",
    ("Pages", "Benchmark: 1 template; Top seller: 58 in all (3 sizes)", "42 in each size, 126 in all", "beat"),
    ("Sizes", "A4 + A5 + US Letter", "US Letter + A4 + Half Letter", "match"),
    ("Editable", "Canva (account needed)", "Google Slides (free), text boxes on the printed lines", "beat"),
    ("Recipe page styles", "1 to several", "6: photo, classic, family, story, two per page, lined", "beat"),
    ("Dividers", "Some", "8 pastel section dividers with watercolor art", "beat"),
    ("Recipe cards", "4 x 6", "4 x 6 + 5 x 7, lined, herb frame, swap cards, crop marks", "beat"),
    ("Guides and planners", "Conversions, meal plan", "Conversions, swaps, USDA temps, 11 planners, holiday + party", "beat"),
    ("Navigation", "Index page", "Clickable contents, section shortcuts, back links", "beat"),
)

register(
    "cute-desk-calendar",
    ("Designs", "Benchmark: 38 card designs", "39: 3 styles x (cover + 12 months)", "beat"),
    ("Week start", "Sunday", "Sunday + Monday, every design", "beat"),
    ("Sizes", "1 card size", "US Letter, A4, 5x7, 4x6", "beat"),
    ("Editable", "Canva (account needed)", "Google Slides (free), a text box in every day", "beat"),
    ("Language", "Spanish", "US English, US holidays on every month", "beat"),
    ("Extras", "Quote cards", "Year at a glance (2), important dates, notes", "match"),
)

register(
    "junk-journal-illusion-pockets",
    ("Pockets", "Benchmark: 4 two-piece pockets", "8, front + back", "beat"),
    ("Inserts", "32 (8 writing cards + 24 shaped)", "48 painted inserts + 17 cards, tags and fold cards", "beat"),
    ("Paper sizes", "A4", "US Letter + A4", "beat"),
    ("Cut guides", "Cutting borders", "Traced cut lines, red window lines, shaded glue band", "beat"),
    ("Instructions", "Illustrated making guide", "Step-by-step how-to page with the real pieces", "match"),
    ("Pages", "6", "13 per size", "beat"),
)
register(
    "baby-shower-games",
    ("Games", "Top bundles: 30-50 games", "60 games, every one in all 3 themes", "beat"),
    ("Answer keys", "Most quizzes", "An answer key for every quiz", "match"),
    ("Signs", "2-4 signs", "12 signs (welcome, games table, prize table, advice station...)", "beat"),
    ("Themes", "1 design", "3 color themes", "beat"),
    ("Sizes", "US Letter, some 5x7", "US Letter + A4 full pages, 5x7 cards", "beat"),
    ("Bingo", "Blank bingo cards", "32 unique picture bingo cards + 10 word bingo cards per theme", "beat"),
    ("Editing", "Canva (needs an account)", "Google Slides decks, free (names, date, prize text)", "beat"),
)
register(
    "baby-shower-guest-book",
    ("Letter pages", "26-28", "52: color and write + color and draw for every letter", "beat"),
    ("Picture per letter", "26 line-art pictures", "26 line-art pictures (A Apple ... Z Zeppelin)", "match"),
    ("Sizes", "US Letter, 5x7, 4x6", "US Letter, A4, 5x7, 4x6", "beat"),
    ("Themes", "1 design", "3 color themes matching the games bundle", "beat"),
    ("Signs", "1-2", "8x10 sign + 2 signs 5x7", "beat"),
    ("Editing", "Canva cover and signs", "Google Slides, free (cover, title page, signs, closing page)", "beat"),
)
register(
    "bridal-shower-games",
    ("Games", "Top bundles: 30-50 games", "60 games in 7 groups, every one in all 3 color variants", "beat"),
    ("Answer keys", "Most quizzes", "Answer keys for 13 games, plus a host guide with the rules of every game", "beat"),
    ("Signs", "2-6 signs", "12 signs, each 8 x 10 in and 5 x 7 in", "beat"),
    ("Colors", "1 design", "3 color variants (Champagne Gold, Blush Pink, Dusty Blue)", "beat"),
    ("Sizes", "US Letter, some 5x7", "US Letter + A4 full pages, 5 x 7 cards", "beat"),
    ("Bingo", "Blank bingo cards", "12 unique picture bingo cards + 10 word bingo cards, guest and gift bingo", "beat"),
    ("Editing", "Canva (needs an account)", "Google Slides decks, free (names, questions, prizes)", "beat"),
    ("Navigation", "None or a list", "Clickable contents page, every page links back", "beat"),
)

register(
    "debt-payoff-tracker",
    ("Payoff methods", "Model: snowball or avalanche; app sellers add more methods",
     "Snowball, Avalanche and Custom (your own order)", "beat"),
    ("Number of debts", "About 5-10 rows on the dashboard", "Up to 30 debts, each with its own donut chart", "beat"),
    ("Debt-free date", "Yes (month)", "Yes, plus months to go and a payoff month for every debt", "beat"),
    ("Extra payment calculator", "Extra payment table (months + interest saved)",
     "With vs without your extra: debt-free date, months saved, interest saved", "match"),
    ("Interest saved", "Yes", "Total plan interest, interest saved by the extra and vs paying minimums only", "beat"),
    ("Payment schedule", "Payoff order list", "Month-by-month schedule per debt for up to 360 months", "beat"),
    ("Payment log", "Some sellers", "400-row log that updates every balance automatically", "beat"),
    ("Dashboard charts", "Donut + balance-over-time line", "Donut per debt, overall progress bar, balance-by-month chart",
     "beat"),
    ("Currency", "One currency (US $)", "Any currency symbol, picked or typed", "beat"),
    ("Color themes", "1", "3: Glacier Blue, Butter Yellow, Soft Coral", "beat"),
    ("Instructions", "One how-to listing image or PDF", "Start Here tab: settings, 6 steps, methods, clickable tab list",
     "beat"),
    ("Printables", "None (spreadsheet sellers)", "Bonus PDF: thermometer, 50 + 100 circle trackers, monthly and "
     "yearly payment checklists, US Letter + A4", "beat"),
    ("Filled example", "Sample data in the preview only", "A full Sample file per theme (12 debts, 11 months logged)",
     "beat"),
)

register(
    "fairy-house-craft",
    ("Fairy houses", "Model: 10", "12 roll-up houses with cone roofs", "beat"),
    ("Fairies", "10", "12, each with a fold-back tent stand", "beat"),
    ("Versions", "Colored + black & white", "Colored + black & white for every piece", "match"),
    ("Garden props", "None", "12 props with fold-back stands", "beat"),
    ("Play mat", "None", "4-piece village play mat, colored + black & white", "beat"),
    ("Design your own", "None", "Blank house, roof and fairy", "beat"),
    ("Navigation + instructions", "None or basic", "Clickable contents + illustrated how-to", "beat"),
    ("Paper sizes", "1 PDF", "US Letter + A4", "beat"),
)

register(
    "wreath-craft",
    ("Wreath bases", "Model: 1 coloring wreath",
     "2 bases: classic evergreen + gingerbread cookie", "beat"),
    ("Decorations", "About 25-30 coloring pieces", "72 decorations (characters, motifs, icons, wreath extras, word tags)",
     "beat"),
    ("Versions", "Black & white to color", "Colored + black & white for every piece", "beat"),
    ("Sizes", "1 size (1 PDF)", "Big 13.5 in door wreath (4 pages per base, tape tabs A-D) + 7 in one-page wreath",
     "beat"),
    ("Bows + banner", "1 bow", "4 bows (red, gold, plaid, green) + name banners in both sizes", "beat"),
    ("Cut lines", "Cut along the outline", "Dashed cut line and white margin on every piece, round center hole",
     "beat"),
    ("Instructions + navigation", "None or basic", "Illustrated how-to + clickable contents, every page links back",
     "beat"),
    ("Paper sizes", "1 PDF", "US Letter + A4", "beat"),
)
