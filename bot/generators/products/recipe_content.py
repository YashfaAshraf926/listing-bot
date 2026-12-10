"""Recipe Binder Kit: every section, page, card and sample recipe (one source of truth).

A 42-page printable recipe binder in 3 sizes (US Letter, A4, Half Letter) that is also an editable Google Slides
deck: cover, contents, how to use, recipe index, 8 colored section dividers, 6 recipe page styles, recipe cards
(4 x 6 and 5 x 7 in, lined and herb frame), recipe swap cards, kitchen gift tags, kitchen conversions,
substitutions and safe temperatures, weekly and monthly meal planners, grocery list, pantry inventory and
staples, freezer, spice and leftovers logs, baking log, recipes to try, notes, party menu, holiday planner,
guest list, binder spine + divider labels and a back cover.

The printables, the Slides deck and the listing images read these constants, so every count shown in the
images is the one in the files.
"""
from __future__ import annotations

from dataclasses import dataclass

PRODUCT_NAME = "Recipe Binder Kit"
STEM = "Recipe-Binder-Kit"
ART_FOLDER = "recipe-template"
MOTIFS = ("rolling_pin", "whisk", "bowl", "teapot", "measuring_cups", "pie", "cupcake", "herbs", "spoon", "lemon")

# --- design system (Rule 4: the product's own look) ------------------------------------------------------
# Warm farmhouse kitchen: cream paper, one soft pastel per section, Cormorant Garamond titles + Figtree text,
# the owner's watercolor still life, herb frame and kitchen motifs.
INK = "2F2A25"
MUTED = "766C62"
CREAM = "FCF8F1"
LINE = "CDBFAC"
ACCENT = "8C5A3C"            # warm brown for rules and numbers
FONTS = {"serif": {"semibold": "CormorantGaramond-SemiBold.ttf", "medium": "CormorantGaramond-Medium.ttf",
                   "italic": "CormorantGaramond-MediumItalic.ttf"},
         "sans": {"regular": "Figtree-Regular.ttf", "semibold": "Figtree-SemiBold.ttf"}}
SLIDES_FONTS = ("Cormorant Garamond", "Figtree")


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    tint: str          # the section's pastel
    deep: str          # its deep shade (titles, rules)
    motif: str
    note: str


SECTIONS = (
    Section("breakfast", "Breakfast", "F7EBC4", "7C6118", "teapot", "Pancakes, eggs, granola and slow Sunday mornings"),
    Section("soups", "Soups and Salads", "DFEAD6", "3E5C39", "herbs", "Bowls, broths and fresh greens"),
    Section("mains", "Main Dishes", "F4DCCF", "8E4429", "bowl", "Weeknight dinners and family favorites"),
    Section("sides", "Sides", "DCEDE4", "2E6450", "lemon", "Vegetables, grains and the dishes that round out a meal"),
    Section("breads", "Breads and Baking", "F2E5D0", "7F5A2E", "rolling_pin", "Loaves, biscuits, rolls and muffins"),
    Section("desserts", "Desserts", "F6DEE2", "8B4253", "pie", "Pies, cakes, cookies and sweet treats"),
    Section("drinks", "Drinks", "DDE8F1", "37607F", "measuring_cups", "Lemonade, cocoa, punch and party pitchers"),
    Section("gatherings", "Holidays and Gatherings", "EAE0EE", "5D4570", "cupcake", "Menus for the days you cook for a crowd"),
)
BY_SECTION = {s.key: s for s in SECTIONS}


@dataclass(frozen=True)
class Page:
    key: str
    kind: str
    title: str
    group: str          # contents group
    section: str = ""   # tint for the page (a section key) or ""

    @property
    def marker(self) -> str:
        return f"ZVRB:{self.key}:"


