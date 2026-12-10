"""Practice content for the Cursive Writing Worksheets (original or public-domain text, US English).

Every list is longer than a Large Lines page can hold; pages show as many items as their rows fit.
"""
from __future__ import annotations

import string

LOWER = string.ascii_lowercase
UPPER = string.ascii_uppercase

# Three short words with the letter for every lowercase page
LOWER_WORDS = {
    "a": ("apple", "cat", "map"), "b": ("bee", "cab", "bubble"), "c": ("cup", "ice", "clock"),
    "d": ("dog", "bed", "cloud"), "e": ("egg", "tree", "seed"), "f": ("fish", "leaf", "gift"),
    "g": ("goat", "frog", "egg"), "h": ("hat", "fish", "home"), "i": ("ink", "milk", "kite"),
    "j": ("jam", "jet", "jog"), "k": ("kite", "book", "milk"), "l": ("lion", "owl", "bell"),
    "m": ("moon", "drum", "lemon"), "n": ("nest", "sun", "pen"), "o": ("owl", "frog", "boat"),
    "p": ("pig", "cup", "apple"), "q": ("quilt", "queen", "quiet"), "r": ("rain", "star", "bird"),
    "s": ("sun", "bus", "nest"), "t": ("tent", "cat", "kite"), "u": ("up", "bus", "drum"),
    "v": ("van", "vest", "five"), "w": ("wave", "owl", "snow"), "x": ("fox", "box", "six"),
    "y": ("yarn", "toy", "day"), "z": ("zoo", "zip", "buzz"),
}

# Capital words (names, places, days) for every uppercase page
UPPER_WORDS = {
    "A": ("Anna", "Austin", "April"), "B": ("Ben", "Boston", "Bella"), "C": ("Cora", "Chicago", "Carl"),
    "D": ("Dallas", "Dana", "Dover"), "E": ("Ella", "Erie", "Evan"), "F": ("Friday", "Fiona", "Florida"),
    "G": ("Grace", "Georgia", "Gus"), "H": ("Hawaii", "Henry", "Hope"), "I": ("Iowa", "Ivy", "Idaho"),
    "J": ("June", "July", "Jack"), "K": ("Kansas", "Kate", "Kyle"), "L": ("Leo", "Luna", "Lima"),
    "M": ("Monday", "Maine", "Mia"), "N": ("Nora", "Nevada", "Noah"), "O": ("Oscar", "Omaha", "Olive"),
    "P": ("Paris", "Paul", "Peru"), "Q": ("Quinn", "Quebec", "Queen"), "R": ("Rosa", "Rome", "Ryan"),
    "S": ("Sunday", "Sam", "Sara"), "T": ("Texas", "Tom", "Tuesday"), "U": ("Utah", "Uma", "Ulysses"),
    "V": ("Vermont", "Vera", "Victor"), "W": ("Wendy", "Wednesday", "Will"), "X": ("Xavier", "Xena", "Xander"),
    "Y": ("York", "Yuki", "Yale"), "Z": ("Zoe", "Zack", "Zion"),
}

# Letter joins: (page title, short explanation, joins)
JOINS = (
    ("Joins after a, c, d, e", "Most letters join with a low curve along the baseline.",
     ("an", "ar", "ce", "de", "el", "ed", "en", "ea")),
    ("Joins after h, i, l, m, n", "Swing up from the baseline into the next letter.",
     ("hi", "in", "it", "le", "me", "ne", "nd", "mi")),
    ("Bridge joins after o", "The o ends high, so the join runs along the midline.",
     ("on", "or", "ow", "ou", "oa", "ol", "oo", "op")),
    ("Bridge joins after b, v, w", "These letters also end high: keep the join at the midline.",
     ("br", "bl", "ve", "vi", "wa", "we", "wi", "be")),
    ("Common letter pairs", "Pairs you will write again and again.",
     ("th", "ch", "sh", "wh", "ph", "ck", "qu", "ng")),
    ("Common endings", "Word endings to write in one smooth movement.",
     ("ing", "ed", "ly", "er", "est", "tion", "ful", "less")),
)

