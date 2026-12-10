"""Realistic sample data for the Funeral Planner's Filled Example (a fictional person).

Keys are page ids from funeral_content. Per page:
  f      field label -> value (field grids)
  t      one list per table on the page: rows of cell values for the non-fixed columns
         (a check column takes "x" for checked, "" for empty)
  cards  one dict per card: field label -> value
  c      checked choices / checklist items
  l      one text per lined area (it flows over the ruled lines)
Phone numbers use the 555-01xx fiction range and emails use example.com.
"""
from __future__ import annotations

NAME = "Margaret Ellen Hayes"
SAMPLE_DATE = "November 2026"

SAMPLE: dict[str, dict] = {
    "cover": {"f": {"This planner belongs to": NAME, "Started on": "March 3, 2026", "Last reviewed": SAMPLE_DATE,
                    "The original will is kept at": "Fireproof box, hall closet"}},
    "about": {"f": {"Full legal name": NAME, "Name I go by": "Maggie", "Date of birth": "March 14, 1952",
                    "Place of birth": "Dayton, Ohio", "Home address": "214 Linden Grove Lane, Columbus, OH 43221",
                    "Mobile phone": "(614) 555-0142", "Email": "maggie.hayes@example.com",
                    "Citizenship": "United States", "Marital status": "Married",
                    "Social Security no. (last 4)": "4417", "Where my card is kept": "Fireproof box, hall closet",
                    "Driver's license (last 4)": "8820", "Passport (last 4)": "3065"},
              "l": ["Margaret Ellen Doyle (maiden name). Friends from school still call me Peggy."]},
    "family": {"f": {"Name": "Robert James Hayes", "Date of marriage": "June 21, 1975", "Phone": "(614) 555-0143",
                     "Email": "bob.hayes@example.com"},
               "t": [[["Thomas Doyle", "No", "", "Dayton, Ohio (1921-1998)"],
                      ["Ruth Doyle", "No", "", "Dayton, Ohio (1925-2011)"]],
                     [["Anne Doyle Whitfield", "(937) 555-0118", "anne.w@example.com", "Kettering, OH"],
                      ["Michael Doyle", "(513) 555-0176", "mdoyle@example.com", "Cincinnati, OH"]]]},
    "emergency-contacts": {"t": [[
        ["Robert Hayes", "Husband", "(614) 555-0143", "(614) 555-0160", "bob.hayes@example.com"],
        ["Daniel Hayes", "Son", "(614) 555-0187", "", "dan.hayes@example.com"],
        ["Claire Morgan", "Daughter", "(312) 555-0129", "(312) 555-0130", "claire.m@example.com"],
        ["Anne Whitfield", "Sister", "(937) 555-0118", "", "anne.w@example.com"],
        ["Linda Park", "Neighbor", "(614) 555-0151", "", "linda.park@example.com"]]]},
    "professionals": {"t": [[
        ["Susan Reid", "Reid & Cole Law", "(614) 555-0110"], ["Daniel Hayes", "(son)", "(614) 555-0187"],
        ["Mark Ellison, CPA", "Ellison Tax", "(614) 555-0122"], ["Priya Shah", "Northpoint Wealth", "(614) 555-0133"],
        ["Tom Becker", "Becker Insurance", "(614) 555-0119"], ["Joan Miller", "First Ohio Bank", "(614) 555-0108"],
        ["Dr. Alan Brooks", "Riverside Family Care", "(614) 555-0171"],
        ["Hollis & Grant", "Hollis & Grant Funeral Home", "(614) 555-0190"],
        ["Rev. Grace Lee", "St. Mark's Church", "(614) 555-0165"], ["", "", ""], ["", "", ""],
        ["Linda Park", "(neighbor)", "(614) 555-0151"]]]},
    "medical-overview": {"f": {"Blood type": "A positive", "Height / weight": "5'5\" / 142 lb",
                               "Primary doctor": "Dr. Alan Brooks", "Doctor's phone": "(614) 555-0171",
                               "Preferred hospital": "Riverside Methodist", "Pharmacy": "Kroger Pharmacy, Henderson Rd",
                               "Health insurance": "Medicare + AARP Plan G", "Insurance card kept at": "Wallet",
                               "Organ donor?": "Yes (on license)", "Advance directive kept at": "Fireproof box"},
                         "l": ["Penicillin (rash). Shellfish.",
                               "High blood pressure since 2014, well controlled. Mild arthritis in both knees. "
                               "Cataract surgery on the right eye in 2023."]},
    "medications": {"t": [[
        ["Lisinopril", "10 mg", "Morning", "Blood pressure", "Dr. Brooks"],
        ["Atorvastatin", "20 mg", "Evening", "Cholesterol", "Dr. Brooks"],
        ["Vitamin D3", "1000 IU", "Morning", "Bones", "Dr. Brooks"],
        ["Meloxicam", "7.5 mg", "With dinner", "Knee pain", "Dr. Patel"],
        ["Latanoprost drops", "1 drop", "Bedtime", "Eye pressure", "Dr. Nguyen"]]]},
    "care-wishes": {"c": ["At home", "Close family only", "Yes, please"],
                    "l": ["My garden in view, Ella Fitzgerald and old hymns, lavender, my family around me, "
                          "and the dog on the bed if he wants to be there.",
                          "Television on all day. Long silences. Please do not let anyone argue at my bedside."]},
    "health-decisions": {"f": {"Healthcare agent / proxy": "Robert Hayes", "Agent's phone": "(614) 555-0143",
                               "Backup agent": "Claire Morgan", "Backup's phone": "(312) 555-0129",
                               "Advance directive / living will kept at": "Fireproof box, hall closet",
                               "Date signed": "April 2, 2026", "DNR / POLST on file?": "No", "Kept at": "",
                               "Organ and tissue donation": "Yes, anything useful", "Registered with": "Ohio BMV"},
                         "l": ["I want comfort care rather than machines if there is no reasonable hope of recovery. "
                               "Please keep me free of pain, even if that makes me sleepy."]},
    "life-insurance": {"cards": [
        {"Company": "Midwest Mutual Life", "Policy number (last 4)": "7731", "Insured person": NAME,
         "Death benefit": "$150,000", "Beneficiaries": "Robert Hayes (100%)", "Agent / phone": "Tom Becker, 555-0119",
         "Policy kept at": "Fireproof box, blue folder"},
        {"Company": "State Teachers Group Life", "Policy number (last 4)": "2204", "Insured person": NAME,
         "Death benefit": "$25,000", "Beneficiaries": "Daniel and Claire (50/50)", "Agent / phone": "STRS, 555-0100",
         "Policy kept at": "Fireproof box, blue folder"}]},
    "bank-accounts": {"cards": [
        {"Bank": "First Ohio Bank", "Account type": "Joint checking", "Account (last 4)": "1186",
         "Joint owner / POD": "Robert Hayes", "Online access?": "Yes", "Phone": "(614) 555-0108"},
        {"Bank": "First Ohio Bank", "Account type": "Savings", "Account (last 4)": "1194",
         "Joint owner / POD": "POD: Daniel, Claire", "Online access?": "Yes", "Phone": "(614) 555-0108"},
        {"Bank": "Buckeye Credit Union", "Account type": "12-month CD", "Account (last 4)": "5520",
         "Joint owner / POD": "Robert Hayes", "Online access?": "No", "Phone": "(614) 555-0156"}]},
    "expenses": {"t": [[
        ["Electricity", "AEP Ohio", "$118", "12th", "Checking", "x"],
        ["Gas", "Columbia Gas", "$74", "18th", "Checking", "x"],
        ["Water / sewer", "City of Columbus", "$61", "25th", "Checking", "x"],
        ["Internet", "Spectrum", "$65", "3rd", "Visa", "x"],
        ["Phones", "Verizon", "$92", "9th", "Visa", "x"],
        ["Home insurance", "Becker Insurance", "$104", "1st", "Checking", "x"],
        ["Car insurance", "Becker Insurance", "$88", "1st", "Checking", "x"],
        ["Medicare Plan G", "AARP / UHC", "$212", "1st", "Checking", "x"],
        ["Lawn service", "Green Acres", "$140", "On visit", "Check", ""],
        ["Church pledge", "St. Mark's", "$100", "Monthly", "Check", ""]]]},
    "house-guide": {"f": {"Water shut-off": "Basement, front wall, red handle", "Breaker box": "Garage, left of door",
                          "Gas shut-off": "Outside, by the meter (wrench on hook)",
                          "Thermostat / filter": "Hallway; filter 16x25, every 3 months",
                          "Trash and recycling day": "Tuesday morning", "Wi-Fi details kept at": "Card on the router",
                          "Alarm code hint": "Dan's first house number", "Spare keys with": "Linda Park (next door)",
                          "Mail / packages": "Linda collects if we travel", "Garage / gate": "Remote in both cars"},
                    "l": ["The sump pump in the basement runs in heavy rain. If it beeps, call Jim's Plumbing "
                          "(614) 555-0177. The furnace is serviced every October."]},
    "valuables": {"t": [[
        ["Diamond ring", "Jewelry box, top drawer", "$2,400", "Was my mother's", "Claire"],
        ["Mantel clock", "Living room", "$600", "Wedding gift", "Daniel"],
        ["Quilt collection", "Cedar chest", "$900", "Mom made them", "Anne"],
        ["Pearl necklace", "Jewelry box", "$1,200", "40th anniversary", "Emma"],
        ["Oak desk", "Study", "$800", "Dad built it", "Daniel"]]]},
    "vehicle-info": {"cards": [
        {"Make / model / year": "Honda CR-V 2021", "Color": "Silver", "License plate": "JHK 4521",
         "VIN (last 6)": "A04412", "Title kept at": "Fireproof box", "Loan / lease with": "Paid off",
         "Registration renews": "March", "Spare key at": "Kitchen drawer"},
        {"Make / model / year": "Buick LaCrosse 2016", "Color": "Dark blue", "License plate": "HRL 8810",
         "VIN (last 6)": "B19870", "Title kept at": "Fireproof box", "Loan / lease with": "Paid off",
         "Registration renews": "August", "Spare key at": "Kitchen drawer"}]},
    "document-map": {"t": [[
        ["x", "Fireproof box, hall closet", "Original, signed 2026"], ["", "", "None"],
        ["x", "Fireproof box", "Agent: Robert"], ["x", "Fireproof box", "Agent: Robert"],
        ["x", "Fireproof box", "Copy with Dr. Brooks"], ["x", "Fireproof box", ""],
        ["x", "Fireproof box", ""], ["x", "Fireproof box", ""], ["x", "Desk, top drawer", "Expires 2031"],
        ["x", "Wallet", ""], ["", "", "Not applicable"], ["x", "Safe deposit box", "First Ohio Bank"],
        ["x", "Fireproof box", "Both cars"], ["x", "Blue folder, study", ""], ["x", "File cabinet, study", "7 years"],
        ["x", "Online + file cabinet", ""], ["x", "File cabinet, study", ""], ["x", "Fireproof box", "Hollis & Grant"],
        ["x", "Fireproof box", "Green Lawn"], ["", "", ""], ["", "", ""]]]},
    "will": {"f": {"Do I have a will?": "Yes", "Date signed": "April 2, 2026",
                   "Original kept at": "Fireproof box, hall closet", "Copies with": "Susan Reid (attorney)",
                   "Attorney who prepared it": "Susan Reid, Reid & Cole", "Attorney's phone": "(614) 555-0110",
                   "Executor": "Daniel Hayes", "Executor's phone": "(614) 555-0187", "Backup executor": "Claire Morgan",
                   "Last reviewed": SAMPLE_DATE},
             "l": ["Dan, Susan has everything. Please call her first, then Mark Ellison about the taxes. "
                   "The house goes to Dad if he survives me."]},
    "password-safety": {"f": {"Password manager I use": "Bitwarden", "Where the master hint is": "Sealed envelope, fireproof box",
                              "Trusted person who knows": "Daniel Hayes", "Their phone": "(614) 555-0187",
                              "Two-factor codes go to": "My cell phone", "Backup codes kept at": "Fireproof box"},
                        "t": [[["iPhone 14", "Our anniversary, backward", "Nightstand"],
                               ["iPad", "Same as phone", "Living room"],
                               ["Laptop", "Rover's name + year", "Study desk"]]]},
    "logins": {"t": [[
        ["First Ohio Bank", "mhayes52", "Grandkids + street", "x"], ["Medicare.gov", "maggie.hayes", "Garden flower + 9", "x"],
        ["Social Security", "mehayes", "Dad's birthday", "x"], ["Amazon", "maggie.hayes@...", "Usual + !", ""],
        ["Netflix", "maggie.hayes@...", "Usual", ""], ["Facebook", "Maggie Hayes", "First dog + year", "x"],
        ["Kroger", "maggie.hayes@...", "Usual", ""], ["AEP Ohio", "mhayes214", "House + street", ""]]]},
    "social-media": {"t": [[
        ["maggie.hayes", "x", "", "Claire Morgan"], ["maggiesgarden", "x", "", "Claire Morgan"],
        ["Margaret Hayes", "", "x", "Daniel Hayes"], ["", "", "", ""], ["", "", "", ""], ["", "", "", ""],
        ["maggiehayes", "", "x", "Claire Morgan"], ["", "", "", ""]]]},
    "pet-profile": {"cards": [
        {"Name": "Rover", "Species / breed": "Dog / Beagle mix", "Age / birthday": "8 (May 2018)",
         "Microchip (last 4)": "6031", "Vet": "Dr. Kim, Upper Arlington Vet", "Vet phone": "(614) 555-0148",
         "Food / amount": "Purina senior, 1 cup twice", "Medications": "Joint chew daily"},
        {"Name": "Pepper", "Species / breed": "Cat / Tabby", "Age / birthday": "5 (2021)",
         "Microchip (last 4)": "2290", "Vet": "Dr. Kim", "Vet phone": "(614) 555-0148",
         "Food / amount": "Wet food, 1 can a day", "Medications": "None"}]},
    "ice": {"f": {"My name": NAME, "Date of birth": "March 14, 1952", "Emergency contact": "Robert Hayes (husband)",
                  "Phone": "(614) 555-0143", "Second contact": "Daniel Hayes (son)",
                  "Doctor": "Dr. Alan Brooks", "Doctor's phone": "(614) 555-0171", "Allergies": "Penicillin, shellfish",
                  "Medications list on page": "See Current Medications", "Blood type": "A positive",
                  "Advance directive at": "Fireproof box, hall closet",
                  "Phone#2": "(614) 555-0187"},
            "l": ["I have high blood pressure. Spare house key with Linda Park next door (614) 555-0151. "
                  "Rover the dog may be in the house; he is friendly."]},
    "funeral-wishes": {"c": ["Celebration of life", "Cremation", "No viewing", "Joyful"],
                       "f": {"Place of service": "St. Mark's Church, Columbus", "Officiant": "Rev. Grace Lee",
                             "Funeral home": "Hollis & Grant", "Pre-arranged?": "Yes, paid in 2025"},
                       "l": ["I would like people to wear color, tell stories and laugh. Short service, long lunch. "
                             "Please scatter some of my ashes in the garden and keep the rest with Bob."]},
    "burial-cremation": {"f": {"Cemetery": "Green Lawn Cemetery", "Plot / section": "Section 42, lot 18",
                               "Deed kept at": "Fireproof box", "Casket preference": "Not needed",
                               "Vault": "Not needed", "Clothing": "Blue dress, pearls",
                               "Crematory": "Hollis & Grant", "Urn preference": "Simple oak box",
                               "My ashes should be": "Half in the garden, half with Bob",
                               "Kept / scattered by": "Daniel and Claire"},
                         "l": ["When Bob passes, please place our ashes together in the Green Lawn plot "
                               "next to my parents."]},
    "service-details": {"f": {"Officiant": "Rev. Grace Lee", "Location": "St. Mark's Church", "Readings": "Psalm 23, Ecclesiastes 3",
                              "Reader": "Emma (granddaughter)", "Opening music": "Amazing Grace (organ)",
                              "Closing music": "What a Wonderful World", "Flowers": "Garden roses, lavender",
                              "Dress code": "Bright colors", "Program / photos by": "Claire",
                              "Livestream?": "Yes, for Anne's family"},
                        "l": ["Welcome by Rev. Lee. Psalm 23. Memories from Daniel and Claire. Ecclesiastes 3. "
                              "Open time for anyone to share a story. Prayer. What a Wonderful World."]},
    "music-readings": {"t": [[
        ["Amazing Grace", "Traditional", "Entry"], ["Psalm 23", "Bible", "First reading"],
        ["Ecclesiastes 3:1-8", "Bible", "Second reading"], ["In My Life", "The Beatles", "Photo slideshow"],
        ["Do Not Stand at My Grave and Weep", "Mary Frye", "Read by Emma"],
        ["What a Wonderful World", "Louis Armstrong", "Closing"]]]},
    "obituary-facts": {"f": {"Full name": "Margaret Ellen (Doyle) Hayes", "Date of birth": "March 14, 1952",
                             "Place of birth": "Dayton, Ohio", "Parents": "Thomas and Ruth Doyle",
                             "Spouse / partner": "Robert Hayes, married 1975", "Children": "Daniel Hayes, Claire Morgan",
                             "Grandchildren": "Emma, Lucas, Nora", "Education": "B.S. Education, Ohio State 1974",
                             "Career": "3rd grade teacher, 34 years", "Service / honors": "Teacher of the Year 1998",
                             "Newspapers / websites": "Columbus Dispatch, Legacy.com", "Photo to use": "Garden photo, 2024"},
                       "l": ["Gardening, quilting, Ohio State football, the church choir and reading to every child "
                             "who would sit still long enough."]},
    "letter": {"f": {"To": "Emma, Lucas and Nora", "Date": "November 9, 2026"},
               "l": ["My darlings, if you are reading this, I want you to know how much joy you brought me. "
                     "Every Saturday morning in the garden with you was the best part of my week. Be kind, "
                     "read every day, and call your parents more than you think you need to. Plant something "
                     "each spring and think of me when it blooms. Look after each other, and look after Grandpa. "
                     "I love you more than all the stars. Grandma"]},
    "first-30-days": {"t": [[
        ["x", "Hospice nurse", "Nov 2"], ["x", "Daniel", "Nov 2"], ["x", "Linda Park", "Nov 2"],
        ["x", "Daniel", "Nov 3"], ["x", "Claire", "Nov 3"], ["x", "Daniel", "Nov 3"], ["x", "Funeral home", "Nov 4"],
        ["x", "Daniel", "Nov 5"], ["", "", ""], ["x", "Funeral home", "Nov 5"], ["", "Daniel", ""],
        ["", "Daniel", ""], ["", "Claire", ""], ["", "", ""], ["", "", ""]]]},
    "who-to-notify": {"t": [[
        ["x", "800-555-0100", "Nov 5", "Funeral home did it"], ["x", "800-555-0101", "Nov 6", "Ref 44821"],
        ["", "614-555-0102", "", ""], ["x", "614-555-0108", "Nov 7", "Joan Miller"], ["", "", "", ""],
        ["x", "800-555-0104", "Nov 7", "Claim 7731-A"], ["", "", "", ""], ["", "", "", ""], ["", "", "", ""],
        ["", "", "", ""], ["", "", "", ""], ["", "", "", ""], ["", "", "", ""], ["", "", "", ""], ["", "", "", ""],
        ["", "", "", ""]]]},
}

# Pages in the Filled Example, in planner order (the cover is added in front)
SAMPLE_PAGES = tuple(k for k in SAMPLE if k != "cover")