PAGES = (
    Page("cover", "cover", "Cover", "Start here"),
    Page("contents", "contents", "Contents", "Start here"),
    Page("how", "how", "How to Use", "Start here"),
    Page("index", "index", "Recipe Index", "Start here"),
    *(Page(f"divider-{s.key}", "divider", s.title, "Section dividers", s.key) for s in SECTIONS),
    Page("recipe-photo", "recipe_photo", "Recipe Page with Photo", "Recipe pages", "mains"),
    Page("recipe-classic", "recipe_classic", "Classic Recipe Page", "Recipe pages", "soups"),
    Page("recipe-family", "recipe_family", "Family Recipe Page", "Recipe pages", "desserts"),
    Page("recipe-story", "recipe_story", "Family Recipe Story", "Recipe pages", "gatherings"),
    Page("recipe-two", "recipe_two", "Two Recipes per Page", "Recipe pages", "breakfast"),
    Page("recipe-lined", "recipe_lined", "Lined Recipe Page", "Recipe pages", "sides"),
    Page("cards-4x6-lined", "cards", "Recipe Cards 4 x 6, Lined", "Cards and tags", "sides"),
    Page("cards-4x6-frame", "cards", "Recipe Cards 4 x 6, Herb Frame", "Cards and tags"),
    Page("cards-5x7-lined", "cards", "Recipe Cards 5 x 7, Lined", "Cards and tags", "breads"),
    Page("cards-5x7-frame", "cards", "Recipe Cards 5 x 7, Herb Frame", "Cards and tags"),
    Page("cards-swap", "cards", "Recipe Swap Cards", "Cards and tags", "desserts"),
    Page("gift-tags", "gift_tags", "Kitchen Gift Tags", "Cards and tags", "gatherings"),
    Page("conversions", "conversions", "Kitchen Conversions", "Kitchen guides", "drinks"),
    Page("substitutions", "substitutions", "Swaps and Safe Temps", "Kitchen guides", "sides"),
    Page("meal-plan", "meal_plan", "Weekly Meal Planner", "Planning pages", "soups"),
    Page("meal-month", "meal_month", "Monthly Meal Planner", "Planning pages", "breakfast"),
    Page("grocery", "grocery", "Grocery List", "Planning pages", "breakfast"),
    Page("pantry", "pantry", "Pantry Inventory", "Planning pages", "breads"),
    Page("staples", "staples", "Pantry Staples Checklist", "Planning pages", "mains"),
    Page("freezer", "freezer", "Freezer Inventory", "Planning pages", "drinks"),
    Page("spices", "spices", "Spice Inventory", "Planning pages", "mains"),
    Page("leftovers", "leftovers", "Leftovers Log", "Planning pages", "soups"),
    Page("baking", "baking", "Baking Log", "Planning pages", "breads"),
    Page("to-try", "to_try", "Recipes to Try", "Planning pages", "desserts"),
    Page("notes", "notes", "Kitchen Notes", "Planning pages", "mains"),
    Page("party", "party", "Party Menu Planner", "Holidays and gatherings", "gatherings"),
    Page("holiday", "holiday", "Holiday Planner", "Holidays and gatherings", "gatherings"),
    Page("guests", "guests", "Guest List", "Holidays and gatherings", "desserts"),
    Page("labels", "labels", "Spine and Divider Labels", "Binder extras"),
    Page("back", "back", "Back Cover", "Binder extras"),
)
BY_PAGE = {p.key: p for p in PAGES}


@dataclass(frozen=True)
class Card:
    key: str
    w: float
    h: float
    label: str

    @property
    def inches(self) -> str:
        return f"{self.w:g} x {self.h:g} in"


CARD_4X6 = Card("4x6", 6.0, 4.0, "4 x 6 in")
CARD_5X7 = Card("5x7", 7.0, 5.0, "5 x 7 in")
CARD_OF = {"cards-4x6-lined": CARD_4X6, "cards-4x6-frame": CARD_4X6, "cards-5x7-lined": CARD_5X7,
           "cards-5x7-frame": CARD_5X7, "cards-swap": CARD_4X6}
