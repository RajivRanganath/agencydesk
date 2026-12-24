"""Demo mode: sign-in without a password, and a private copy of the sample data for every visitor."""
from datetime import date, datetime, timedelta

import pytest

import models
import settings
from conftest import TestingSessionLocal, client, engine
from database import Base
from demo import DEMO_ACCOUNTS

TABLES = [m.class_ for m in Base.registry.mappers]


@pytest.fixture(autouse=True)
def demo_mode(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def enter(account="admin", sandbox=None, **body):
    """Sign in to the demo. Returns the answer and a function that sends requests in the first agency."""
    data = client.post("/api/demo/login", json={"account": account, "sandbox": sandbox, **body}).json()
    headers = {"Authorization": f"Bearer {data['access_token']}", "X-Agency-ID": data["memberships"][0]["agency_id"]}
    return data, lambda method, path, **kw: client.request(method, path, headers=headers, **kw)


def rows():
    with TestingSessionLocal() as db:
        return {t.__name__: db.query(t).count() for t in TABLES}


def test_demo_is_only_offered_in_demo_mode(monkeypatch):
    assert client.get("/api/demo").json()["accounts"] == DEMO_ACCOUNTS
    monkeypatch.setattr(settings, "DEMO_MODE", False)
    assert client.get("/api/demo").json() == {"accounts": []}
    assert client.post("/api/demo/login", json={"account": "admin"}).status_code == 404
    assert sum(rows().values()) == 0


def test_every_offered_account_works_and_no_other():
    names = {a["account"]: enter(a["account"])[0]["user"]["full_name"] for a in DEMO_ACCOUNTS}
    assert names == {a["account"]: a["name"] for a in DEMO_ACCOUNTS}
    assert client.post("/api/demo/login", json={"account": "leah"}).status_code == 404


def test_visitors_cannot_see_or_change_each_others_data():
    _, first = enter()
    _, second = enter()
    task = first("GET", "/api/tasks/").json()[0]
    assert first("POST", "/api/comments/", json={"task_id": task["id"], "content": "private"}).status_code == 200
    first("PATCH", f"/api/tasks/{task['id']}", json={"status": "done"})

    assert second("GET", f"/api/tasks/{task['id']}").status_code == 404
    assert second("PATCH", f"/api/tasks/{task['id']}", json={"status": "todo"}).status_code == 404
    same_task = next(t for t in second("GET", "/api/tasks/").json() if t["title"] == task["title"])
    assert same_task["status"] == task["status"]
    assert "private" not in [c["content"] for c in second("GET", f"/api/comments/{same_task['id']}").json()]


def test_one_visitor_keeps_their_copy_when_changing_roles():
    login, client_user = enter("client")
    file = client_user("GET", "/api/files/?status=pending").json()[0]
    assert client_user("PUT", f"/api/files/{file['id']}/status", json={"status": "approved"}).status_code == 200
    again, admin = enter("admin", sandbox=login["sandbox"])
    assert again["sandbox"] == login["sandbox"]
    assert admin("GET", f"/api/tasks/{file['task_id']}").json()["status"] == "done"


def test_unknown_sandbox_gives_a_new_copy():
    assert enter(sandbox="made-up")[0]["sandbox"] != "made-up"


def test_nobody_can_sign_in_to_a_copy_with_a_password():
    email = enter()[0]["user"]["email"]
    for password in ("password", "no password", ""):
        response = client.post("/api/auth/login", data={"username": email, "password": password})
        assert response.status_code in (401, 422)


def test_expired_copy_is_removed_completely_and_others_stay():
    old, _ = enter()
    one_copy = rows()
    _, other = enter()
    with TestingSessionLocal() as db:
        db.get(models.DemoSandbox, old["sandbox"]).created_at = datetime.utcnow() - timedelta(days=1)
        db.commit()
    assert enter(sandbox=old["sandbox"])[0]["sandbox"] != old["sandbox"]
    assert rows() == {name: n * 2 for name, n in one_copy.items()}
    assert other("GET", "/api/tasks/").status_code == 200


def test_oldest_copy_makes_room_when_the_demo_is_full(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MAX_SANDBOXES", 2)
    _, first = enter()
    _, second = enter()
    enter()
    assert rows()["DemoSandbox"] == 2
    assert first("GET", "/api/tasks/").status_code == 401  # signed out, the next sign-in makes a new copy
    assert second("GET", "/api/tasks/").status_code == 200


@pytest.mark.parametrize("days, used", [(1, 1), (-1, -1), (400, 0)])
def test_dates_follow_the_visitors_own_day(days, used):
    """Someone east of the server is already in tomorrow. A made-up date is ignored."""
    _, send = enter(today=str(date.today() + timedelta(days=days)))
    due = next(t["due_date"] for t in send("GET", "/api/tasks/").json() if t["title"].startswith("Store finder"))
    assert due == str(date.today() + timedelta(days=used))


def test_uploads_and_joining_other_agencies_are_off():
    _, send = enter()
    task = send("GET", "/api/tasks/").json()[0]["id"]
    assert send("POST", f"/api/files/{task}", files={"file": ("x.html", b"x")}).status_code == 403
    _, other = enter()
    email = other("GET", "/api/auth/me").json()["email"]
    invite = send("POST", "/api/invitations/", json={"email": email, "role": "agency_admin"}).json()
    assert other("POST", f"/api/invitations/{invite['invitation_id']}/accept").status_code == 403
