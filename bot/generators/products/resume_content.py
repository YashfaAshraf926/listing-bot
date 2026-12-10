"""Text of the Resume & Cover Letter Template: sample person, blank guidance, tips and action verbs.

All people, companies and contact details are fictional (example.com e-mail,
555 phone numbers). Each page has text that appears on no other page, so
renders and checks can find it in the printed PDF.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    title: str
    company: str
    dates: str
    bullets: tuple[str, ...]


@dataclass(frozen=True)
class Reference:
    name: str
    role: str
    relation: str
    phone: str
    email: str
    topics: tuple[str, ...]       # what this person can speak to (bullets on the card)


@dataclass(frozen=True)
class ResumeContent:
    name: str
    tagline: str
    contact: str
    # 1-page resume
    profile: str
    achievements: tuple[str, ...]
    jobs: tuple[Job, ...]
    education: tuple[tuple[str, str, str], ...]          # degree, school, years
    skills: tuple[str, ...]
    tools: tuple[str, ...]
    certifications: tuple[str, ...]
    languages: tuple[str, ...]
    # 2-page resume
    profile_long: str
    jobs_long: tuple[Job, ...]                           # 2 on page 1, the rest on page 2
    strengths: tuple[str, ...]
    projects: tuple[tuple[str, str, str], ...]           # title, meta, text
    awards: tuple[str, ...]
    volunteering: tuple[str, ...]
    interests: tuple[str, ...]
    # ATS resume
    summary_ats: str
    # cover letter
    letter_date: str
    recipient: tuple[str, ...]
    subject: str
    greeting: str
    letter: tuple[str, ...]
    closing: str
    # references
    references_intro: str
    references: tuple[Reference, ...]


_SAMPLE_JOBS = (
    Job("Marketing Manager", "Brightline Home Goods  ·  Austin, TX", "2021 – Present", (
        "Lead a team of 5 across email, paid social and content for a $40M home brand.",
        "Grew email revenue 38% in two years with lifecycle journeys and better segmentation.",
        "Cut paid-media cost per order 22% by shifting budget to the best-performing channels.",
        "Launched 3 product lines with integrated campaigns, each beating its sales target.",
    )),
    Job("Senior Marketing Specialist", "Cedar & Pine Studio  ·  Dallas, TX", "2018 – 2021", (
        "Planned and ran 40+ campaigns a year with the design and sales teams.",
        "Built the first marketing report, saving 6 hours of manual work each week.",
        "Increased organic traffic 65% through a content calendar and SEO updates.",
    )),
    Job("Marketing Coordinator", "Northfield Outdoor Co.  ·  Denver, CO", "2016 – 2018", (
        "Coordinated trade shows, product launches and partner promotions.",
        "Managed social media calendars for 4 channels and grew followers 120%.",
    )),
)

SAMPLE = ResumeContent(
    name="Jordan Ellis",
    tagline="Marketing Manager",
    contact="jordan.ellis@example.com  ·  (512) 555-0147  ·  Austin, TX  ·  jordanellis.example.com",
    profile=("Marketing manager with 8 years of experience growing consumer brands through data-driven "
             "campaigns, clear storytelling and close teamwork with sales and product. Known for turning "
             "complex goals into simple plans that teams can execute."),
    achievements=(
        "Named Brightline’s 2023 Leader of the Year for team growth and results.",
        "Rebuilt the welcome email series, lifting first-order conversion 27%.",
        "Spoke at the 2024 Austin Retail Marketing Summit on lifecycle email.",
    ),
    jobs=_SAMPLE_JOBS,
    education=(("B.A. Marketing", "University of Texas at Austin", "2012 – 2016"),),
    skills=("Campaign strategy", "Email & lifecycle marketing", "Paid social", "Content & SEO", "Budget planning",
            "Team leadership", "Data analysis"),
    tools=("Google Analytics", "HubSpot", "Meta Ads Manager", "Canva", "Excel & Google Sheets"),
    certifications=("Google Analytics Certification", "HubSpot Inbound Marketing"),
    languages=("English (native)", "Spanish (professional)"),
    profile_long=("Results-focused marketing manager with 8 years of experience across home goods, outdoor "
                  "and lifestyle brands. I build lifecycle programs, run paid and organic campaigns and lead "
                  "small teams that ship on time. I work closely with sales, product and finance so every "
                  "campaign ties back to revenue, and I enjoy coaching new marketers as they grow."),
    jobs_long=(
        Job("Marketing Manager", "Brightline Home Goods  ·  Austin, TX", "2021 – Present", (
            "Lead a team of 5 across email, paid social and content for a $40M home brand.",
            "Grew email revenue 38% in two years with lifecycle journeys and better segmentation.",
            "Cut paid-media cost per order 22% by shifting budget to the best-performing channels.",
            "Launched 3 product lines with integrated campaigns, each beating its sales target.",
            "Own a $2.4M yearly budget and report results to the leadership team each month.",
            "Hired and trained 3 marketers; two have since been promoted.",
        )),
        Job("Senior Marketing Specialist", "Cedar & Pine Studio  ·  Dallas, TX", "2018 – 2021", (
            "Planned and ran 40+ campaigns a year with the design and sales teams.",
            "Built the first marketing report, saving 6 hours of manual work each week.",
            "Increased organic traffic 65% through a content calendar and SEO updates.",
            "Managed 4 agency partners and cut agency spend 15% without losing output.",
            "Wrote the brand voice guide used by every team that writes for customers.",
        )),
        Job("Marketing Coordinator", "Northfield Outdoor Co.  ·  Denver, CO", "2016 – 2018", (
            "Coordinated 12 trade shows a year, from booth design to lead follow-up.",
            "Managed social media calendars for 4 channels and grew followers 120%.",
            "Organized partner promotions with 20+ outdoor retailers across the West.",
        )),
        Job("Marketing Intern", "Lone Star Media Group  ·  Austin, TX", "2015 – 2016", (
            "Supported campaign launches for 6 local clients in retail and food service.",
            "Wrote weekly social posts and tracked results in a shared report.",
        )),
    ),
    strengths=("Clear communicator", "Calm under pressure", "Coach and mentor", "Detail-oriented"),
    projects=(
        ("Customer Loyalty Program Launch", "Brightline Home Goods  ·  2024",
         "Designed and launched a points program with the product and finance teams. "
         "It reached 60,000 members in 9 months and raised repeat orders 18%."),
        ("Website Redesign", "Cedar & Pine Studio  ·  2020",
         "Led content and SEO for a full site rebuild. Organic sign-ups doubled in the first quarter after launch."),
        ("Trade Show Booth Refresh", "Northfield Outdoor Co.  ·  2017",
         "Redesigned the booth and lead form with the sales team. Qualified leads per show rose 45% "
         "in the first season."),
    ),
    awards=("Leader of the Year, Brightline (2023)", "Best Email Campaign, Texas Marketing Awards (2022)"),
    volunteering=("Marketing mentor, Austin Women in Business", "Food drive organizer, Central Texas Food Bank"),
    interests=("Trail running", "Home cooking", "Local history"),
    summary_ats=("Consumer marketing manager with 8 years of experience in email marketing, lifecycle marketing, paid "
                 "social, content marketing and SEO. Proven record of growing revenue, lowering cost per order "
                 "and leading cross-functional teams for consumer brands."),
    letter_date="March 4, 2027",
    recipient=("Ms. Dana Patel", "Head of Marketing", "Riverstone Living", "1200 Lamar Boulevard",
               "Austin, TX 78703"),
    subject="Re: Senior Marketing Manager",
    greeting="Dear Ms. Patel,",
    letter=(
        "I am excited to apply for the Senior Marketing Manager role at Riverstone Living. Your focus on "
        "thoughtful, well-made home products matches the brands I have helped grow over the past eight years.",
        "At Brightline Home Goods I lead a team of five across email, paid social and content. Together we grew "
        "email revenue by 38% and lowered paid-media cost per order by 22%, while launching three new product "
        "lines that each beat their sales targets.",
        "I enjoy turning big goals into clear plans that teams can deliver. I work closely with sales and "
        "product, and I would love to bring that same approach to Riverstone as you expand into new markets.",
        "Thank you for your time and consideration. I would welcome the chance to discuss how I can help your "
        "team reach its goals this year.",
    ),
    closing="Sincerely,",
    references_intro=("The people below have agreed to speak about my work. Please let me know before you "
                      "contact them, and I will be happy to share more details."),
    references=(
        Reference("Michael Chen", "VP of Marketing, Brightline Home Goods", "Current manager, 4 years",
                  "(512) 555-0192", "michael.chen@example.com",
                  ("Team leadership", "Budget planning", "Campaign results", "Hiring and coaching")),
        Reference("Laura Gomez", "Creative Director, Cedar & Pine Studio", "Former manager, 3 years",
                  "(214) 555-0168", "laura.gomez@example.com",
                  ("Content strategy", "Brand voice", "Creative projects", "Working with designers")),
        Reference("Ethan Brooks", "Sales Lead, Northfield Outdoor Co.", "Cross-team partner, 2 years",
                  "(303) 555-0124", "ethan.brooks@example.com",
                  ("Trade shows", "Partner promotions", "Teamwork with sales", "Event planning")),
        Reference("Priya Raman", "Founder, Austin Women in Business", "Volunteer lead, 3 years",
                  "(512) 555-0110", "priya.raman@example.com",
                  ("Mentoring", "Community events", "Public speaking", "Volunteer leadership")),
    ),
)

_BLANK_JOB_BULLETS = (
    "Start each bullet with an action verb, such as Led, Built or Improved.",
    "Add a result with a number: grew sales 20%, saved 5 hours a week.",
    "Describe the scope: team size, budget or number of clients.",
    "Keep each bullet to one or two lines.",
)

BLANK = ResumeContent(
    name="Your Name",
    tagline="Your Job Title",
    contact="email@example.com  ·  (000) 000-0000  ·  City, State  ·  yourwebsite.com",
    profile=("Write 2–3 sentences about who you are, your years of experience and the value you bring. "
             "Keep it specific to the job you want and mention one or two strengths employers ask for."),
    achievements=(
        "Add an award, promotion or result you are proud of.",
        "Choose achievements that match the job you want.",
        "Use numbers to show the size of the result.",
    ),
    jobs=(
        Job("Job Title", "Company Name  ·  City, State", "20XX – Present", _BLANK_JOB_BULLETS),
        Job("Job Title", "Company Name  ·  City, State", "20XX – 20XX", (
            "List your main achievements in this role.",
            "Show how you helped the team or the company.",
            "Mention tools or skills that match the new job.",
        )),
        Job("Job Title", "Company Name  ·  City, State", "20XX – 20XX", (
            "Earlier roles can be shorter: one or two bullets.",
            "Delete this section if you do not need it.",
        )),
    ),
    education=(("Degree or Certificate", "School Name", "20XX – 20XX"),),
    skills=("Key skill one", "Key skill two", "Key skill three", "Key skill four", "Key skill five",
            "Key skill six", "Key skill seven"),
    tools=("Software or tool", "Software or tool", "Software or tool", "Software or tool", "Software or tool"),
    certifications=("Certification name", "Certification name"),
    languages=("Language (level)", "Language (level)"),
    profile_long=("Use the 2-page resume when you have many years of experience or many projects to show. "
                  "Write 3–4 sentences: your title and years of experience, the areas you know best, "
                  "how you work with others and the results you are known for. Match the words to the "
                  "job posting so readers see the fit right away."),
    jobs_long=(
        Job("Job Title", "Company Name  ·  City, State", "20XX – Present", _BLANK_JOB_BULLETS + (
            "Mention a budget, a team or a project you are responsible for.",
            "Add a promotion or new responsibility you earned.",
        )),
        Job("Job Title", "Company Name  ·  City, State", "20XX – 20XX", (
            "List your main achievements in this role.",
            "Show how you helped the team or the company.",
            "Mention tools or skills that match the new job.",
            "Add a number to each bullet where you can.",
            "Keep the most relevant bullets at the top.",
        )),
        Job("Job Title", "Company Name  ·  City, State", "20XX – 20XX", (
            "Earlier roles can be shorter: two or three bullets.",
            "Focus on results that still matter for the new job.",
            "Delete this section if you do not need it.",
        )),
        Job("Job Title", "Company Name  ·  City, State", "20XX – 20XX", (
            "Your first roles or internships can go here.",
            "One or two bullets are enough.",
        )),
    ),
    strengths=("Strength one", "Strength two", "Strength three", "Strength four"),
    projects=(
        ("Project Name", "Company or School  ·  Year",
         "Describe the goal, what you did and the result. Use one or two sentences with a number "
         "that shows the impact."),
        ("Project Name", "Company or School  ·  Year",
         "Add a second project that shows a different skill, such as planning, teamwork or writing."),
        ("Project Name", "Company or School  ·  Year",
         "Add a third project, or delete this one if you do not need it."),
    ),
    awards=("Award name (Year)", "Award name (Year)"),
    volunteering=("Role, Organization", "Role, Organization"),
    interests=("Interest one", "Interest two", "Interest three"),
    summary_ats=("Use this plain version when you apply through an online job portal. Write 2–3 sentences "
                 "with the same words the job posting uses for skills and job titles. Keep the simple "
                 "headings below so applicant tracking systems can read every section."),
    letter_date="Month Day, Year",
    recipient=("Hiring Manager Name", "Their Job Title", "Company Name", "Street Address", "City, State ZIP"),
    subject="Re: Job Title You Are Applying For",
    greeting="Dear Hiring Manager,",
    letter=(
        "Opening: say which job you are applying for and why the company interests you. One or two sentences "
        "are enough to make a strong first impression.",
        "Middle: share one or two achievements that show you can do this job well. Use numbers where you can, "
        "and connect your experience to what the company needs.",
        "Next: explain what you would bring to the team and why you are excited about the role. Mention "
        "something specific about the company to show you did your research.",
        "Closing: thank the reader, say you would welcome an interview and add how they can reach you.",
    ),
    closing="Sincerely,",
    references_intro=("Write one sentence to introduce your references. Ask each person for permission "
                      "before you list them, and tell them which jobs you are applying for."),
    references=tuple(
        Reference("Reference Name", "Job Title, Company", "How you know them, years",
                  "(000) 000-0000", "email@example.com",
                  ("A strength they saw in your work", "A project you did together",
                   "How you work with others", "Add or delete lines as needed"))
        for _ in range(4)
    ),
)

TIPS = (
    ("Match the job posting", "Read the posting twice and use its exact words for skills and job titles. "
     "Recruiters and applicant tracking systems look for them."),
    ("Lead with results", "Start each bullet with an action verb and end it with a result, such as "
     "“Grew sales 20% in one year.”"),
    ("Keep it short", "Use one page for under 10 years of experience and two pages for more. "
     "Cut anything that does not help you get this job."),
    ("Use the ATS version online", "When you apply through a job portal, send the single-column ATS "
     "version. Use the designed versions for e-mail and interviews."),
    ("Write a new cover letter each time", "Name the company and the role, and give one reason you "
     "want to work there. Keep it under one page."),
    ("Save as PDF", "Send a PDF unless the posting asks for a Word file. Name it "
     "“Firstname-Lastname-Resume.pdf”."),
    ("Proofread out loud", "Read every line out loud, check dates and contact details, and ask a "
     "friend to read it once more."),
)

CHECKLIST = (
    "Your name, phone and e-mail are correct on every page.",
    "Dates line up and the newest job comes first.",
    "Each bullet starts with an action verb.",
    "The cover letter names the company and the role.",
    "You deleted the pages you are not sending, including this one.",
    "The file is saved as a PDF with your name in the file name.",
)

ACTION_VERBS = (
    ("Leadership", ("Led", "Managed", "Directed", "Coached", "Mentored", "Guided")),
    ("Results", ("Increased", "Grew", "Reduced", "Saved", "Improved", "Doubled")),
    ("Building", ("Created", "Built", "Designed", "Launched", "Developed", "Founded")),
    ("Teamwork", ("Partnered", "Coordinated", "Supported", "Collaborated", "United")),
    ("Planning", ("Planned", "Organized", "Scheduled", "Prioritized", "Streamlined")),
    ("Communication", ("Presented", "Wrote", "Negotiated", "Trained", "Explained")),
    ("Analysis", ("Analyzed", "Measured", "Researched", "Evaluated", "Forecast")),
    ("Problem Solving", ("Solved", "Resolved", "Simplified", "Fixed", "Rebuilt")),
)