CARDS_PER_SHEET = 2                           # US Letter and A4; Half Letter prints one upright card per page
CARD_COUNT = len(CARD_OF) * CARDS_PER_SHEET
GIFT_TAG = Card("tag", 2.25, 3.5, "2.25 x 3.5 in")
GIFT_TAG_SMALL = Card("tag", 2.0, 3.1, "2 x 3.1 in")         # Half Letter
TAG_LINES = ("Made with Love", "Homemade", "Fresh from the Oven", "From Our Kitchen", "Baked with Love", "Enjoy")
TAG_MOTIFS = ("pie", "cupcake", "rolling_pin", "teapot", "whisk", "lemon")
BACK_MOTIFS = ("whisk", "bowl", "teapot", "pie", "lemon", "cupcake", "herbs", "measuring_cups", "spoon")
RECIPE_STYLES = sum(1 for p in PAGES if p.kind.startswith("recipe_"))
PLANNERS = sum(1 for p in PAGES if p.group in ("Kitchen guides", "Planning pages"))


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float
    h: float


LETTER = Paper("letter", "US Letter", 8.5, 11)
A4 = Paper("a4", "A4", 8.27, 11.69)
HALF = Paper("half", "Half Letter", 5.5, 8.5)
PAPERS = (LETTER, A4, HALF)
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 0.6, 0.62, 0.6


# --- kitchen guides (checked against USDA and standard baking references) ---------------------------------
VOLUME = (("1 tablespoon", "3 teaspoons", "15 ml"),
          ("1/4 cup", "4 tablespoons", "60 ml"),
          ("1/3 cup", "5 tbsp + 1 tsp", "80 ml"),
          ("1/2 cup", "8 tablespoons", "120 ml"),
          ("3/4 cup", "12 tablespoons", "180 ml"),
          ("1 cup", "16 tablespoons", "240 ml"),
          ("1 pint", "2 cups", "475 ml"),
          ("1 quart", "4 cups", "950 ml"),
          ("1 gallon", "16 cups", "3.8 liters"))
WEIGHT = (("1 ounce", "28 g"), ("4 ounces", "113 g"), ("8 ounces", "227 g"), ("1 pound", "454 g"),
          ("2.2 pounds", "1 kg"))
OVEN = (("250 °F", "120 °C"), ("300 °F", "150 °C"), ("325 °F", "165 °C"), ("350 °F", "175 °C"),
        ("375 °F", "190 °C"), ("400 °F", "200 °C"), ("425 °F", "220 °C"), ("450 °F", "230 °C"))
CUP_WEIGHTS = (("All-purpose flour", "120 g"), ("Granulated sugar", "200 g"), ("Brown sugar, packed", "213 g"),
               ("Powdered sugar", "113 g"), ("Butter", "227 g"), ("Rolled oats", "90 g"), ("Honey", "340 g"),
               ("Cocoa powder", "85 g"))
ABBREVIATIONS = (("tsp", "teaspoon"), ("tbsp", "tablespoon"), ("c", "cup"), ("oz", "ounce"), ("lb", "pound"),
                 ("pt", "pint"), ("qt", "quart"), ("g", "gram"), ("ml", "milliliter"))
SUBSTITUTIONS = (
    ("1 cup buttermilk", "1 tbsp lemon juice or white vinegar + milk to make 1 cup; rest 5 minutes"),
    ("1 tsp baking powder", "1/4 tsp baking soda + 1/2 tsp cream of tartar"),
    ("1 cup cake flour", "1 cup all-purpose flour, remove 2 tbsp, add 2 tbsp cornstarch"),
    ("1 egg (in baking)", "1 tbsp ground flaxseed + 3 tbsp water; rest 5 minutes"),
    ("1 cup sour cream", "1 cup plain Greek yogurt"),
    ("1 cup brown sugar", "1 cup granulated sugar + 1 tbsp molasses"),
    ("1 oz unsweetened chocolate", "3 tbsp cocoa powder + 1 tbsp butter or oil"),
    ("1 tbsp fresh herbs", "1 tsp dried herbs"),
)
SAFE_TEMPS = (("Poultry, whole or ground", "165 °F", "74 °C"),
              ("Ground beef, pork, lamb", "160 °F", "71 °C"),
              ("Beef, pork, lamb steaks, roasts, chops", "145 °F + 3 min rest", "63 °C"),
              ("Fish and shellfish", "145 °F", "63 °C"),
              ("Egg dishes", "160 °F", "71 °C"),
              ("Leftovers and casseroles", "165 °F", "74 °C"))
