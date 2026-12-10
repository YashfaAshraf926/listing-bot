"""Bridal Shower Games Bundle: themes, games, signs and pages (one source of truth), on the baby shower game engine.

Design (owner, Dec 3, 2026): "Coquette Champagne Pearl Bow". A light ivory base with satin bows, cream pearls,
champagne glasses and gold accents, in 3 color variants (Champagne Gold, Blush Pink, Dusty Blue); Pinyon Script
titles + Listing Serif text (2 families). Every page sits on the owner's watercolor bow-and-pearl frame
(assets/bridal-shower-games/<theme>-frame), the cover on the owner's champagne-glass cover (<theme>-cover).

The full bundle (owner approved the Gift Box thumbnail, Dec 3): 60 games in 7 groups, 12 signs (8 x 10 and
5 x 7 in), answer keys and a host guide, in 3 color variants and 2 paper sizes. Generic game names only (Rule 11);
every answer key fact is checked. `PLANNED_GAMES` / `PLANNED_SIGNS` equal the real counts (tests).
"""
from __future__ import annotations

import random

from bot.generators.products.babyshower_content import (  # the shared game engine's data types and helpers
    A4, LETTER, PAPERS, Game, Group, Page, Sign, Theme, WordSearch, _sc, key_answers, match_key, match_letters, search_of,
    word_search)
from bot.generators.products.babyshower_content import seek_layout as _seek_layout

__all__ = ("A4", "LETTER", "PAPERS", "WordSearch", "key_answers", "match_key", "match_letters", "search_of",
           "word_search")

PRODUCT_NAME = "Bridal Shower Games Bundle"
STEM = "Bridal-Shower-Games"
ART_FOLDER = "bridal-shower-games"
DESIGN = "Coquette Champagne Pearl Bow"
PLANNED_GAMES, PLANNED_SIGNS = 60, 12        # the full bundle (plan, Dec 2); the draft holds the games below

INK = "3F3934"
MUTED = "7D736A"
FONTS = {"script": "PinyonScript-Regular.ttf", "hand": "PinyonScript-Regular.ttf",
         "sans": {"regular": "ListingSerif-Regular.ttf", "medium": "ListingSerif-Regular.ttf",
                  "semibold": "ListingSerif-SemiBold.ttf"}}
SLIDES_FONTS = ("Pinyon Script", "Playfair Display")

# coquette-motifs.png (4 x 3, reading order) and bingo-icons.png (4 x 4, reading order)
MOTIFS = ("glass", "bottle", "bow", "pearls", "ring", "rose", "earrings", "perfume", "cake", "envelope", "locket",
          "teacup")
ICONS = (("ring", "Diamond Ring"), ("bouquet", "Bouquet"), ("cake", "Wedding Cake"), ("champagne", "Champagne"),
         ("veil", "Veil"), ("heels", "Bridal Heels"), ("garter", "Garter"), ("teacup", "Teacup"),
         ("gift", "Gift Box"), ("letter", "Love Letter"), ("bell", "Wedding Bell"), ("candle", "Candle"),
         ("perfume", "Perfume"), ("necklace", "Pearl Necklace"), ("jewelry", "Jewelry Box"), ("lipstick", "Lipstick"))
# bingo-icons-2.png (a loose 3-row sheet): the 9 items not already on bingo-icons, each found by its center on the
# sheet (x, y as fractions), key and name; its repeats (a 2nd robe, tiara and bucket, a teacup, envelope and
# perfume) are not used
ICONS_2 = (((0.13, 0.23), "macarons", "Macaron Tower"), ((0.37, 0.23), "robe", "Bridal Robe"),
           ((0.73, 0.24), "petals", "Rose Petals"), ((0.37, 0.53), "tiara", "Tiara"),
           ((0.73, 0.52), "mirror", "Hand Mirror"), ((0.12, 0.82), "clutch", "Pearl Clutch"),
           ((0.37, 0.80), "cupcake", "Cupcake"), ((0.63, 0.80), "bucket", "Champagne Bucket"),
           ((0.88, 0.84), "ringdish", "Ring Dish"))
ICONS = ICONS + tuple((k, name) for _i, k, name in ICONS_2)
ICON_NAMES = dict(ICONS)
PICTURE_ICONS = tuple((k, n) for k, n in ICONS if k != "candle")    # the 24 pictures of picture bingo

THEMES = (
    Theme("champagne", "Champagne Gold", "A07C45", "765A31", "E2D4B8",
          ("F5EDDD", "F3EADA", "F6EFE2", "F2E8D6", "F5ECDB", "F4EDE1", "F2EADA"), MOTIFS, bg="F7F1E5", wash="FAFAF4"),
    Theme("blush", "Blush Pink", "B46C78", "8A4C57", "EACDD1",
          ("F8E5E7", "F9ECEA", "F6E3E8", "FAEEEB", "F4E1E5", "F9E8E7", "F7ECED"), MOTIFS, bg="F8EAEA", wash="FAF9F3"),
    Theme("blue", "Dusty Blue", "6A83A3", "4B6182", "CBD6E3",
          ("E4EBF3", "EBF0F6", "E2E9F1", "EDF1F6", "E5EBF2", "E9EEF4", "ECF0F5"), MOTIFS, bg="E9EFF6", wash="FBFAF5"),
)
BY_THEME = {t.key: t for t in THEMES}
PAPER = "FFFEFB"

CARD_W, CARD_H = 7.0, 5.0
SIGN_W, SIGN_H = 8.0, 10.0

GROUPS = (
    Group("bingo", "Bingo", "Picture, word, guest and gift bingo"),
    Group("quiz", "Quizzes and Puzzles", "Trivia, word games and picture puzzles"),
    Group("bride", "All About the Bride", "How well do your guests know the bride and groom?"),
    Group("party", "Party Games", "Passing games, purse games and charades"),
    Group("keepsake", "Keepsakes", "Advice, wishes and predictions to keep"),
    Group("table", "Activity Stations", "Tasting, raffle and icebreakers"),
    Group("more", "More Games", "Photos, phrases and more"),
)
GROUP_TINT = {g.key: i for i, g in enumerate(GROUPS)}
BY_GROUP = {g.key: g for g in GROUPS}

SCRAMBLE_WORDS = ("bouquet", "veil", "champagne", "honeymoon", "bridesmaid", "engagement", "garter", "ceremony",
                  "reception", "toast", "romance", "newlyweds", "tiara", "vows", "pearls")
WORDSEARCH_WORDS = ("BRIDE", "GROOM", "VOWS", "RINGS", "VEIL", "BOUQUET", "CAKE", "TOAST", "DANCE", "LACE",
                    "PEARLS", "KISS", "LOVE", "SATIN", "CHAMPAGNE", "HONEYMOON")
