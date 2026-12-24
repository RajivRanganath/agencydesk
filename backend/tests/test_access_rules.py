"""Tenant isolation, role permissions and client visibility, checked across every router.

Two agencies are built with the same shape. Agency A also has a second client and a second
project, so access inside one agency can be checked as well as access between agencies.
"""
import tempfile
from types import SimpleNamespace

import pytest
from sqlalchemy import inspect

import models
from conftest import TestingSessionLocal, app, client, engine
from database import Base
from security import get_password_hash

Role = models.RoleEnum
PASSWORD_HASH = get_password_hash("test")
MISSING = "00000000-0000-0000-0000-000000000000"

with tempfile.NamedTemporaryFile(delete=False) as stored:
    stored.write(b"file content")
STORED_FILE = stored.name


def build_agency(db, key):
    """Create one agency with an admin, a member, a client and one project full of data."""
    def add(obj):
        db.add(obj)
        db.flush()
        return obj

    ids = SimpleNamespace()
    ids.agency = add(models.Agency(name=f"Agency {key}")).id
    ids.client = add(models.Client(agency_id=ids.agency, name=f"Client {key}")).id
    ids.project = add(models.Project(agency_id=ids.agency, client_id=ids.client, name=f"Project {key}")).id
    for role in (Role.agency_admin, Role.agency_member, Role.client_user):
        name = role.value.split("_")[1]  # admin, member, user
        user = add(models.User(email=f"{name}_{key}@test.com", password_hash=PASSWORD_HASH, full_name=f"{name} {key}"))
        add(models.AgencyMembership(user_id=user.id, agency_id=ids.agency, role=role,
                                    client_id=ids.client if role == Role.client_user else None))
        setattr(ids, name, user.id)
    add(models.ProjectMember(project_id=ids.project, user_id=ids.member, agency_id=ids.agency))
    for kind, internal in (("visible", False), ("internal", True)):
        task = add(models.Task(agency_id=ids.agency, project_id=ids.project, title=f"{kind} task {key}",
                               is_internal=internal, assignee_id=ids.member))
        setattr(ids, f"{kind}_task", task.id)
        add(models.TimeEntry(agency_id=ids.agency, task_id=task.id, user_id=ids.member, duration_minutes=60))
    for kind, internal in (("visible", False), ("internal", True)):
        add(models.Comment(agency_id=ids.agency, task_id=ids.visible_task, user_id=ids.admin,
                           content=f"{kind} comment {key}", is_internal=internal))
        file = add(models.FileAttachment(agency_id=ids.agency, task_id=ids.visible_task, uploaded_by_id=ids.member,
                                         filename=f"{kind}_{key}.pdf", file_path=STORED_FILE, is_internal=internal))
        setattr(ids, f"{kind}_file", file.id)
    # A file that is not marked internal, sitting on a task that is
    ids.file_on_internal_task = add(models.FileAttachment(
        agency_id=ids.agency, task_id=ids.internal_task, uploaded_by_id=ids.member,
        filename=f"hidden_{key}.pdf", file_path=STORED_FILE)).id
    ids.notification = add(models.Notification(agency_id=ids.agency, user_id=ids.admin, message=f"note {key}")).id
    ids.form = add(models.IntakeForm(agency_id=ids.agency, title=f"Form {key}")).id
    return ids


@pytest.fixture(autouse=True)
def world():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        a, b = build_agency(db, "a"), build_agency(db, "b")
        # Second client and project in agency A. member_a and user_a have no access to it.
        other_client = models.Client(agency_id=a.agency, name="Other client")
        db.add(other_client)
        db.flush()
        other_project = models.Project(agency_id=a.agency, client_id=other_client.id, name="Other project")
        db.add(other_project)
        db.flush()
        other_task = models.Task(agency_id=a.agency, project_id=other_project.id, title="other task")
        db.add(other_task)
        db.flush()
        other_file = models.FileAttachment(agency_id=a.agency, task_id=other_task.id, uploaded_by_id=a.admin,
                                           filename="other.pdf", file_path=STORED_FILE)
        db.add(other_file)
        db.commit()
        other = SimpleNamespace(client=other_client.id, project=other_project.id, task=other_task.id, file=other_file.id)
    yield SimpleNamespace(a=a, b=b, other=other)
    Base.metadata.drop_all(bind=engine)


