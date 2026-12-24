"""Sample data for local development, for the live demo and for the tests.

python seed.py    drop and recreate the tables, then add the sample data. Existing data is removed.
"""
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import (
    Agency, AgencyMembership, Client, Comment, FileAttachment, FileStatusEnum, IntakeForm, IntakeSubmission,
    Notification, Project, ProjectMember, RoleEnum, Task, TaskStatusEnum, TimeEntry, User, generate_uuid,
)
from security import get_password_hash

SAMPLE_PASSWORD = "password"
SAMPLE_FILES = Path(__file__).resolve().parent / "sample_files"

TODO, DOING, REVIEW, DONE = (
    TaskStatusEnum.todo, TaskStatusEnum.in_progress, TaskStatusEnum.client_review, TaskStatusEnum.done)
WAITING, APPROVED, CHANGES = FileStatusEnum.pending, FileStatusEnum.approved, FileStatusEnum.needs_changes


def delete_everything(db: Session):
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())


def add_sample_data(db: Session, today: date = None, tag: str = "", password_hash: str = "no password"):
    """Add two agencies with people, projects and tasks. Dates are counted from today.

    tag goes into the email addresses, so the same data can be added many times. Without a password_hash
    nobody can sign in with a password. Returns the ids of the agencies and of the users the demo offers.
    """
    today = today or date.today()
    rows = []

    def add(obj):
        obj.id = generate_uuid()  # set here, so everything can be saved in a few large inserts at the end
        rows.append(obj)
        return obj

    def user(email, name):
        if tag:
            email = email.replace("@", f".{tag}@")
        return add(User(email=email, full_name=name, password_hash=password_hash))

    def member(agency, who, role, client=None):
        add(AgencyMembership(user_id=who.id, agency_id=agency.id, role=role, client_id=client.id if client else None))

    def project(agency, client, name, color, members=()):
        p = add(Project(agency_id=agency.id, client_id=client.id, name=name, color=color))
        for m in members:
            add(ProjectMember(project_id=p.id, user_id=m.id, agency_id=agency.id))
        return p

    def task(p, title, status, priority, due, assignee, about=None, internal=False, hours=(), comments=(), files=()):
        """due: days from today, below zero is in the past.
        hours: (who, days ago, minutes, note). comments: (who, days ago, text, internal).
        files: (who, name, status, internal), with a picture of that name in sample_files."""
        t = add(Task(agency_id=p.agency_id, project_id=p.id, title=title, description=about, status=status, priority=priority,
                     due_date=today + timedelta(days=due), assignee_id=assignee.id if assignee else None,
                     is_internal=internal))
        for who, days_ago, minutes, note in hours:
            add(TimeEntry(agency_id=p.agency_id, task_id=t.id, user_id=who.id, duration_minutes=minutes, note=note,
                          date=today - timedelta(days=days_ago)))
        for n, (who, days_ago, text, is_internal) in enumerate(comments):
            add(Comment(agency_id=p.agency_id, task_id=t.id, user_id=who.id, content=text, is_internal=is_internal,
                        created_at=datetime.combine(today - timedelta(days=days_ago), time(8 + n, 10 + 13 * n))))
        for who, name, file_status, is_internal in files:
            add(FileAttachment(agency_id=p.agency_id, task_id=t.id, uploaded_by_id=who.id, filename=name,
                               file_path=str(SAMPLE_FILES / name), status=file_status, is_internal=is_internal))

    # People
    maya = user("admin@agencyone.com", "Maya Fernandes")
    arjun = user("member@agencyone.com", "Arjun Mehta")
    leah = user("leah@agencyone.com", "Leah Osei")
    tomas = user("admin@agencytwo.com", "Tomas Lindqvist")
    nadia = user("member@agencytwo.com", "Nadia Rahman")
    colin = user("colin@oaklinedental.example", "Colin Marsh")
    elena = user("contact@sharedclient.com", "Elena Rossi")  # a client of both agencies

    # Agency one
    north = add(Agency(name="Northlight Studio"))
    fernhill_n = add(Client(agency_id=north.id, name="Fernhill Coffee"))
    oakline = add(Client(agency_id=north.id, name="Oakline Dental"))
    kestrel = add(Client(agency_id=north.id, name="Kestrel Outdoor"))
    member(north, maya, RoleEnum.agency_admin)
    member(north, arjun, RoleEnum.agency_member)
    member(north, leah, RoleEnum.agency_member)
    member(north, elena, RoleEnum.client_user, fernhill_n)
    member(north, colin, RoleEnum.client_user, oakline)

    website = project(north, fernhill_n, "Fernhill website", "green", [arjun, leah])
    task(website, "Product photos for the shop page", DOING, "medium", -5, leah,
         "Twelve product shots on plain backgrounds, cropped square for the shop grid.",
         hours=[(leah, 6, 330, "Shoot at the roastery"), (leah, 4, 230, "Cutting out and colour")],
         comments=[(leah, 3, "The first set is approved. The jars need another go, the labels are catching the light.", False),
                   (elena, 2, "Thank you. I will post two new jars tomorrow.", False)],
         files=[(leah, "shop-photos-set-1.png", APPROVED, False)])
    task(website, "Menu page design", REVIEW, "high", -3, arjun,
         "The menu as a page people can read on a phone, instead of the PDF they have now.",
         hours=[(arjun, 6, 180, "Layout"), (arjun, 3, 120, "Seasonal section"), (leah, 2, 45, "Checked it on small phones")],
         comments=[(elena, 4, "The seasonal menu changes next week. I will send the new list.", False),
                   (maya, 3, "They change this often. Build it so they can reorder items without us.", True),
                   (arjun, 2, "Version 2 is up. Seasonal items now sit above the regular drinks.", False)],
         files=[(arjun, "menu-page-v2.png", WAITING, False), (maya, "till-price-check.png", WAITING, True)])
    task(website, "Store finder with opening hours", DOING, "high", 0, arjun,
         "Map and list of the six shops, with today's opening hours first.",
         hours=[(arjun, 1, 190, "List view and holiday hours")])
    task(website, "Review budget before phase two", DOING, "high", 1, maya,
         "Check hours used against the quote before we agree the next phase.", internal=True,
         hours=[(maya, 1, 75, "Compared hours with the quote")],
         comments=[(maya, 1, "Photos took longer than planned, the rest is on track. I will raise it before phase two.", True)])
    task(website, "Contact form wording", TODO, "low", 2, leah, "Short labels, and a clear message after sending.")
    task(website, "Move blog posts to the new site", TODO, "medium", 8, leah, "34 posts. Keep the old links working.")
    task(website, "Accessibility check", TODO, "medium", 14, None,
         "Keyboard, contrast and screen reader pass on the five main page types.")
    task(website, "Homepage wireframes", DONE, "high", -13, leah, "Layout only, no colours yet.",
         hours=[(leah, 17, 240, "First draft"), (leah, 15, 120, "Changes after review")],
         comments=[(elena, 14, "Happy with this. Please go ahead.", False)],
         files=[(leah, "home-wireframes.png", APPROVED, False)])

    loyalty = project(north, fernhill_n, "Fernhill loyalty", "pink", [leah])
    task(loyalty, "Points and rewards flow", REVIEW, "high", 3, leah,
         "From the first stamp to the free drink, in three screens.",
         hours=[(leah, 3, 270, "Screens"), (leah, 1, 180, "Changes after a test with two regulars")],
         comments=[(leah, 1, "Three screens, start to finish. The tenth stamp opens the reward by itself.", False)],
         files=[(leah, "rewards-flow.png", WAITING, False)])
    task(loyalty, "Clickable prototype", TODO, "medium", 18, leah, "Enough to test with ten customers in one shop.")
    task(loyalty, "Interview five regular customers", DONE, "high", -9, maya,
         hours=[(maya, 10, 300, "Interviews and notes")])

    booking = project(north, oakline, "Oakline booking", "orange", [arjun])
    task(booking, "Appointment calendar", DOING, "high", -2, arjun, "Week view where a patient picks a free time.",
         hours=[(arjun, 5, 390, "Week view"), (arjun, 4, 275, "Free and taken times")],
         comments=[(colin, 2, "Can we hide the days we are closed? We never open on Sundays.", False)],
         files=[(arjun, "calendar-week-view.png", CHANGES, False)])
    task(booking, "Reminder email text", TODO, "low", 4, arjun, "One email the day before, with a link to change the time.")
    task(booking, "Cancel and rebook an appointment", TODO, "medium", 6, arjun,
         "A patient can move a booking without calling the practice.")
    task(booking, "Sign-in for patients", DONE, "high", -10, arjun, hours=[(arjun, 12, 330, "Sign-in screens")],
         files=[(arjun, "sign-in-screens.png", APPROVED, False)])

    catalogue = project(north, kestrel, "Kestrel catalogue", "blue", [leah])
    task(catalogue, "Get printing quotes", TODO, "medium", -4, maya,
         "Three quotes for 2,000 copies, 48 pages, uncoated paper.", internal=True,
         hours=[(maya, 4, 40, "Wrote to three printers")],
         comments=[(maya, 4, "Two printers have replied. Waiting for the third.", True)])
    task(catalogue, "Tent and backpack spreads", TODO, "medium", 12, leah, "Eight pages. The photos arrive in January.")
    task(catalogue, "Cover options", DONE, "high", -7, leah, "Two directions for the spring cover.",
         hours=[(leah, 9, 495, "Two covers")],
         comments=[(maya, 8, "They picked the blue one.", False)],
         files=[(leah, "cover-options.png", APPROVED, False)])

    form = add(IntakeForm(agency_id=north.id, title="New project request", description="Tell us about your project"))
    add(IntakeSubmission(agency_id=north.id, form_id=form.id, client_name="Priya Nair", client_email="priya@example.com",
                         data_json='{"project": "Online shop for a pottery studio"}'))
    add(Notification(agency_id=north.id, user_id=maya.id, message="New intake submission from Priya Nair"))

    # Agency two
    harbour = add(Agency(name="Harbour Digital"))
    fernhill_h = add(Client(agency_id=harbour.id, name="Fernhill Coffee"))
    peak = add(Client(agency_id=harbour.id, name="Peak Cycles"))
    member(harbour, tomas, RoleEnum.agency_admin)
    member(harbour, nadia, RoleEnum.agency_member)
    member(harbour, elena, RoleEnum.client_user, fernhill_h)

    campaign = project(harbour, fernhill_h, "Fernhill winter ads", "purple", [nadia])
    task(campaign, "Social media calendar", REVIEW, "medium", -1, nadia, "Four weeks, three posts a week.",
         hours=[(nadia, 1, 100, "Four weeks planned")],
         comments=[(nadia, 1, "All four weeks are in. The opening offer moved to the second week.", False)],
         files=[(nadia, "social-calendar.png", WAITING, False)])
    task(campaign, "Media spend plan", DOING, "high", 3, tomas, "How to split the budget between channels.", internal=True,
         hours=[(tomas, 2, 80, "Draft split by channel")])
    task(campaign, "Email to newsletter readers", TODO, "medium", 5, nadia)
    task(campaign, "Window posters for the shops", TODO, "low", 13, nadia, "Six shops, two sizes.")
    task(campaign, "Main campaign picture", DONE, "high", -5, nadia, hours=[(nadia, 7, 270, "Three directions")],
         comments=[(elena, 6, "We like this one best.", False)],
         files=[(nadia, "campaign-picture.png", APPROVED, False)])

    launch = project(harbour, peak, "Peak Cycles launch", "teal")
    task(launch, "Photo shoot list", TODO, "medium", -2, None, "Every shot we need before the bikes go back.")
    task(launch, "Launch page", REVIEW, "high", 6, tomas, "One long page for the new road bike.",
         hours=[(tomas, 3, 140, "First version")],
         files=[(tomas, "launch-page.png", WAITING, False)])

    # Parents first, so every id a row points to is already there
    for table in Base.metadata.sorted_tables:
        db.add_all(r for r in rows if r.__table__ is table)
        db.flush()
    return {
        "agencies": [north.id, harbour.id],
        "users": {"admin": maya.id, "member": arjun.id, "client": elena.id, "other_admin": tomas.id,
                  "leah": leah.id, "nadia": nadia.id, "colin": colin.id},
    }


def seed(db: Session):
    """Replace every row with the sample data."""
    delete_everything(db)
    add_sample_data(db, password_hash=get_password_hash(SAMPLE_PASSWORD))
    db.commit()


if __name__ == "__main__":
    print("Creating tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed(session)
    print("Seed complete!")
