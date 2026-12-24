"""The client review status, what a decision on a file does to its task, and file downloads."""
import pytest

import models
from conftest import TestingSessionLocal
from test_access_rules import STORED_FILE, as_user, task_body, world  # noqa: F401 (world is a fixture)


def status_of(world):
    return as_user("admin_a", world.a.agency)("GET", f"/api/tasks/{world.a.visible_task}").json()["status"]


def send_to_client(world):
    path = f"/api/tasks/{world.a.visible_task}"
    assert as_user("admin_a", world.a.agency)("PATCH", path, json={"status": "client_review"}).status_code == 200


def decide(world, decision, file=None, name="user_a"):
    path = f"/api/files/{file or world.a.visible_file}/status"
    assert as_user(name, world.a.agency)("PUT", path, json={"status": decision}).status_code == 200


def test_client_approval_finishes_the_task(world):
    send_to_client(world)
    decide(world, "approved")
    assert status_of(world) == "done"
    assert as_user("member_a", world.a.agency)("GET", "/api/notifications/").json()  # the assignee is told


def test_change_request_puts_the_task_back_in_progress(world):
    send_to_client(world)
    decide(world, "needs_changes")
    assert status_of(world) == "in_progress"


def test_task_waits_until_every_file_the_client_sees_is_approved(world):
    with TestingSessionLocal() as db:
        second = models.FileAttachment(agency_id=world.a.agency, task_id=world.a.visible_task, filename="second.pdf",
                                       uploaded_by_id=world.a.member, file_path=STORED_FILE)
        db.add(second)
        db.commit()
        second_id = second.id
    send_to_client(world)
    decide(world, "approved")
    assert status_of(world) == "client_review"
    decide(world, "approved", file=second_id)
    assert status_of(world) == "done"  # the internal file on this task is still pending and does not count


def test_taking_a_decision_back_returns_the_task_to_review(world):
    send_to_client(world)
    decide(world, "approved")
    decide(world, "pending")
    assert status_of(world) == "client_review"


def test_decision_leaves_a_task_alone_when_it_is_not_in_review(world):
    decide(world, "approved")
    assert status_of(world) == "todo"


def test_internal_file_never_moves_the_task(world):
    send_to_client(world)
    for decision in ("approved", "needs_changes", "pending"):
        decide(world, decision, file=world.a.internal_file, name="admin_a")
        assert status_of(world) == "client_review"


def test_internal_task_cannot_go_to_client_review(world):
    send = as_user("admin_a", world.a.agency)
    body = task_body(world.a.project, status="client_review", is_internal=True)
    assert send("POST", "/api/tasks/", json=body).status_code == 400
    assert send("PUT", f"/api/tasks/{world.a.visible_task}", json=body).status_code == 400
    assert send("PATCH", f"/api/tasks/{world.a.internal_task}", json={"status": "client_review"}).status_code == 400


def test_dashboard_counts_every_status(world):
    send_to_client(world)
    stats = as_user("admin_a", world.a.agency)("GET", f"/api/dashboard/{world.a.project}").json()
    assert (stats["total_tasks"], stats["todo_tasks"], stats["client_review_tasks"]) == (2, 1, 1)


def test_patch_changes_only_the_fields_that_are_sent(world):
    send = as_user("admin_a", world.a.agency)
    path = f"/api/tasks/{world.a.visible_task}"
    before = send("GET", path).json()
    assert send("PATCH", path, json={"due_date": "2026-03-01"}).json() == {**before, "due_date": "2026-03-01"}
    cleared = send("PATCH", path, json={"assignee_id": None}).json()
    assert cleared == {**before, "due_date": "2026-03-01", "assignee_id": None, "assignee_name": None}
    assert send("PATCH", path, json={}).json() == cleared
    assert send("PATCH", path, json={"status": None}).status_code == 422


def upload(world, name, content=b"file content"):
    files = {"file": (name, content, "text/html")}
    saved = as_user("member_a", world.a.agency)("POST", f"/api/files/{world.a.visible_task}", files=files).json()
    return as_user("user_a", world.a.agency)("GET", f"/api/files/{saved['id']}/download")


def test_client_can_download_what_the_team_uploaded(world):
    response = upload(world, "design.png", b"picture")
    assert response.content == b"picture"
    assert response.headers["content-type"] == "image/png"


@pytest.mark.parametrize("name", ["page.html", "drawing.svg", "script.js", "no-extension"])
def test_uploaded_pages_and_scripts_are_only_ever_downloaded(world, name):
    headers = upload(world, name).headers
    assert headers["content-type"] == "application/octet-stream"
    assert headers["content-disposition"].startswith("attachment")
    assert headers["x-content-type-options"] == "nosniff"


def test_missing_stored_file_is_a_404(world):
    with TestingSessionLocal() as db:
        db.get(models.FileAttachment, world.a.visible_file).file_path = "gone"
        db.commit()
    assert as_user("admin_a", world.a.agency)("GET", f"/api/files/{world.a.visible_file}/download").status_code == 404
