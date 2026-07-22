from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routers import auth, projects, tasks, time_tracking, files, dashboard, comments, invitations, intake, notifications

# Create all tables (in a real app, use alembic)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AgencyDesk API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For dev only
    allow_credentials=True,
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

@app.get("/api/health")
def health_check():
    return {"status": "ok"}
