"""Sample project for the Gantt Chart Template: a realistic small-business website launch.

Dates are relative to the project start, so the Sample always shows done, active,
waiting, overdue and future work on the day it is built. Names are generic.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

TASK, MILESTONE = "Task", "Milestone"
HIGH, MEDIUM, LOW = "High", "Medium", "Low"


@dataclass(frozen=True)
class Task:
    phase: str
    name: str
    owner: str
    priority: str
    kind: str                 # TASK or MILESTONE
    depends_on: int | None    # task number (1-based) that must finish first
    start_day: int            # days after the project start
    days: int                 # calendar days (milestones: 1)
    progress: float


@dataclass(frozen=True)
class RaidItem:
    kind: str                 # Risk | Assumption | Issue | Decision
    text: str
    owner: str
    impact: str
    likelihood: str
    action: str
    due_day: int              # days after the project start
    status: str               # Open | In progress | Closed


SAMPLE_PROJECT = "Website Launch"
SAMPLE_PHASES = ("Discovery", "Design", "Build", "Content", "Testing", "Launch")
SAMPLE_TEAM = ("Alex", "Priya", "Jordan", "Sam", "Maya", "Chris")

SAMPLE_TASKS = (
    Task("Discovery", "Kickoff meeting", "Alex", HIGH, TASK, None, 0, 1, 1.0),
    Task("Discovery", "Stakeholder interviews", "Priya", MEDIUM, TASK, 1, 2, 9, 1.0),
    Task("Discovery", "Competitor review", "Chris", LOW, TASK, 1, 3, 8, 1.0),
    Task("Discovery", "Requirements signed off", "Alex", HIGH, MILESTONE, 2, 14, 1, 1.0),
    Task("Design", "Sitemap and user flows", "Priya", MEDIUM, TASK, 4, 15, 9, 1.0),
    Task("Design", "Wireframes", "Maya", HIGH, TASK, 5, 24, 12, 1.0),
    Task("Design", "Visual design", "Maya", HIGH, TASK, 6, 36, 12, 0.8),
    Task("Design", "Design approved", "Alex", HIGH, MILESTONE, 7, 49, 1, 0.0),
    Task("Build", "Development setup", "Jordan", MEDIUM, TASK, 4, 28, 5, 1.0),
    Task("Build", "Front-end build", "Jordan", HIGH, TASK, 6, 36, 30, 0.45),
    Task("Build", "CMS setup", "Sam", MEDIUM, TASK, 9, 40, 14, 0.6),
    Task("Build", "Online store and payments", "Jordan", HIGH, TASK, 10, 66, 14, 0.0),
    Task("Content", "Copywriting", "Chris", MEDIUM, TASK, 5, 30, 24, 0.55),
    Task("Content", "Product photography", "Sam", MEDIUM, TASK, 7, 48, 10, 0.3),
    Task("Content", "SEO setup", "Priya", LOW, TASK, 13, 70, 8, 0.0),
    Task("Testing", "QA testing", "Sam", HIGH, TASK, 12, 80, 12, 0.0),
    Task("Testing", "Accessibility review", "Maya", MEDIUM, TASK, 10, 84, 6, 0.0),
    Task("Testing", "Fixes and polish", "Jordan", HIGH, TASK, 16, 92, 10, 0.0),
    Task("Launch", "Launch checklist", "Alex", MEDIUM, TASK, 18, 102, 5, 0.0),
    Task("Launch", "Go live", "Alex", HIGH, MILESTONE, 19, 107, 1, 0.0),
    Task("Launch", "Launch email and social posts", "Chris", MEDIUM, TASK, 20, 108, 4, 0.0),
    Task("Launch", "Post-launch review", "Priya", LOW, TASK, 20, 112, 3, 0.0),
    Task("Launch", "Project closed", "Alex", MEDIUM, MILESTONE, 22, 116, 1, 0.0),
)

SAMPLE_RAID = (
    RaidItem("Risk", "Payment provider approval takes longer than planned", "Jordan", HIGH, MEDIUM,
             "Apply this week; keep invoice checkout as a backup", 20, "In progress"),
    RaidItem("Risk", "Product photos not ready for launch", "Sam", MEDIUM, MEDIUM,
             "Book the studio now; use supplier photos if needed", 40, "Open"),
    RaidItem("Assumption", "Client gives feedback within 3 working days", "Alex", MEDIUM, LOW,
             "Confirm review days in the kickoff", 2, "Closed"),
    RaidItem("Issue", "Brand fonts not licensed for web use", "Maya", MEDIUM, HIGH,
             "Switch to a free web font with the same feel", 30, "In progress"),
    RaidItem("Decision", "Launch with 40 products, add the rest in phase two", "Alex", LOW, LOW,
             "Agreed with the client on the kickoff call", 1, "Closed"),
    RaidItem("Risk", "Key developer on vacation in week 12", "Jordan", HIGH, LOW,
             "Hand over notes; Sam covers CMS tasks", 75, "Open"),
    RaidItem("Issue", "Old site blog posts need redirects", "Priya", LOW, HIGH,
             "List old URLs and add redirects in the CMS", 72, "Open"),
    RaidItem("Assumption", "Hosting plan handles launch-day traffic", "Sam", HIGH, LOW,
             "Run a load test before go live", 95, "Open"),
)

SAMPLE_WEEKS_BEFORE_TODAY = 7          # the sample started 7 weeks before the file was built


def sample_start(today: dt.date | None = None) -> dt.date:
    """Monday 7 weeks before `today`, so the sample shows done, active, waiting, late and future work."""
    today = today or dt.date.today()
    return today - dt.timedelta(days=today.weekday()) - dt.timedelta(weeks=SAMPLE_WEEKS_BEFORE_TODAY)


# Baseline vs actual: the sample's original plan ended these tasks earlier (task number -> days late)
SAMPLE_SLIPS = {7: 3, 10: 5, 11: 4, 13: 2, 14: 3}


@dataclass(frozen=True)
class Recurring:
    name: str
    owner: str
    every: str                # Daily | Weekly | Monthly
    weekday: str = ""         # Mon..Sun (weekly)
    day: int | None = None    # day of month (monthly)


SAMPLE_RECURRING = (
    Recurring("Daily stand-up", "Alex", "Daily"),
    Recurring("Team planning meeting", "Alex", "Weekly", weekday="Mon"),
    Recurring("Client check-in call", "Priya", "Weekly", weekday="Wed"),
    Recurring("Weekly status report", "Alex", "Weekly", weekday="Fri"),
    Recurring("Budget review", "Chris", "Monthly", day=1),
    Recurring("Website backup check", "Sam", "Monthly", day=15),
)