BINGO_WORDS = ("Towels", "Wine Glasses", "Candles", "Blender", "Robe", "Lingerie", "Picture Frame", "Vase",
               "Mixing Bowls", "Cookbook", "Coffee Maker", "Serving Tray", "Toaster", "Bath Set", "Gift Card",
               "Bedding", "Champagne", "Cutting Board", "Dishes", "Silverware", "Pot Set", "Throw Blanket",
               "Spa Basket", "Recipe Box", "Photo Album", "Flowers", "Jewelry", "Perfume", "Wine", "Apron",
               "Tea Set", "Pillows", "Knife Set", "Slippers", "Mugs", "Cake Stand", "Cheese Board", "Pajamas",
               "Teapot", "Candle Holder")
WORD_BINGO_CARDS = 10
PICTURE_BINGO_CARDS = 12                   # unique 5 x 5 picture cards (4 per page): the 24 pictures shuffled

PASS_PRIZE = (
    "We're here for the bride, so lovely and sweet, so pass the prize {R} to the friend in the next seat.",
    "She said yes to the ring and yes to the dress, pass it {L} to the guest who traveled the farthest, we guess.",
    "The champagne is poured and the cake is so tall, pass the prize {R} and smile at us all.",
    "If you've been to a wedding this year with a bow, pass it {L}, nice and slow.",
    "Pearls and satin and ribbons of white, pass the prize {R}, hold it tight!",
    "Something old, something new, pass it {L} if you're wearing blue.",
    "The vows are all written, the flowers are bought, pass the prize {R}, it's not to be caught!",
    "If you've ever danced till the end of the night, pass it {L}, then back to the {R}, that's right!",
    "Whoever is holding the prize right now: it's yours to keep! Please stand up and take a bow.",
)
PURSE = (("Lipstick or lip gloss", 5), ("Hand sanitizer", 5), ("A receipt", 5), ("Gum or mints", 5),
         ("A safety pin", 10), ("A hair tie", 5), ("A wedding photo", 20), ("A bandage", 10), ("Bobby pins", 10),
         ("Perfume", 15), ("Tissues", 5), ("A pen", 5), ("Nail file", 10), ("Phone charger", 10),
         ("Something blue", 15), ("A mirror", 10), ("Lotion", 10), ("A ring", 15), ("Pearls", 20),
         ("A love note", 25))

PASS_GIFT = (
    "Once upon a time, a bride said yes, and friends came from {L} and {R} to help her say yes to the dress.",
    "The maid of honor planned the shower {R}, then checked the list {L} and checked it twice.",
    "Mom ordered the flowers {L}, Dad booked the band {R}, and the dog waited {L} for a slice of cake.",
    "Friends brought candles {R}, towels {L} and enough champagne {R} to toast until midnight.",
    "The bride tried on veils {L}, then tried on more veils {R}, because the first one was not quite right.",
    "The cake was tasted {R}, the vows were written {L} and the rings were tucked safely {R} in a box.",
    "Everyone waited {L}, and waited {R}, for the big day to finally arrive {L}.",
    "At last the music played, the bride walked {R} down the aisle, smiled {L} at her groom and stole {R} every heart.",
    "Whoever holds the gift now gets to keep it. Congratulations!",
)
PHONE = (("A photo of the bride", 15), ("A wedding photo", 20), ("Over 1,000 photos", 10),
         ("A selfie from this week", 5), ("A calendar alert today", 10), ("A pet photo", 5),
         ("A playlist with a love song", 15), ("A podcast app", 5), ("A recipe screenshot", 10),
         ("A photo of a sunset", 5), ("A photo of flowers", 10), ("A notes app list", 5),
         ("A screenshot of a dress", 15), ("A banking app", 5), ("Flashlight on right now", 25),
         ("A cracked screen", 15), ("An unheard voicemail", 10), ("Battery under 20%", 10),
         ("Over 5,000 steps today", 10), ("A group chat about this shower", 20))
STORY_PROMPTS = ("Adjective", "Place", "Food", "Verb ending in -ing", "Number", "Animal", "Color", "Adjective",
                 "Silly word", "Plural noun", "Body part", "Song title")
STORY = ("The bride-to-be was feeling very (1) the day she met her future husband at the (2). He was holding a "
         "plate of (3) and was busy (4), so she said hello (5) times before he noticed her. On their first date "
         "he brought a pet (6) and a bunch of (7) roses. When he proposed, she was so (8) that all she could say "
         "was “(9)!” Now they are planning a wedding with a cake shaped like giant (10), and they promise to dance "
         "until their (11) hurt to their favorite song, “(12).” They will live happily ever after.")
WORDSEARCH_HARD = ("BRIDESMAID", "ENGAGEMENT", "RECEPTION", "CEREMONY", "TUXEDO", "GARTER", "TIARA", "CHAPEL",
                   "ALTAR", "FIANCE", "CONFETTI", "SPARKLERS", "FIRSTDANCE", "GUESTBOOK", "RSVP", "NEWLYWEDS")
HONEYMOON_WORDS = ("Paris", "Hawaii", "Bali", "Rome", "Santorini", "Maldives", "Venice", "Tahiti", "Fiji", "Cancun",
                   "Aruba", "Tuscany")
SILHOUETTES = ("ring", "bouquet", "cake", "champagne", "veil", "heels", "bell", "teacup", "perfume", "tiara", "mirror",
               "cupcake")

