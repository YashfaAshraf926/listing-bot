"""Wedding Thank You Card & Menu Template Suite: words, styles and sample data.

Everything a page, a Google Slides deck, a Word file or a listing image shows comes from here, so the
three formats and the images always say the same thing.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    key: str
    number: int
    name: str                      # shown to buyers
    short: str                     # one line description
    bg: str                        # card background (hex, no #)
    ink: str                       # main text
    soft: str                      # secondary text
    accent: str                    # rules, ornaments
    accent2: str                   # second art color (botanical buds)
    script: str                    # font role -> font key in FONTS
    caps: str
    body: str
    display: str                   # big words ("Thank you", "Menu")


# Fonts: free Google Fonts only (built into Google Slides and Google Docs). key -> (family, files for print)
FONTS = {
    "pinyon": ("Pinyon Script", {"normal": "PinyonScript-Regular.ttf"}),
    "jost": ("Jost", {"normal": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf"}),
    "cormorant": ("Cormorant Garamond", {"normal": "CormorantGaramond-Medium.ttf",
                                         "italic": "CormorantGaramond-MediumItalic.ttf",
                                         "medium": "CormorantGaramond-SemiBold.ttf"}),
    "playfair": ("Playfair Display", {"normal": "ListingSerif-Regular.ttf", "italic": "ListingSerif-Italic.ttf",
                                      "medium": "ListingSerif-SemiBold.ttf"}),
}

STYLES = (
    Style("minimal", 1, "Modern Minimalist", "Clean caps, a calligraphy script, black on white",
          bg="FFFFFF", ink="222222", soft="5E5E5E", accent="222222", accent2="222222",
          script="pinyon", caps="jost", body="jost", display="pinyon"),
    Style("oldmoney", 2, "Old Money Elegance", "Ivory, navy and gold, a double frame and a monogram",
          bg="FBF8F1", ink="1E2A44", soft="4A5470", accent="A88B5A", accent2="1E2A44",
          script="cormorant", caps="cormorant", body="cormorant", display="cormorant"),
    Style("botanical", 3, "Soft Botanical", "Sage and blush line botanicals, a graceful serif",
          bg="FFFDF9", ink="38433A", soft="5B675D", accent="7E9A80", accent2="D59F92",
          script="playfair", caps="playfair", body="playfair", display="playfair"),
)
STYLE_BY_KEY = {s.key: s for s in STYLES}


@dataclass(frozen=True)
class Item:
    key: str
    name: str                      # buyer-facing name
    size: str                      # e.g. "4 x 9 in"
    face_w: float                  # one printed face (in)
    face_h: float
    note: str                      # what it is


ITEMS = (
    Item("menu", "Dinner Menu + Thank You Back", "4 x 9 in", 4, 9, "Double-sided: the menu on the front, "
         "a thank-you message on the back"),
    Item("card57", "Thank You Card", "5 x 7 in", 5, 7, "Flat card, portrait"),
    Item("note46", "Flat Thank You Note", "4 x 6 in", 6, 4, "Flat note, landscape"),
    Item("a2", "Folded Thank You Card", "A2, 5.5 x 4.25 in folded", 5.5, 4.25, "Top-fold card, folds from "
         "5.5 x 8.5 in; message inside"),
    Item("place", "Place Card", "3.5 x 2 in folded", 3.5, 2, "Tent card, folds from 3.5 x 4 in"),
    Item("sign", "Thank You Table Sign", "8 x 10 in", 8, 10, "For the welcome or gift table, fits an 8x10 frame"),
)
ITEM_BY_KEY = {i.key: i for i in ITEMS}
TEMPLATE_COUNT = len(STYLES) * len(ITEMS)          # 18


# --- Words on the cards ------------------------------------------------------------------------------
# "sample": the filled example (Google Slides, Word, listing images): a fictional couple.
# "blank": the ready-to-print PDFs: no names; lines where a pen is better (signatures, guest names) and
#          short guidance where the buyer must add their own words (menu dishes).

@dataclass(frozen=True)
class Words:
    names: str
    initials: tuple[str, str]
    date: str
    date_long: str
    venue: str
    sign_off: str
    menu_title: str
    courses: tuple[tuple[str, str, str], ...]       # (course, dish, description)
    back_message: tuple[str, ...]                    # 4x9 back: lines
    card_message: tuple[str, ...]                    # 5x7
    note_message: tuple[str, ...]                    # 4x6
    a2_message: tuple[str, ...]                      # A2 inside
    sign_message: tuple[str, ...]                    # 8x10
    guests: tuple[tuple[str, str], ...]              # place cards: (guest, table)
    write_in: bool                                   # signature and guest lines instead of names


SAMPLE = Words(
    names="Olivia & James",
    initials=("O", "J"),
    date="09.18.2027",
    date_long="September 18, 2027",
    venue="Rosewood Manor",
    sign_off="With love,",
    menu_title="Dinner",
    courses=(
        ("Starter", "Roasted Beet & Goat Cheese", "candied pecans, citrus vinaigrette"),
        ("Main", "Braised Short Rib", "creamy polenta, red wine jus"),
        ("Or", "Wild Mushroom Risotto", "parmesan, fresh thyme"),
        ("Dessert", "Lemon Olive Oil Cake", "whipped mascarpone, berries"),
    ),
    back_message=("Your love and support made our", "day more beautiful than we", "ever imagined. Thank you for",
                  "celebrating with us."),
    card_message=("Thank you so much for celebrating", "our wedding day with us and for", "your generous gift.",
                  "Having you there meant the world", "to us, and we will treasure the", "memories for years to come."),
    note_message=("Thank you for sharing our wedding day", "with us and for your thoughtful gift.",
                  "We are so grateful to have you in our lives."),
    a2_message=("Thank you for celebrating", "with us and for your", "beautiful gift. We are so",
                "lucky to have you in our", "lives, and we can't wait", "to see you again soon."),
    sign_message=("Thank you for being here", "to celebrate the beginning", "of our forever."),
    guests=(("Margaret Ellis", "Table Four"), ("Daniel Brooks", "Table Two"), ("Claire Bennett", "Table Four"),
            ("Henry Walsh", "Table One")),
    write_in=False,
)

BLANK = Words(
    names="",
    initials=("", ""),
    date="",
    date_long="",
    venue="",
    sign_off="With love,",
    menu_title="Dinner",
    courses=(
        ("First Course", "Your first course", "a few words about the dish"),
        ("Main Course", "Your main course", "sides, sauce or garnish"),
        ("Or", "A second main course", "a vegetarian option"),
        ("Dessert", "Your dessert", "a sweet note to finish"),
    ),
    back_message=SAMPLE.back_message,
    card_message=SAMPLE.card_message[:2] + ("your kindness. Having you there", "meant the world to us, and we",
                                             "will treasure the memories", "for years to come."),
    note_message=("Thank you for sharing our wedding day", "with us and for your kindness.",
                  "We are so grateful to have you in our lives."),
    a2_message=("Thank you for celebrating", "with us and for your", "kindness. We are so",
                "lucky to have you in our", "lives, and we can't wait", "to see you again soon."),
    sign_message=SAMPLE.sign_message,
    guests=(("", ""),) * 4,
    write_in=True,
)
VERSION_WORDS = {"sample": SAMPLE, "blank": BLANK}


# --- 30 thank-you wordings (Wording and Guide PDF) ---------------------------------------------------

WORDINGS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("For a wedding gift", "Name the gift and say how you will use it.", (
        "Thank you so much for the beautiful dinnerware. We have already used it for our first dinner party "
        "as newlyweds, and every plate reminds us of you.",
        "We love the cozy throw you gave us! It has found its place on our couch, and we think of you every "
        "movie night. Thank you for celebrating with us.",
        "Thank you for the lovely picture frame. It now holds our favorite photo from the wedding, and it "
        "sits right by our front door.",
        "The kitchen mixer was at the top of our wish list. Thank you for your generosity; the first batch "
        "of cookies is coming your way.",
        "Thank you for the thoughtful gift and for making the trip to be with us. Your kindness made our "
        "day even more special.",
    )),
    ("For a money gift", "Say what it is going toward, never the amount.", (
        "Thank you for your generous gift. It is going straight into our house fund, and we can't wait to "
        "have you over once we move in.",
        "Your generous gift is helping us plan our honeymoon in Italy. We will raise a glass to you in "
        "Rome. Thank you for celebrating with us!",
        "Thank you so much for your kind gift. We are using it to furnish our first home together, and we "
        "will think of you every time we sit down to dinner.",
        "We are so grateful for your generosity. Your gift is giving us a wonderful start to our married "
        "life together.",
        "Thank you for your thoughtful gift and your warm wishes. Having you at our wedding meant more to "
        "us than words can say.",
    )),
    ("For attending", "Thank them for being there and share a memory.", (
        "Thank you for traveling so far to be with us. Seeing your face in the crowd made our day complete.",
        "We are so glad you could celebrate with us. Your dance moves will be the talk of the family for "
        "years to come!",
        "Thank you for sharing our wedding day with us. Your presence was the greatest gift we could ask "
        "for.",
        "It meant the world to have you there as we said our vows. Thank you for your love and support, "
        "today and always.",
        "Thank you for celebrating with us. We loved catching up with you during the reception, and we "
        "hope to see you again very soon.",
    )),
    ("For helping out", "Name exactly what they did.", (
        "Thank you for spending the whole morning setting up the reception. The tables looked beautiful "
        "because of you.",
        "We could not have pulled off the flowers without you. Thank you for your time, your talent and "
        "your patience.",
        "Thank you for hosting our out-of-town guests. Your hospitality made everyone feel at home.",
        "Your toast had the whole room laughing and crying at once. Thank you for your beautiful words.",
        "Thank you for keeping everything running on schedule. You made our day stress-free, and we are "
        "so grateful.",
    )),
    ("For the bridal party", "Thank them for the whole journey, not just the day.", (
        "Thank you for standing beside me, from the dress shopping to the last dance. I could not have "
        "done it without you.",
        "You have been there for every big moment of my life, and our wedding day was no exception. Thank "
        "you for everything.",
        "Thank you for the unforgettable bachelorette weekend and for keeping me calm on the big day. You "
        "are the best.",
        "Thank you for being our ring bearer. You did a wonderful job, and you looked so handsome in your "
        "little suit!",
        "We are so lucky to have friends like you. Thank you for your love, your laughter and your "
        "endless support.",
    )),
    ("For vendors", "Be specific, and mention a review if you left one.", (
        "Thank you for capturing our day so beautifully. We have looked through our photos a hundred times "
        "already, and we love every one.",
        "The flowers were more beautiful than we ever imagined. Thank you for bringing our vision to life.",
        "Thank you for the delicious dinner. Our guests are still talking about the short rib!",
        "Thank you for keeping the dance floor full all night long. You made our reception a celebration "
        "to remember.",
        "Thank you for your planning and your calm. Every detail was perfect, and we have left you a "
        "five-star review.",
    )),
)
WORDING_COUNT = sum(len(w[2]) for w in WORDINGS)                    # 30

# --- Guide text ---------------------------------------------------------------------------------------

PAPER_TIPS = (
    ("Paper", "Matte or linen cardstock, 80-110 lb cover (216-300 gsm). Do a test print on plain paper first."),
    ("Printer settings", "Print at Actual size or 100% scale, never Fit to page. Choose the best quality."),
    ("Double-sided", "Menu front + back and the folded card: print the first sheet, put it back in the tray, "
                     "then print the next sheet. Check the direction with a plain-paper test."),
    ("Cutting", "Cut along the crop marks with a paper trimmer. Small marks outside the cards show every cut."),
    ("Folding", "Score the fold line first (a ruler and a dull knife), then fold with a bone folder or spoon."),
    ("Print shop", "Upload the PDF you downloaded from Google Slides and ask for cardstock at 100% scale."),
)

ENVELOPES = (
    ("Thank You Card 5 x 7 in", "A7 envelope (5.25 x 7.25 in)"),
    ("Flat Note 4 x 6 in", "A6 envelope (4.75 x 6.5 in)"),
    ("Folded Card 5.5 x 4.25 in", "A2 envelope (5.75 x 4.375 in)"),
    ("Menu 4 x 9 in", "Place on the plate (or a #10 envelope to mail)"),
    ("Table Sign 8 x 10 in", "An 8 x 10 in frame or easel"),
)

ETIQUETTE = (
    ("Shower and engagement gifts", "Within 2-3 weeks of the party"),
    ("Gifts received before the wedding", "Within 2 weeks of receiving them"),
    ("Gifts given at the wedding", "Within 3 months of the wedding"),
    ("Help from friends and family", "Within 2 weeks of the wedding"),
    ("Vendors", "Within a month, with a review if you can"),
)
ETIQUETTE_TIPS = (
    "Address the note by name and mention the gift or help.",
    "Add one personal line: a memory, or how you will use the gift.",
    "Sign with both names; whoever writes the note signs for both.",
    "Money gifts: say what it is going toward, never the amount.",
)

SLIDES_STEPS = (
    ("Open your link", "Open Thank-You-For-Purchase.pdf and click the link for your paper size."),
    ("Make a copy", "Sign in to your free Google account and click Make a copy. The copy is yours."),
    ("Edit", "Click any text to change it: names, date, menu, message. Fonts are built in."),
    ("Download", "File > Download > PDF Document. Each slide becomes one print-ready sheet."),
    ("Print", "Print at Actual size (100%) and cut along the crop marks."),
)
WORD_STEPS = (
    ("Unzip", "Unzip Thank-You-Suite-Word.zip: one Word file per card size, all three styles inside."),
    ("Fonts", "The script and most fonts are built into the Word files. For Style 3, install the free Playfair Display font first (link below). Google Docs has every font built in."),
    ("Edit and print", "Each page is the card's exact size. Change the text, save as PDF and print at Actual size "
                       "(the card prints in the middle of the sheet), or send the PDF to a print shop."),
)

GUIDE_PRINT_SHEETS = "Thank-You-Suite-Print-US-Letter.pdf and -A4.pdf"
