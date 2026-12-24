"""The public demo: one-click sign-in, and a private copy of the sample data for every visitor.

A copy is two agencies and their users, kept apart by the same tenant rules as real agencies.
Nothing here is used unless DEMO_MODE is on.
"""
import json
import secrets
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

import models
import settings
from database import Base
from seed import add_sample_data

DEMO_ACCOUNTS = [
    {"account": "admin", "label": "Agency admin", "name": "Maya Fernandes",
     "description": "Sees every project at Northlight Studio."},
    {"account": "member", "label": "Team member", "name": "Arjun Mehta",
     "description": "Sees only the projects he works on."},
    {"account": "client", "label": "Client", "name": "Elena Rossi",
     "description": "Approves work from two agencies. Never sees internal tasks."},
    {"account": "other_admin", "label": "Admin of another agency", "name": "Tomas Lindqvist",
     "description": "Sees Harbour Digital, and nothing of Northlight Studio."},
]


def remove_sandboxes(db: Session, sandboxes):
    contents = [json.loads(s.data_json) for s in sandboxes]
    agency_ids = [i for c in contents for i in c["agencies"]]
    user_ids = [i for c in contents for i in c["users"].values()]
    for table in reversed(Base.metadata.sorted_tables):
        if "agency_id" in table.c:
            db.execute(table.delete().where(table.c.agency_id.in_(agency_ids)))
    db.query(models.Agency).filter(models.Agency.id.in_(agency_ids)).delete()
    db.query(models.User).filter(models.User.id.in_(user_ids)).delete()
    db.query(models.DemoSandbox).filter(models.DemoSandbox.id.in_([s.id for s in sandboxes])).delete()


def make_room(db: Session):
    """Remove expired copies, and the oldest ones when there are too many."""
    oldest_first = db.query(models.DemoSandbox).order_by(models.DemoSandbox.created_at).all()
    expired = datetime.utcnow() - timedelta(seconds=settings.DEMO_RESET_SECONDS)
    too_many = len(oldest_first) - settings.DEMO_MAX_SANDBOXES + 1
    old = [s for n, s in enumerate(oldest_first) if n < too_many or s.created_at < expired]
    if old:
        remove_sandboxes(db, old)


def open_sandbox(db: Session, account: str, sandbox_id: str = None, today: date = None):
    """Return (sandbox, user) for this account, in the visitor's own copy or in a new one."""
    make_room(db)
    sandbox = db.get(models.DemoSandbox, sandbox_id) if sandbox_id else None
    if not sandbox:
        # Sample dates are counted from the visitor's own date, which can be a day off from the server's
        server_today = date.today()
        if not today or abs((today - server_today).days) > 1:
            today = server_today
        content = add_sample_data(db, today=today, tag=secrets.token_hex(3))
        sandbox = models.DemoSandbox(id=secrets.token_urlsafe(24), data_json=json.dumps(content))
        db.add(sandbox)
    db.commit()
    return sandbox, db.get(models.User, json.loads(sandbox.data_json)["users"][account])
