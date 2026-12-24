import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

import settings
from body_limit import BodyLimitMiddleware
from database import DATABASE_URL, engine, Base, get_db
from demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from seed import seed_data
from routers import auth, projects, tasks, time_tracking, files, dashboard, comments, invitations, intake, notifications, team

# SQLite is only for quick local runs, so its tables are made here. PostgreSQL uses Alembic.
if DATABASE_URL.startswith("sqlite"):
    Base.metadata.create_all(bind=engine)

async def reset_demo_regularly():
    while True:
        await asyncio.sleep(settings.DEMO_RESET_SECONDS)
        try:
            await asyncio.to_thread(seed_data, data_only=True)
        except Exception as error:  # keep the old data and try again next time
            print("Demo reset failed:", error)

@asynccontextmanager
async def lifespan(app):
    """In demo mode, replace all data with the sample data at startup and every few hours."""
    if not settings.DEMO_MODE:
        yield
        return
    seed_data(data_only=True)
    resets = asyncio.create_task(reset_demo_regularly())
    yield
    resets.cancel()

app = FastAPI(title="AgencyDesk API", lifespan=lifespan)

app.add_middleware(BodyLimitMiddleware, max_bytes=settings.MAX_BODY_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(time_tracking.router, prefix="/api/time", tags=["time_tracking"])
app.include_router(files.router, prefix="/api/files", tags=["files"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(comments.router, prefix="/api/comments", tags=["comments"])
app.include_router(invitations.router, prefix="/api/invitations", tags=["invitations"])
app.include_router(intake.router, prefix="/api/intake", tags=["intake"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(team.router, prefix="/api/team", tags=["team"])

@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}

@app.get("/api/demo")
def demo_accounts():
    """Tells the sign-in page which demo buttons to show. Empty outside demo mode."""
    if not settings.DEMO_MODE:
        return {"accounts": []}
    return {"accounts": [{**account, "password": DEMO_PASSWORD} for account in DEMO_ACCOUNTS]}

DIST = Path(settings.FRONTEND_DIST).resolve()

if (DIST / "index.html").is_file():
    @app.exception_handler(404)
    async def serve_frontend(request: Request, exc):
        """Paths the API does not know belong to the React app, so a refresh on /tasks works."""
        path = request.url.path
        if request.method not in ("GET", "HEAD") or path.startswith("/api/"):
            return await http_exception_handler(request, exc)
        file = (DIST / path.lstrip("/")).resolve()
        if file.is_relative_to(DIST) and file.is_file():
            return FileResponse(file)
        if path.startswith("/assets/"):
            return await http_exception_handler(request, exc)
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
