"""Sample data, body limit and the secret key."""
import os
import subprocess
import sys

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from body_limit import BodyLimitMiddleware
from conftest import TestingSessionLocal, client, engine
from database import Base
from models import FileAttachment
from seed import SAMPLE_PASSWORD, seed


@pytest.fixture
def seeded():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        seed(db)
        seed(db)  # a second run replaces the data instead of adding to it
    yield
    Base.metadata.drop_all(bind=engine)


def test_sample_accounts_see_only_their_own_projects(seeded):
    expected = {
        "admin@agencyone.com": [{"Fernhill website", "Fernhill loyalty", "Oakline booking", "Kestrel catalogue"}],
        "member@agencyone.com": [{"Fernhill website", "Oakline booking"}],
        "contact@sharedclient.com": [{"Fernhill website", "Fernhill loyalty"}, {"Fernhill winter ads"}],
        "admin@agencytwo.com": [{"Fernhill winter ads", "Peak Cycles launch"}],
    }
    for email, projects in expected.items():
        login = client.post("/api/auth/login", data={"username": email, "password": SAMPLE_PASSWORD}).json()
        seen = [
            {p["name"] for p in client.get("/api/projects/", headers={
                "Authorization": f"Bearer {login['access_token']}", "X-Agency-ID": m["agency_id"]}).json()}
            for m in sorted(login["memberships"], key=lambda m: m["agency_name"], reverse=True)
        ]
        assert seen == projects, email


def test_every_sample_file_can_be_opened(seeded):
    with TestingSessionLocal() as db:
        paths = [f.file_path for f in db.query(FileAttachment)]
    assert len(paths) >= 10 and all(os.path.isfile(p) for p in paths)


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