def as_user(name, agency_id=None):
    """Return a function that sends requests as this user, inside this agency."""
    login = client.post("/api/auth/login", data={"username": f"{name}@test.com", "password": "test"})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    if agency_id:
        headers["X-Agency-ID"] = agency_id
    return lambda method, path, **kw: client.request(method, path, headers=headers, **kw)


def snapshot():
    """Every row in the database, to prove a refused request changed nothing."""
    with TestingSessionLocal() as db:
        return {
            m.class_.__name__: sorted(
                repr([getattr(row, c.key) for c in inspect(m.class_).columns]) for row in db.query(m.class_))
            for m in Base.registry.mappers
        }


def task_body(project_id, **changes):
    return {"project_id": project_id, "title": "changed", "status": "done", **changes}


def requests_against(target):
    """Every request that reads or changes one agency's data by id."""
    time_entry = {"task_id": target.visible_task, "duration_minutes": 5, "note": "x", "date": "2026-01-01"}
    return {
        "list project tasks": ("GET", f"/api/tasks/?project_id={target.project}", {}),
        "read task": ("GET", f"/api/tasks/{target.visible_task}", {}),
        "create task": ("POST", "/api/tasks/", {"json": task_body(target.project)}),
        "update task": ("PUT", f"/api/tasks/{target.visible_task}", {"json": task_body(target.project)}),
        "change task status": ("PATCH", f"/api/tasks/{target.visible_task}", {"json": {"status": "done"}}),
        "read time entries": ("GET", f"/api/time/{target.visible_task}", {}),
        "read dashboard": ("GET", f"/api/dashboard/{target.project}", {}),
        "read comments": ("GET", f"/api/comments/{target.visible_task}", {}),
        "create comment": ("POST", "/api/comments/", {"json": {"task_id": target.visible_task, "content": "x"}}),
        "list files": ("GET", f"/api/files/{target.visible_task}", {}),
        "upload file": ("POST", f"/api/files/{target.visible_task}", {"files": {"file": ("x.txt", b"x")}}),
        "download file": ("GET", f"/api/files/{target.visible_file}/download", {}),
        "change file status": ("PUT", f"/api/files/{target.visible_file}/status", {"json": {"status": "approved"}}),
        "log time": ("POST", "/api/time/", {"json": time_entry}),
        "remove project member": ("DELETE", f"/api/projects/{target.project}/members/{target.member}", {}),
    }


ACTIONS = list(requests_against(SimpleNamespace(
    project="", visible_task="", visible_file="", member="")))


# ---------- Between agencies ----------

@pytest.mark.parametrize("action", ACTIONS)
def test_admin_cannot_reach_another_agency_by_id(world, action):
    """Admin A stays in their own agency but uses ids that belong to agency B."""
    send = as_user("admin_a", world.a.agency)
    method, path, kwargs = requests_against(world.b)[action]
    before = snapshot()
    assert send(method, path, **kwargs).status_code == 404
    assert snapshot() == before


@pytest.mark.parametrize("action", ACTIONS)
def test_admin_cannot_claim_another_agency_in_the_header(world, action):
    """Admin A sends agency B's id in X-Agency-ID."""
    send = as_user("admin_a", world.b.agency)
    method, path, kwargs = requests_against(world.b)[action]
    before = snapshot()
    assert send(method, path, **kwargs).status_code == 403
    assert snapshot() == before


def test_own_admin_can_do_all_of_it(world):
    """The same requests work for the right admin, so the refusals above mean something."""
    send = as_user("admin_b", world.b.agency)
    for action, (method, path, kwargs) in requests_against(world.b).items():
        assert send(method, path, **kwargs).status_code == 200, action


def test_lists_only_contain_own_agency(world):
    send = as_user("admin_a", world.a.agency)
    assert {p["name"] for p in send("GET", "/api/projects/").json()} == {"Project a", "Other project"}
    assert {t["title"] for t in send("GET", "/api/tasks/").json()} == {"visible task a", "internal task a", "other task"}
    assert [n["message"] for n in send("GET", "/api/notifications/").json()] == ["note a"]
    assert {f["filename"] for f in send("GET", "/api/files/").json()} == {
        "visible_a.pdf", "internal_a.pdf", "hidden_a.pdf", "other.pdf"}
    assert {p["full_name"] for p in send("GET", "/api/team/").json()} == {"admin a", "member a", "user a"}


