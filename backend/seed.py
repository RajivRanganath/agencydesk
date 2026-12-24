"""Fills the database with sample data. All existing data is removed first.

python seed.py              drop and recreate the tables, then seed (local development)
python seed.py --data-only  keep the tables made by Alembic and only replace the rows
"""
import sys
from datetime import date, datetime, timedelta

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

    def task(p, title, status, priority, due, assignee, internal=False, hours=(), comments=(), files=()):
        """hours: (who, days ago, minutes, note). comments: (who, text, internal). files: (who, name, status, internal)."""
        t = add(Task(agency_id=p.agency_id, project_id=p.id, title=title, status=status, priority=priority,
                     due_date=today + timedelta(days=due), assignee_id=assignee.id if assignee else None,
                     is_internal=internal))
        for who, days_ago, minutes, note in hours:
            add(TimeEntry(agency_id=p.agency_id, task_id=t.id, user_id=who.id, duration_minutes=minutes, note=note,
                          date=today - timedelta(days=days_ago)))
        for n, (who, text, is_internal) in enumerate(comments):
            add(Comment(agency_id=p.agency_id, task_id=t.id, user_id=who.id, content=text, is_internal=is_internal,
                        created_at=datetime.utcnow() - timedelta(hours=30 - n)))
        for who, name, file_status, is_internal in files:
            # Sample records only: there is no stored file behind them
            add(FileAttachment(agency_id=p.agency_id, task_id=t.id, uploaded_by_id=who.id, filename=name,
                               file_path="sample", status=file_status, is_internal=is_internal))
        return t

    # People
    maya = user("admin@agencyone.com", "Maya Fernandes")
    arjun = user("member@agencyone.com", "Arjun Mehta")
    tomas = user("admin@agencytwo.com", "Tomas Lindqvist")
    nadia = user("member@agencytwo.com", "Nadia Rahman")
    elena = user("contact@sharedclient.com", "Elena Rossi")  # a client of both agencies

    # Agency one
    north = add(Agency(name="Northlight Studio"))
    fernhill_n = add(Client(agency_id=north.id, name="Fernhill Coffee"))
    oakline = add(Client(agency_id=north.id, name="Oakline Dental"))
    add(AgencyMembership(user_id=maya.id, agency_id=north.id, role=RoleEnum.agency_admin))
    add(AgencyMembership(user_id=arjun.id, agency_id=north.id, role=RoleEnum.agency_member))
    add(AgencyMembership(user_id=elena.id, agency_id=north.id, role=RoleEnum.client_user, client_id=fernhill_n.id))

    website = project(north, fernhill_n, "Fernhill website redesign", [arjun])
    task(website, "Homepage wireframes", DONE, "high", -12, arjun,
         hours=[(arjun, 16, 240, "First draft"), (arjun, 14, 150, "Changes after review")],
         comments=[(arjun, "Wireframes for desktop and mobile are ready for review.", False),
                   (elena, "Looks good. Please make the store finder easier to spot.", False)],
         files=[(arjun, "homepage-wireframes.pdf", FileStatusEnum.approved, False)])
    task(website, "Menu page design", DOING, "high", 3, arjun,
         hours=[(arjun, 3, 180, "Layout"), (arjun, 1, 120, "Seasonal menu section")],
         comments=[(elena, "The autumn menu changes next week, I will send the new list.", False),
                   (maya, "Keep the section flexible, they change this often.", True)],
         files=[(arjun, "menu-page-v2.png", FileStatusEnum.pending, False),
                (arjun, "menu-page-cost-notes.xlsx", FileStatusEnum.pending, True)])
    task(website, "Move blog posts to the new site", TODO, "medium", 9, arjun)
    task(website, "Accessibility check", TODO, "medium", 14, None)
    task(website, "Review budget before phase two", DOING, "high", 5, maya, internal=True,
         hours=[(maya, 2, 90, "Compared hours with the estimate")],
         comments=[(maya, "Design is close to the estimate. Raise phase two early.", True)])
    task(website, "Compare hosting options", DONE, "low", -6, arjun, internal=True,
         hours=[(arjun, 8, 75, "Short comparison")])

    loyalty = project(north, fernhill_n, "Fernhill loyalty app", [])
    task(loyalty, "Interview five regular customers", DONE, "high", -4, maya,
         hours=[(maya, 9, 300, "Interviews and notes")])
    task(loyalty, "Points and rewards flow", DOING, "high", 6, maya, hours=[(maya, 1, 160, "Flow diagram")])
    task(loyalty, "Clickable prototype", TODO, "medium", 18, None)
    task(loyalty, "Estimate the build", TODO, "medium", 11, maya, internal=True)

    booking = project(north, oakline, "Oakline booking portal", [arjun])
    task(booking, "Appointment calendar", DOING, "high", 2, arjun,
         hours=[(arjun, 4, 210, "Calendar view"), (arjun, 2, 195, "Time slots")])
    task(booking, "Reminder email text", TODO, "low", 8, arjun)
    task(booking, "Sign-in for patients", DONE, "high", -9, arjun, hours=[(arjun, 11, 330, "Sign-in screens")])
    task(booking, "Security review notes", TODO, "high", 4, maya, internal=True)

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

    campaign = project(harbour, fernhill_h, "Fernhill autumn campaign", [nadia])
    task(campaign, "Campaign key visual", DONE, "high", -5, nadia, hours=[(nadia, 7, 270, "Three directions")],
         comments=[(elena, "We like the second direction.", False)],
         files=[(nadia, "key-visual-b.jpg", FileStatusEnum.approved, False)])
    task(campaign, "Social media calendar", DOING, "medium", 4, nadia, hours=[(nadia, 1, 100, "First two weeks")])
    task(campaign, "Email to newsletter readers", TODO, "medium", 10, nadia)
    task(campaign, "Media spend plan", DOING, "high", 3, tomas, internal=True,
         hours=[(tomas, 2, 80, "Draft split by channel")])

    launch = project(harbour, peak, "Peak Cycles product launch", [])
    task(launch, "Launch page copy", DOING, "high", 7, tomas, hours=[(tomas, 3, 140, "First draft")])
    task(launch, "Photo shoot list", TODO, "medium", 12, None)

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
