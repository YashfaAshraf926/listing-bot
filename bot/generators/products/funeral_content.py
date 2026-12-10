"""Page content of the Funeral Planner (End of Life Planner).

Every page is defined here as a list of blocks; funeral.py lays them out and the template draws them.
Block helpers:
  F(labels, cols)    field grid: a label over a writing line (a typeable field in the digital PDF)
  T(columns, rows)   table; rows=None fills the page to the footer. "?Done" = a checkbox column,
                     "Name:3" = column weight 3. pre= prints fixed first-column text (e.g. task lists)
  CARD(fields, n)    n record cards (e.g. 3 bank accounts) that share the page height
  CH(label, options) a line of checkbox choices
  C(items, cols)     a checklist
  L(label, rows)     lined writing area; rows=None fills the page
  GRID(label)        dot grid that fills the page (notes)
  H(text)            a small heading inside the page
  N(text)            a calm note box (safety notes, how-to tips)

Rows that fill the page are computed in the browser for each paper size, so US Letter, A4 and A5 are
all full without overflow. LEGAL_NOTE is printed on the welcome page and on every will / legal page.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LEGAL_NOTE = ("This planner is not a legal document and not legal advice. It does not replace a will, trust, "
              "power of attorney or advance directive. Laws vary by state and country: review your plans with "
              "a qualified local attorney.")
PASSWORD_NOTE = ("Write hints, not full passwords: a clue only you and your trusted person understand. "
                 "Keep this binder in a secure, private place, and tell one trusted person where it is.")
TIP_ID = "For ID numbers, note only the last 4 digits and where the card or document is kept."


# --- blocks ----------------------------------------------------------------------------------------

def _field(label):
    if isinstance(label, tuple):
        return {"label": label[0], "span": label[1]}
    return {"label": label, "span": 1}


def F(*labels, cols: int = 2) -> dict:
    return {"k": "fields", "cols": cols, "items": [_field(x) for x in labels]}


def _col(spec: str) -> dict:
    check = spec.startswith("?")
    name, _, weight = spec.lstrip("?").partition(":")
    return {"label": name, "w": float(weight or (0.7 if check else 2)), "check": check}


def T(*columns: str, rows: int | None = None, pre: tuple[str, ...] = ()) -> dict:
    return {"k": "table", "cols": [_col(c) for c in columns], "rows": rows, "pre": list(pre)}


def CARD(*labels, n: int = 2, cols: int = 2, title: str = "") -> dict:
    return {"k": "cards", "n": n, "cols": cols, "title": title, "items": [_field(x) for x in labels]}


def CH(label: str, *options: str) -> dict:
    return {"k": "choice", "label": label, "options": list(options)}


def C(*items: str, cols: int = 2) -> dict:
    return {"k": "checks", "items": list(items), "cols": cols}


def L(label: str = "", rows: int | None = None) -> dict:
    return {"k": "lines", "label": label, "rows": rows}


def GRID(label: str = "") -> dict:
    return {"k": "grid", "label": label}


def H(text: str) -> dict:
    return {"k": "head", "text": text}


def N(text: str) -> dict:
    return {"k": "note", "text": text}


def fills(block: dict) -> bool:
    """True if the block grows to the footer (the page then has no empty area)."""
    return (block["k"] in ("table", "lines") and block["rows"] is None) or block["k"] in ("cards", "grid")


# --- pages and sections ----------------------------------------------------------------------------

@dataclass(frozen=True)
class PageDef:
    id: str
    title: str
    intro: str
    blocks: tuple[dict, ...]
    copies: int = 1
    legal: bool = False


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    tab: str                          # short label on the digital side tabs
    icon: str                         # icon name (funeral template macros)
    intro: str
    pages: tuple[PageDef, ...] = field(default_factory=tuple)

    @property
    def page_count(self) -> int:
        return sum(p.copies for p in self.pages)


def P(id: str, title: str, intro: str, *blocks: dict, copies: int = 1, legal: bool = False) -> PageDef:
    return PageDef(id, title, intro, tuple(blocks), copies, legal)


ACCOUNT_LIST = ("Account:3", "Institution:2.4", "Last 4 digits:1.4", "Where statements are:2.4")

SECTIONS: tuple[Section, ...] = (
    Section("personal", "Personal Information", "Personal", "user",
            "The basic facts about you that your family will be asked for first.", (
        P("about", "About Me", "The details on official forms, all in one place.",
          F("Full legal name", "Name I go by", "Date of birth", "Place of birth", ("Home address", 2),
            "Mobile phone", "Email", "Citizenship", "Marital status", "Social Security no. (last 4)",
            "Where my card is kept", "Driver's license (last 4)", "Passport (last 4)"),
          N(TIP_ID), L("Other names I have used (maiden name, nicknames) and notes")),
        P("family", "My Family", "Partner, parents and siblings.",
          H("Spouse or partner"), F("Name", "Date of marriage", "Phone", "Email", cols=2),
          H("Parents"), T("Name:3", "Living?:1.2", "Phone:2", "Address:3", rows=2),
          H("Brothers and sisters"), T("Name:3", "Phone:2", "Email:2.4", "Address:3")),
        P("children", "My Children", "Two children per page; use the second copy for more.",
          CARD("Full name", "Date of birth", "Phone", "Email", ("Address", 2), "Partner / spouse",
               "Their children", n=2, title="Child"), copies=2),
        P("family-tree", "My Family Tree", "Names and dates across the generations.",
          H("Grandparents"), T("Side:1.4", "Grandfather:3", "Grandmother:3", "Hometown:2.4",
                               rows=2, pre=("Father's side", "Mother's side")),
          H("Grandchildren and great-grandchildren"), T("Name:3", "Parent:2.4", "Birthday:1.6", "Notes:3")),
        P("life-history", "Education and Service", "Facts for an obituary and for official records.",
          H("Education"), T("School:3.4", "City:2", "Years:1.4", "Degree / diploma:2.4", rows=5),
          H("Military service"), F("Branch", "Service number (last 4)", "Dates of service", "Rank at discharge",
                                   "Discharge papers (DD214) kept at", "Veteran benefits / VA contact"),
          L("Honors, awards and achievements")),
        P("places", "Places I Have Lived", "Helpful for records, stories and the obituary.",
          T("Address:4.4", "City / state:2.4", "From:1.2", "To:1.2")),
        P("faith", "Faith and Community", "Groups that matter to me and should hear the news.",
          F("Faith / spiritual community", "Leader / contact", "Phone", "Address"),
          H("Clubs, groups and memberships"), T("Organization:3.4", "Contact:2.4", "Phone:2", "Notify?:1")),
        P("important-dates", "Important Dates", "Birthdays, anniversaries and dates to remember.",
          T("Date:1.6", "Occasion:3", "Person:3", "Notes:2.4")),
        P("life-story", "My Life Story", "A few lines on each prompt: where I grew up, turning points, what I am proud of.",
          L("In my own words")),
    )),
    Section("contacts", "Contacts", "Contacts", "book",
            "Who should be called, and how to reach them.", (
        P("emergency-contacts", "Emergency Contacts", "Call these people first.",
          T("Name:3", "Relationship:2", "Phone:2", "Alt. phone:2", "Email:2.6")),
        P("family-contacts", "Family Contacts", "Relatives to call or write to.",
          T("Name:3", "Relationship:2", "Phone:2", "Email:2.6", "City:1.8"), copies=2),
        P("friend-contacts", "Friends", "Friends who would want to know.",
          T("Name:3", "How we know each other:2.6", "Phone:2", "Email:2.6"), copies=2),
        P("professionals", "Professional Contacts", "The people who handle my affairs.",
          T("Role:2.4", "Name:3", "Firm:2.4", "Phone:2", rows=None,
            pre=("Attorney", "Executor", "Accountant / tax", "Financial advisor", "Insurance agent", "Banker",
                 "Primary doctor", "Funeral home", "Clergy / officiant", "Employer / HR", "Landlord / HOA",
                 "Trusted helper"))),
        P("neighbors", "Neighbors and Helpers", "People nearby who know my home, pets or routine.",
          T("Name:3", "Helps with:2.6", "Phone:2", "Has a key?:1.2")),
    )),
    Section("medical", "Medical Information", "Medical", "heart",
            "Health facts for doctors, caregivers and family.", (
        P("medical-overview", "Medical Overview", "The one page to hand to a doctor or paramedic.",
          F("Blood type", "Height / weight", "Primary doctor", "Doctor's phone", "Preferred hospital", "Pharmacy",
            "Health insurance", "Insurance card kept at", "Organ donor?", "Advance directive kept at"),
          H("Allergies"), L(rows=2), H("Ongoing conditions"), L()),
        P("doctors", "Doctors and Specialists", "Everyone involved in my care.",
          T("Name:3", "Specialty:2.4", "Phone:2", "Address / clinic:3.2")),
        P("medications", "Current Medications", "Keep this up to date; bring it to appointments.",
          T("Medication:3", "Dose:1.4", "When I take it:2", "For:2", "Prescribed by:2"), copies=2),
        P("conditions", "Conditions and Allergies", "Diagnoses and reactions, with dates.",
          H("Conditions"), T("Condition:3.4", "Since:1.4", "Treated by:2.4", "Notes:3", rows=7),
          H("Allergies and reactions"), T("Allergy to:3", "Reaction:3", "Severity:1.6", "Notes:3")),
        P("surgeries", "Surgeries and Hospital Stays", "Procedures and hospital visits.",
          T("Date:1.4", "Procedure / reason:4", "Hospital:2.6", "Doctor:2.4")),
        P("vaccines", "Vaccination Record", "Shots and boosters with dates.",
          T("Vaccine:3", "Date:1.6", "Dose / booster:1.8", "Where given:3")),
        P("family-history", "Family Medical History", "Conditions that run in the family.",
          T("Relative:2.4", "Condition:3.6", "Age at diagnosis:1.6", "Notes:3",
            pre=("Mother", "Father", "Grandmother", "Grandfather", "Sister", "Brother"))),
        P("appointments", "Medical Appointment Log", "Visits, results and next steps.",
          T("Date:1.4", "Doctor:2.4", "Reason:3", "Results / next steps:4"), copies=2),
        P("devices", "Medical Equipment and Devices", "Implants, aids and the companies that support them.",
          T("Device:3", "Model / serial:2.4", "Supplier:2.4", "Phone:2", rows=6),
          H("Notes for caregivers"), L()),
        P("medical-notes", "Medical Notes", "Questions for the doctor, symptoms, changes.", L()),
    )),
    Section("care", "Care Preferences", "Care", "hand",
            "How I would like to be cared for if I cannot speak for myself.", (
        P("care-wishes", "My Care Preferences", "So the people caring for me know what matters to me.",
          CH("I would prefer to be cared for", "At home", "With family", "Assisted living", "Hospice", "No preference"),
          CH("Visitors", "Everyone welcome", "Close family only", "Ask me first"),
          CH("Spiritual care", "Yes, please", "No, thank you", "Ask me"),
          H("Things that comfort me (music, readings, scents, people)"), L(rows=4),
          H("Things I do not want"), L()),
        P("health-decisions", "Healthcare Decisions", "Who decides, and where my documents are.",
          F("Healthcare agent / proxy", "Agent's phone", "Backup agent", "Backup's phone",
            "Advance directive / living will kept at", "Date signed", "DNR / POLST on file?", "Kept at",
            "Organ and tissue donation", "Registered with"),
          H("My wishes about life support, pain relief and comfort care"), L(), legal=True),
        P("daily-comforts", "My Daily Routine", "Small things that help me feel at home.",
          F("I wake up around", "I go to bed around", "Favorite foods", "Foods I avoid", "Favorite music",
            "Favorite shows / books"),
          H("A normal day for me"), L()),
    )),
    Section("insurance", "Insurance", "Insurance", "shield",
            "Policies to claim or cancel, and who to call.", (
        P("life-insurance", "Life Insurance", "One card per policy.",
          CARD("Company", "Policy number (last 4)", "Insured person", "Death benefit", "Beneficiaries",
               "Agent / phone", ("Policy kept at", 2), n=2, title="Policy"), copies=2),
        P("health-insurance", "Health and Medicare", "Medical, dental, vision and Medicare plans.",
          CARD("Plan / company", "Member ID (last 4)", "Group number", "Phone", ("Card kept at", 2),
               n=3, title="Plan")),
        P("home-insurance", "Home or Renters Insurance", "Property, liability and flood policies.",
          CARD("Company", "Policy number (last 4)", "Property covered", "Renewal date", "Agent / phone",
               "Policy kept at", n=2, title="Policy")),
        P("auto-insurance", "Auto Insurance", "Cars, motorcycles, boats and RVs.",
          CARD("Company", "Policy number (last 4)", "Vehicles covered", "Renewal date", "Agent / phone",
               "Policy kept at", n=2, title="Policy")),
        P("ltc-insurance", "Long-Term Care and Disability", "Care, disability and accident policies.",
          CARD("Company", "Policy number (last 4)", "Type of cover", "Benefit", "Agent / phone",
               "Policy kept at", n=2, title="Policy")),
        P("other-insurance", "Other Policies", "Funeral, pet, travel, umbrella and any other cover.",
          T("Type:2.4", "Company:2.6", "Policy (last 4):1.8", "Phone:2", "Kept at:2.4")),
    )),
    Section("financial", "Financial Information", "Finances", "coins",
            "Accounts, income and debts, so nothing is missed or lost.", (
        P("money-overview", "Financial Overview", "A summary of where everything is.",
          F("Main bank", "Financial advisor", "Accountant", "Tax returns kept at", "Safe deposit box at",
            "Box key kept at", "Login hints kept at", "Statements arrive by"),
          H("Things my family should know about my finances"), L()),
        P("bank-accounts", "Bank Accounts", "Checking, savings, CDs and money market accounts.",
          CARD("Bank", "Account type", "Account (last 4)", "Joint owner / POD", "Online access?", "Phone",
               n=3, title="Account"), copies=2),
        P("credit-cards", "Credit Cards", "Cards to pay off and close.",
          T("Card:2.6", "Issuer:2.4", "Last 4:1.2", "Phone:2", "Auto-pay?:1.2", "Notes:2")),
        P("investments", "Investment Accounts", "Brokerage accounts, stocks, bonds and funds.",
          CARD("Firm", "Account type", "Account (last 4)", "Advisor / phone", "Beneficiary", "Statements kept at",
               n=3, title="Account"), copies=2),
        P("retirement", "Retirement Accounts", "401(k), IRA, 403(b) and annuities.",
          CARD("Provider", "Plan type", "Account (last 4)", "Beneficiary", "Phone", "Statements kept at",
               n=3, title="Account"), copies=2),
        P("pensions", "Income Sources", "Social Security, pensions, rental and other income.",
          T("Source:3", "Paid by:2.6", "Amount:1.6", "How often:1.6", "Deposited to:2.4")),
        P("debts", "Loans and Debts", "What I owe and to whom.",
          T("Lender:2.6", "Type:2", "Account (last 4):1.6", "Balance:1.6", "Payment:1.6", "Due day:1.2")),
        P("mortgage", "Mortgage and Home Loans", "Mortgages, home equity loans and lines of credit.",
          CARD("Lender", "Property", "Loan (last 4)", "Monthly payment", "Payment due day", "Phone",
               ("Documents kept at", 2), n=2, title="Loan")),
        P("money-owed", "Money Owed to Me", "Loans I have made and money still due to me.",
          T("Who owes:3", "Amount:1.6", "Date:1.4", "Paperwork kept at:2.6", "Forgive?:1.2")),
        P("beneficiaries", "Beneficiary Summary", "Who is named on each account and policy.",
          T("Account / policy:3.4", "Primary beneficiary:3", "Share:1.2", "Backup beneficiary:3")),
        P("net-worth", "Net Worth Snapshot", "A quick picture of assets and debts. Update once a year.",
          H("What I own"), T("Asset:4", "Value:2", "Date:1.6", rows=7),
          H("What I owe"), T("Debt:4", "Balance:2", "Date:1.6")),
        P("taxes", "Taxes", "Information my executor will need for final tax returns.",
          F("Tax preparer", "Phone", "Returns kept at (years)", "Last year filed", "Property tax due dates",
            "Estimated tax payments?"),
          H("Notes"), L()),
        P("safe-deposit", "Safe Deposit Box and Safe", "What is stored, and how to get in.",
          F("Bank / branch", "Box number", "Key kept at", "Who else has access", "Home safe location",
            "Combination hint"),
          H("Contents"), T("Item:4.4", "Notes:4")),
    )),
    Section("household", "Household Expenses", "Household", "house",
            "Bills and how the house runs, so nothing gets shut off.", (
        P("expenses", "Monthly Household Expenses", "Bills, amounts and how each is paid.",
          T("Bill:2.6", "Company:2.4", "Amount:1.4", "Due day:1.2", "Paid by:2", "?Auto:0.9"), copies=2),
        P("utilities", "Utilities and Services", "Account details for each service at home.",
          T("Service:2.2", "Company:2.4", "Account (last 4):1.6", "Phone:2", "Notes:2.4",
            pre=("Electricity", "Gas / heating", "Water / sewer", "Trash / recycling", "Internet", "Phone",
                 "TV / streaming", "Security system", "Lawn / snow", "Cleaning"))),
        P("subscriptions", "Subscriptions and Memberships", "To cancel or transfer.",
          T("Service:2.8", "Cost:1.4", "Renews:1.6", "Paid with:2", "?Cancel:1"), copies=2),
        P("home-services", "Home Maintenance Contacts", "People I trust to work on the house.",
          T("Service:2.4", "Name / company:3", "Phone:2", "Last visit:1.6",
            pre=("Plumber", "Electrician", "Heating / AC", "Handyman", "Roofer", "Pest control", "Appliance repair",
                 "Locksmith"))),
        P("house-guide", "How the House Works", "What someone stepping in will need to know.",
          F("Water shut-off", "Breaker box", "Gas shut-off", "Thermostat / filter", "Trash and recycling day",
            "Wi-Fi details kept at", "Alarm code hint", "Spare keys with", "Mail / packages", "Garage / gate"),
          H("Other notes"), L()),
        P("dependents", "Dependent Care", "Instructions for children or adults who rely on me.",
          F("Name", "Usual caregiver", "School / day program", "Phone", "Daily routine notes", "Medical needs"),
          H("Who should step in, and how"), L()),
        P("annual-expenses", "Yearly and Seasonal Expenses", "Bills that come once or twice a year.",
          T("Expense:3", "Paid to:2.6", "Amount:1.4", "Month due:1.6", "?Paid:0.9",
            pre=("Property tax", "Home insurance", "Car registration", "Car insurance", "Life insurance",
                 "HOA dues", "Furnace / AC service", "Memberships"))),
        P("payment-calendar", "Bill Calendar", "Which bills are due each month.",
          T("Month:1.6", "Bills due:5", "Total:1.4", rows=12,
            pre=("January", "February", "March", "April", "May", "June", "July", "August", "September",
                 "October", "November", "December")),
          H("Notes"), L()),
    )),
    Section("property", "Property and Assets", "Property", "key",
            "What I own, where it is and who it should go to.", (
        P("real-estate", "Real Estate", "Homes, land and rental property.",
          CARD("Address", "Owned with", "Deed kept at", "Mortgage with", "Property tax due", "Insurance",
               n=2, title="Property"), copies=2),
        P("valuables", "Valuables and Heirlooms", "Items with money or family value.",
          T("Item:3", "Where it is:2.4", "Value:1.4", "Story / notes:2.6", "For:2"), copies=2),
        P("inventory", "Home Contents Inventory", "Room by room, for insurance and the estate.",
          T("Room:1.8", "Item:3", "Year bought:1.4", "Value:1.4", "Receipt / photo:2"), copies=2),
        P("storage", "Storage and Other Places", "Storage units, lockers and items kept elsewhere.",
          CARD("Place", "Address", "Unit / locker", "Access code hint", "Rent / due", "Key kept at",
               ("What is stored there", 2), n=2, title="Location")),
        P("collections", "Collections", "Coins, art, stamps, books, tools and more.",
          T("Collection:3", "Approx. value:1.8", "Appraised by:2.4", "Who should receive it:3")),
        P("belongings-wishes", "My Wishes for My Belongings", "How I would like my things shared.",
          CH("Sharing my things", "As listed in my will", "Family takes turns choosing", "Executor decides"),
          CH("Clothes and household items", "Donate", "Family first, then donate", "Sell"),
          H("Special requests"), L()),
        P("donate-destroy", "Items to Donate or Destroy", "Things that should not simply be kept.",
          H("To donate"), T("Item:3.6", "Give to:3.2", "Notes:2.6", rows=6),
          H("To destroy or delete without reading"), T("Item:3.6", "Where it is:3.2", "Notes:2.6")),
    )),
    Section("vehicles", "Vehicles", "Vehicles", "car",
            "Cars and other vehicles: titles, loans and upkeep.", (
        P("vehicle-info", "Vehicle Information", "One card per vehicle.",
          CARD("Make / model / year", "Color", "License plate", "VIN (last 6)", "Title kept at", "Loan / lease with",
               "Registration renews", "Spare key at", n=2, title="Vehicle"), copies=2),
        P("vehicle-log", "Vehicle Maintenance Log", "Service history and next service.",
          T("Date:1.4", "Vehicle:2", "Mileage:1.4", "Service:3.4", "Shop:2.4"), copies=2),
        P("vehicle-renewals", "Registrations and Renewals", "Dates to keep vehicles legal on the road.",
          T("Vehicle:2.6", "Item:2.6", "Due:1.4", "Cost:1.4", "?Done:0.9",
            pre=("Registration", "Inspection / emissions", "Insurance", "Roadside service", "Driver's license"))),
        P("other-vehicles", "Other Vehicles", "Boats, RVs, motorcycles, trailers and golf carts.",
          T("Vehicle:3", "Registration / ID:2.4", "Kept at:2.4", "Title kept at:2.4")),
    )),
    Section("business", "Business Information", "Business", "briefcase",
            "If I own or run a business: who to call and what to do.", (
        P("business-profile", "Business Profile", "One page per business.",
          F("Business name", "Type (LLC, sole prop...)", "Ownership share", "EIN (last 4)", ("Address", 2), "Phone",
            "Website", "Registered agent", "Business bank"),
          H("What the business does"), L(), copies=2),
        P("business-people", "Partners and Key People", "Co-owners, staff and advisors.",
          T("Name:3", "Role:2.4", "Phone:2", "Email:2.8")),
        P("business-accounts", "Business Accounts", "Bank, payment, payroll and software accounts.",
          T("Account:3", "Provider:2.4", "Last 4:1.2", "Who has access:2.6")),
        P("business-succession", "Business Succession Wishes", "What should happen to the business.",
          CH("My wish", "Sell it", "Pass it on", "Close it", "Partners decide"),
          F("Buy-sell agreement kept at", "Successor / buyer", "Business attorney", "Phone"),
          H("Instructions"), L(), legal=True),
        P("business-documents", "Key Business Documents", "Where the important papers are.",
          T("Document:3.6", "Kept at:3.2", "Notes:2.6",
            pre=("Operating agreement", "Articles / licenses", "Tax returns", "Leases", "Contracts", "Insurance",
                 "Loans"))),
        P("suppliers", "Suppliers and Clients", "Who to tell about any change.",
          T("Name:3", "Supplier / client:2", "Contact:2.4", "Phone:2")),
    )),
    Section("employment", "Employment", "Work", "badge",
            "Work history and the benefits that may pay out.", (
        P("current-job", "Current Employment", "My employer and what they need to know.",
          F("Employer", "Job title", "Start date", "HR contact", "HR phone", "Employee ID (last 4)",
            ("Address", 2), "Final paycheck to", "Unused vacation pay?"),
          H("Notes"), L()),
        P("benefits", "Employer Benefits", "Group life insurance, pensions and stock plans.",
          T("Benefit:3", "Provider:2.4", "Contact / phone:2.6", "Beneficiary:2.4",
            pre=("Group life insurance", "401(k) / 403(b)", "Pension", "Stock / options", "Health savings",
                 "Disability"))),
        P("past-jobs", "Past Employment", "Earlier employers (pensions and old retirement plans).",
          T("Employer:3", "Title:2.4", "Years:1.4", "Pension / plan left there?:3")),
        P("licenses", "Licenses and Memberships", "Professional licenses, unions and associations.",
          T("License / membership:3.4", "Number (last 4):1.8", "Renews:1.4", "Cancel / notify:2.6")),
    )),
    Section("documents", "Important Documents", "Documents", "folder",
            "Where every important paper is kept.", (
        P("document-map", "Where to Find My Documents", "Tick what you have and say exactly where it is.",
          T("?Have:0.9", "Document:3", "Where it is kept:3.4", "Notes:2.2",
            pre=("Will", "Trust documents", "Power of attorney (financial)", "Healthcare power of attorney",
                 "Advance directive / living will", "Birth certificate", "Marriage / divorce papers",
                 "Social Security card", "Passport", "Driver's license", "Military discharge (DD214)",
                 "Deeds and titles", "Vehicle titles", "Insurance policies", "Tax returns", "Bank statements",
                 "Retirement statements", "Funeral pre-arrangement", "Cemetery deed", "Adoption papers",
                 "Citizenship papers"))),
        P("document-map-2", "Where to Find My Documents (continued)", "Other papers and where they are.",
          T("?Have:0.9", "Document:3", "Where it is kept:3.4", "Notes:2.2",
            pre=("Loan papers", "Business documents", "Medical records", "Pet records", "Warranties / receipts",
                 "Keys and combinations", "Photos and albums", "Letters to loved ones"))),
        P("will", "My Will", "Facts about my will. Keep the signed original safe.",
          F("Do I have a will?", "Date signed", "Original kept at", "Copies with", "Attorney who prepared it",
            "Attorney's phone", "Executor", "Executor's phone", "Backup executor", "Last reviewed"),
          H("Notes for my executor"), L(), legal=True),
        P("poa", "Powers of Attorney", "Who can act for me while I am alive.",
          H("Financial power of attorney"), F("Agent", "Phone", "Date signed", "Document kept at"),
          H("Healthcare power of attorney"), F("Agent", "Phone", "Date signed", "Document kept at"),
          H("Notes"), L(), legal=True),
        P("trusts", "Trusts", "Any trust I created or benefit from.",
          CARD("Trust name", "Date created", "Trustee", "Trustee's phone", "Successor trustee", "Attorney",
               ("Documents kept at", 2), n=2, title="Trust"), legal=True),
        P("id-documents", "Identification Documents", "Where each ID is and when it expires.",
          T("Document:3", "Last 4 digits:1.6", "Expires:1.4", "Kept at:3",
            pre=("Driver's license", "Passport", "Social Security card", "Medicare card", "Birth certificate",
                 "Military ID", "Voter card"))),
        P("keys", "Keys and Combinations", "Every key, fob and code hint, and where it is.",
          T("Key / lock:3", "Where it is:3", "Hint (not the code):3")),
    )),
    Section("passwords", "Password Hints", "Passwords", "lock",
            "Usernames and hints that help my family get into accounts safely.", (
        P("password-safety", "Before You Begin", "How to use this section safely.",
          N(PASSWORD_NOTE),
          F("Password manager I use", "Where the master hint is", "Trusted person who knows", "Their phone",
            "Two-factor codes go to", "Backup codes kept at"),
          H("Devices"), T("Device:2.6", "Unlock hint (not the PIN):3.4", "Where it is:2.4")),
        P("email-accounts", "Email Accounts", "Email is the key to most other accounts.",
          N(PASSWORD_NOTE),
          CARD("Email address", "Provider", "Password hint", "Recovery phone / email", n=3, title="Email")),
        P("logins", "Website Logins", "Usernames and hints for online accounts.",
          T("Website / app:2.6", "Username:2.6", "Password hint:3", "2FA?:0.9"), copies=4),
    )),
    Section("digital", "Digital Legacy", "Digital", "cloud",
            "What should happen to my online life.", (
        P("social-media", "Social Media Wishes", "Memorialize, delete or hand over each account.",
          T("Platform:2", "Username:2.4", "?Memorialize:1.3", "?Delete:1", "Legacy contact:2.6",
            pre=("Facebook", "Instagram", "LinkedIn", "X", "TikTok", "YouTube", "Pinterest", "Other"))),
        P("digital-wishes", "My Digital Wishes", "Email, photos and the things I post online.",
          CH("My email accounts", "Close them", "Keep for a while", "Let my family decide"),
          CH("My photos and files", "Save and share", "Save privately", "Delete"),
          F("Legacy contact (Google, Apple)", "Who should handle my accounts", "Last post / message I would like shared",
            "Website or blog"),
          H("Other wishes"), L()),
        P("digital-memories", "Photos and Digital Memories", "Where the photos, videos and files are.",
          T("What:3", "Stored in (cloud / drive):3", "Who should get a copy:3")),
        P("online-subscriptions", "Online Accounts to Cancel", "Streaming, shopping and app subscriptions.",
          T("Service:3", "Account email:3", "Paid with:2", "?Cancelled:1.2")),
        P("digital-assets", "Digital Assets", "Crypto wallets, domains, online shops and earnings.",
          CARD("Asset", "Platform / wallet", "Value (approx.)", "Access hint kept at", ("Instructions", 2),
               n=3, title="Asset")),
    )),
    Section("pets", "Pet Care Plan", "Pets", "paw",
            "Who will look after my pets, and how.", (
        P("pet-profile", "Pet Profile", "Two pets per page.",
          CARD("Name", "Species / breed", "Age / birthday", "Microchip (last 4)", "Vet", "Vet phone", "Food / amount",
               "Medications", n=2, title="Pet")),
        P("pet-care", "Pet Care Instructions", "The daily routine that keeps them happy.",
          F("Feeding times", "Walks / exercise", "Where they sleep", "Favorite toys / treats", "Fears / dislikes",
            "Grooming"),
          H("Health notes and special needs"), L()),
        P("pet-guardian", "Pet Guardian Plan", "Who takes them in, and what that person needs.",
          F("Guardian", "Guardian's phone", "Backup guardian", "Backup's phone", "Money set aside for care",
            "Pet insurance", "Records kept at", "Pet trust?"),
          H("My wishes for my pets"), L()),
    )),
    Section("emergency", "Emergency Information", "Emergency", "alert",
            "What to do first in an emergency.", (
        P("ice", "In Case of Emergency", "Tape a copy inside a kitchen cabinet or by the door.",
          F("My name", "Date of birth", "Emergency contact", "Phone", "Second contact", "Phone",
            "Doctor", "Doctor's phone", "Allergies", "Medications list on page", "Blood type", "Advance directive at"),
          H("Important notes for responders"), L()),
        P("emergency-plan", "Household Emergency Plan", "Where to meet and who to call.",
          F("Meeting place near home", "Meeting place away from home", "Out-of-town contact", "Phone",
            "Escape routes", "Shelter-in-place room"),
          H("Pets, medicines and people who need help"), L()),
        P("emergency-kit", "Emergency Kit Checklist", "Check items once a year.",
          C("Water (1 gallon per person per day)", "Non-perishable food", "Flashlight and batteries",
            "First aid kit", "Medications (7 days)", "Copies of IDs", "Phone chargers / power bank",
            "Cash in small bills", "Whistle", "Blankets", "Spare glasses", "Pet food and leash", "Local maps",
            "Hand-crank radio", "Face masks", "Wet wipes", "Copies of insurance", "Spare keys",
            "Change of clothes", "Sturdy shoes", "Multi-tool", "Hygiene items", "Notepad and pen",
            "Contact list (this page)"),
          H("Kit is kept at"), L()),
        P("emergency-cards", "Emergency Wallet Cards", "Fill in, cut out and keep one in your wallet and car.",
          CARD("Name", "Date of birth", "Emergency contact", "Phone", "Allergies", "Blood type", "Doctor / phone",
               "My planner is kept at", n=6, cols=2, title="Wallet card")),
        P("go-list", "Grab-and-Go List", "What to take if you have to leave quickly.",
          T("?Got it:1", "Item:4", "Where it is:3.4",
            pre=("This planner", "Medications", "Wallet and IDs", "Phone and charger", "Glasses / hearing aids",
                 "Pet carrier", "Laptop / backup drive", "Important papers"))),
        P("safety-info", "Home Safety Information", "Detectors, extinguishers and first aid.",
          T("Item:3", "Location:3", "Last checked:1.8", "Next check:1.8",
            pre=("Smoke detectors", "CO detectors", "Fire extinguisher", "First aid kit", "Flashlights",
                 "Water shut-off", "Gas shut-off"))),
    )),
    Section("funeral", "End of Life and Funeral Arrangements", "Funeral", "lily",
            "My wishes for my funeral, burial or cremation, and how I would like to be remembered.", (
        P("funeral-wishes", "My Funeral Wishes", "The big decisions, at a glance.",
          CH("Type of service", "Funeral", "Memorial", "Celebration of life", "Graveside", "No service"),
          CH("My body", "Burial", "Cremation", "Green burial", "Donation to science"),
          CH("Viewing", "Open casket", "Closed casket", "Private family only", "No viewing"),
          CH("Mood of the service", "Traditional", "Religious", "Joyful", "Simple and quiet"),
          F("Place of service", "Officiant", "Funeral home", "Pre-arranged?"),
          H("In my own words"), L()),
        P("funeral-home", "Funeral Home and Pre-Arrangements", "Contracts and plans already in place.",
          F("Funeral home", "Phone", ("Address", 2), "Pre-need contract?", "Contract kept at", "Paid in full?",
            "Policy / account number", "Burial insurance", "Veteran honors?"),
          H("What is already arranged"), L()),
        P("burial-cremation", "Burial or Cremation Details", "The details the funeral home will ask about.",
          H("Burial"), F("Cemetery", "Plot / section", "Deed kept at", "Casket preference", "Vault", "Clothing"),
          H("Cremation"), F("Crematory", "Urn preference", "My ashes should be", "Kept / scattered by"),
          H("Other wishes"), L()),
        P("service-details", "The Service", "Readings, music and the people who take part.",
          F("Officiant", "Location", "Readings", "Reader", "Opening music", "Closing music", "Flowers",
            "Dress code", "Program / photos by", "Livestream?"),
          H("Order of service"), L()),
        P("music-readings", "Music, Readings and Prayers", "Songs and words that mean something to me.",
          T("Song / reading / prayer:4", "Artist / author:2.6", "When (entry, service...):2.6")),
        P("participants", "Pallbearers and Speakers", "People I would like to take part.",
          H("Pallbearers"), T("Name:3.6", "Phone:2.4", "Asked?:1.2", rows=6),
          H("Speakers and eulogy"), T("Name:3.6", "Role:2.4", "Phone:2.4")),
        P("reception", "Reception or Gathering", "After the service: where and how.",
          F("Venue", "Address", "Food / caterer", "Drinks", "Music", "Hosted by"),
          H("The feeling I would like"), L()),
        P("obituary-facts", "Obituary Facts", "Facts to get right in the obituary.",
          F("Full name", "Date of birth", "Place of birth", "Parents", "Spouse / partner", "Children",
            "Grandchildren", "Education", "Career", "Service / honors", "Newspapers / websites", "Photo to use"),
          H("Hobbies, passions and what I was known for"), L()),
        P("obituary-draft", "My Obituary, in My Words", "A draft for my family to finish.", L()),
        P("memorial", "Headstone and Memorial", "How I would like to be remembered.",
          F("Headstone / marker type", "Material and color", "Inscription", "Symbols / photo", "Memorial bench / tree",
            "Paid by"),
          H("Other memorial ideas"), L()),
        P("photo-display", "Photos and Memory Display", "Photos, keepsakes and the slideshow.",
          F("Photo for the program", "Kept at", "Slideshow made by", "Slideshow music"),
          H("Keepsakes to display"), T("Item:3.6", "Where it is:3", "Who brings it:2.4")),
        P("donations", "Donations in Lieu of Flowers", "Causes close to my heart.",
          T("Charity / cause:3.6", "Website / address:3.6", "Why it matters:3")),
        P("guest-list", "People to Invite", "Family, friends and colleagues to tell about the service.",
          T("Name:3", "Phone / email:3", "?Told:0.9", "?Coming:1.1", "Notes:2")),
        P("funeral-budget", "Funeral Budget", "Plan costs ahead and see what is already paid.",
          T("Item:3", "Estimate:1.6", "Actual:1.6", "Paid by:2", "?Paid:0.9",
            pre=("Funeral home services", "Casket / urn", "Cemetery plot", "Opening and closing", "Headstone",
                 "Flowers", "Obituary", "Programs", "Reception", "Officiant", "Music", "Transportation",
                 "Death certificates"))),
        P("final-wishes", "Final Wishes", "Anything else I want my family to know or do.",
          H("Please do"), L(rows=7), H("Please do not"), L()),
        P("funeral-checklist", "Funeral Planning Checklist", "For my family, step by step.",
          T("?Done:0.9", "Task:5", "Who:2", "Date:1.4",
            pre=("Call the funeral home", "Find this planner and the will", "Tell close family and friends",
                 "Choose date, time and place", "Confirm burial or cremation", "Choose officiant",
                 "Write and place obituary", "Choose readings and music", "Arrange flowers", "Ask pallbearers",
                 "Order programs", "Plan the reception", "Order death certificates", "Send thank-you notes"))),
        P("things-to-know", "Things to Know About Me", "Memories, sayings and stories for the eulogy.", L()),
    )),
    Section("letters", "Letters to Loved Ones", "Letters", "envelope",
            "Words for the people I love, written while I can.", (
        P("letter", "A Letter To", "Write freely. You can also say where a sealed letter is kept.",
          F("To", "Date"), L(), copies=8),
        P("milestones", "Messages for the Future", "Letters or gifts for birthdays, weddings and other days.",
          T("For:2.6", "Occasion:2.6", "Where the letter / gift is:3.4", "?Given:1")),
        P("life-lessons", "Life Lessons and Advice", "What life has taught me.", L()),
        P("gratitude", "What I Am Grateful For", "People, moments and things I am thankful for.", L()),
        P("traditions", "Family Traditions and Recipes", "Things I would love the family to keep doing.",
          H("Traditions"), L(rows=8), H("Favorite family recipe"), L()),
    )),
    Section("family", "For My Family", "Family", "clipboard",
            "Practical steps for the people I leave behind.", (
        P("first-30-days", "The First 30 Days", "A checklist for my family. Go slowly; ask for help.",
          T("?Done:0.9", "Task:5", "Who:2", "Date:1.4",
            pre=("Get a legal pronouncement of death", "Tell close family and friends", "Arrange care for pets and dependents",
                 "Secure the home and car", "Contact the funeral home", "Find the will and this planner",
                 "Order 10+ death certificates", "Contact the executor / attorney", "Notify employer",
                 "Contact Social Security", "Contact life insurance companies", "Notify banks", "Forward the mail",
                 "Cancel recurring services", "Notify credit bureaus"))),
        P("first-30-days-2", "The First 30 Days (continued)", "Later steps and your own notes.",
          T("?Done:0.9", "Task:5", "Who:2", "Date:1.4",
            pre=("Secure digital accounts", "Collect unpaid wages / benefits", "Check veteran benefits",
                 "Notify DMV; transfer vehicles", "Return medical equipment", "Keep receipts for estate costs",
                 "Send thank-you notes"))),
        P("who-to-notify", "Who to Notify", "Organizations to contact, with date and reference number.",
          T("?Done:0.9", "Organization:3", "Phone:2", "Date:1.4", "Reference no.:2",
            pre=("Social Security", "Medicare / Medicaid", "Employer / pension", "Banks", "Credit card companies",
                 "Life insurance", "Health insurance", "Car insurance", "Home insurance", "Mortgage lender",
                 "Credit bureaus", "DMV", "Post office", "Utilities", "Voter registration", "VA (veterans)"))),
        P("who-to-notify-2", "Who to Notify (continued)", "Other people and places to tell.",
          T("?Done:0.9", "Name / organization:3", "Phone:2", "Date:1.4", "Reference no.:2",
            pre=("Accountant / tax preparer", "Doctors and pharmacy", "Clubs and memberships", "Faith community",
                 "Subscriptions"))),
        P("first-year", "The First Year", "Things that come up in the months after.",
          T("?Done:0.9", "Task:5", "Due:1.6", "Notes:2.4",
            pre=("File final income tax return", "File estate tax return (if needed)", "Close remaining accounts",
                 "Transfer property titles", "Distribute belongings", "Close the estate", "Set up the headstone",
                 "Mark the first anniversary"))),
    )),
    Section("notes", "Notes", "Notes", "pencil",
            "Room for anything else.", (
        P("notes-lined", "Notes", "", L(), copies=4),
        P("notes-dot", "Notes", "", GRID(), copies=2),
        P("update-record", "Planner Update Record", "Review this planner once a year or after any big change.",
          T("Date:1.6", "Pages updated:5", "Initials:1.4")),
    )),
)

FRONT_PAGES = ("cover", "welcome", "contents-1", "contents-2")

# Cover options: every title in every style (the first pair is the planner's own front cover). The others
# are printed at the back; buyers print the one they like for the binder front.
COVER_TITLES = (
    ("End of Life Planner", "Everything my family will need, in one place"),
    ("Funeral Planner", "My wishes, written down with love"),
    ("Just in Case Binder", "Important information for the people I love"),
    ("My Final Wishes", "What I would like my family to know"),
)
COVER_STYLES = ("cream", "sage", "white")

HOW_TO = (
    ("Start with the essentials", "Fill in About Me, Emergency Contacts, the Medical Overview, My Funeral "
                                  "Wishes and Where to Find My Documents first."),
    ("Go one section at a time", "There is no need to finish in a week. Pick a section on a quiet day."),
    ("Write hints, not secrets", "For passwords and ID numbers, write a hint or the last 4 digits only."),
    ("Keep it safe and findable", "Store the binder somewhere secure, and tell one trusted person where it is."),
    ("Review it once a year", "Note each review on the Planner Update Record at the back."),
)