MEASURING_TIPS = ("Spoon flour into the cup and level it with a knife; scooping packs in too much.",
                  "Pack brown sugar firmly into the cup; it should hold its shape when turned out.",
                  "Read liquid measures at eye level, on a flat counter.")
STAPLES = ("All-purpose flour", "Bread flour", "Granulated sugar", "Brown sugar", "Powdered sugar", "Baking powder",
           "Baking soda", "Yeast", "Vanilla extract", "Cocoa powder", "Chocolate chips", "Rolled oats", "Rice",
           "Pasta", "Breadcrumbs", "Olive oil", "Vegetable oil", "White vinegar", "Soy sauce", "Honey",
           "Maple syrup", "Peanut butter", "Chicken broth", "Canned tomatoes", "Tomato paste", "Beans",
           "Coconut milk", "Tuna", "Salt", "Black pepper", "Garlic", "Onions", "Potatoes", "Eggs", "Butter",
           "Milk", "Cheese", "Lemons", "Coffee", "Tea")
SPICES = ("Allspice", "Basil", "Bay leaves", "Cardamom", "Cayenne", "Chili powder", "Cinnamon", "Cloves",
          "Coriander", "Cumin", "Curry powder", "Dill", "Garlic powder", "Ginger", "Italian seasoning",
          "Nutmeg", "Onion powder", "Oregano", "Paprika", "Smoked paprika", "Parsley", "Red pepper flakes",
          "Rosemary", "Sage", "Thyme", "Turmeric")
BINDER_TIPS = ("Slip your most-used recipes into sheet protectors so spills wipe right off.",
               "Print the dividers, cards and tags on cardstock so they last.",
               "Keep your Google Slides copy as the master: edit a recipe, then print the page again.",
               "Reprint the index, meal planners and grocery list as often as you need them.",
               "Add a pocket page in the back for clippings and handwritten cards.")
HOLIDAY_STEPS = ("Two weeks before", "One week before", "Two days before", "The day before", "On the day")
GROCERY_AISLES = ("Produce", "Meat and Seafood", "Dairy and Eggs", "Bakery", "Pantry", "Frozen", "Spices", "Other")
PANTRY_GROUPS = ("Baking", "Grains and Pasta", "Cans and Jars", "Oils and Vinegars", "Spices", "Snacks")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


# --- sample (the listing images) and blank guidance --------------------------------------------------------
@dataclass(frozen=True)
class Recipe:
    title: str
    serves: str
    prep: str
    cook: str
    ingredients: tuple[str, ...]
    steps: tuple[str, ...]
    notes: str = ""
    source: str = ""
    story: str = ""


ROAST_CHICKEN = Recipe(
    "Lemon Herb Roast Chicken", "4 to 6", "20 min", "1 hr 20 min",
    ("1 whole chicken, about 4 lb", "2 tbsp butter, softened", "1 lemon, halved", "4 garlic cloves, smashed",
     "1 tbsp fresh thyme leaves", "1 tsp chopped rosemary", "1 1/2 tsp kosher salt", "1/2 tsp black pepper",
     "1 lb baby potatoes, halved"),
    ("Heat the oven to 425 °F. Pat the chicken dry.",
     "Rub the butter, thyme, rosemary, salt and pepper all over and under the skin.",
     "Put the lemon halves and garlic inside the chicken. Tie the legs.",
     "Set the chicken on the potatoes in a roasting pan.",
     "Roast 75 to 90 minutes, until the thickest part of the thigh reads 165 °F.",
     "Rest 15 minutes before carving. Spoon the pan juices over the potatoes."),
    "Dry brine overnight for extra crisp skin.")
