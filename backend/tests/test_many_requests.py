"""A burst of requests has to finish, also when there are far more requests than database connections."""
import asyncio

import httpx
from fastapi import Depends, FastAPI
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import database


def test_burst_of_requests_does_not_lock_up(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/burst.db", pool_size=3, max_overflow=0, pool_timeout=5)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(database, "slots", asyncio.Semaphore(3))
    app = FastAPI()

    # The connection is taken in a dependency and used again in the endpoint, like in the real routes
    def signed_in(db=Depends(database.get_db)):
        db.execute(text("SELECT 1"))

    @app.get("/")
    def read(db=Depends(database.get_db), _=Depends(signed_in)):
        return db.execute(text("SELECT 1")).scalar()

    async def burst():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test", timeout=None) as c:
            return await asyncio.gather(*(c.get("/") for _ in range(150)))

    assert [r.status_code for r in asyncio.run(burst())] == [200] * 150