def test_every_route_checks_login_and_membership(world):
    """Walks the API schema, so a new route without the agency check fails here."""
    open_routes = {"/api/health", "/api/demo", "/api/demo/login", "/api/auth/login", "/api/intake/submit/{form_id}"}
    no_agency_needed = {"/api/auth/me", "/api/invitations/{invitation_id}/accept"}
    outsider = as_user("admin_a", world.b.agency)
    no_agency = as_user("admin_a")
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        if path in open_routes:
            continue
        for method in methods:
            assert client.request(method, path).status_code == 401, (method, path)
            assert outsider(method, path).status_code == 403, (method, path)
            if path not in no_agency_needed:
                assert no_agency(method, path).status_code == 400, (method, path)
            checked += 1
    assert checked >= 21


def test_cannot_mark_someone_elses_notification_read(world):
    as_user("admin_a", world.a.agency)("PUT", f"/api/notifications/{world.b.notification}/read")
    as_user("member_a", world.a.agency)("PUT", f"/api/notifications/{world.a.notification}/read")
    with TestingSessionLocal() as db:
        assert db.query(models.Notification).filter(models.Notification.is_read == True).count() == 0


@pytest.mark.parametrize("assignee", ["b.member", "a.user", "missing"])
def test_task_cannot_be_assigned_outside_agency_staff(world, assignee):
    """Not to another agency's user, not to a client, not to an id that does not exist."""
    user_id = {"b.member": world.b.member, "a.user": world.a.user, "missing": MISSING}[assignee]
    send = as_user("admin_a", world.a.agency)
    body = task_body(world.a.project, assignee_id=user_id)
    before = snapshot()
    assert send("POST", "/api/tasks/", json=body).status_code == 400
    path = f"/api/tasks/{world.a.visible_task}"
    assert send("PUT", path, json=body).status_code == 400
    assert send("PATCH", path, json={"assignee_id": user_id, "status": "done"}).status_code == 400
    assert snapshot() == before


def test_client_invite_must_name_a_client_of_this_agency(world):
    send = as_user("admin_a", world.a.agency)
    invite = {"email": "new@test.com", "role": "client_user"}
    assert send("POST", "/api/invitations/", json={**invite, "client_id": world.b.client}).status_code == 400
    assert send("POST", "/api/invitations/", json=invite).status_code == 400
    assert send("POST", "/api/invitations/", json={**invite, "client_id": world.a.client}).status_code == 200


def test_invitation_only_works_for_the_invited_email(world):
    invite = as_user("admin_a", world.a.agency)(
        "POST", "/api/invitations/", json={"email": "member_b@test.com", "role": "agency_member"}).json()
    path = f"/api/invitations/{invite['invitation_id']}/accept"
    assert as_user("admin_b")("POST", path).status_code == 404
    assert as_user("member_b", world.a.agency)("GET", "/api/projects/").status_code == 403
    assert as_user("member_b")("POST", path).status_code == 200
    # Now a member of agency A, but on none of its projects
    assert as_user("member_b", world.a.agency)("GET", "/api/projects/").json() == []


def test_intake_submission_notifies_only_that_agency(world):
    body = {"client_email": "lead@test.com", "client_name": "Lead", "data_json": "{}"}
    assert client.post(f"/api/intake/submit/{world.b.form}", json=body).status_code == 200
    assert len(as_user("admin_a", world.a.agency)("GET", "/api/notifications/").json()) == 1
    assert len(as_user("admin_b", world.b.agency)("GET", "/api/notifications/").json()) == 2


# ---------- Roles inside one agency ----------

@pytest.mark.parametrize("name", ["member_a", "user_a"])
def test_no_access_to_unassigned_project_in_same_agency(world, name):
    """A member who is not on the project, and a client who does not own it, get nothing."""
    send = as_user(name, world.a.agency)
    target = SimpleNamespace(project=world.other.project, visible_task=world.other.task,
                             visible_file=world.other.file, member=world.a.member)
    before = snapshot()
    for action, (method, path, kwargs) in requests_against(target).items():
        assert send(method, path, **kwargs).status_code in (403, 404), action
    assert snapshot() == before
    assert [p["name"] for p in send("GET", "/api/projects/").json()] == ["Project a"]
    assert "other task" not in [t["title"] for t in send("GET", "/api/tasks/").json()]


