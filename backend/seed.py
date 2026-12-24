"""Fills the database with sample data. All existing data is removed first.

python seed.py              drop and recreate the tables, then seed (local development)
python seed.py --data-only  keep the tables made by Alembic and only replace the rows
"""
import sys
from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from demo import DEMO_PASSWORD
from models import (
    Agency, AgencyMembership, Client, Comment, FileAttachment, FileStatusEnum, IntakeForm, IntakeSubmission,
    Notification, Project, ProjectMember, RoleEnum, Task, TaskStatusEnum, TimeEntry, User,
)
from security import get_password_hash

TODO, DOING, DONE = TaskStatusEnum.todo, TaskStatusEnum.in_progress, TaskStatusEnum.done


def seed(db: Session):
    """Replace every row in one transaction, so a running app never sees a half-filled database."""
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())

    today = date.today()
    # The demo password is public, so a cheap hash is fine and keeps sign-in quick on small servers
    password_hash = get_password_hash(DEMO_PASSWORD, rounds=8)

    def add(obj):
        db.add(obj)
        db.flush()  # fills in the id
        return obj

    def user(email, name):
        return add(User(email=email, full_name=name, password_hash=password_hash))

    def project(agency, client, name, members=()):
        p = add(Project(agency_id=agency.id, client_id=client.id, name=name))
        for m in members:
            add(ProjectMember(project_id=p.id, user_id=m.id, agency_id=agency.id))
        return p

    def task(p, title, status, priority, due, assignee, about=None, internal=False, hours=(), comments=(), files=()):
        """due: days from today, below zero is in the past.
        hours: (who, days ago, minutes, note). comments: (who, text, internal). files: (who, name, status, internal)."""
        t = add(Task(agency_id=p.agency_id, project_id=p.id, title=title, description=about, status=status, priority=priority,
                     due_date=today + timedelta(days=due), assignee_id=assignee.id if assignee else None,
                     is_internal=internal))
        for who, days_ago, minutes, note in hours:
            add(TimeEntry(agency_id=p.agency_id, task_id=t.id, user_id=who.id, duration_minutes=minutes, note=note,
                          date=today - timedelta(days=days_ago)))
        for n, (who, text, is_internal) in enumerate(comments):
            add(Comment(agency_id=p.agency_id, task_id=t.id, user_id=who.id, content=text, is_internal=is_internal,
                        # One comment a day up to yesterday, during working hours
                        created_at=datetime.combine(today - timedelta(days=len(comments) - n), time(8 + n, 10 + 13 * n))))
        for who, name, file_status, is_internal in files:
            # Sample records only: there is no stored file behind them
            add(FileAttachment(agency_id=p.agency_id, task_id=t.id, uploaded_by_id=who.id, filename=name,
                               file_path="sample", status=file_status, is_internal=is_internal))
        return t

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
    add(AgencyMembership(user_id=maya.id, agency_id=north.id, role=RoleEnum.agency_admin))
    add(AgencyMembership(user_id=arjun.id, agency_id=north.id, role=RoleEnum.agency_member))
    add(AgencyMembership(user_id=leah.id, agency_id=north.id, role=RoleEnum.agency_member))
    add(AgencyMembership(user_id=elena.id, agency_id=north.id, role=RoleEnum.client_user, client_id=fernhill_n.id))
    add(AgencyMembership(user_id=colin.id, agency_id=north.id, role=RoleEnum.client_user, client_id=oakline.id))

    website = project(north, fernhill_n, "Fernhill website redesign", [arjun, leah])
    task(website, "Homepage wireframes", DONE, "high", -12, arjun,
         "Desktop and mobile wireframes for the homepage. The store finder has to be reachable without scrolling.",
         hours=[(arjun, 16, 240, "First draft"), (arjun, 14, 150, "Changes after review")],
         comments=[(arjun, "Wireframes for desktop and mobile are ready for review.", False),
                   (elena, "Looks good. Please make the store finder easier to spot.", False),
                   (arjun, "Moved it into the header on both sizes.", False)],
         files=[(arjun, "homepage-wireframes.pdf", FileStatusEnum.approved, False)])
    task(website, "Menu page design", DOING, "high", -2, arjun,
         "One page for drinks and food, with a seasonal section at the top that Fernhill can edit themselves.\n\n"
         "Prices come from their till export, so leave room for three sizes per drink.",
         hours=[(arjun, 4, 180, "Layout"), (arjun, 2, 120, "Seasonal section"), (leah, 1, 45, "Checked prices on mobile")],
         comments=[(elena, "The seasonal menu changes next week. I will send the new list on Monday.", False),
                   (maya, "They change this often. Build the section so they can reorder it without us.", True),
                   (arjun, "Version 2 is attached. The seasonal items now sit above the regular drinks.", False)],
         files=[(arjun, "menu-page-v2.png", FileStatusEnum.pending, False),
                (arjun, "menu-page-cost-notes.xlsx", FileStatusEnum.pending, True)])
    task(website, "Product photos for the shop page", DOING, "medium", -4, leah,
         "Twelve bags and four brewing kits, white background, same angle for all.",
         hours=[(leah, 5, 210, "Shoot at the roastery")],
         comments=[(leah, "Two of the bags have the old label. Can you send new ones?", False),
                   (elena, "They are in the post, you should have them in a day or two.", False)],
         files=[(leah, "shop-photos-first-set.zip", FileStatusEnum.needs_changes, False)])
    task(website, "Store finder with opening hours", DOING, "high", 1, arjun,
         "Map plus a plain list. Holiday hours override the normal ones.",
         hours=[(arjun, 1, 165, "List view and holiday hours")])
    task(website, "Contact form wording", TODO, "low", 3, leah,
         "Shorter labels, and say how long a reply normally takes.")
    task(website, "Move blog posts to the new site", TODO, "medium", 9, leah,
         "48 posts. Keep the old addresses working with redirects.")
    task(website, "Accessibility check", TODO, "medium", 14, None,
         "Keyboard, contrast and screen reader pass on the five main page types.")
    task(website, "Review budget before phase two", DOING, "high", 2, maya,
         "Compare hours so far with the estimate and decide what to raise with Fernhill.", internal=True,
         hours=[(maya, 2, 90, "Compared hours with the estimate")],
         comments=[(maya, "Design is close to the estimate. Raise phase two early.", True),
                   (arjun, "The menu page took longer than planned, the rest is on track.", True)])
    task(website, "Compare hosting options", DONE, "low", -6, arjun, internal=True,
         hours=[(arjun, 8, 75, "Short comparison")])

    loyalty = project(north, fernhill_n, "Fernhill loyalty app", [leah])
    task(loyalty, "Interview five regular customers", DONE, "high", -8, maya,
         hours=[(maya, 9, 300, "Interviews and notes")])
    task(loyalty, "Points and rewards flow", DOING, "high", 4, leah,
         "From scanning the code at the till to redeeming a free drink. Cover the case where the phone is offline.",
         hours=[(leah, 1, 160, "Flow diagram")],
         comments=[(elena, "Staff asked if they can add points by hand when the scanner fails.", False)],
         files=[(leah, "rewards-flow.pdf", FileStatusEnum.pending, False)])
    task(loyalty, "Clickable prototype", TODO, "medium", 18, leah)
    task(loyalty, "Estimate the build", TODO, "medium", 11, maya, internal=True)

    booking = project(north, oakline, "Oakline booking portal", [arjun])
    task(booking, "Appointment calendar", DOING, "high", -1, arjun,
         "Week view for reception, day view for patients. Slots are 15 minutes.",
         hours=[(arjun, 4, 210, "Calendar view"), (arjun, 3, 195, "Time slots")],
         comments=[(colin, "Reception needs to block out lunch for each dentist separately.", False),
                   (arjun, "Added. You can set it per dentist in the week view.", False)])
    task(booking, "Reminder email text", TODO, "low", 5, arjun,
         "Two reminders: one week before and the day before.")
    task(booking, "Cancel and rebook an appointment", TODO, "medium", 7, arjun,
         "Patients can do this up to 24 hours before. After that they are asked to call.")
    task(booking, "Sign-in for patients", DONE, "high", -9, arjun, hours=[(arjun, 11, 330, "Sign-in screens")],
         files=[(arjun, "sign-in-screens.pdf", FileStatusEnum.approved, False)])
    task(booking, "Security review notes", TODO, "high", 6, maya, internal=True)

    catalogue = project(north, kestrel, "Kestrel spring catalogue", [leah])
    task(catalogue, "Page plan", DONE, "medium", -10, leah, hours=[(leah, 12, 120, "48 page plan")])
    task(catalogue, "Cover options", DOING, "high", 0, leah,
         "Three covers: product, landscape and type only.", hours=[(leah, 2, 200, "Three covers")],
         files=[(leah, "catalogue-covers.pdf", FileStatusEnum.pending, False)])
    task(catalogue, "Tent and backpack spreads", TODO, "medium", 12, leah)
    task(catalogue, "Get printing quotes", TODO, "medium", -3, maya,
         "Ask three printers for 5,000 copies on recycled paper.", internal=True,
         comments=[(maya, "Two quotes are in. Waiting for the third.", True)])
    task(catalogue, "Size tables", TODO, "low", 16, None)

    form = add(IntakeForm(agency_id=north.id, title="New project request", description="Tell us about your project"))
    add(IntakeSubmission(agency_id=north.id, form_id=form.id, client_name="Priya Nair", client_email="priya@example.com",
                         data_json='{"project": "Online shop for a pottery studio"}'))
    add(Notification(agency_id=north.id, user_id=maya.id, message="New intake submission from Priya Nair"))
    add(Notification(agency_id=north.id, user_id=arjun.id,
                     message="File 'homepage-wireframes.pdf' status updated to approved"))

    # Agency two
    harbour = add(Agency(name="Harbour Digital"))
    fernhill_h = add(Client(agency_id=harbour.id, name="Fernhill Coffee"))
    peak = add(Client(agency_id=harbour.id, name="Peak Cycles"))
    add(AgencyMembership(user_id=tomas.id, agency_id=harbour.id, role=RoleEnum.agency_admin))
    add(AgencyMembership(user_id=nadia.id, agency_id=harbour.id, role=RoleEnum.agency_member))
    add(AgencyMembership(user_id=elena.id, agency_id=harbour.id, role=RoleEnum.client_user, client_id=fernhill_h.id))

    campaign = project(harbour, fernhill_h, "Fernhill seasonal campaign", [nadia])
    task(campaign, "Campaign key visual", DONE, "high", -5, nadia, hours=[(nadia, 7, 270, "Three directions")],
         comments=[(elena, "We like the second direction.", False)],
         files=[(nadia, "key-visual-b.jpg", FileStatusEnum.approved, False)])
    task(campaign, "Social media calendar", DOING, "medium", -1, nadia,
         "Six weeks, three posts a week.", hours=[(nadia, 1, 100, "First two weeks")],
         files=[(nadia, "social-calendar.xlsx", FileStatusEnum.pending, False)])
    task(campaign, "Email to newsletter readers", TODO, "medium", 5, nadia)
    task(campaign, "Window posters for the shops", TODO, "low", 13, nadia)
    task(campaign, "Media spend plan", DOING, "high", 3, tomas, internal=True,
         hours=[(tomas, 2, 80, "Draft split by channel")])

    launch = project(harbour, peak, "Peak Cycles product launch")
    task(launch, "Launch page copy", DOING, "high", 6, tomas, hours=[(tomas, 3, 140, "First draft")])
    task(launch, "Photo shoot list", TODO, "medium", -2, None)

    db.commit()


def seed_data(data_only=False):
    if not data_only:
        print("Creating tables...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
    print("Seed complete!")


if __name__ == "__main__":
    seed_data(data_only="--data-only" in sys.argv)