TOMATO_SOUP = Recipe(
    "Creamy Tomato Basil Soup", "4", "10 min", "30 min",
    ("2 tbsp olive oil", "1 yellow onion, diced", "3 garlic cloves, minced", "2 cans (28 oz) whole tomatoes",
     "2 cups vegetable broth", "1/2 cup heavy cream", "1 cup fresh basil leaves", "1 tsp sugar",
     "Salt and pepper to taste"),
    ("Warm the oil in a large pot over medium heat. Cook the onion 6 minutes.",
     "Add the garlic and cook 1 minute.",
     "Add the tomatoes, broth and sugar. Simmer 20 minutes.",
     "Add the basil and blend until smooth.",
     "Stir in the cream. Season with salt and pepper."),
    "Serve with grilled cheese on sourdough.")
APPLE_CRUMBLE = Recipe(
    "Grandma Ruth's Apple Crumble", "8", "20 min", "45 min",
    ("6 tart apples, peeled and sliced", "1/4 cup granulated sugar", "1 tsp cinnamon", "1 tbsp lemon juice",
     "1 cup all-purpose flour", "3/4 cup brown sugar, packed", "3/4 cup rolled oats", "1/2 cup cold butter, cubed"),
    ("Heat the oven to 350 °F. Butter a 9 x 13 in dish.",
     "Toss the apples with the sugar, cinnamon and lemon juice. Spread in the dish.",
     "Rub the flour, brown sugar, oats and butter together until crumbly.",
     "Scatter the topping over the apples.",
     "Bake 45 minutes, until golden and bubbling."),
    "Best warm with vanilla ice cream.", "Grandma",
    "Every fall we picked apples at the Miller orchard, and Grandma baked this the same night. "
    "The kitchen smelled of cinnamon for days.")
PANCAKES = Recipe(
    "Buttermilk Pancakes", "4", "10 min", "15 min",
    ("2 cups all-purpose flour", "2 tbsp sugar", "2 tsp baking powder", "1/2 tsp baking soda",
     "2 cups buttermilk", "2 eggs", "3 tbsp melted butter"),
    ("Whisk the dry ingredients. Whisk the wet ones in another bowl.",
     "Stir together until just combined; small lumps are fine.",
     "Cook 1/4 cup scoops on a buttered griddle, 2 minutes a side."),
    "Add blueberries after you pour the batter.")
LEMONADE = Recipe(
    "Honey Mint Lemonade", "6", "10 min", "5 min",
    ("1 cup fresh lemon juice", "1/2 cup honey", "1/2 cup hot water", "5 cups cold water", "1 handful fresh mint"),
    ("Stir the honey into the hot water until it dissolves.",
     "Add the lemon juice and cold water. Chill.",
     "Serve over ice with mint."))
GREEN_BEANS = Recipe(
    "Garlic Butter Green Beans", "4", "5 min", "10 min",
    ("1 lb green beans, trimmed", "2 tbsp butter", "3 garlic cloves, sliced", "Pinch of salt", "Squeeze of lemon"),
    ("Boil the beans 4 minutes. Drain.", "Melt the butter, add the garlic, cook 1 minute.",
     "Toss the beans in the butter. Finish with salt and lemon."))
COOKIES = Recipe(
    "Brown Butter Chocolate Chip Cookies", "24 cookies", "20 min", "11 min",
    ("1 cup butter, browned and cooled", "1 cup brown sugar, packed", "1/2 cup sugar", "2 eggs", "2 tsp vanilla",
     "2 3/4 cups all-purpose flour", "1 tsp baking soda", "1 tsp salt", "2 cups chocolate chips"),
    ("Heat the oven to 350 °F.", "Beat the butter and sugars, then the eggs and vanilla.",
     "Mix in the dry ingredients and the chips.", "Bake 2 tbsp scoops 10 to 12 minutes."))