GAMES: tuple[Game, ...] = (
    # ---------------------------------------------------------------- bingo
    Game("picture-bingo", "Bridal Picture Bingo", "bingo", "bingo_picture",
         "Mark each picture as it is opened or called. Five in a row wins!",
         "Give each guest a card. As gifts are opened (or as you call pictures from the call sheet), guests mark "
         "the matching picture. The first full row, column or diagonal wins.",
         motif=3),
    Game("word-bingo", "Bridal Shower Bingo", "bingo", "bingo_words",
         "Mark each gift as the bride opens it. Five in a row wins!",
         "Give each guest a card. Guests mark each gift as the bride opens it (or as you call words from the call "
         "sheet). The first full row, column or diagonal wins.",
         motif=2),
    Game("guest-bingo", "Find the Guest Bingo", "bingo", "bingo_guest",
         "Find a guest who matches each square and have them sign it.",
         "Guests mingle and ask each other questions. A guest who fits a square signs it (one square per person). "
         "The first full row wins.",
         items=("Has been a bridesmaid", "Shares the bride's birth month", "Has been married 10+ years",
                "Caught a bouquet", "Knows the couple's song", "Has 3 or more siblings", "Is an only child",
                "Met the bride at work", "Brought a handmade gift", "Drove over an hour", "Knows the wedding date",
                "Has a pet cat", "Speaks two languages", "Has planned a wedding", "Is wearing something pink",
                "Has the same initial as the bride", "Eloped or wants to", "Went to 5+ weddings this year",
                "Has seen the dress", "Has a dog", "Plays an instrument", "Is wearing pearls",
                "Was born in another state", "Has the same birthday month as you"),
         motif=8),
    Game("gift-bingo", "Gift Bingo", "bingo", "bingo_gift",
         "Write a gift you think the bride will get in each square.",
         "Before the gifts are opened, guests fill every square with a gift they expect. Mark each gift as it is "
         "opened. The first full row wins.",
         motif=11),
    # ---------------------------------------------------------------- quizzes and puzzles
    Game("wedding-trivia", "Wedding Traditions Trivia", "quiz", "lines", "How much do you know about weddings?",
         "Guests answer on their own. Read the answers from the key; the most correct answers wins.",
         items=("On which finger is the wedding ring worn?", "What does the bride toss to her guests?",
                "Which anniversary is celebrated with paper?", "What is the groom's helper called?",
                "Which flower is the symbol of love?", "Something old, something new, something...",
                "What is the trip after the wedding called?", "Which anniversary is celebrated with silver?",
                "Which cake tier is saved for a year?", "What does the groom carry the bride over?",
                "Who traditionally gives the first toast?", "Which anniversary is celebrated with gold?"),
         answers=("The ring finger, left hand", "The bouquet", "The 1st", "The best man", "The red rose",
                  "Borrowed, blue", "The honeymoon", "The 25th", "The top tier", "The threshold",
                  "The best man", "The 50th"),
         motif=4),
    Game("true-false", "Wedding True or False", "quiz", "choice", "Tick true or false.",
         "Guests tick an answer for each fact. Read the answers from the key; the most correct wins.",
         items=("A royal bride made white gowns a trend in 1840.",
                "The ring goes on the left hand in every country.",
                "Bridesmaids once dressed like the bride for luck.",
                "June is the most popular month for US weddings.",
                "The bride usually stands on the groom's left.", "A diamond is the hardest natural material.",
                "Something blue stands for love and loyalty.", "Saturday is the most popular wedding day.",
                "The top cake tier is eaten on the wedding day.", "Rice was thrown as a wish for plenty.",
                "Bouquets were first carried only as decoration.", "Ancient Roman brides wore flame-colored veils."),
         answers=("True", "False", "True", "False", "True", "True", "True", "True", "False", "True", "False", "True"),
         options=("True", "False"), motif=9),
    Game("world-traditions", "Wedding Traditions Around the World", "quiz", "lines",
         "Where does each wedding tradition come from?",
         "Guests answer each question. Read the answers from the key; the most correct wins.",
         items=("Where do newlyweds saw a log in half together?", "Where do guests smash plates for good luck?",
                "What color does a bride wear in Chinese tradition?", "What is painted on the bride's hands in India?",
                "What pattern does a Scottish groom wear?", "What does the groom break at a Jewish wedding?",
                "What loop is placed around a Mexican couple?", "What does an Irish Claddagh ring show?",
                "Where do brides put coins in their shoes?", "What sweet favor do Italian guests get?",
                "How many sips of sake in a Japanese wedding?", "What carved birds are a Korean wedding gift?"),
         answers=("Germany", "Greece", "Red", "Henna (mehndi)", "Tartan (a kilt)", "A glass",
                  "El lazo (a rope or rosary)", "Hands holding a crowned heart", "Sweden", "Sugared almonds", "Nine",
                  "Wooden ducks (geese)"),
         motif=11),
    Game("anniversary-quiz", "Anniversary Gift Quiz", "quiz", "lines", "Name the traditional gift for each anniversary.",
         "Guests write the traditional (US) gift for each anniversary. The most correct answers wins.",
         items=("1st anniversary", "5th anniversary", "10th anniversary", "15th anniversary", "20th anniversary",
                "25th anniversary", "30th anniversary", "35th anniversary", "40th anniversary", "45th anniversary",
                "50th anniversary", "60th anniversary"),
         answers=("Paper", "Wood", "Tin", "Crystal", "China", "Silver", "Pearl", "Coral", "Ruby", "Sapphire", "Gold",
                  "Diamond"),
         motif=3),
    Game("flower-match", "Flower Meanings Match", "quiz", "match", "Match each flower to its traditional meaning.",
         "Guests write the letter of each meaning next to its flower. The most correct matches wins.",
         items=("Rose", "Peony", "Daisy", "Sunflower", "Lavender", "Forget-me-not", "Baby's breath", "Gardenia", "Ivy",
                "Orchid", "Lily", "Iris"),
         answers=("Love", "Happy marriage", "Innocence", "Adoration", "Devotion", "Remembrance", "Everlasting love",
                  "Secret love", "Fidelity", "Beauty", "Purity", "Faith"),
         motif=5),
    Game("over-under", "Wedding Over or Under", "quiz", "choice", "Tick over or under for each wedding number.",
         "Guests tick over or under for each number. The most correct answers wins.",
         items=("Guests at an average US wedding: 50", "Average engagement length: 6 months",
                "Average age of a first-time US bride: 25", "Tiers on a classic wedding cake: 6",
                "Bridesmaids in an average bridal party: 2", "Days in an average honeymoon: 14",
                "Minutes in a typical ceremony: 60", "Roses in a classic bridal bouquet: 3",
                "Years a golden anniversary marks: 40", "Weeks before the wedding invites go out: 2",
                "Hours a typical reception lasts: 8", "Months ahead most couples book the venue: 1"),
         answers=("Over", "Over", "Over", "Under", "Over", "Under", "Under", "Over", "Over", "Over", "Under", "Over"),
         options=("Over", "Under"), motif=8),
    Game("wedding-riddles", "Wedding Riddles", "quiz", "lines", "What am I?",
         "Guests solve each riddle. The most correct answers wins.",
         items=("I have a band, but I never play music.", "I'm cut, but never hurt; everyone gets a slice.",
                "I'm tossed over a shoulder and caught with a squeal.", "I cover the bride's face until the reveal.",
                "I'm popped with a cheer and poured in tall glasses.", "I'm two little words said at the altar.",
                "I'm the trip with no work, right after the vows.", "I'm worn on a leg and tossed to the crowd.",
                "I ring out loud when the couple is wed.", "I'm written by hand and promised forever.",
                "I tell every guest where to sit.", "The bride walks down me, but I'm not a street."),
         answers=("A ring", "The wedding cake", "The bouquet", "The veil", "Champagne", "“I do”", "The honeymoon",
                  "The garter", "Wedding bells", "The vows", "The seating chart", "The aisle"),
         motif=1),
    Game("emoji-quiz", "Wedding Emoji Quiz", "quiz", "emoji", "What wedding word do the pictures show?",
         "Guests guess the wedding word or phrase that each row of pictures shows. The most correct answers wins.",
         items=(("ring", "gift"), ("cake", "champagne"), ("veil", "bouquet"), ("bell", "ring"), ("letter", "candle"),
                ("heels", "garter"), ("necklace", "jewelry"), ("teacup", "cake"), ("perfume", "lipstick"),
                ("champagne", "bell"), ("bouquet", "gift"), ("candle", "teacup")),
         answers=("Engagement gift", "The reception", "Here comes the bride", "Wedding bells", "Love letters by "
                  "candlelight", "Something blue", "Pearls and jewels", "Bridal tea party", "Getting ready",
                  "A toast to the couple", "Thank you gift", "Candlelit tea"),
         motif=0),
    Game("silhouette", "Guess the Silhouette", "quiz", "silhouette", "Name each bridal item from its shadow.",
         "Guests write the name of each item. The most correct answers wins.",
         items=SILHOUETTES, answers=tuple(ICON_NAMES[k] for k in SILHOUETTES), motif=7),
    Game("word-scramble", "Wedding Word Scramble", "quiz", "lines", "Unscramble each wedding word.",
         "Guests unscramble the words. The first guest to finish them all correctly wins.",
         items=tuple(_sc(w, i + 7) for i, w in enumerate(SCRAMBLE_WORDS)),
         answers=tuple(w.capitalize() for w in SCRAMBLE_WORDS), motif=5),
    Game("honeymoon-scramble", "Honeymoon Scramble", "quiz", "lines", "Unscramble these dreamy honeymoon spots.",
         "Guests unscramble the places. The first guest to finish them all correctly wins.",
         items=tuple(_sc(w, i + 51) for i, w in enumerate(HONEYMOON_WORDS)), answers=HONEYMOON_WORDS, motif=9),
    Game("wordsearch", "Wedding Word Search", "quiz", "wordsearch", "Find the 16 wedding words.",
         "Words run across, down and diagonally. The first guest to find them all wins.",
         items=WORDSEARCH_WORDS, options=(15, 314, True), motif=3),
    Game("wordsearch-hard", "Expert Word Search", "quiz", "wordsearch",
         "Find 16 words: across, down, diagonal and backwards.",
         "Words run in every direction, even backwards. The first guest to find them all wins.",
         items=WORDSEARCH_HARD, options=(15, 777, True), motif=1),
    Game("hidden-words", "Hidden Words", "quiz", "write_grid", "How many words can you make from these letters?",
         "Set a timer for 5 minutes. Guests write every word they can make from the letters. The longest valid "
         "list wins.",
         options=("BRIDAL SHOWER CELEBRATION", 36), motif=6),
    Game("bridal-alphabet", "Bridal Alphabet", "quiz", "az", "Write a wedding word for every letter.",
         "Guests write a wedding word for each letter. Set a timer for 5 minutes; the most letters wins.",
         motif=2),
    Game("finish-the-phrase", "Finish the Love Phrase", "quiz", "lines", "Finish each love saying.",
         "Guests finish each saying. The most correct answers wins.",
         items=("Happily ever ...", "Tie the ...", "Head over ...", "Love at first ...", "Pop the ...",
                "A match made in ...", "Two peas in a ...", "Walk down the ...", "Get cold ...", "My better ...",
                "Something borrowed, something ...", "You may now kiss the ..."),
         answers=("after", "knot", "heels", "sight", "question", "heaven", "pod", "aisle", "feet", "half", "blue",
                  "bride"),
         motif=4),
    # ---------------------------------------------------------------- all about the bride
    Game("bride-best", "Who Knows the Bride Best?", "bride", "lines", "How well do you know the bride-to-be?",
         "Before the shower, the bride fills in her own sheet. Read her answers; the most matches wins.",
         items=("Her favorite food", "Her favorite movie", "Her favorite color", "Where she was born",
                "Her dream honeymoon", "Her favorite dessert", "Where the couple first met",
                "Her favorite flower", "Her first job", "Her favorite season", "What she does to relax",
                "Her middle name", "Coffee or tea?", "Her favorite holiday", "Her go-to drink"),
         sample=("Sushi", "A classic romance", "Champagne", "Savannah", "Santorini", "Tiramisu", "A bookstore",
                 "Peonies", "Bakery", "Spring", "Pilates", "Grace", "Coffee", "Christmas", "Prosecco"),
         motif=6),
    Game("groom-best", "Who Knows the Groom Best?", "bride", "lines", "How well do you know the groom-to-be?",
         "Before the shower, the groom fills in his own sheet. Read his answers; the most matches wins.",
         items=("His favorite food", "His favorite sports team", "His favorite movie", "Where he was born",
                "His dream car", "His favorite snack", "His first job", "His favorite band", "His hidden talent",
                "His favorite holiday", "Early bird or night owl?", "His middle name", "His favorite breakfast",
                "What he loves most about her", "His go-to dance move"),
         motif=4),
    Game("bride-or-groom", "Guess Who: Bride or Groom", "bride", "choice",
         "Is it the bride or the groom? Tick one.",
         "Before the shower, ask the couple about each line. Guests tick the bride or the groom; the host reads "
         "the couple's answers and the most correct wins.",
         items=("Made the first move", "Is the better cook", "Takes longer to get ready", "Gets lost more often",
                "Plans the date nights", "Is always running late", "Steals the blankets", "Is the better dancer",
                "Cried at the proposal", "Spends more on shoes", "Falls asleep during movies", "Tells the best jokes",
                "Says sorry first", "Wakes up earlier", "Kills the spiders"),
         options=("Bride", "Groom"), motif=10,
         sample=("Groom", "Groom", "Bride", "Groom", "Bride", "Bride", "Bride", "Groom", "Groom", "Bride", "Groom",
                 "Groom", "Bride", "Bride", "Groom")),
    Game("he-said-she-said", "He Said, She Said", "bride", "choice", "Who said it, the bride or the groom? Tick one.",
         "Before the shower, ask the couple each question. Guests tick who they think said it; the most correct "
         "wins.",
         items=("I said I love you first", "I am the better cook", "I take longer to get ready",
                "I planned our first date", "I am always running late", "I hog the blankets",
                "I am the better dancer", "I cried at the proposal", "I am the bigger spender",
                "I fall asleep during movies", "I am the funnier one", "I will say sorry first"),
         options=("He", "She"), motif=4,
         sample=("He", "He", "She", "He", "She", "She", "She", "He", "She", "He", "He", "She")),
    Game("couple-quiz", "How Well Do You Know the Couple?", "bride", "lines", "Test your knowledge of the happy couple.",
         "Guests answer each question about the couple. The bride reads the answers; the most correct wins.",
         items=("Where did they first meet?", "Who said “I love you” first?", "Where was their first date?",
                "How long have they been together?", "Where did the proposal happen?", "Their favorite date night",
                "Their favorite place to travel", "Who is the better cook?", "Their wedding date",
                "Where is the honeymoon?", "Their favorite show to watch", "Their song"),
         motif=10),
    Game("groom-says", "What Did the Groom Say?", "bride", "lines", "Guess how the groom answered each question.",
         "Before the shower, ask the groom each question and write his answers on the host copy. The bride and the "
         "guests guess; read his answers at the end.",
         items=("What was she wearing when you met?", "What is her best quality?", "Her most-used phrase",
                "What she orders at a restaurant", "Her favorite way to relax", "What will make her cry?",
                "Her dream vacation", "Her funniest habit", "Who is her best friend?", "Her favorite thing about you",
                "Her favorite song", "Your favorite date with her"),
         motif=0),
    Game("would-she-rather", "Would She Rather?", "bride", "pairs", "Tick what the bride would choose.",
         "Guests tick the bride's choice. She reads her answers; the most matches wins.",
         items=(("Beach honeymoon", "City honeymoon"), ("Champagne", "Wine"), ("Dance all night", "Sit and chat"),
                ("Sunrise", "Sunset"), ("Coffee", "Tea"), ("Cook dinner", "Order takeout"), ("Cats", "Dogs"),
                ("Breakfast in bed", "Dinner out"), ("Pearls", "Diamonds"), ("Summer", "Winter"),
                ("Heels", "Flats"), ("Text", "Call")),
         motif=1, sample=("Beach honeymoon", "Champagne", "Dance all night", "Sunset", "Coffee", "Order takeout",
                          "Dogs", "Breakfast in bed", "Pearls", "Summer", "Flats", "Text")),
    Game("would-he-rather", "Would He Rather?", "bride", "pairs", "Tick what the groom would choose.",
         "Guests tick the groom's choice. The bride reads his answers; the most matches wins.",
         items=(("Beach", "Mountains"), ("Pizza", "Burgers"), ("Movie night", "Game night"), ("Dogs", "Cats"),
                ("Sports game", "Concert"), ("Road trip", "Flight"), ("Breakfast", "Dinner"), ("Suit", "Jeans"),
                ("Early bird", "Night owl"), ("Sweet", "Salty"), ("Cook", "Order in"), ("Text", "Call")),
         motif=7),
    Game("this-or-that", "This or That: Wedding Edition", "bride", "pairs",
         "Tick what you think the couple will choose.",
         "Guests tick the couple's choice for each pair. The bride reads their answers; the most matches wins.",
         items=(("Big wedding", "Small wedding"), ("Beach", "Ballroom"), ("Cake", "Dessert bar"), ("DJ", "Live band"),
                ("Day wedding", "Evening wedding"), ("Summer", "Winter"), ("Buffet", "Plated dinner"),
                ("Roses", "Peonies"), ("Champagne toast", "Signature cocktail"), ("First look", "Aisle reveal"),
                ("Sparkler exit", "Petal toss"), ("Honeymoon right away", "Honeymoon later")),
         motif=2),
    Game("wedding-predictions", "Wedding Day Predictions", "bride", "fields", "Make your best guess about the big day.",
         "Guests predict each detail. Keep the sheets and read them after the wedding; the closest guesses win.",
         items=("Who will cry first", "First dance song", "Who will dance the most", "Number of guests",
                "Who will catch the bouquet", "Time the party ends", "Cake flavor", "Best toast by",
                "One thing that goes off script", "Your name"),
         sample=("The groom", "A slow classic", "Aunt Linda", "150", "Chloe", "11:30 p.m.", "Lemon raspberry",
                 "The maid of honor", "The rain!", "Aunt Rose"),
         motif=11),
    Game("marriage-predictions", "Marriage Predictions", "bride", "fields", "Predict the couple's future together.",
         "Guests predict each detail. Seal the sheets and open them on the couple's first anniversary.",
         items=("Number of kids", "First pet", "Dream home city", "Who does the dishes", "Who controls the remote",
                "First big trip", "Who wins the arguments", "10-year anniversary trip", "Who becomes the better cook",
                "Your name"),
         motif=9),
    Game("design-the-dress", "Design the Dress", "bride", "draw",
         "Sketch the bride's wedding dress the way you imagine it!",
         "Guests sketch a wedding dress for the bride. She picks the winner (most beautiful, or most fun).",
         motif=5),
    # ---------------------------------------------------------------- party games
    Game("pass-the-prize", "Pass the Prize", "party", "story",
         "Read the poem aloud. Pass the prize left or right at each cue!",
         "Guests sit in a circle and pass a small wrapped prize left or right as the host reads. Whoever holds it at "
         "the end wins it.",
         items=PASS_PRIZE, motif=9),
    Game("pass-the-gift", "Pass the Gift Story", "party", "story",
         "Read the story aloud. Pass the gift left or right at each cue!",
         "Guests sit in a circle and pass a wrapped prize left or right as the host reads the story. Whoever holds "
         "it at the end wins it.",
         items=PASS_GIFT, motif=11),
    Game("purse", "What's in Your Purse?", "party", "points", "Score points for each item in your purse.",
         "Guests check their purse or bag and add up the points. The highest score wins.",
         items=PURSE, motif=7),
    Game("phone", "What's on Your Phone?", "party", "points", "Score points for each item on your phone.",
         "Guests check their phone and add up the points. The highest score wins.",
         items=PHONE, motif=8),
    Game("guess-the-price", "Guess the Price", "party", "price",
         "Guess the price of each gift. Closest without going over wins!",
         "Host: write the real prices on your copy first. Guests guess each price; the closest total without going "
         "over wins.",
         items=("Stand mixer", "Set of 4 wine glasses", "Bath towel set", "Coffee maker", "Throw blanket",
                "Bottle of champagne", "Scented candle", "Cutting board", "Air fryer", "Picture frame", "Toaster",
                "Satin robe"),
         motif=3),
    Game("memory", "Bridal Memory Game", "party", "numbered_lines",
         "Study the tray for 30 seconds, then write every item you remember.",
         "Fill a tray with about 20 bridal and beauty items. Show it for 30 seconds, then cover it. The guest who "
         "remembers the most items wins.",
         options=(20,), motif=2),
    Game("charades", "Wedding Charades", "party", "charades", "Cut out the cards. Act it out, no words!",
         "Split into two teams. Each player draws a card and acts it out without words. One point for each correct "
         "guess in a minute.",
         items=("Proposing on one knee", "Tossing the bouquet", "Cutting the cake", "The first dance",
                "Saying “I do”", "Lifting the veil", "Walking down the aisle", "Popping champagne",
                "Trying on dresses", "Writing the vows", "A nervous groom", "Catching the garter",
                "Throwing confetti", "Giving a toast", "Packing for the honeymoon", "Sending invitations",
                "Doing the bride's hair", "Tasting the cake", "Crying happy tears", "A selfie with the bride",
                "Opening gifts", "Dancing all night", "Carrying the bride", "Kissing the bride"),
         motif=5),
    Game("selfie-hunt", "Selfie Scavenger Hunt", "party", "checklist", "Snap a selfie for each challenge and check it off!",
         "Guests take a selfie for each challenge during the party. The most checked boxes wins.",
         items=("With the bride-to-be", "With the cake", "With a champagne glass", "With someone you just met",
                "Doing your best bridal pose", "With the gift table", "With the oldest guest", "With the youngest guest",
                "Holding the bouquet", "With a balloon", "In a group of 5", "With the host",
                "Wearing something sparkly", "Wearing a bow", "With the decorations"),
         motif=8),
    Game("guess-how-many", "Guess How Many Kisses", "party", "slips", "How many kisses are in the jar? Write your guess.",
         "Fill a jar with wrapped chocolate kisses or candies. Guests write a guess on a slip; the closest guess wins "
         "the jar.",
         options=("Your guess", "Your name"), motif=6),
    # ---------------------------------------------------------------- keepsakes
    Game("advice-card", "Marriage Advice", "keepsake", "card_lines", "Share your best advice for the happy couple.",
         "Guests write a piece of advice on a card. Keep the cards in a box or a wedding album.",
         sample=("Never go to bed angry,", "and always save the last dance for each other!"), motif=4),
    Game("wishes-card", "Wishes for the Bride", "keepsake", "card_lines", "Write your wish for the bride-to-be.",
         "Guests write a wish for the bride on a card. Keep the cards in a box or a wedding album.",
         sample=("May your love grow", "a little more every day."), motif=0),
    Game("date-night", "Date Night Ideas", "keepsake", "card_lines", "A date night idea for the newlyweds.",
         "Guests write a date night idea on a card. The couple draws one each month of their first year.",
         motif=9),
    Game("recipe-card", "Recipe for a Happy Marriage", "keepsake", "card_fields", "Write your recipe for a happy marriage.",
         "Guests fill in a card. Keep the cards in a recipe box for the couple.",
         items=("1 cup of", "2 spoons of", "A pinch of", "Mix with", "Bake for", "Serve with", "From"),
         sample=("patience", "laughter", "spontaneity", "date nights", "a lifetime", "breakfast in bed", "Aunt Rose"),
         motif=8),
    Game("predictions-card", "Predictions for the Couple", "keepsake", "card_fields",
         "Fill in your predictions for the newlyweds.",
         "Guests fill in a card. Seal the cards and open them on the first anniversary.",
         items=("First home", "First pet", "Kids", "Anniversary trip", "Who cooks", "Who takes out the trash",
                "Date night", "Your name"),
         motif=1),
    Game("letter-to-bride", "Letter to the Bride", "keepsake", "letter",
         "Write a letter for the bride to open on her first anniversary.",
         "Guests write a letter; seal them in an envelope for the bride to open on her first anniversary.",
         motif=7),
    Game("bucket-list", "Couple's Bucket List", "keepsake", "numbered_lines",
         "Something the couple should do together in their first year.",
         "Guests add ideas for the couple's first year of marriage. Give the finished list to the newlyweds.",
         options=(20,), motif=3),
    Game("story-fill-in", "Love Story Fill-in", "keepsake", "fillin",
         "Fill in your words first, then read the story aloud!",
         "Without showing the story, ask a guest for each word in the list. Write them in, then read the story "
         "aloud.",
         items=STORY_PROMPTS, options=(STORY,), motif=6),
    Game("tip-jar", "Marriage Tip Jar", "keepsake", "slips", "Share your best marriage tip.",
         "Guests write a tip on a slip and drop it in a jar for the couple.",
         options=("Your tip", "From"), motif=2),
    Game("open-when", "Open When Notes", "keepsake", "slips", "Write a note for the couple to open on a special day.",
         "Guests write when to open the note (after the first fight, on a rainy day...) and a message. Collect them "
         "in a box for the couple.",
         options=("Open when...", "From"), motif=10),
    # ---------------------------------------------------------------- activity stations
    Game("dont-say-wedding", "Don't Say Wedding", "table", "pins", "Say “wedding” and you lose your pin!",
         "Give each guest a pin or clip. If someone hears another guest say “wedding”, they take that guest's pin. "
         "The guest with the most pins at the end wins.",
         motif=0),
    Game("raffle", "Recipe Raffle", "table", "tickets", "Bring a favorite recipe, get a raffle ticket!",
         "Each guest who brings a recipe card for the bride writes their name on a ticket. Draw a winner at the end.",
         motif=11),
    Game("icebreakers", "Guest Icebreakers", "table", "question_cards", "Cut out the cards and get to know each other.",
         "Put a card at each place setting. Guests take turns answering their question.",
         items=("How do you know the bride?", "What is the best wedding you've been to?",
                "What is the best advice you ever got?", "What was your first job?",
                "What is your favorite family tradition?", "What song gets you on the dance floor?",
                "What is your best date night story?", "What was your nickname as a kid?",
                "Where is your dream vacation?", "What does every new couple need?",
                "What is your favorite love story?", "Your favorite memory with the bride?"),
         motif=4),
    Game("honeymoon-ideas", "Honeymoon Ideas", "table", "two_columns", "Suggest dream spots and must-dos for the honeymoon.",
         "Guests write their favorite destinations and activities. Give the list to the couple for inspiration.",
         options=("Dream destinations", "Must-do activities", 16), motif=1),
    Game("tasting", "Wine Tasting Game", "table", "tasting", "Taste each glass and guess the wine.",
         "Pour 10 wines into numbered glasses and hide the labels. Guests taste and guess; the most correct wins.",
         options=(10, "Glass"), motif=5),
    # ---------------------------------------------------------------- more games
    Game("seek-and-find", "Seek and Find", "more", "seek", "Count every bridal item on the page.",
         "Guests count each item and write the totals. The first guest with every total right wins.",
         items=(("ring", 7), ("champagne", 5), ("bouquet", 6), ("cake", 4), ("heels", 8), ("bell", 3)),
         answers=("7 rings", "5 champagne glasses", "6 bouquets", "4 wedding cakes", "8 bridal heels",
                  "3 wedding bells"), motif=10),
    Game("how-old", "How Old Was the Bride?", "more", "photos", "Guess how old the bride was in each photo.",
         "Add 6 photos of the bride at different ages (in Google Slides, or glue prints). Guests guess each age.",
         options=(6, "Age"), motif=3),
    Game("guest-photos", "Guess the Childhood Photo", "more", "photos", "Match each childhood photo to a guest.",
         "Ask guests to send a childhood photo before the shower. Number the photos; guests guess who is who.",
         options=(9, "Who is it?"), motif=11),
    Game("superlatives", "Bridal Shower Superlatives", "more", "vote_cards", "Vote for the guest most likely to...",
         "Guests vote on a card. Read the winners at the end of the party.",
         items=("Catch the bouquet", "Cry at the ceremony", "Dance on a table", "Get married next",
                "Give the best toast", "Be the last one dancing", "Lose a shoe", "Take the most photos"),
         motif=7),
)
BY_KEY = {g.key: g for g in GAMES}
GAME_COUNT = len(GAMES)


