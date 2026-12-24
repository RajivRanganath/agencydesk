from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from database import get_db
import models, schemas, security

router = APIRouter()

def check_project_access(db: Session, project_id: str, context: dict):
    agency_id = context["agency_id"]
    role = context["role"]
    user_id = context["user"].id

    project = db.query(models.Project).filter(
        models.Project.id == project_id,
        models.Project.agency_id == agency_id
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if role == models.RoleEnum.client_user:
        if project.client_id != context["client_id"]:
            raise HTTPException(status_code=403, detail="Access denied")
    elif role == models.RoleEnum.agency_member:
        is_member = db.query(models.ProjectMember).filter(
            models.ProjectMember.project_id == project_id,
            models.ProjectMember.user_id == user_id
        ).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Access denied")
    return project

def check_assignee(db: Session, assignee_id: str, context: dict):
    """A task can only be assigned to staff of the same agency."""
    if assignee_id is None:
        return
    is_staff = db.query(models.AgencyMembership).filter(
        models.AgencyMembership.user_id == assignee_id,
        models.AgencyMembership.agency_id == context["agency_id"],
        models.AgencyMembership.role != models.RoleEnum.client_user
    ).first()
    if not is_staff:
        raise HTTPException(status_code=400, detail="Assignee is not a team member of this agency")

def check_review(status: models.TaskStatusEnum, is_internal: bool):
    """Clients never see internal tasks, so one of those can never be waiting for them."""
    if is_internal and status == models.TaskStatusEnum.client_review:
        raise HTTPException(status_code=400, detail="The client cannot see this task, so it cannot go to client review")

def visible_tasks(db: Session, context: dict, project_id: str = None):
    """Query for every task this person may see in the current agency."""
    agency_id = context["agency_id"]
    role = context["role"]
    user_id = context["user"].id

    query = db.query(models.Task).filter(models.Task.agency_id == agency_id)

    if project_id:
        check_project_access(db, project_id, context)
        query = query.filter(models.Task.project_id == project_id)
    else:
        # If no project_id, we must filter by what they have access to
        if role == models.RoleEnum.client_user:
            query = query.join(models.Project).filter(models.Project.client_id == context["client_id"])
        elif role == models.RoleEnum.agency_member:
            query = query.join(models.ProjectMember, models.ProjectMember.project_id == models.Task.project_id)\
                         .filter(models.ProjectMember.user_id == user_id)

    # CRITICAL: Internal content leaking to clients
    if role == models.RoleEnum.client_user:
        query = query.filter(models.Task.is_internal == False)

    return query

def change_status(db: Session, task: models.Task, new_status: models.TaskStatusEnum, context: dict):
    """Set the status and tell the assignee when it changed."""
    if task.status != new_status and task.assignee_id:
        db.add(models.Notification(
            agency_id=context["agency_id"],
            user_id=task.assignee_id,
            message=f"Task '{task.title}' status changed to {new_status.value.replace('_', ' ')}"
        ))
    task.status = new_status

@router.get("/", response_model=List[schemas.TaskOut])
def get_tasks(project_id: str = None, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    return visible_tasks(db, context, project_id)\
        .options(joinedload(models.Task.project), joinedload(models.Task.assignee))\
        .order_by(models.Task.due_date, models.Task.title).all()

@router.post("/", response_model=schemas.TaskOut)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot create tasks")
        
    check_project_access(db, task.project_id, context)
    check_assignee(db, task.assignee_id, context)
    check_review(task.status, task.is_internal)
    
    new_task = models.Task(
        agency_id=context["agency_id"],
        **task.dict()
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@router.get("/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.agency_id == context["agency_id"]
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    check_project_access(db, task.project_id, context)
    
    if context["role"] == models.RoleEnum.client_user and task.is_internal:
        raise HTTPException(status_code=404, detail="Task not found") # Hide internal status by throwing 404
        
    return task

@router.put("/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: str, task_update: schemas.TaskCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot update tasks or change status")
        
    task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.agency_id == context["agency_id"]
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    check_project_access(db, task.project_id, context)
    check_assignee(db, task_update.assignee_id, context)
    check_review(task_update.status, task_update.is_internal)
    
    # BONUS: Automations & Notifications
    change_status(db, task, task_update.status, context)
    
    task.title = task_update.title
    if "description" in task_update.model_fields_set:
        task.description = task_update.description
    task.priority = task_update.priority
    task.assignee_id = task_update.assignee_id
    task.due_date = task_update.due_date
    task.is_internal = task_update.is_internal
    
    db.commit()
    db.refresh(task)
    return task

@router.patch("/{task_id}", response_model=schemas.TaskOut)
def patch_task(task_id: str, changes: schemas.TaskPatch, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot update tasks or change status")

    task = get_task(task_id, db, context)
    sent = changes.model_fields_set
    if "assignee_id" in sent:
        check_assignee(db, changes.assignee_id, context)
        task.assignee_id = changes.assignee_id
    if "due_date" in sent:
        task.due_date = changes.due_date
    if "status" in sent:
        check_review(changes.status, task.is_internal)
        change_status(db, task, changes.status, context)
    db.commit()
    db.refresh(task)
    return task