SAMPLE_RECIPES = {"recipe-photo": ROAST_CHICKEN, "recipe-classic": TOMATO_SOUP, "recipe-family": APPLE_CRUMBLE,
                  "recipe-two": (PANCAKES, LEMONADE), "cards-4x6-lined": (GREEN_BEANS, None),
                  "cards-5x7-lined": (COOKIES, None), "cards-swap": (LEMONADE, None)}
SAMPLE_STORY = ("Grandma Ruth's Apple Crumble", "Grandma Ruth Miller", "Every October, after apple picking",
                "She never measured the cinnamon. She said you add it until the kitchen smells like fall. We made it "
                "together every year at the Miller orchard, and now I make it with my own kids.")
SAMPLE_BAKING = (("Nov 2", "Brown butter chocolate chip cookies", "350 °F", "11 min",
                  "Chilled the dough 1 hour: thicker and chewier. Keep it."),
                 ("Nov 9", "Sourdough focaccia", "425 °F", "22 min", "Needs more salt on top."))
SAMPLE_FREEZER = (("Chicken broth", "Nov 1", "4 qt", "Feb 1"), ("Apple crumble", "Nov 5", "1 pan", "Jan 5"),
                  ("Turkey chili", "Nov 12", "6 cups", "Feb 12"))
SAMPLE_GUESTS = (("Aunt May", "Yes", "Vegetarian", "Green beans"), ("Tom and Sarah", "Yes", "Nut-free", "Rolls"),
                 ("Grandpa Joe", "Yes", "Low salt", "Pecan pie"))
SAMPLE_INDEX = (("Lemon Herb Roast Chicken", "Main Dishes", "12"), ("Creamy Tomato Basil Soup", "Soups and Salads", "13"),
                ("Grandma Ruth's Apple Crumble", "Desserts", "14"), ("Buttermilk Pancakes", "Breakfast", "15"),
                ("Honey Mint Lemonade", "Drinks", "15"), ("Garlic Butter Green Beans", "Sides", "16"),
                ("Brown Butter Chocolate Chip Cookies", "Desserts", "18"))
SAMPLE_MEALS = {"Monday": ("Overnight oats", "Tomato soup + grilled cheese", "Sheet pan chicken fajitas"),
                "Tuesday": ("Yogurt + berries", "Leftover fajita bowls", "Spaghetti and meatballs"),
                "Wednesday": ("Buttermilk pancakes", "Turkey wraps", "Lemon herb roast chicken"),
                "Thursday": ("Eggs + toast", "Chicken salad", "Taco night"),
                "Friday": ("Smoothies", "Lunch out", "Homemade pizza")}
SAMPLE_GROCERY = {"Produce": ("Lemons (4)", "Fresh basil", "Baby potatoes", "Green beans"),
                  "Meat and Seafood": ("Whole chicken", "Ground beef"),
                  "Dairy and Eggs": ("Buttermilk", "Eggs (1 doz)", "Heavy cream"),
                  "Pantry": ("Whole tomatoes (2 cans)", "Honey")}
SAMPLE_TO_TRY = (("Sourdough focaccia", "Aunt May's blog", "Breads"), ("Chicken tortilla soup", "Library cookbook", "Soups"),
                 ("Lemon bars", "Sarah at work", "Desserts"))
SAMPLE_PARTY = ("Thanksgiving 2026", "Nov 26", "12 guests",
                (("Starters", "Cheese board, spiced nuts"), ("Main", "Herb roast turkey"),
                 ("Sides", "Garlic green beans, mashed potatoes, stuffing"), ("Dessert", "Apple crumble, pumpkin pie"),
                 ("Drinks", "Cider, honey mint lemonade")))
LABEL_SIZES = (("1 in binder", 1.0), ("1.5 in binder", 1.5), ("2 in binder", 2.0))