@pytest.mark.parametrize("name", ["member_a", "user_a"])
def test_admin_only_actions(world, name):
    send = as_user(name, world.a.agency)
    before = snapshot()
    assert send("POST", "/api/invitations/", json={"email": "x@test.com", "role": "agency_admin"}).status_code == 403
    assert send("POST", "/api/intake/forms", json={"title": "x"}).status_code == 403
    assert send("DELETE", f"/api/projects/{world.a.project}/members/{world.a.member}").status_code == 403
    assert snapshot() == before


def test_member_can_work_on_own_project(world):
    send = as_user("member_a", world.a.agency)
    actions = requests_against(world.a)
    del actions["remove project member"]
    for action, (method, path, kwargs) in actions.items():
        assert send(method, path, **kwargs).status_code == 200, action


def test_removing_a_member_ends_access_and_unassigns_open_tasks(world):
    path = f"/api/projects/{world.a.project}/members/{world.a.member}"
    assert as_user("admin_a", world.a.agency)("DELETE", path).status_code == 200
    member = as_user("member_a", world.a.agency)
    assert member("GET", "/api/tasks/").json() == []
    assert member("GET", f"/api/tasks/{world.a.visible_task}").status_code == 403
    with TestingSessionLocal() as db:
        assert db.get(models.Task, world.a.visible_task).assignee_id is None


def test_file_list_follows_project_access_and_status(world):
    send = as_user("member_a", world.a.agency)
    names = {f["filename"] for f in send("GET", "/api/files/?status=pending").json()}
    assert names == {"visible_a.pdf", "internal_a.pdf", "hidden_a.pdf"}  # not other.pdf
    send("PUT", f"/api/files/{world.a.visible_file}/status", json={"status": "approved"})
    assert "visible_a.pdf" not in [f["filename"] for f in send("GET", "/api/files/?status=pending").json()]


def test_member_team_list_hides_projects_and_clients_they_cannot_see(world):
    with TestingSessionLocal() as db:
        # member_b joins agency A on the other project, and the other client gets a contact
        db.add(models.AgencyMembership(user_id=world.b.member, agency_id=world.a.agency, role=Role.agency_member))
        db.add(models.ProjectMember(project_id=world.other.project, user_id=world.b.member, agency_id=world.a.agency))
        db.add(models.AgencyMembership(user_id=world.b.user, agency_id=world.a.agency, role=Role.client_user,
                                       client_id=world.other.client))
        db.commit()

    def team(name):
        return {p["full_name"]: p["projects"] for p in as_user(name, world.a.agency)("GET", "/api/team/").json()}

    own = {"admin a": [], "member a": ["Project a"], "user a": ["Project a"]}
    assert team("admin_a") == {**own, "member b": ["Other project"], "user b": ["Other project"]}
    assert team("member_a") == {**own, "member b": []}


def test_status_change_touches_nothing_else(world):
    send = as_user("member_a", world.a.agency)
    path = f"/api/tasks/{world.a.visible_task}"
    before = send("GET", path).json()
    assert send("PATCH", path, json={"status": "in_progress"}).json() == {**before, "status": "in_progress"}
    assert send("PATCH", path, json={"status": "nonsense"}).status_code == 422
    assert send("GET", path).json()["status"] == "in_progress"


def test_update_without_a_description_keeps_the_old_one(world):
    send = as_user("admin_a", world.a.agency)
    path = f"/api/tasks/{world.a.visible_task}"
    send("PUT", path, json=task_body(world.a.project, description="Details"))
    assert send("PUT", path, json=task_body(world.a.project)).json()["description"] == "Details"


# ---------- What a client can see and do ----------

def test_client_cannot_see_time_entries_or_the_team(world):
    send = as_user("user_a", world.a.agency)
    assert send("GET", f"/api/time/{world.a.visible_task}").status_code == 403
    assert send("GET", "/api/team/").status_code == 403


