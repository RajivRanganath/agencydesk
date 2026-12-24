from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
import models, schemas, security

router = APIRouter()

@router.get("/{project_id}", response_model=schemas.DashboardStats)
def get_dashboard(project_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    from routers.tasks import check_project_access
    check_project_access(db, project_id, context)
    
    agency_id = context["agency_id"]
    
    task_query = db.query(models.Task).filter(
        models.Task.project_id == project_id,
        models.Task.agency_id == agency_id
    )
    
    if context["role"] == models.RoleEnum.client_user:
        task_query = task_query.filter(models.Task.is_internal == False)
        
    tasks = task_query.all()
    
    total_tasks = len(tasks)
    todo = sum(1 for t in tasks if t.status == models.TaskStatusEnum.todo)
    in_progress = sum(1 for t in tasks if t.status == models.TaskStatusEnum.in_progress)
    client_review = sum(1 for t in tasks if t.status == models.TaskStatusEnum.client_review)
    done = sum(1 for t in tasks if t.status == models.TaskStatusEnum.done)
    
    # Calculate hours logged. If client_user, they might only see time for client_visible tasks?
    # The spec says "A simple per-project hours summary is enough — no invoicing needed." 
    # "scoped to what the viewer (agency vs client) is allowed to see."
    # So if they can't see internal tasks, they shouldn't see time logged on internal tasks.
    
    task_ids = [t.id for t in tasks]
    total_minutes = 0
    if task_ids:
        total_minutes = db.query(func.sum(models.TimeEntry.duration_minutes))\
            .filter(models.TimeEntry.task_id.in_(task_ids), models.TimeEntry.agency_id == agency_id)\
            .scalar() or 0
            
    return schemas.DashboardStats(
        total_tasks=total_tasks,
        todo_tasks=todo,
        in_progress_tasks=in_progress,
        client_review_tasks=client_review,
        done_tasks=done,
        total_hours_logged=total_minutes / 60.0
    )