# Themed word pages: (theme, words)
WORD_THEMES = (
    ("Animals", ("horse", "rabbit", "turtle", "monkey", "parrot", "zebra", "otter", "kitten", "tiger", "camel")),
    ("Nature", ("river", "flower", "forest", "valley", "ocean", "meadow", "pebble", "sunset", "breeze", "maple")),
    ("Food", ("bread", "cherry", "pasta", "honey", "carrot", "cookie", "salad", "melon", "butter", "pepper")),
    ("Family and Home", ("mother", "father", "sister", "brother", "garden", "kitchen", "window", "pillow", "family", "blanket")),
    ("Colors", ("red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "silver", "golden")),
    ("Numbers", ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")),
    ("Days of the Week", ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "today", "weekend", "tomorrow")),
    ("Months of the Year", ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October")),
    ("Seasons and Weather", ("winter", "spring", "summer", "autumn", "sunny", "rainy", "snowy", "cloudy", "windy", "stormy")),
    ("At School", ("pencil", "teacher", "lesson", "reading", "recess", "library", "eraser", "paper", "notebook", "student")),
    ("Feelings", ("happy", "calm", "brave", "proud", "excited", "kind", "curious", "thankful", "gentle", "cheerful")),
    ("Sight Words 1", ("about", "after", "again", "could", "every", "first", "never", "other", "where", "which")),
    ("Sight Words 2", ("always", "because", "before", "better", "friend", "great", "little", "people", "right", "thought")),
    ("Places", ("America", "Canada", "London", "Texas", "Alaska", "Europe", "Mexico", "Boston", "Denver", "Seattle")),
)

# Sentence pages: (title, sentences)
SENTENCES = (
    ("Short Sentences", ("I can write.", "We like to read.", "The sun is up.", "My cat naps.", "It is a fun day.", "Look at me go.")),
    ("At Home", ("Dad bakes bread.", "Mom reads to us.", "The dog sleeps.", "We eat at six.", "I made my bed.", "Our home is cozy.")),
    ("Animals", ("A fox runs fast.", "Owls hoot at night.", "Bees make honey.", "The frog can jump.", "Fish swim in a lake.", "Ducks love rain.")),
    ("Outdoors", ("The sky is blue.", "Leaves fall down.", "Birds sing at dawn.", "We hike up a hill.", "Snow is soft.", "The wind is cool.")),
    ("All About Me", ("My name is Lily.", "I am eight.", "I like to paint.", "I have a sister.", "Green is my color.", "I love to swim.")),
    ("School Days", ("We read a book.", "I sharpen my pencil.", "Recess is fun.", "We count to ten.", "Our class is kind.", "I raise my hand.")),
    ("Questions", ("How are you?", "Where is my hat?", "Can we play now?", "What time is it?", "Who is at the door?", "Is it time to go?")),
    ("Kind Words", ("Thank you so much.", "You are a good friend.", "Please come in.", "I am glad you came.", "Have a nice day.", "Well done!")),
    ("Days and Plans", ("Today is Monday.", "We go out on Friday.", "June is warm.", "We visit Grandma.", "Sunday is calm.", "Lunch is at noon.")),
    ("Seasons", ("Spring has rain.", "Summer is hot.", "Fall is crisp.", "Winter is cold.", "I like the snow.", "Flowers bloom.")),
    ("Silly Sentences", ("A pig in a wig.", "The cow says moo.", "My hat is too big.", "A bug on a rug.", "The cat wore socks.", "Ten fat hens.")),
    ("Every Letter (Pangrams)", ("The quick brown fox", "jumps over the lazy dog.", "Pack my box with five", "dozen liquor jugs.", "Jim quickly realized", "the box was empty.")),
    ("Good Habits", ("I brush my teeth.", "I tidy my room.", "I drink water.", "I go to bed early.", "I help at home.", "I try my best.")),
    ("Weekend Fun", ("We ride our bikes.", "We bake cookies.", "We fly a kite.", "We plant seeds.", "We go to the park.", "We play a game.")),
)

# Copywork: short passages (public-domain proverbs and quotations)
COPYWORK = (
    ("Proverb", "Practice makes perfect. A little each day goes a long way."),
    ("Benjamin Franklin", "Well done is better than well said."),
    ("Proverb", "Slow and steady wins the race. Every step counts."),
    ("Aesop", "No act of kindness, no matter how small, is ever wasted."),
    ("Proverb", "Where there is a will, there is a way."),
    ("Ralph Waldo Emerson", "Write it on your heart that every day is the best day."),
    ("Proverb", "A journey of a thousand miles begins with a single step."),
    ("Henry David Thoreau", "Go confidently in the direction of your dreams."),
)

# Before-and-after page: a short sentence that fits one row in both line sizes
BEFORE_AFTER_SENTENCE = "I can write neatly."
IMPROVEMENTS = ("Letters sit on the baseline", "Every letter leans the same way", "Letters join smoothly",
                "Spaces between words are even")

# Parent FAQ: (question, answer). No page numbers here: the template adds those.
FAQ = (
    ("What age is this for?",
     "Most children start cursive at 7 to 9 years old (2nd to 4th grade). Teens and adults use the "
     "Standard Lines files to relearn neat cursive."),
    ("Large or Standard Lines?",
     "Large Lines give beginners room for big, careful letters. Standard Lines are closer to "
     "notebook paper. Many families start Large and move to Standard."),
    ("Where should we begin?",
     "Do the warm-ups and the before page first. Then go letter by letter, a to z, before the "
     "capitals, joins, words and sentences."),
    ("How much each day?",
     "One page a day, about 10 minutes, works better than a long session once a week. Short and "
     "regular builds the habit."),
    ("Does it work for left-handers?",
     "Yes. Tilt the paper to the right, keep the hand below the line and choose a pencil that does "
     "not smudge."),
    ("Can I print pages again?",
     "Yes. Print a page as often as you like for your own family or classroom. The practice paper "
     "pages are made for reprinting."),
    ("How should I print?",
     "Print at 100% or \"Actual size\" on plain paper. Black and white works well, but color makes the "
     "pages more fun."),
    ("Can we use a tablet?",
     "Yes. Open the PDF in an app that lets you write with a stylus, such as GoodNotes or Notability. "
     "Every link in the file works."),
)

# The completed example's details
SAMPLE_NAME = "Lily Carter"
SAMPLE_DATE = "Sept. 14"
SAMPLE_AFTER_DATE = "Dec. 12"            # the before-and-after page's second date