def test_client_never_sees_internal_items(world):
    send = as_user("user_a", world.a.agency)
    task = world.a.visible_task
    assert [t["title"] for t in send("GET", "/api/tasks/").json()] == ["visible task a"]
    assert [t["title"] for t in send("GET", f"/api/tasks/?project_id={world.a.project}").json()] == ["visible task a"]
    assert [c["content"] for c in send("GET", f"/api/comments/{task}").json()] == ["visible comment a"]
    assert [f["filename"] for f in send("GET", f"/api/files/{task}").json()] == ["visible_a.pdf"]
    # Not the internal file, and not the ordinary file on the internal task
    assert [f["filename"] for f in send("GET", "/api/files/").json()] == ["visible_a.pdf"]
    stats = send("GET", f"/api/dashboard/{world.a.project}").json()
    assert (stats["total_tasks"], stats["total_hours_logged"]) == (1, 1.0)


def test_client_gets_404_for_anything_on_an_internal_task(world):
    send = as_user("user_a", world.a.agency)
    task = world.a.internal_task
    before = snapshot()
    responses = [
        send("GET", f"/api/tasks/{task}"),
        send("GET", f"/api/comments/{task}"),
        send("GET", f"/api/files/{task}"),
        send("POST", "/api/comments/", json={"task_id": task, "content": "x"}),
        send("POST", f"/api/files/{task}", files={"file": ("x.txt", b"x")}),
        send("PUT", f"/api/files/{world.a.internal_file}/status", json={"status": "approved"}),
        send("GET", f"/api/files/{world.a.internal_file}/download"),
        send("GET", f"/api/files/{world.a.file_on_internal_task}/download"),
        send("PUT", f"/api/files/{world.a.file_on_internal_task}/status", json={"status": "approved"}),
    ]
    assert [r.status_code for r in responses] == [404] * len(responses)
    assert snapshot() == before


def test_client_can_comment_and_approve_but_not_manage(world):
    send = as_user("user_a", world.a.agency)
    actions = requests_against(world.a)
    allowed = {"create comment", "upload file", "change file status"}
    for action, (method, path, kwargs) in actions.items():
        if method != "GET":
            assert send(method, path, **kwargs).status_code == (200 if action in allowed else 403), action
    task = world.a.visible_task
    assert send("POST", "/api/comments/",
                json={"task_id": task, "content": "x", "is_internal": True}).status_code == 403
    assert send("POST", f"/api/files/{task}?is_internal=true", files={"file": ("x.txt", b"x")}).status_code == 403


# ---------- Bad input ----------

def test_empty_comment_is_rejected(world):
    body = {"task_id": world.a.visible_task, "content": ""}
    assert as_user("admin_a", world.a.agency)("POST", "/api/comments/", json=body).status_code == 422


@pytest.mark.parametrize("changes", [{"status": None}, {"priority": None}, {"is_internal": None}])
def test_null_task_fields_are_rejected(world, changes):
    """A stored null used to make every later task list fail."""
    send = as_user("admin_a", world.a.agency)
    assert send("POST", "/api/tasks/", json=task_body(world.a.project, **changes)).status_code == 422
    assert send("GET", "/api/tasks/").status_code == 200


@pytest.mark.parametrize("minutes", [-60, 0, 1441, 10**12])
def test_time_entry_must_be_a_real_duration(world, minutes):
    body = {"task_id": world.a.visible_task, "duration_minutes": minutes, "note": "x", "date": "2026-01-01"}
    assert as_user("admin_a", world.a.agency)("POST", "/api/time/", json=body).status_code == 422


def test_time_entry_is_returned_after_saving(world):
    body = {"task_id": world.a.visible_task, "duration_minutes": 30, "note": "x", "date": "2026-01-01"}
    saved = as_user("admin_a", world.a.agency)("POST", "/api/time/", json=body).json()
    assert saved["duration_minutes"] == 30 and saved["agency_id"] == world.a.agency


def test_status_change_notification_is_readable(world):
    as_user("admin_a", world.a.agency)(
        "PUT", f"/api/tasks/{world.a.visible_task}", json=task_body(world.a.project))
    notes = as_user("member_a", world.a.agency)("GET", "/api/notifications/").json()
    assert notes[0]["message"] == "Task 'visible task a' status changed to done"
