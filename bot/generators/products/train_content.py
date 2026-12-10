"""Christmas Train Activity Book: every page, level and color (one source of truth).

A K-3 Christmas train adventure activity book: 48 pages in 9 sections (start, all aboard, write, words, math & logic,
read, play, color, finish), every page in full color plus an ink-saver black-and-white copy, in US Letter and A4.
Activities are marked K-1 (one star) or 2-3 (two stars). The art module, the pages and the listing images read these
constants, so every count in the images is the one in the files.

Owner's art (assets/christmas-train-book/): train-poster-1, train-poster-2 (color posters), coloring-1/2/3 (line art),
golden-ticket (blank gold ticket), train-icons (3 x 4 icons), letter-frame (train border). The conductor hat icon
carries a trademarked name on its plaque: train_art paints it blank. That name is never used anywhere (Rule 11).
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Christmas Train Activity Book"
STEM = "Christmas-Train-Activity-Book"
ART_DIR_NAME = "christmas-train-book"
KEYWORD = "christmas train activities"

# --- design system (Rule 4): Rubik titles + Figtree body; midnight navy, sleigh red, ticket gold, pine ---------------
NAVY = "1F2A4A"            # accent (listing images): midnight navy, apart from the wreath's poppy red and bingo's pine
NAVY_DEEP = "141B33"
RED = "B23A32"
GOLD = "C9A04A"
PINE = "2F5D46"
INK = "22252E"
MUTED = "626877"
CREAM = "FBF6EC"
LINE = "E4DCCB"
FONTS = {"title": "Rubik-Bold.ttf", "title_regular": "Rubik-Regular.ttf",
         "body": "Figtree-Regular.ttf", "body_bold": "Figtree-SemiBold.ttf", "body_black": "Figtree-ExtraBold.ttf",
         "hand": "PlaywriteUSTrad-Regular.ttf"}


@dataclass(frozen=True)
class Section:
    key: str
    name: str
    tint: str              # the soft pastel band of this section (color version)
    icon: str              # train-icons key for its header


SECTIONS = (
    Section("start", "Start", "E6EEF8", "engine"),
    Section("aboard", "All Aboard", "FBF0CF", "lantern"),
    Section("write", "Write", "F8E1DE", "pocket-watch"),
    Section("words", "Words", "DFF0E6", "bell"),
    Section("math", "Math & Logic", "E9E2F5", "station-clock"),
    Section("read", "Read", "FCE6D4", "cocoa"),
    Section("play", "Play", "DDEFF2", "gift"),
    Section("color", "Color", "F3E9DA", "snow-globe"),
    Section("finish", "Finish", "FBF0CF", "conductor-hat"),
)
SECTION_BY_KEY = {s.key: s for s in SECTIONS}

# The 12 icons of train-icons.jpg (3 columns x 4 rows), reading order.
ICONS = ("engine", "passenger-car", "caboose", "bell", "conductor-hat", "station-clock",
         "cocoa", "pajamas", "gift", "snow-globe", "lantern", "pocket-watch")
ICON_LABELS = {"engine": "engine", "passenger-car": "passenger car", "caboose": "caboose", "bell": "bell",
               "conductor-hat": "conductor hat", "station-clock": "clock", "cocoa": "hot cocoa", "pajamas": "pajamas",
               "gift": "gift", "snow-globe": "snow globe", "lantern": "lantern", "pocket-watch": "pocket watch"}


@dataclass(frozen=True)
class Page:
    key: str
    section: str
    title: str
    level: str = "K-3"     # "K-1", "2-3" or "K-3"


PAGES = (
    Page("cover", "start", "My Christmas Train Adventure Book"),
    Page("cover-color-me", "start", "Color Your Own Cover"),
    Page("guide", "start", "Parent & Teacher Guide"),
    Page("tickets", "aboard", "Golden Tickets"),
    Page("tickets-color-me", "aboard", "Color Your Own Tickets"),
    Page("passport", "aboard", "My Passenger Passport"),
    Page("headband", "aboard", "Conductor Headband Craft"),
    Page("gift-tags", "aboard", "Train Gift Tags"),
    Page("bookmarks", "aboard", "Train Bookmarks"),
    Page("letter-k1", "write", "Letter to Santa", "K-1"),
    Page("letter-23", "write", "Letter to Santa", "2-3"),
    Page("story-k1", "write", "My Train Adventure", "K-1"),
    Page("story-23", "write", "My Train Adventure", "2-3"),
    Page("if-i-rode", "write", "If I Rode the Christmas Train..."),
    Page("acrostic", "write", "TRAIN Acrostic Poem"),
    Page("wish-list", "write", "My Wish List Train"),
    Page("thank-you", "write", "Thank You, Conductor!"),
    Page("wordsearch-k1", "words", "Train Word Search", "K-1"),
    Page("wordsearch-23", "words", "Train Word Search", "2-3"),
    Page("crossword", "words", "Picture Crossword"),
    Page("scramble", "words", "Word Scramble", "2-3"),
    Page("abc-order", "words", "ABC Order Train", "2-3"),
    Page("trace", "words", "Trace the Words", "K-1"),
    Page("i-spy", "math", "I Spy & Count", "K-1"),
    Page("graph", "math", "Graph It!", "K-1"),
    Page("number-train", "math", "Number Train 1-20", "K-1"),
    Page("addition", "math", "Train Car Addition", "K-1"),
    Page("add-subtract", "math", "Add & Subtract", "2-3"),
    Page("clocks", "math", "What Time Does the Train Leave?", "2-3"),
    Page("patterns", "math", "Pattern Train"),
    Page("maze", "math", "Maze to the North Pole"),
    Page("reading-23", "read", "The Midnight Train", "2-3"),
    Page("read-draw", "read", "Read & Draw", "K-1"),
    Page("sequence", "read", "Story Sequencing"),
    Page("bingo-1", "play", "Train Bingo: Cards 1-2"),
    Page("bingo-2", "play", "Train Bingo: Cards 3-4 + Calling Cards"),
    Page("would-you-rather", "play", "Would You Rather?"),
    Page("roll-draw", "play", "Roll & Draw a Train"),
    Page("coloring-1", "color", "Coloring: Over the Bridge"),
    Page("coloring-2", "color", "Coloring: All Aboard"),
    Page("coloring-3", "color", "Coloring: North Pole Village"),
    Page("poster-1", "color", "Poster: The Night Train"),
    Page("poster-2", "color", "Poster: Arriving at the North Pole"),
    Page("certificate", "finish", "Certificate of Adventure"),
    Page("favorite-part", "finish", "My Favorite Part"),
    Page("answers-1", "finish", "Answer Key: Words"),
    Page("answers-2", "finish", "Answer Key: Math & Logic"),
    Page("answers-3", "finish", "Answer Key: Reading & Mazes"),
)
PAGE_BY_KEY = {p.key: p for p in PAGES}
PAGE_COUNT = len(PAGES)                    # per version (color, B&W) and per size (Letter, A4)
VERSIONS = ("color", "B&W")
SIZES = ("US Letter", "A4")


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float               # inches
    h: float
    margin: float


PAPERS = (Paper("letter", "US Letter", 8.5, 11.0, 0.5), Paper("a4", "A4", 8.27, 11.69, 0.5))

# --- word lists (original; no trademarked names) ---------------------------------------------------------------
# K-1 words each have a picture in the word bank (an icon from train-icons, the gold ticket, or a drawn star).
WORDS_K1 = (("TRAIN", "engine"), ("BELL", "bell"), ("GIFT", "gift"), ("COCOA", "cocoa"), ("HAT", "conductor-hat"),
            ("CLOCK", "station-clock"), ("TICKET", "ticket"), ("STAR", "star"))
WORDS_23 = ("ENGINE", "CABOOSE", "CONDUCTOR", "TICKET", "LANTERN", "PAJAMAS", "COCOA", "SLEIGH", "REINDEER",
            "NORTH POLE", "WHISTLE", "STATION", "SNOWFLAKE", "JOURNEY", "BELIEVE", "TRACKS")
LETTER_PROMPTS_K1 = ("Dear Santa,", "I have been good. I like to", "For Christmas I wish for", "Love,")
TICKETS_PER_PAGE = 8       # 2 x 4 gold tickets
TICKET_FIELDS = ("Passenger", "Seat")

# Listing image numbers (true, from the lists above).
COLOR_PAGES = PAGE_COUNT
BW_PAGES = PAGE_COUNT

# --- page content (original writing for this book) --------------------------------------------------------------
GUIDE_INTRO = ("Welcome aboard! One magic Christmas train ride, 48 pages of writing, word, math, reading, game and "
               "coloring fun for K-3. Print the whole book, or just the stops your child is ready for.")
GUIDE_TIPS = (("One star", "K-1 pages: picture clues, big letters, primary lines."),
              ("Two stars", "grades 2-3: longer words, reading, bigger numbers."),
              ("No star", "fun for every child, K-3."),
              ("Ink saver", "print the black and white copy of any page."),
              ("Passport", "color a station stamp after each section (page 6)."),
              ("Answers", "the answer keys are on the last 3 pages."))
SCHEDULE = (("9:00", "All aboard!", "Golden tickets, passport and conductor headband"),
            ("9:30", "Writing car", "Letter to Santa and my train adventure"),
            ("10:15", "Word car", "Word search, crossword and word scramble"),
            ("11:00", "Snack stop", "Hot cocoa and the Midnight Train story"),
            ("11:30", "Math car", "Number train, addition and clocks"),
            ("1:00", "Game car", "Train bingo and would you rather"),
            ("1:45", "Art car", "Coloring pages and roll & draw a train"),
            ("2:30", "North Pole!", "Certificate of adventure"))
STAMPS = ("Ticket Office", "Writing Car", "Word Car", "Math Car", "Story Car", "Game Car", "Art Car", "North Pole")
PASSPORT_FIELDS = ("Name", "Age", "Home station", "Favorite treat", "Seat number")
GIFT_TAG_ICONS = ("engine", "gift", "bell", "cocoa", "snow-globe", "lantern", "passenger-car", "caboose", "conductor-hat")
BOOKMARKS = (("engine", "All Aboard the Reading Train!"), ("lantern", "Next Stop: a Good Book"),
             ("cocoa", "Read, Sip & Believe"), ("caboose", "This Bookmark Rides the Train"))
STORY_K1_STARTERS = ("On the train I saw", "I liked")
STORY_23_PROMPTS = ("Beginning: How did your trip start?", "Middle: What happened on the train?",
                    "End: What happened at the North Pole?")
IF_I_RODE = ("I would bring", "I would sit next to", "Out the window I would see", "At the North Pole I would")
ACROSTIC = "TRAIN"
ACROSTIC_EXAMPLE = ("T is for tickets that shine like gold,", "R is for reindeer out in the cold.")
WISH_CARS = 4
THANK_YOU_LINES = ("Dear Conductor,", "Thank you for", "My favorite part was", "From,")
CROSSWORD = (("ENGINE", "engine"), ("BELL", "bell"), ("GIFT", "gift"), ("COCOA", "cocoa"), ("HAT", "conductor-hat"),
             ("CLOCK", "station-clock"), ("LANTERN", "lantern"), ("CABOOSE", "caboose"), ("PAJAMAS", "pajamas"))
SCRAMBLE = (("TRAIN", "engine"), ("BELL", "bell"), ("GIFT", "gift"), ("COCOA", "cocoa"), ("CLOCK", "station-clock"),
            ("LANTERN", "lantern"), ("CABOOSE", "caboose"), ("PAJAMAS", "pajamas"), ("TICKET", "ticket"),
            ("WATCH", "pocket-watch"))
ABC_WORDS = ("TRAIN", "BELL", "COCOA", "GIFT", "STAR", "HAT", "SNOW", "ELF")
TRACE = (("train", "engine"), ("bell", "bell"), ("gift", "gift"), ("hat", "conductor-hat"), ("cocoa", "cocoa"),
         ("ticket", "ticket"))
I_SPY = (("bell", 7), ("gift", 5), ("cocoa", 4), ("lantern", 6), ("snow-globe", 3), ("pocket-watch", 8))
GRAPH = (("engine", 4), ("bell", 6), ("gift", 3), ("cocoa", 5), ("lantern", 2))
GRAPH_MAX = 8
NUMBER_TRAIN = 20
NUMBER_MISSING = 9
ADDITION_COUNT, ADDITION_LIMIT = 12, 10
ADD_SUB_COUNT, ADD_SUB_LIMIT = 20, 20
CLOCKS_READ = ((7, 0), (8, 30), (9, 0), (10, 30), (11, 0), (12, 30))
CLOCKS_DRAW = ((3, 0), (4, 30))
PATTERNS = (("bell", "gift"), ("engine", "engine", "caboose"), ("cocoa", "lantern", "bell"),
            ("gift", "gift", "bell", "bell"), ("snow-globe", "pocket-watch"), ("conductor-hat", "cocoa", "cocoa"))
PATTERN_SHOWN = 6                          # pictures shown in each row before the 2 blank boxes
MAZE_ROWS, MAZE_COLS = 13, 11
READING_TITLE = "The Midnight Train"
READING = (
    "On Christmas Eve, Mia could not sleep. At midnight she heard a bell ring outside her window. A shiny red train "
    "was waiting in the snow, puffing white clouds of steam.",
    "\"All aboard!\" called the conductor. He handed Mia a golden ticket. It said NORTH POLE in bright letters.",
    "Mia found a seat by the window. A helper brought her a mug of hot cocoa with three marshmallows. Outside, "
    "snowy pine trees rushed by and the moon lit up the hills.",
    "When the train stopped, Mia saw a village of glowing houses and a giant Christmas tree. A small bell was "
    "waiting for her on the tree. She put it in her pocket and smiled all the way home.",
)
READING_QUESTIONS = (
    ("What time did Mia hear the bell?", ("at noon", "at midnight", "at breakfast"), 1),
    ("What did the conductor give Mia?", ("a golden ticket", "a red mitten", "a map"), 0),
    ("How many marshmallows were in the cocoa?", None, "three"),
    ("What did Mia find on the giant tree?", None, "a small bell"),
)
READ_DRAW = ("Draw a red train with 3 cars.", "Draw 2 gifts with bows.", "Draw a big yellow moon and 5 stars.",
             "Draw yourself in your pajamas.")
SEQUENCE = (("ticket", "Get your golden ticket."), ("engine", "Climb aboard the train."),
            ("cocoa", "Sip hot cocoa on the ride."), ("gift", "Open a gift at the North Pole."))
SEQUENCE_SHOWN = (2, 0, 3, 1)              # the order the panels are printed in (shuffled)
BINGO_PICTURES = ("engine", "passenger-car", "caboose", "bell", "conductor-hat", "station-clock", "cocoa",
                  "pajamas", "gift", "snow-globe", "lantern", "pocket-watch", "ticket")
BINGO_CARDS = 4
WOULD_YOU_RATHER = (("ride in the engine", "ride in the caboose"), ("drink hot cocoa", "eat a candy cane"),
                    ("be the conductor", "be a passenger"), ("see a reindeer", "see a snowman"),
                    ("wear pajamas all day", "wear a conductor hat all day"),
                    ("ride on a snowy night", "ride on a sunny day"), ("ring the train bell", "blow the whistle"),
                    ("visit the toy workshop", "visit the cocoa shop"))
ROLL_DRAW = (("Train color", ("red", "green", "blue", "gold", "purple", "silver")),
             ("Number of cars", ("1", "2", "3", "4", "5", "6")),
             ("Cargo", ("gifts", "teddy bears", "candy canes", "snowballs", "Christmas trees", "cocoa mugs")),
             ("Passenger", ("a reindeer", "an elf", "a snowman", "a penguin", "a polar bear", "you!")))
RATING_STARS = 5