SIGNS = (
    Sign("welcome", "Welcome", ("to the bridal shower", "please come in and celebrate"), 2),
    Sign("lets-play", "Let's Play!", ("grab a pen and a game sheet,", "prizes for the winners"), 3),
    Sign("prizes", "Prizes", ("for our game winners",), 11),
    Sign("cards-gifts", "Cards and Gifts", ("thank you for celebrating with us",), 9),
    Sign("favors", "Favors", ("please take one,", "thank you for coming"), 2),
    Sign("advice", "Advice", ("please write your best advice", "for the happy couple"), 9),
    Sign("wishes", "Wishes for the Bride", ("please leave a wish", "for the bride-to-be"), 5),
    Sign("dont-say-wedding", "Don't Say Wedding", ("take a pin and keep it,", "but say “wedding” and you lose it!"), 4),
    Sign("raffle", "Recipe Raffle", ("bring a favorite recipe,", "get a ticket for the prize draw"), 7),
    Sign("guess-how-many", "Guess How Many", ("how many kisses are in the jar?", "the closest guess wins!"), 6),
    Sign("mimosa-bar", "Mimosa Bar", ("pop, pour and enjoy,", "cheers to the bride!"), 0),
    Sign("photo-booth", "Photo Booth", ("strike a pose", "and celebrate the bride"), 10),
)
SIGN_COUNT = len(SIGNS)

