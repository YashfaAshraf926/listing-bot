"""Sample content for the Printable Calendar: a realistic year for a busy US household.

Everything here is example text for the Sample file only; the Blank files have
empty lines instead. Names are generic, and no real people or places appear.
"""
from __future__ import annotations

# Calendar boxes: day of month -> plan (holidays are added by the calendar itself)
SAMPLE_PLANS = (
    {3: "Gym 7am", 9: "Dentist 9:30", 14: "Book club", 22: "Mom's birthday", 28: "Pay rent"},
    {4: "Team lunch", 11: "Car service", 14: "Dinner reservation", 20: "Yoga class", 26: "Pay rent"},
    {5: "Haircut 4pm", 12: "Parent meeting", 17: "Movie night", 24: "Pay rent", 29: "Spring cleaning"},
    {2: "Tax documents", 9: "Farmers market", 15: "File taxes", 22: "Plant garden", 27: "Pay rent"},
    {1: "Weekend trip", 8: "Mother's Day gift", 13: "Doctor 10am", 21: "Recital", 27: "Pay rent"},
    {4: "Swim lessons", 12: "BBQ with friends", 18: "Dad's gift", 23: "Vacation", 28: "Pay rent"},
    {2: "Road trip", 10: "Concert", 16: "Vet appointment", 21: "Beach day", 27: "Pay rent"},
    {3: "School supplies", 8: "Camping", 14: "Back to school", 22: "Date night", 27: "Pay rent"},
    {2: "Soccer practice", 10: "Bake sale", 17: "Anniversary", 23: "Car payment", 28: "Pay rent"},
    {1: "Flu shot", 9: "Pumpkin patch", 15: "Book club", 23: "Costume shopping", 27: "Pay rent"},
    {3: "Vote", 7: "Family photos", 13: "Grocery run", 20: "Host dinner", 27: "Pay rent"},
    {4: "Decorate", 9: "Gift shopping", 16: "Holiday party", 20: "Bake cookies", 27: "Pay rent"},
)

# Monthly planning pages: (3 goals, to-do list, a note)
MONTH_PLANS = (
    (("Walk 30 minutes a day", "Set up the yearly budget", "Read two books"),
     ("Book dentist check-up", "Cancel unused subscriptions", "Renew car registration",
      "Plan Mom's birthday dinner", "Order new planner refills", "Back up phone photos"),
     "Fresh start: keep evenings screen-free on weekdays."),
    (("Cook at home 5 nights a week", "Finish the online course", "Call Grandma every Sunday"),
     ("Car service on the 11th", "Book Valentine's dinner", "Clean out the hall closet",
      "Send thank-you cards", "Update emergency contacts"),
     "Short month: keep the weekends free for rest."),
    (("Start the spring garden plan", "Save $200 for summer trip", "Try one new recipe a week"),
     ("Haircut on the 5th", "Spring cleaning list", "Sign up for swim lessons",
      "Check smoke detector batteries", "Donate winter clothes"),
     "Clocks change this month: check the car clock too."),
    (("File taxes early", "Plant tomatoes and herbs", "Walk 10,000 steps 4 days a week"),
     ("Gather tax documents", "Book spring photos", "Fix the garden gate",
      "Buy seeds and soil", "Plan Easter brunch"),
     "Keep receipts in one folder for next year."),
    (("Plan the summer trip", "Declutter the garage", "Join the community run"),
     ("Mother's Day gift and card", "Doctor on the 13th", "Book campsite for August",
      "Recital outfit", "Wash the car"),
     "Long weekend: family picnic at the lake."),
    (("Swim twice a week", "Finish the photo album", "Save $300 for vacation"),
     ("Swim lessons start", "Father's Day gift", "Pack for vacation",
      "Hold the mail", "Water plan for the garden"),
     "Vacation week: out of office 23rd to 30th."),
    (("Read by the pool", "Plan a family road trip", "Drink more water"),
     ("Concert tickets", "Vet appointment on the 16th", "Book oil change",
      "Beach bag and sunscreen", "Fourth of July cookout list"),
     "Keep one weekend with nothing planned."),
    (("Back-to-school routine", "Meal-prep Sundays", "Camping trip"),
     ("School supplies list", "Book school check-ups", "Label lunch boxes",
      "Camping gear check", "Set up homework corner"),
     "First day of school: photo on the porch."),
    (("Run a 5K", "Organize family paperwork", "Learn a new skill"),
     ("Soccer practice schedule", "Bake sale treats", "Anniversary dinner booking",
      "Car payment on the 23rd", "Fall wardrobe swap"),
     "Anniversary on the 17th: babysitter booked."),
    (("Make Halloween costumes", "Plan holiday budget", "Get the flu shot"),
     ("Flu shots for everyone", "Pumpkin patch trip", "Costume shopping",
      "Clean gutters", "Book holiday flights"),
     "Start the holiday gift list early."),
    (("Host Thanksgiving dinner", "Finish holiday shopping", "Gratitude journal daily"),
     ("Vote on the 3rd", "Family photos on the 7th", "Thanksgiving grocery list",
      "Order the turkey", "Write holiday cards"),
     "Thanksgiving: 8 guests, kids' table in the den."),
    (("Enjoy the holidays slowly", "Give back to a local charity", "Plan next year's goals"),
     ("Decorate the house", "Wrap gifts", "Holiday party on the 16th",
      "Bake cookies with the kids", "Year-end photo backup"),
     "Celebrate the year: what went well?"),
)

HABITS = ("Walk 30 min", "Drink 8 glasses", "Read 20 pages", "No phone after 9")

BIRTHDAYS = {
    1: ("Jan 22 – Mom's birthday",), 2: ("Feb 8 – Liam turns 9",),
    3: ("Mar 15 – Grandpa Joe",), 4: ("Apr 3 – Aunt Rosa",),
    5: ("May 19 – Maya's birthday",), 6: ("Jun 12 – Dad's birthday",),
    7: ("Jul 30 – Cousin Ben",), 8: ("Aug 11 – Grandma Ellen",),
    9: ("Sep 17 – Our anniversary",), 10: ("Oct 5 – Ava turns 6",),
    11: ("Nov 21 – Uncle Dan",), 12: ("Dec 9 – Neighbor Sue",),
}

GOAL_AREAS = ("Health", "Home", "Work", "Money", "Family & Friends", "Fun & Learning")
SAMPLE_GOALS = {
    "Health": ("Walk 30 minutes a day", "Run a 5K in September"),
    "Home": ("Declutter one room a month", "Plant a vegetable garden"),
    "Work": ("Finish the online course", "Ask for a review in June"),
    "Money": ("Save $3,000 for emergencies", "Pay off the credit card"),
    "Family & Friends": ("Sunday calls with Grandma", "Monthly game night"),
    "Fun & Learning": ("Read 24 books", "Learn to make sourdough"),
}
WORD_OF_THE_YEAR = "Balance"
