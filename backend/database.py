import asyncio
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./agencydesk.db")

# Requests that may use the database at the same time. PostgreSQL has to allow at least this many connections.
MAX_CONNECTIONS = int(os.getenv("DB_MAX_CONNECTIONS", 20))

# Use standard sync engine for simplicity and compatibility with SQLite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    # An in-memory SQLite database has its own kind of pool
    **({} if ":memory:" in DATABASE_URL else {"pool_size": MAX_CONNECTIONS, "max_overflow": 0}),
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

slots = asyncio.Semaphore(MAX_CONNECTIONS)

async def get_db():
    """One database session per request.

    Requests over the limit wait here, without using up a worker thread. When they waited inside a thread
    instead, a burst of visitors could fill every thread, and the requests that already had a connection
    could not finish and give it back.
    """
    async with slots:
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()