HOW_TO = (("1", "Choose your theme", "Champagne Gold, Blush Pink or Dusty Blue, each in US Letter and A4."),
          ("2", "Personalize it", "Open your Google Slides copy (link in the Thank You PDF) to add the bride's name "
                                  "and prizes or edit any question. Free, no Canva needed."),
          ("3", "Print", "Print the games you want at 100% on 24 to 32 lb paper or card stock. Trim the signs and "
                         "cards on the marks."),
          ("4", "Play", "The host guide gives the rules of every game; the answer keys make scoring easy."))


def picture_cards(count: int = PICTURE_BINGO_CARDS, seed: int = 2027) -> list[list[str | None]]:
    """`count` unique 5 x 5 picture cards: the 24 pictures shuffled, the center is FREE (None)."""
    rng = random.Random(seed)
    keys = [k for k, _ in PICTURE_ICONS]
    cards, seen = [], set()
    while len(cards) < count:
        order = keys[:]
        rng.shuffle(order)
        if tuple(order) in seen:
            continue
        seen.add(tuple(order))
        cards.append(order[:12] + [None] + order[12:])
    return cards


def word_cards(count: int = WORD_BINGO_CARDS, seed: int = 214) -> list[list[str | None]]:
    """`count` unique 5 x 5 word cards: 24 of the 40 gift words, the center is FREE (None)."""
    rng = random.Random(seed)
    cards, seen = [], set()
    while len(cards) < count:
        pick = rng.sample(BINGO_WORDS, 24)
        if tuple(sorted(pick)) in seen:
            continue
        seen.add(tuple(sorted(pick)))
        cards.append(pick[:12] + [None] + pick[12:])
    return cards


