"""Baby Shower Games Printable Bundle: every game, sign, answer key and theme (one source of truth).

60 distinct printable baby shower games + 12 signs (8 x 10 and 5 x 7 in), answer keys and a host guide, in
3 color themes (Sage Botanical, Blush Bow, Dusty Blue Clouds) and 2 paper sizes (US Letter, A4), plus an
editable Google Slides deck per theme and size. Gender neutral, US English, generic game names only (Rule 11).

The printables, the Slides decks, the listing images and the tests read these constants, so every count in the
images is the count in the files.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

PRODUCT_NAME = "Baby Shower Games Bundle"
STEM = "Baby-Shower-Games"
ART_FOLDER = "baby-shower-games"

# --- design system (Rule 4: the product's own look) ---------------------------------------------------------
# Airy nursery stationery: white paper, a painted spray across the top of every page, one soft pastel per game
# group inside each theme, Playwrite US Trad (a clean, readable hand) for titles + Jost for text.
INK = "3A3633"
MUTED = "7C7570"
FONTS = {"script": "PlaywriteUSTrad-Regular.ttf", "hand": "PlaywriteUSTrad-ExtraLight.ttf",
         "sans": {"regular": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf", "semibold": "Jost-SemiBold.ttf"}}
SLIDES_FONTS = ("Playwrite US Trad", "Jost")


@dataclass(frozen=True)
class Theme:
    key: str
    label: str
    accent: str             # titles, rules, numbers
    deep: str               # small caps labels
    line: str               # answer lines
    tints: tuple[str, ...]  # one soft pastel per game group (Rule 7: colorful pages)
    motifs: tuple[str, ...]  # the motif sheet, in reading order
    bg: str = "FFFEFC"      # cut-out cards and sheets of signs: the theme's page color (never white)
    wash: str = "FFFEFC"    # the center wash of the owner's frame (<theme>-frame): the content panel's color

    @property
    def wash_rgb(self) -> str:
        return ", ".join(str(int(self.wash[i:i + 2], 16)) for i in (0, 2, 4))


THEMES = (
    Theme("sage", "Sage Botanical", "5E7A55", "4A6242", "C9D3C0",
          ("E4ECDD", "F3EDDF", "E9EEE2", "F5E9E1", "E3EAE6", "EEF0E2", "F1ECE4"),
          ("eucalyptus", "babys_breath", "olive", "fern", "bow", "booties", "rattle", "blanket", "balloon", "moon",
           "onesie", "bonnet"), bg="D6E4CA", wash="DFE5D6"),
    Theme("blush", "Blush Bow", "B0646E", "8E4E58", "E6CBCB",
          ("F8E4E4", "FBEDE6", "F6E8EC", "FAF0E4", "F3E3E8", "FBEAE2", "F7EEEA"),
          ("bow", "peony", "ribbon", "shoes", "bonnet", "pacifier", "onesie", "swan", "heart", "tulip", "macarons",
           "gift"), bg="F5D9D8", wash="F8E8E8"),
    Theme("blue", "Dusty Blue Clouds", "5B7290", "475C77", "C8D2DE",
          ("E2E9F1", "EEF1F5", "E6ECEE", "F1EFEA", "E4E8F2", "EAF0F0", "EFF1F4"),
          ("cloud", "stars", "moon", "balloon", "paper_boat", "sailboat", "bow", "booties", "hat", "mobile", "onesie",
           "blanket"), bg="CFDCEC", wash="DEE9F2"),
)
BY_THEME = {t.key: t for t in THEMES}

# baby-icons-1 + baby-icons-2 (12 each, reading order) with their names (picture bingo call sheet, quizzes)
ICONS = (("bottle", "Bottle"), ("pacifier", "Pacifier"), ("rattle", "Rattle"), ("bib", "Bib"), ("onesie", "Onesie"),
         ("booties", "Booties"), ("crib", "Crib"), ("stroller", "Stroller"), ("duck", "Rubber Duck"),
         ("bathtub", "Baby Bath"), ("diaper", "Diaper"), ("hat", "Knit Hat"),
         ("rings", "Stacking Rings"), ("blocks", "Toy Blocks"), ("teether", "Teether"), ("sneakers", "Baby Shoes"),
         ("carseat", "Car Seat"), ("mobile", "Crib Mobile"), ("lotion", "Baby Lotion"), ("diaperbag", "Diaper Bag"),
         ("swaddle", "Swaddle"), ("monitor", "Baby Monitor"), ("spoon", "Baby Spoon"), ("nightlight", "Night Light"))
ICON_NAMES = dict(ICONS)


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float


LETTER = Paper("letter", "US Letter", 8.5, 11)
A4 = Paper("a4", "A4", 8.27, 11.69)
PAPERS = (LETTER, A4)
CARD_W, CARD_H = 7.0, 5.0            # 5 x 7 in cards, landscape, 2 per sheet
SIGN_W, SIGN_H = 8.0, 10.0           # 8 x 10 in signs


@dataclass(frozen=True)
class Group:
    key: str
    title: str
    note: str


GROUPS = (
    Group("bingo", "Bingo", "Picture, word, guest and gift bingo"),
    Group("quiz", "Quizzes and Puzzles", "Trivia, word games and picture puzzles"),
    Group("parents", "All About the Parents", "How well do your guests know the parents-to-be?"),
    Group("party", "Party Games", "Passing games, purse games and table games"),
    Group("keepsake", "Keepsakes", "Advice, wishes and predictions to keep"),
    Group("table", "Activity Stations", "Tasting, raffle and icebreakers"),
    Group("more", "More Games", "Photos, phrases and a seek and find"),
)
GROUP_TINT = {g.key: i for i, g in enumerate(GROUPS)}
BY_GROUP = {g.key: g for g in GROUPS}


@dataclass(frozen=True)
class Game:
    key: str
    title: str
    group: str
    kind: str                    # layout in the template (see games.html)
    intro: str                   # one line under the title
    host: str                    # how to play (host guide)
    items: tuple = ()            # rows / prompts; shape depends on kind
    answers: tuple = ()          # answer key (same order as items); () = no key
    options: tuple = ()          # shared choices (choice kind) or extra data
    motif: int = 0               # theme motif shown by the title
    sample: tuple = ()           # handwritten example answers (sample file, listing images)


def _sc(word: str, seed: int) -> str:
    """A word scrambled (never equal to the word)."""
    rng = random.Random(seed)
    letters = list(word.upper())
    for _ in range(50):
        rng.shuffle(letters)
        if "".join(letters) != word.upper():
            break
    return "".join(letters)


SCRAMBLE_WORDS = ("diaper", "bottle", "rattle", "cradle", "stroller", "blanket", "pacifier", "nursery", "lullaby",
                  "onesie", "bassinet", "teething", "newborn", "booties", "swaddle")
NAME_WORDS = ("Olivia", "Liam", "Emma", "Noah", "Amelia", "Oliver", "Sophia", "Elijah", "Mia", "James", "Ava",
              "Lucas")

WORDSEARCH_EASY = ("BABY", "BOTTLE", "CRIB", "DIAPER", "RATTLE", "BIB", "BOOTIES", "STROLLER", "BLANKET", "LULLABY")
WORDSEARCH_HARD = ("PACIFIER", "BASSINET", "NURSERY", "SWADDLE", "ONESIE", "TEETHING", "NEWBORN", "CRADLE",
                   "MOBILE", "BURPCLOTH", "PLAYMAT", "HIGHCHAIR", "BABYMONITOR", "CARSEAT", "MITTENS", "BEDTIME")

BINGO_WORDS = ("Bottle", "Bib", "Rattle", "Crib", "Diaper", "Wipes", "Onesie", "Booties", "Blanket", "Pacifier",
               "Stroller", "Car Seat", "Bath", "Lotion", "Teether", "Mobile", "Swaddle", "Burp Cloth", "Socks",
               "Hat", "Books", "Toys", "Bouncer", "Monitor", "Night Light", "Bath Towel", "Mittens", "Sleep Sack",
               "Play Mat", "High Chair", "Spoon", "Diaper Bag", "Bassinet", "Rocker", "Lullaby", "Nursery",
               "Teddy", "Bubbles", "Washcloth", "Hamper")
PICTURE_BINGO_CARDS = 32          # unique cards per theme (4 per page)
WORD_BINGO_CARDS = 10             # unique cards per theme (1 per page)

PASS_BOTTLE = (
    "We gathered today for a baby so sweet, so pass the bottle {R} to the friend on your seat.",
    "The nursery is ready, the crib is made, so pass it along {L} before the cake is laid.",
    "The diapers are stacked from the floor to the shelf, pass the bottle {R} and keep none for yourself.",
    "Booties and blankets, so tiny and new, pass it {L} to a guest wearing blue.",
    "Late-night feedings will come with the moon, pass the bottle {R}, the baby comes soon!",
    "Lullabies hummed in a rocking chair, pass it {L} to the guest with the longest hair.",
    "Strollers and car seats and rattles that shake, pass the bottle {R} for goodness' sake!",
    "A first little smile, a first little laugh, pass it {L} to the one who took the last photograph.",
    "If you brought a gift wrapped up with a bow, pass the bottle {R}, then {L}, nice and slow.",
    "Whoever is holding the bottle right now: it's yours to keep! Please stand up and take a bow.",
)
PASS_GIFT = (
    "Once upon a time, a little baby was on the way, and friends came from {L} and {R} to celebrate the day.",
    "The parents-to-be packed the diaper bag {R}, then unpacked it {L} to check it twice.",
    "Grandma knitted booties {L}, Grandpa built a crib {R}, and the dog waited {L} by the door.",
    "Friends brought blankets {R}, rattles {L} and enough wipes {R} to last until kindergarten.",
    "The nursery was painted {L}, then painted again {R}, because the first color was not quite right.",
    "The bags were packed {R}, the car seat clicked {L} into place and the stroller rolled {R} down the hall.",
    "Everyone waited {L}, and waited {R}, and waited a little more {L}.",
    "At last the baby arrived and was passed {R} to Grandma, {L} to the parents, and {R} into everyone's hearts.",
    "Whoever holds the gift now gets to keep it. Congratulations!",
)
STORY_PROMPTS = ("Adjective", "Baby item", "Noun", "Verb ending in -ing", "Number", "Food", "Animal", "Adjective",
                 "Place", "Silly word", "Body part", "Plural noun")
STORY = ("The parents-to-be were feeling very (1) as the big day came closer. They bought a brand new (2) and a "
         "giant (3), and every night they practiced (4) the baby to sleep. Friends said the baby would need about "
         "(5) diapers a day and would only eat (6). Grandpa insisted the baby would be as strong as a (7) and as (8) "
         "as a summer morning. On the first trip to (9), the baby said its very first word: “(10)!” "
         "Everyone agreed the baby had its mother's (11) and its father's love of (12). It was the best day ever.")

PURSE = (("Lipstick or lip balm", 5), ("Hand sanitizer", 5), ("A receipt", 5), ("Gum or mints", 5),
         ("A safety pin", 10), ("A coupon", 10), ("A photo of a baby", 15), ("A bandage", 10), ("Hair tie", 5),
         ("Pacifier", 25), ("Tissues", 5), ("A pen", 5), ("Nail file", 10), ("Phone charger", 10),
         ("A snack", 10), ("Sunglasses", 5), ("Lotion", 10), ("A key with a keychain", 5), ("A coin", 5),
         ("Something blue", 15))
PHONE = (("A photo of the mom-to-be", 15), ("A baby photo of yourself", 20), ("Over 1,000 photos", 10),
         ("A selfie from this week", 5), ("A calendar alert today", 10), ("A pet photo", 5),
         ("A grocery list", 10), ("A podcast app", 5), ("A sleep or calm app", 10),
         ("A photo of a sunset", 5), ("A recipe screenshot", 10), ("A notes app", 5),
         ("A video of a baby laughing", 15), ("A banking app", 5), ("Flashlight on right now", 25),
         ("A cracked screen", 15), ("An unheard voicemail", 10), ("Battery under 20%", 10),
         ("Over 5,000 steps today", 10), ("A photo of a baby item", 15))


GAMES: tuple[Game, ...] = (
    # ---------------------------------------------------------------- bingo
    Game("picture-bingo", "Picture Bingo", "bingo", "bingo_picture",
         "Mark each picture as it is opened or called. Five in a row wins!",
         "Give each guest a card. As gifts are opened (or as you call pictures from the call sheet), guests mark "
         "the matching picture. The first full row, column or diagonal wins.",
         motif=3),
    Game("word-bingo", "Baby Word Bingo", "bingo", "bingo_words",
         "Mark each word as it is called. Five in a row wins!",
         "Give each guest a card. Cut out the words on the call sheet, draw them from a bowl and read them aloud. "
         "The first full row, column or diagonal wins.",
         motif=6),
    Game("guest-bingo", "Find the Guest Bingo", "bingo", "bingo_guest",
         "Find a guest who matches each square and have them sign it.",
         "Guests mingle and ask each other questions. A guest who fits a square signs it (one square per person). "
         "The first full row wins.",
         items=("Has a baby under 1", "Was born in the same month as the mom", "Has twins in the family",
                "Changed a diaper this week", "Knows a lullaby by heart", "Has 3 or more kids",
                "Is an only child", "Met the mom at work", "Brought a handmade gift", "Drove over an hour",
                "Can whistle a lullaby", "Has a pet cat", "Speaks two languages", "Has been a babysitter",
                "Is wearing pink or blue", "Has the same initial as the mom", "Has never changed a diaper",
                "Is a grandparent", "Has visited the nursery", "Has a dog", "Plays an instrument",
                "Is wearing sneakers", "Was born in another state", "Has the same birthday month as you"),
         motif=8),
    Game("gift-bingo", "Gift Bingo", "bingo", "bingo_gift",
         "Write a gift you think the parents will get in each square.",
         "Before the gifts are opened, guests fill every square with a gift they expect. Mark each gift as it is "
         "opened. The first full row wins.",
         motif=11),
    # ---------------------------------------------------------------- quizzes and puzzles
    Game("baby-trivia", "Baby Trivia", "quiz", "lines", "How much do you know about newborns?",
         "Guests answer on their own. Read the answers from the key; the most correct answers wins.",
         items=("About how many bones is a baby born with?", "A newborn's stomach on day one is about the size of a...",
                "What is a baby kangaroo called?", "What is the soft spot on a baby's head called?",
                "What reflex makes a newborn grip your finger?", "What is a newborn's first stool called?",
                "About how many weeks is a full-term pregnancy?", "What is the fine hair on some newborns called?",
                "What score is given to a baby right after birth?", "Newborns see best at about how many inches?",
                "What is the waxy coating on a newborn called?", "What reflex makes a startled baby fling its arms?"),
         answers=("About 300", "A cherry", "A joey", "The fontanelle", "The grasp reflex", "Meconium", "40 weeks",
                  "Lanugo", "The Apgar score", "8 to 12 inches", "Vernix", "The Moro (startle) reflex"),
         motif=2),
    Game("true-false", "Baby True or False", "quiz", "choice", "Circle true or false.",
         "Guests circle an answer for each fact. Read the answers from the key; the most correct wins.",
         items=("Babies are born with kneecaps made of cartilage.", "Newborns cry tears from the very first day.",
                "A baby's heart beats faster than an adult's.", "Most babies arrive on their exact due date.",
                "Newborns sleep about 14 to 17 hours a day.", "First teeth usually appear around 6 months.",
                "Babies are born knowing how to swim.", "A newborn can recognize its mother's voice.",
                "A baby's eye color is final at birth.", "Newborns can taste sweet flavors.",
                "Babies grow fastest during their first year.", "Babies have more bones than adults."),
         answers=("True", "False", "True", "False", "True", "True", "False", "True", "False", "True", "True", "True"),
         options=("True", "False"), motif=9),
    Game("nursery-rhymes", "Nursery Rhyme Quiz", "quiz", "lines", "Fill in the missing word.",
         "Guests fill in the missing word of each nursery rhyme. The most correct answers wins.",
         items=("Twinkle, twinkle, little ...", "Humpty Dumpty sat on a ...", "Hey diddle diddle, the cat and the ...",
                "Jack and Jill went up the ...", "Mary had a little ...", "Little Bo-Peep has lost her ...",
                "Baa, baa, black sheep, have you any ...?", "Hickory dickory dock, the mouse ran up the ...",
                "Little Miss Muffet sat on a ...", "Old Mother Hubbard went to the ...", "Hot cross ...",
                "Rub-a-dub-dub, three men in a ..."),
         answers=("star", "wall", "fiddle", "hill", "lamb", "sheep", "wool", "clock", "tuffet", "cupboard", "buns",
                  "tub"),
         motif=9),
    Game("lullaby-quiz", "Lullaby Quiz", "quiz", "lines", "Finish the title of each classic lullaby.",
         "Guests finish each traditional lullaby or nursery song title. The most correct answers wins.",
         items=("Rock-a-bye ...", "Hush, Little ...", "All the Pretty Little ...", "Golden ...", "Sleep, Baby, ...",
                "Are You Sleeping, Brother ...?", "Lavender's ...", "Bye, Baby ...", "Rain, Rain, Go ...",
                "Row, Row, Row Your ...", "Star Light, Star ...", "The Itsy Bitsy ..."),
         answers=("Baby", "Baby", "Horses", "Slumbers", "Sleep", "John", "Blue", "Bunting", "Away", "Boat", "Bright",
                  "Spider"),
         motif=4),
    Game("animal-pregnancy", "Animal Pregnancy Quiz", "quiz", "lines", "How long does each mama carry her baby?",
         "Guests guess how long each animal is pregnant. Closest guesses win; the key gives the usual length.",
         items=("Elephant", "Giraffe", "Horse", "Cow", "Human", "Goat", "Pig", "Dog", "Cat", "Rabbit", "Hamster",
                "Blue whale"),
         answers=("About 22 months", "About 15 months", "About 11 months", "About 9 months", "About 9 months",
                  "About 5 months", "About 4 months", "About 2 months", "About 2 months", "About 1 month",
                  "About 16 days", "About 11 months"),
         motif=10),
    Game("animal-match", "Baby Animal Match", "quiz", "match", "Match each animal to the name of its baby.",
         "Guests write the letter of each baby's name next to its parent. The most correct matches wins.",
         items=("Kangaroo", "Cow", "Horse", "Sheep", "Goat", "Deer", "Swan", "Goose", "Frog", "Owl", "Bear", "Hen"),
         answers=("Joey", "Calf", "Foal", "Lamb", "Kid", "Fawn", "Cygnet", "Gosling", "Tadpole", "Owlet", "Cub",
                  "Chick"),
         motif=1),
    Game("over-under", "Over or Under", "quiz", "choice", "Circle over or under for each baby fact.",
         "Guests circle over or under for each number. The most correct answers wins.",
         items=("A newborn's heart rate: 100 beats a minute", "An average newborn's weight: 7 pounds",
                "Hours a newborn sleeps a day: 12", "Age of the first tooth: 4 months",
                "Diapers in the first year: 2,000", "A newborn's length: 15 inches",
                "Weeks in a full-term pregnancy: 36", "Age babies usually walk: 9 months",
                "Words a 1-year-old usually says: 10", "Age of the first real smile: 3 months",
                "Bones in a newborn: 250", "Feedings a day for a newborn: 6"),
         answers=("Over", "Over", "Over", "Over", "Over", "Over", "Over", "Over", "Under", "Under", "Over", "Over"),
         options=("Over", "Under"), motif=8),
    Game("baby-riddles", "Baby Riddles", "quiz", "lines", "What am I?",
         "Guests solve each riddle. The most correct answers wins.",
         items=("I hold warm milk and I'm held by tiny hands.", "I'm changed many times a day.",
                "I sway back and forth and lull the baby to sleep.", "I have four wheels and carry precious cargo.",
                "I go in the mouth, but I'm not food.", "I shake, but I'm not a snake.",
                "I wrap you up snug as a bug.", "I have bars, but I'm not a jail.", "I float in the tub and squeak.",
                "I catch the spills under the chin.", "I spin above the crib at night.",
                "I come in pairs and keep tiny toes warm."),
         answers=("A bottle", "A diaper", "A cradle", "A stroller", "A pacifier", "A rattle", "A swaddle", "A crib",
                  "A rubber duck", "A bib", "A crib mobile", "Booties"),
         motif=5),
    Game("emoji-quiz", "Baby Emoji Quiz", "quiz", "emoji", "What baby phrase do the pictures show?",
         "Guests guess the baby word or phrase that each row of pictures shows. The most correct answers wins.",
         items=(("duck", "bathtub"), ("crib", "nightlight"), ("bottle", "spoon"), ("booties", "sneakers"),
                ("rings", "blocks"), ("carseat", "stroller"), ("diaper", "diaperbag"), ("swaddle", "crib"),
                ("lotion", "bathtub"), ("mobile", "crib"), ("onesie", "hat"), ("monitor", "nightlight")),
         answers=("Bath time", "Bedtime", "Feeding time", "First steps", "Playtime", "Coming home",
                  "Diaper change", "Sleep tight", "Bath and bedtime", "Nursery", "Baby's first outfit",
                  "Night watch"),
         motif=2),
    Game("silhouette", "Guess the Silhouette", "quiz", "silhouette", "Name each baby item from its shadow.",
         "Guests write the name of each baby item. The most correct answers wins.",
         items=("bottle", "stroller", "pacifier", "duck", "crib", "onesie", "rattle", "rings", "sneakers",
                "bib", "spoon", "mobile"),
         answers=tuple(ICON_NAMES[k] for k in ("bottle", "stroller", "pacifier", "duck", "crib", "onesie",
                                                "rattle", "rings", "sneakers", "bib", "spoon", "mobile")),
         motif=7),
    Game("word-scramble", "Baby Word Scramble", "quiz", "lines", "Unscramble each baby word.",
         "Guests unscramble the words. The first guest to finish them all correctly wins.",
         items=tuple(_sc(w, i + 11) for i, w in enumerate(SCRAMBLE_WORDS)),
         answers=tuple(w.capitalize() for w in SCRAMBLE_WORDS), motif=6),
    Game("name-scramble", "Baby Name Scramble", "quiz", "lines", "Unscramble these popular baby names.",
         "Guests unscramble the names. The first guest to finish them all correctly wins.",
         items=tuple(_sc(w, i + 41) for i, w in enumerate(NAME_WORDS)), answers=NAME_WORDS, motif=11),
    Game("wordsearch-easy", "Baby Word Search", "quiz", "wordsearch", "Find the 10 baby words.",
         "Words run across and down. The first guest to find them all wins.",
         items=WORDSEARCH_EASY, options=(12, 501, False), motif=4),
    Game("wordsearch-hard", "Expert Word Search", "quiz", "wordsearch",
         "Find 16 words: across, down, diagonal and backwards.",
         "Words run in every direction, even backwards. The first guest to find them all wins.",
         items=WORDSEARCH_HARD, options=(15, 777, True), motif=1),
    Game("hidden-words", "Hidden Words", "quiz", "write_grid",
         "How many words can you make from these letters?",
         "Set a timer for 5 minutes. Guests write every word they can make from the letters. The longest valid "
         "list wins.",
         options=("BABY SHOWER CELEBRATION", 36), motif=3),
    Game("baby-alphabet", "Baby Alphabet", "quiz", "az", "Write a baby word for every letter.",
         "Guests write a baby-related word for each letter. Set a timer for 5 minutes; the most letters wins.",
         motif=5),
    # ---------------------------------------------------------------- all about the parents
    Game("mommy-best", "Who Knows Mommy Best?", "parents", "lines", "How well do you know the mom-to-be?",
         "Before the shower, the mom-to-be fills in her own sheet. Read her answers; the most matches wins.",
         items=("Her favorite food", "Her favorite movie", "Her favorite color", "Where she was born",
                "Her dream vacation", "Her favorite dessert", "Her biggest pregnancy craving",
                "Her favorite song", "Her first job", "Her favorite season", "What she does to relax",
                "Her middle name", "Coffee or tea?", "Her favorite holiday", "Her favorite flower"),
         sample=("Tacos", "Pride and Prejudice", "Sage green", "Denver", "Italy", "Lemon cake", "Pickles",
                 "Here Comes the Sun", "Ice cream shop", "Fall", "Yoga", "Rose", "Coffee", "Thanksgiving",
                 "Peonies"),
         motif=10),
    Game("daddy-best", "Who Knows Daddy Best?", "parents", "lines", "How well do you know the dad-to-be?",
         "Before the shower, the dad-to-be fills in his own sheet. Read his answers; the most matches wins.",
         items=("His favorite food", "His favorite sports team", "His favorite movie", "Where he was born",
                "His dream car", "His favorite snack", "His first job", "His favorite band",
                "His hidden talent", "His favorite holiday", "Early bird or night owl?", "His middle name",
                "His favorite breakfast", "His biggest parenting fear", "His go-to dad joke"),
         motif=4),
    Game("mommy-or-daddy", "Mommy or Daddy?", "parents", "choice", "Who is more likely to... Circle one.",
         "Guests circle who is more likely to do each thing. The parents-to-be read their answers.",
         items=("Change the first diaper", "Get up for night feedings", "Cry on the first day of school",
                "Spoil the baby", "Sing lullabies", "Read bedtime stories", "Forget the diaper bag",
                "Take the most photos", "Be the strict parent", "Fall asleep first", "Be the baby's favorite",
                "Plan the first birthday party"),
         options=("Mommy", "Daddy"), motif=6),
    Game("would-she-rather", "Would She Rather?", "parents", "pairs", "Circle what the mom-to-be would choose.",
         "Guests circle the mom-to-be's choice. She reads her answers; the most matches wins.",
         items=(("Beach vacation", "Mountain cabin"), ("Sweet snack", "Salty snack"), ("Movie night", "Game night"),
                ("Sunrise", "Sunset"), ("Coffee", "Tea"), ("Cook dinner", "Order takeout"), ("Cats", "Dogs"),
                ("Read the book", "Watch the movie"), ("Breakfast in bed", "Dinner out"), ("Summer", "Winter"),
                ("Sneakers", "Sandals"), ("Text", "Call")),
         motif=7),
    Game("this-or-that", "This or That: Baby Edition", "parents", "pairs",
         "Circle what you think the parents-to-be will choose.",
         "Guests circle the parents' choice for each pair. The parents read their answers; the most matches wins.",
         items=(("Cloth diapers", "Disposable"), ("Crib", "Bassinet"), ("Stroller", "Baby carrier"),
                ("Nursery theme", "No theme"), ("Early bedtime", "Late bedtime"), ("Name before birth", "Name after"),
                ("Many photos", "A few photos"), ("Lullabies", "White noise"), ("Big first birthday", "Small party"),
                ("Grandma babysits", "A sitter"), ("Bath at night", "Bath in the morning"),
                ("Matching outfits", "No way")),
         motif=0),
    Game("look-alike", "Who Will Baby Look Like?", "parents", "choice", "Circle Mom or Dad for each feature.",
         "Guests predict which parent the baby will take after. Keep the sheets and compare after the birth!",
         items=("Eyes", "Nose", "Smile", "Hair color", "Ears", "Laugh", "Sense of humor", "Stubbornness",
                "Sleep habits", "Appetite", "Height", "Personality"),
         options=("Mom", "Dad"), motif=11),
    Game("baby-firsts", "Baby Firsts Quiz", "parents", "lines", "At about what age do most babies...",
         "Guests guess the age. The key gives the usual age; the closest guesses win.",
         items=("Smile at you", "Laugh out loud", "Get a first tooth", "Sit up without help", "Wave bye-bye",
                "Crawl", "Say a first word", "Take first steps", "Clap their hands", "Roll from tummy to back",
                "Sleep through the night", "Eat a first solid food"),
         answers=("About 2 months", "About 4 months", "About 6 months", "About 6 to 9 months", "About 9 months",
                  "About 9 months", "About 12 months", "About 12 months", "About 9 to 12 months",
                  "About 4 to 6 months", "About 6 months or later", "About 6 months"),
         motif=2),
    Game("baby-stats", "Guess the Baby Stats", "parents", "fields", "Make your best guess about the big day.",
         "Guests guess each detail. Keep the sheets and award a prize to the closest guess after the birth.",
         items=("Birth date", "Time of birth", "Weight", "Length", "Hair color", "Eye color", "Hours of labor",
                "Who the baby looks like", "First word", "Your name"),
         sample=("June 14", "6:20 a.m.", "7 lb 8 oz", "20 in", "Brown", "Blue", "11", "Mom", "Mama", "Aunt Rose"),
         motif=9),
    Game("milestone-predictions", "Baby Milestone Predictions", "parents", "fields",
         "Predict this baby's firsts. Keep the sheets to compare!",
         "Guests predict each milestone. Save the sheets in the baby book and compare as the baby grows.",
         items=("First smile", "First tooth", "First word", "First steps", "First trip", "First food",
                "First haircut", "Favorite toy", "Future job", "Your name"),
         motif=5),
    Game("name-race", "Baby Name Race", "parents", "az", "Write a baby name for every letter.",
         "Set a timer for 3 minutes. Guests write a baby name for each letter; the most letters wins.",
         motif=6),
    # ---------------------------------------------------------------- party games
    Game("pass-the-bottle", "Pass the Bottle", "party", "story",
         "Read the poem aloud. Pass the bottle left or right at each cue!",
         "Guests sit in a circle and pass a baby bottle (or a small gift) left or right as the host reads. "
         "Whoever holds it at the end wins it.",
         items=PASS_BOTTLE, motif=0),
    Game("pass-the-gift", "Pass the Gift Story", "party", "story",
         "Read the story aloud. Pass the gift left or right at each cue!",
         "Guests sit in a circle and pass a wrapped prize left or right as the host reads the story. Whoever "
         "holds it at the end wins it.",
         items=PASS_GIFT, motif=11),
    Game("purse", "What's in Your Purse?", "party", "points", "Score points for each item in your purse.",
         "Guests check their purse or bag and add up the points. The highest score wins.",
         items=PURSE, motif=10),
    Game("phone", "What's on Your Phone?", "party", "points", "Score points for each item on your phone.",
         "Guests check their phone and add up the points. The highest score wins.",
         items=PHONE, motif=8),
    Game("guess-the-price", "Guess the Price", "party", "price",
         "Guess the price of each baby item. Closest without going over wins!",
         "Host: write the real prices on your copy first. Guests guess each price; the closest total without "
         "going over wins.",
         items=("Pack of newborn diapers", "Box of baby wipes", "Baby bottle set", "Infant car seat",
                "Swaddle blankets (pack of 3)", "Baby bathtub", "Crib mattress", "Baby monitor", "Stroller",
                "Teething toy", "Baby lotion", "Diaper bag"),
         motif=3),
    Game("memory", "Baby Memory Game", "party", "numbered_lines",
         "Study the tray for 30 seconds, then write every item you remember.",
         "Fill a tray with about 20 baby items. Show it for 30 seconds, then cover it. The guest who remembers "
         "the most items wins.",
         options=(20,), motif=2),
    Game("charades", "Baby Charades", "party", "charades", "Cut out the cards. Act it out, no words!",
         "Split into two teams. Each player draws a card and acts it out without words. One point for each "
         "correct guess in a minute.",
         items=("Changing a diaper", "Burping a baby", "Pushing a stroller", "Rocking a crib", "Giving a bath",
                "Swaddling", "Teething", "First steps", "Baby crawling", "Night feeding", "Folding tiny clothes",
                "Packing the hospital bag", "Installing a car seat", "Singing a lullaby", "Peekaboo",
                "Building a crib", "Spit-up on your shirt", "Tummy time", "Taking a baby photo", "Sleepy parents",
                "A diaper blowout", "Assembling a high chair", "Baby's first word", "Reading a bedtime story"),
         motif=5),
    Game("selfie-hunt", "Selfie Scavenger Hunt", "party", "checklist",
         "Snap a selfie for each challenge and check it off!",
         "Guests take a selfie for each challenge during the party. The most checked boxes wins.",
         items=("With the mom-to-be", "With the cake", "With a baby item", "With someone you just met",
                "Making a baby face", "With the gift table", "With the oldest guest", "With the youngest guest",
                "Holding a bottle", "With a balloon", "In a group of 5", "With the host",
                "With something pink and something blue", "Wearing a bow", "With the decorations"),
         motif=8),
    Game("guess-how-many", "Guess How Many", "party", "slips",
         "How many are in the jar? Write your guess.",
         "Fill a jar with candies, cotton balls or tiny pacifiers. Guests write a guess on a slip; the closest "
         "guess wins the jar.",
         options=("Your guess", "Your name"), motif=6),
    Game("belly-guess", "How Big Is the Belly?", "party", "slips",
         "Guess how many inches around the mom-to-be's belly.",
         "Guests write their guess. Measure the belly with a ribbon or tape; the closest guess wins.",
         options=("Inches", "Your name"), motif=9),
    # ---------------------------------------------------------------- keepsakes
    Game("predictions-card", "Baby Predictions", "keepsake", "card_fields",
         "Fill in your predictions for the baby.",
         "Guests fill in a card. Keep the cards in the baby book.",
         items=("Birth date", "Weight", "Length", "Hair", "Eyes", "Looks like", "Personality", "Your name"),
         sample=("June 14", "7 lb 8 oz", "20 in", "Brown", "Blue", "Mom", "Sweet, silly", "Aunt Rose"),
         motif=1),
    Game("advice-card", "Advice for the Parents", "keepsake", "card_lines",
         "Share your best advice for the parents-to-be.",
         "Guests write a piece of advice on a card. Keep the cards in the baby book.",
         sample=("Sleep when the baby sleeps,", "and say yes to every homemade meal!"), motif=4),
    Game("wishes-card", "Wishes for Baby", "keepsake", "card_lines",
         "Write your wish for the little one.",
         "Guests write a wish for the baby on a card. Keep the cards in the baby book.",
         sample=("May you always know", "how loved you are."), motif=0),
    Game("letter-to-baby", "Letter to Baby", "keepsake", "letter",
         "Write a letter for the baby to open on their 18th birthday.",
         "Guests write a letter; seal them in an envelope or time capsule for the baby's 18th birthday.",
         motif=7),
    Game("bucket-list", "Baby Bucket List", "keepsake", "numbered_lines",
         "Something to do together in the baby's first year.",
         "Guests add ideas for the baby's first year. Give the finished list to the parents.",
         options=(20,), motif=3),
    Game("date-night", "Date Night Ideas", "keepsake", "card_lines",
         "A date night idea for the parents (they will need it!).",
         "Guests write a date night idea on a card. The parents draw one each month.",
         motif=9),
    Game("diaper-notes", "Late Night Diaper Notes", "keepsake", "slips",
         "Write a note to cheer up the parents at a late-night diaper change.",
         "Guests write a short note on a slip. Tape the notes to diapers for the parents to find at night.",
         options=("Your note", "From"), motif=10),
    Game("tip-jar", "Parenting Tip Jar", "keepsake", "slips", "Share your best parenting tip.",
         "Guests write a tip on a slip and drop it in a jar for the parents.",
         options=("Your tip", "From"), motif=2),
    Game("story-fill-in", "Baby Story Fill-in", "keepsake", "fillin",
         "Fill in your words first, then read the story aloud!",
         "Without showing the story, ask a guest for each word in the list. Write them in, then read the story "
         "aloud.",
         items=STORY_PROMPTS, options=(STORY,), motif=6),
    Game("draw-the-baby", "Draw the Baby", "keepsake", "draw",
         "Draw the baby with your eyes closed (or on top of your head)!",
         "Guests draw the baby with their eyes closed. The parents pick the funniest or best drawing.",
         motif=8),
    # ---------------------------------------------------------------- activity stations
    Game("baby-food", "Baby Food Taste Test", "table", "tasting",
         "Taste each jar and guess the flavor.",
         "Number 10 jars of baby food and cover the labels. Guests taste and guess; the most correct wins.",
         options=(10,), motif=5),
    Game("dont-say-baby", "Don't Say Baby", "table", "pins",
         "Say “baby” and you lose your pin!",
         "Give each guest a pin or clip. If someone hears another guest say “baby”, they take that "
         "guest's pin. The guest with the most pins at the end wins.",
         motif=0),
    Game("diaper-raffle", "Diaper Raffle", "table", "tickets",
         "Bring a pack of diapers, get a raffle ticket!",
         "Each guest who brings a pack of diapers writes their name on a ticket. Draw a winner at the end.",
         motif=11),
    Game("icebreakers", "Guest Icebreakers", "table", "question_cards", "Cut out the cards and get to know each other.",
         "Put a card at each place setting. Guests take turns answering their question.",
         items=("How do you know the parents-to-be?", "What was your favorite toy as a child?",
                "What is the best advice you ever got?", "What was your first job?",
                "What is your favorite family tradition?", "What lullaby do you remember?",
                "What is your best babysitting story?", "What was your nickname as a kid?",
                "What is your favorite childhood book?", "What does every new parent need?",
                "What is your favorite baby name?", "Your favorite memory with the mom-to-be?"),
         motif=4),
    Game("name-ideas", "Baby Name Ideas", "table", "two_columns",
         "Suggest names for the little one.",
         "Guests write their favorite names. Give the list to the parents for inspiration.",
         options=("First name ideas", "Middle name ideas", 16), motif=1),
    # ---------------------------------------------------------------- more games
    Game("finish-the-phrase", "Finish the Phrase", "more", "lines", "Finish each baby saying.",
         "Guests finish each saying. The most correct answers wins.",
         items=("It takes a ... to raise a child", "Sleep when the baby ...", "A bundle of ...", "A bun in the ...",
                "Over the ...", "Snug as a bug in a ...", "Cute as a ...", "Sweet ...",
                "The pitter-patter of little ...", "Tickled ...", "Like taking candy from a ...",
                "Ready to ..."),
         answers=("village", "sleeps", "joy", "oven", "moon", "rug", "button", "dreams", "feet", "pink", "baby",
                  "pop"),
         motif=7),
    Game("seek-and-find", "Seek and Find", "more", "seek", "Count every baby item on the page.",
         "Guests count each item and write the totals. The first guest with every total right wins.",
         items=(("bottle", 7), ("duck", 5), ("pacifier", 6), ("rattle", 4), ("booties", 8), ("blocks", 3)),
         answers=("7 bottles", "5 rubber ducks", "6 pacifiers", "4 rattles", "8 booties", "3 toy blocks"), motif=10),
    Game("how-old", "How Old Were They?", "more", "photos",
         "Guess how old the parents-to-be were in each photo.",
         "Add 6 photos of the parents at different ages (in Google Slides, or glue prints). Guests guess each age.",
         options=(6, "Age"), motif=3),
    Game("baby-photos", "Guess the Baby Photo", "more", "photos",
         "Match each baby photo to a guest.",
         "Ask guests to send a baby photo before the shower. Number the photos; guests guess who is who.",
         options=(9, "Who is it?"), motif=11),
    Game("superlatives", "Baby Shower Superlatives", "more", "vote_cards",
         "Vote for the guest most likely to...",
         "Guests vote on a card. Read the winners at the end of the party.",
         items=("Babysit first", "Teach a bad habit", "Buy the loudest toy", "Cry at the birth",
                "Plan the first party", "Be the baby's favorite", "Show up with snacks", "Take the most photos"),
         motif=7),
)
BY_KEY = {g.key: g for g in GAMES}
GAME_COUNT = len(GAMES)


@dataclass(frozen=True)
class Sign:
    key: str
    title: str
    lines: tuple[str, ...]
    motif: int = 0


SIGNS = (
    Sign("welcome", "Welcome", ("to the baby shower", "please come in and celebrate"), 4),
    Sign("lets-play", "Let's Play!", ("grab a pen and a game sheet,", "prizes for the winners"), 2),
    Sign("prizes", "Prizes", ("for our game winners",), 11),
    Sign("cards-gifts", "Cards and Gifts", ("thank you for celebrating with us",), 11),
    Sign("favors", "Favors", ("please take one,", "thank you for coming"), 0),
    Sign("advice", "Advice", ("please write your best advice", "for the parents-to-be"), 4),
    Sign("wishes", "Wishes for Baby", ("please leave a wish", "for the little one"), 0),
    Sign("dont-say-baby", "Don't Say Baby", ("take a pin and keep it,", "but say “baby” and you lose it!"), 5),
    Sign("diaper-raffle", "Diaper Raffle", ("bring a pack of diapers,", "get a ticket for the prize draw"), 11),
    Sign("guess-how-many", "Guess How Many", ("how many are in the jar?", "the closest guess wins!"), 6),
    Sign("belly", "Belly Guess", ("how big is the bump?", "the closest guess wins!"), 9),
    Sign("diaper-notes", "Late Night Diapers", ("write a note on a diaper", "for the 2 a.m. change"), 10),
)
SIGN_COUNT = len(SIGNS)

HOW_TO = (("1", "Choose your theme", "Sage Botanical, Blush Bow or Dusty Blue Clouds, each in US Letter and A4."),
          ("2", "Personalize it", "Open your Google Slides copy (link in the Thank You PDF) to add names and "
                                  "prizes or edit any question. Free, no Canva needed."),
          ("3", "Print", "Print the games you want at 100% on 24 to 32 lb paper or card stock. Trim the signs and "
                         "cards on the marks."),
          ("4", "Play", "The host guide gives the rules of every game; the answer keys make scoring easy."))


# --- generated content: word searches, bingo cards, matches, seek and find (deterministic) ------------------
DIRS_EASY = ((0, 1), (1, 0))
DIRS_HARD = ((0, 1), (1, 0), (1, 1), (-1, 1), (0, -1), (-1, 0), (1, -1), (-1, -1))
FILL = "ABCDEFGHIKLMNOPRSTUWY"


@dataclass(frozen=True)
class WordSearch:
    size: int
    grid: tuple[str, ...]
    cells: frozenset[tuple[int, int]]       # every cell used by a word (answer key)


def word_search(words: tuple[str, ...], size: int, seed: int, hard: bool) -> WordSearch:
    """Place every word, fill the rest with random letters; raises if it cannot."""
    for attempt in range(200):
        rng = random.Random(seed + attempt)
        grid = [[""] * size for _ in range(size)]
        used: set[tuple[int, int]] = set()
        ok = True
        for word in sorted(words, key=len, reverse=True):
            dirs = DIRS_HARD if hard else DIRS_EASY
            spots = [(r, c, d) for r in range(size) for c in range(size) for d in dirs]
            rng.shuffle(spots)
            for r, c, (dr, dc) in spots:
                end_r, end_c = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
                if not (0 <= end_r < size and 0 <= end_c < size):
                    continue
                cells = [(r + dr * i, c + dc * i) for i in range(len(word))]
                if all(grid[y][x] in ("", word[i]) for i, (y, x) in enumerate(cells)):
                    for i, (y, x) in enumerate(cells):
                        grid[y][x] = word[i]
                    used.update(cells)
                    break
            else:
                ok = False
                break
        if ok:
            for y in range(size):
                for x in range(size):
                    if not grid[y][x]:
                        grid[y][x] = rng.choice(FILL)
            return WordSearch(size, tuple("".join(row) for row in grid), frozenset(used))
    raise ValueError(f"Cannot place the words in a {size} x {size} grid")


def search_of(game: Game) -> WordSearch:
    size, seed, hard = game.options
    return word_search(game.items, size, seed, hard)


def picture_cards(count: int = PICTURE_BINGO_CARDS, seed: int = 2027) -> list[list[str | None]]:
    """`count` unique 5 x 5 picture cards: the 24 icons shuffled, the center is FREE (None)."""
    rng = random.Random(seed)
    keys = [k for k, _ in ICONS]
    cards, seen = [], set()
    while len(cards) < count:
        order = keys[:]
        rng.shuffle(order)
        if tuple(order) in seen:
            continue
        seen.add(tuple(order))
        cards.append(order[:12] + [None] + order[12:])
    return cards


def word_cards(count: int = WORD_BINGO_CARDS, seed: int = 61) -> list[list[str | None]]:
    """`count` unique 5 x 5 word cards: 24 of the 40 words, the center is FREE (None)."""
    rng = random.Random(seed)
    cards, seen = [], set()
    while len(cards) < count:
        pick = rng.sample(BINGO_WORDS, 24)
        if tuple(sorted(pick)) in seen:
            continue
        seen.add(tuple(sorted(pick)))
        cards.append(pick[:12] + [None] + pick[12:])
    return cards


def match_letters(game: Game) -> tuple[tuple[str, str], ...]:
    """The right column of a match game: (letter, baby name) in a fixed shuffled order."""
    order = list(game.answers)
    random.Random(17).shuffle(order)
    return tuple((chr(65 + i), name) for i, name in enumerate(order))


def match_key(game: Game) -> tuple[str, ...]:
    letters = {name: letter for letter, name in match_letters(game)}
    return tuple(f"{letters[a]} ({a})" for a in game.answers)


def key_answers(game: Game) -> tuple[str, ...]:
    """The answer key lines of a game, as printed."""
    if game.kind == "match":
        return tuple(f"{q}: {a}" for q, a in zip(game.items, match_key(game)))
    return game.answers


def seek_layout(game: Game, seed: int = 9) -> list[tuple[str, float, float, float, float]]:
    """(icon, x, y, size, rotation) for every icon of the seek and find, as fractions of the play area, one per
    cell of a 6 x 6 grid (so no two icons overlap)."""
    icons = [k for k, n in game.items for _ in range(n)]
    rng = random.Random(seed)
    rng.shuffle(icons)
    cols, rows = 6, 6
    cells = [(c, r) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    out = []
    for icon, (c, r) in zip(icons, cells):
        size = rng.uniform(0.115, 0.14)
        x = (c + 0.5) / cols + rng.uniform(-0.015, 0.015)
        y = (r + 0.5) / rows + rng.uniform(-0.015, 0.015)
        out.append((icon, x, y, size, rng.uniform(-16, 16)))
    return out


# --- pages ----------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Page:
    key: str
    kind: str                 # cover | contents | how | guide | game | callsheet | sign | sign57 | key
    title: str
    group: str = ""           # contents group
    game: str = ""            # game key
    part: int = 0             # page part (bingo cards, guide pages, sign pairs, key pages)
    tint: int = 0

    @property
    def marker(self) -> str:
        return f"ZVBS:{self.key}:"


KEYED = tuple(g for g in GAMES if g.answers)
GUIDE_PER_PAGE = 12
GUIDE_PAGES = -(-GAME_COUNT // GUIDE_PER_PAGE)
KEYS_PER_PAGE = 4
SEARCHES = tuple(g for g in GAMES if g.kind == "wordsearch")
LIST_KEYS = tuple(g for g in KEYED if g.kind != "wordsearch")
KEY_PAGES = -(-len(LIST_KEYS) // KEYS_PER_PAGE) + 1      # + 1 page with both word search keys
CARD_GAMES = frozenset({"card_fields", "card_lines", "vote_cards"})


def _game_pages(g: Game) -> list[Page]:
    tint = GROUP_TINT[g.group]
    group = GROUPS[tint].title
    if g.kind == "bingo_picture":
        return ([Page(f"{g.key}-{i + 1}", "game", g.title, group, g.key, i, tint)
                 for i in range(PICTURE_BINGO_CARDS // 4)]
                + [Page(f"{g.key}-calls", "callsheet", f"{g.title} Call Sheet", group, g.key, 0, tint)])
    if g.kind == "bingo_words":
        return ([Page(f"{g.key}-{i + 1}", "game", g.title, group, g.key, i, tint) for i in range(WORD_BINGO_CARDS)]
                + [Page(f"{g.key}-calls", "callsheet", f"{g.title} Call Sheet", group, g.key, 0, tint)])
    if g.kind == "charades":
        return [Page(f"{g.key}-{i + 1}", "game", g.title, group, g.key, i, tint) for i in range(2)]
    return [Page(g.key, "game", g.title, group, g.key, 0, tint)]


def _pages() -> tuple[Page, ...]:
    pages = [Page("cover", "cover", "Cover", "Start here"),
             Page("contents", "contents", "Contents", "Start here"),
             Page("how", "how", "How to Use", "Start here")]
    pages += [Page(f"guide-{i + 1}", "guide", "Host Guide", "Start here", part=i) for i in range(GUIDE_PAGES)]
    for g in GAMES:
        pages += _game_pages(g)
    pages += [Page(f"sign-{s.key}", "sign", s.title, "Signs", part=i, tint=i % 7) for i, s in enumerate(SIGNS)]
    pages += [Page(f"signs57-{i + 1}", "sign57", "Signs 5 x 7 in", "Signs", part=i, tint=i % 7)
              for i in range(-(-SIGN_COUNT // 2))]
    pages += [Page(f"keys-{i + 1}", "key", "Answer Keys", "Answer keys", part=i) for i in range(KEY_PAGES)]
    return tuple(pages)


PAGES = _pages()
BY_PAGE = {p.key: p for p in PAGES}
PAGE_COUNT = len(PAGES)


def page_number(key: str) -> int:
    return next(i for i, p in enumerate(PAGES, start=1) if p.key == key)


def first_page(game_key: str) -> int:
    return next(i for i, p in enumerate(PAGES, start=1) if p.game == game_key)
