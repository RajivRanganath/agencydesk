"""Demo sign-in, sample data, body limit and the secret key."""
import os
import subprocess
import sys

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

import settings
from body_limit import BodyLimitMiddleware
from conftest import TestingSessionLocal, client, engine
from database import Base
from demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from seed import seed


@pytest.fixture
def seeded():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        seed(db)
        seed(db)  # a second run replaces the data instead of adding to it
    yield
    Base.metadata.drop_all(bind=engine)


def test_demo_accounts_see_only_their_own_projects(seeded):
    expected = {
        "admin@agencyone.com": [{"Fernhill website redesign", "Fernhill loyalty app", "Oakline booking portal",
                                  "Kestrel spring catalogue"}],
        "member@agencyone.com": [{"Fernhill website redesign", "Oakline booking portal"}],
        "contact@sharedclient.com": [{"Fernhill website redesign", "Fernhill loyalty app"}, {"Fernhill seasonal campaign"}],
        "admin@agencytwo.com": [{"Fernhill seasonal campaign", "Peak Cycles product launch"}],
    }
    assert {a["email"] for a in DEMO_ACCOUNTS} == set(expected)
    for email, projects in expected.items():
        login = client.post("/api/auth/login", data={"username": email, "password": DEMO_PASSWORD}).json()
        seen = [
            {p["name"] for p in client.get("/api/projects/", headers={
                "Authorization": f"Bearer {login['access_token']}", "X-Agency-ID": m["agency_id"]}).json()}
            for m in sorted(login["memberships"], key=lambda m: m["agency_name"], reverse=True)
        ]
        assert seen == projects, email


def test_demo_accounts_are_only_offered_in_demo_mode(monkeypatch):
    assert client.get("/api/demo").json() == {"accounts": []}
    monkeypatch.setattr(settings, "DEMO_MODE", True)
    assert len(client.get("/api/demo").json()["accounts"]) == 4


def test_uploads_are_off_in_demo_mode(seeded, monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True)
    login = client.post("/api/auth/login", data={"username": "admin@agencyone.com", "password": DEMO_PASSWORD}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}", "X-Agency-ID": login["memberships"][0]["agency_id"]}
    task_id = client.get("/api/tasks/", headers=headers).json()[0]["id"]
    response = client.post(f"/api/files/{task_id}", headers=headers, files={"file": ("x.html", b"x")})
    assert response.status_code == 403


def test_large_bodies_are_refused():
    small = FastAPI()
    small.add_middleware(BodyLimitMiddleware, max_bytes=100)

    @small.post("/")
    async def echo(request: Request):
        return len(await request.body())

    @small.post("/json")
    def echo_json(data: dict):
        return data

    c = TestClient(small)
    assert c.post("/", content=b"x" * 100).json() == 100
    assert c.post("/", content=b"x" * 101).status_code == 413
    # No content-length header: the size is only known while reading
    assert c.post("/", content=iter([b"x" * 60, b"x" * 60])).status_code == 413
    assert c.post("/json", content=iter([b'{"a": "', b"x" * 100, b'"}'])).status_code == 413


def test_secret_key_is_random_unless_set():
    def key(**env):
        clean = {k: v for k, v in os.environ.items() if k != "SECRET_KEY"}
        return subprocess.run([sys.executable, "-c", "import security; print(security.SECRET_KEY)"],
                              env={**clean, **env}, capture_output=True, text=True, check=True).stdout.strip()

    first, second = key(), key(SECRET_KEY="")
    assert first != second and len(first) >= 32 and len(second) >= 32
    assert key(SECRET_KEY="from-the-environment") == "from-the-environment"