def seek_layout(game: Game, seed: int = 9) -> list:
    """(icon, x, y, size, rotation) of every icon of the seek and find (the shared engine's layout)."""
    return _seek_layout(game, seed)


KEYED = tuple(g for g in GAMES if g.answers)
GUIDE_PER_PAGE = 12
GUIDE_PAGES = -(-GAME_COUNT // GUIDE_PER_PAGE)
KEYS_PER_PAGE = 4
SEARCHES = tuple(g for g in GAMES if g.kind == "wordsearch")
LIST_KEYS = tuple(g for g in KEYED if g.kind != "wordsearch")
KEY_PAGES = -(-len(LIST_KEYS) // KEYS_PER_PAGE) + 1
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


# The template's product wording and cover layout (the baby shower defaults live in babyshower_suite.COPY)
COPY = dict(footer="Bridal Shower Games", cover_lines=("Bridal Shower", "Games"),
            cover_event="Celebrating the bride-to-be", dont_say="WEDDING", letter_to="Dear Bride,",
            # the title on a champagne-tinted plaque with a gold double rule, inside the cover's ivory panel
            cover_box="left: 54%; right: 5%; top: 9%; bottom: 9%; display: flex; flex-direction: column; "
                      "justify-content: center; border-radius: 12pt; "
                      "background: color-mix(in srgb, var(--accent) 16%, #FFF6E6); "
                      "box-shadow: inset 0 0 0 1.4pt var(--accent), inset 0 0 0 5pt color-mix(in srgb, var(--accent) "
                      "16%, #FFF6E6), inset 0 0 0 6pt var(--accent);",
            cover_size=40, cover_lh=1.6)

# Game page style (owner, Dec 3, 2026; Rule 15 model): every game page opens with a huge two-part title (a small
# script word over big bold serif caps, about 25% of the page), on clean white with a light tint of the theme,
# darker and larger body text, and a thin bow-and-pearl border (the owner's frame drawn as a slim border image).
# Blush Pink uses the owner's deep rose #9E2A4F; the other two variants use the same style in their own deep tone.
HERO_COLORS = {  # theme: (title, body text, page, rules); light looks only, no dark brown (owner, Dec 3)
    "blush": ("9E2A4F", "5E2438", "FFF9F9", "D9A3B1"),
    "champagne": ("A27A36", "5A4834", "F5EBDD", "C9AE7A"),
    "blue": ("3D5A80", "2C3D57", "DCE6F0", "93A8C2"),
}
HERO_TITLES = {  # game key: (script word, caps lines)
    "picture-bingo": ("picture", ("BINGO",)),
    "word-bingo": ("bridal shower", ("BINGO",)),
    "wedding-trivia": ("wedding", ("TRIVIA",)),
    "emoji-quiz": ("wedding", ("EMOJI QUIZ",)),
    "word-scramble": ("wedding word", ("SCRAMBLE",)),
    "wordsearch": ("wedding", ("WORD SEARCH",)),
    "bride-best": ("who knows", ("THE BRIDE",)),
    "bride-or-groom": ("guess who", ("BRIDE OR", "GROOM")),
    "he-said-she-said": ("he said", ("SHE SAID",)),
    "would-she-rather": ("would she", ("RATHER",)),
    "pass-the-prize": ("pass the", ("PRIZE",)),
    "purse": ("what's in", ("YOUR PURSE?",)),
    "guest-bingo": ("find the guest", ("BINGO",)),
    "gift-bingo": ("gift", ("BINGO",)),
    "true-false": ("wedding", ("TRUE OR FALSE",)),
    "world-traditions": ("traditions around", ("THE WORLD",)),
    "anniversary-quiz": ("anniversary", ("GIFT QUIZ",)),
    "flower-match": ("flower meanings", ("MATCH",)),
    "over-under": ("wedding", ("OVER OR UNDER",)),
    "wedding-riddles": ("wedding", ("RIDDLES",)),
    "silhouette": ("guess the", ("SILHOUETTE",)),
    "honeymoon-scramble": ("honeymoon", ("SCRAMBLE",)),
    "wordsearch-hard": ("expert", ("WORD SEARCH",)),
    "hidden-words": ("hidden", ("WORDS",)),
    "bridal-alphabet": ("bridal", ("ALPHABET",)),
    "finish-the-phrase": ("finish the", ("LOVE PHRASE",)),
    "groom-best": ("who knows", ("THE GROOM",)),
    "couple-quiz": ("how well do you know", ("THE COUPLE",)),
    "groom-says": ("what did", ("THE GROOM SAY?",)),
    "would-he-rather": ("would he", ("RATHER",)),
    "this-or-that": ("wedding edition", ("THIS OR THAT",)),
    "wedding-predictions": ("wedding day", ("PREDICTIONS",)),
    "marriage-predictions": ("marriage", ("PREDICTIONS",)),
    "design-the-dress": ("design", ("THE DRESS",)),
    "pass-the-gift": ("pass the gift", ("STORY",)),
    "phone": ("what's on", ("YOUR PHONE?",)),
    "guess-the-price": ("guess the", ("PRICE",)),
    "memory": ("bridal", ("MEMORY GAME",)),
    "charades": ("wedding", ("CHARADES",)),
    "selfie-hunt": ("selfie", ("SCAVENGER HUNT",)),
    "guess-how-many": ("guess how many", ("KISSES",)),
    "advice-card": ("marriage", ("ADVICE",)),
    "wishes-card": ("wishes for", ("THE BRIDE",)),
    "date-night": ("date night", ("IDEAS",)),
    "recipe-card": ("recipe for a", ("HAPPY MARRIAGE",)),
    "predictions-card": ("predictions for", ("THE COUPLE",)),
    "letter-to-bride": ("letter to", ("THE BRIDE",)),
    "bucket-list": ("couple's", ("BUCKET LIST",)),
    "story-fill-in": ("love story", ("FILL-IN",)),
    "tip-jar": ("marriage", ("TIP JAR",)),
    "open-when": ("open when", ("NOTES",)),
    "dont-say-wedding": ("don't say", ("WEDDING",)),
    "raffle": ("recipe", ("RAFFLE",)),
    "icebreakers": ("guest", ("ICEBREAKERS",)),
    "honeymoon-ideas": ("honeymoon", ("IDEAS",)),
    "tasting": ("wine", ("TASTING",)),
    "seek-and-find": ("seek and", ("FIND",)),
    "how-old": ("how old was", ("THE BRIDE?",)),
    "guest-photos": ("guess the childhood", ("PHOTO",)),
    "superlatives": ("bridal shower", ("SUPERLATIVES",)),
}
HERO_WIDTH_PT = 460          # the caps line's width budget (the text column is 6.6 in = 475 pt)


def hero_caps_pt(lines: tuple[str, ...]) -> int:
    """The caps size: as big as the longest line allows, at most 50 pt (two lines) or 72 pt (one line)."""
    longest = max(len(line) for line in lines)
    return min(50 if len(lines) > 1 else 72, int(HERO_WIDTH_PT / (longest * 0.74)))


COPY["hero"] = dict(colors=HERO_COLORS, frame_slice="20%", frame_width=0.5, frame_inset=0.16,
                    frame_filter={"blush": "contrast(1.5) saturate(1.2) hue-rotate(-14deg)",   # 2x stronger (owner, Dec 3)
                                  "champagne": "contrast(1.5) saturate(1.1)", "blue": "contrast(1.5) saturate(1.2)"},
                    titles={k: (script, caps, hero_caps_pt(caps)) for k, (script, caps) in HERO_TITLES.items()})
# the layout without the old 90% zoom inside the frame (the border is thin now): wider margins, the footer and body
# end inside the border; game pages put their body below the big title
NUMBERS = dict(mx=0.95, body_bottom=1.12, foot_b=0.82, fz=1.0, fx=0.0, fy=0.0,
               hero_top=2.36, hero_h=2.0, hero_name=4.62, hero_body=4.94, q_w=66, pb_cell=0.41, pb_w=2.1,
               ws_cell=lambda size: round(min(0.42, 3.3 / size), 3))   # the grid fits under the big title
# the bow-and-pearl decoration of every game page (coquette-motifs): one satin bow over a pearl strand at the top
# center above the title, a small cluster in each top corner; each variant tints the bow its own color
DECOR = dict(bow="bow", pearls="pearls", top=-0.02, top_h=2.34, top_pl=1.45, corner=0.62, corner_in=0.42,
             tint={"blush": "saturate(1.6) contrast(1.08) hue-rotate(-14deg)", "champagne": "sepia(.55) saturate(1.5) hue-rotate(-12deg)",
                   "blue": "hue-rotate(190deg) saturate(.9)"})
COPY["hero"]["decor"] = DECOR
# list games (lines, choice, pairs) as an elegant table (owner, Dec 3): thin gold border; per variant its own
# (header row and score box, alternating row, number circle) colors
TABLE = dict(border="C9A35B",
             colors={"blush": ("F6D9DD", "FDF1F3", "F6D9DD"), "champagne": ("F0E0C0", "FBF5EA", "F0E0C0"),
                     "blue": ("D6E2EF", "F1F5FA", "D6E2EF")},
             heads={"bride-or-groom": "Who...", "he-said-she-said": "Who said it?", "would-she-rather": "Tick her choice",
                    "bride-best": "About the bride", "wedding-trivia": "Question", "word-scramble": "Scrambled word",
                    "true-false": "Wedding fact", "over-under": "Wedding number", "anniversary-quiz": "Anniversary",
                    "wedding-riddles": "Riddle", "honeymoon-scramble": "Scrambled spot", "finish-the-phrase": "Saying",
                    "groom-best": "About the groom", "couple-quiz": "About the couple",
                    "groom-says": "Question for the groom", "would-he-rather": "Tick his choice",
                    "this-or-that": "Tick their choice"},
             answer={"bride-best": "Your guess", "word-scramble": "Your answer", "anniversary-quiz": "Gift",
                     "honeymoon-scramble": "Your answer", "finish-the-phrase": "Missing word",
                     "groom-best": "Your guess", "couple-quiz": "Your guess", "groom-says": "Your guess"},
             totals={"bride-or-groom": "12", "he-said-she-said": "10", "would-she-rather": "9", "bride-best": "11"})
COPY["hero"]["table"] = TABLE
SAMPLE = dict(sample_name="Aunt Rose", sample_event="Celebrating Emma Carter", sample_date="May 15, 2027")
