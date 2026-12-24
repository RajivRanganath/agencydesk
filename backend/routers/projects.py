from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import models, schemas, security

router = APIRouter()

def visible_projects(db: Session, context: dict):
    """Query for every project this person may see in the current agency."""
    agency_id = context["agency_id"]
    role = context["role"]
    client_id = context["client_id"]
    user_id = context["user"].id

    query = db.query(models.Project).filter(models.Project.agency_id == agency_id)

    # Access control based on role
    if role == models.RoleEnum.client_user:
        if not client_id:
            raise HTTPException(status_code=403, detail="Client user has no associated client ID")
        query = query.filter(models.Project.client_id == client_id)
    elif role == models.RoleEnum.agency_member:
        # Agency members only see projects they are assigned to
        query = query.join(models.ProjectMember).filter(models.ProjectMember.user_id == user_id)
    # agency_admin sees all projects in the agency
    
    return query

@router.get("/", response_model=List[schemas.ProjectOut])
def get_projects(db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    return visible_projects(db, context).order_by(models.Project.name).all()

@router.delete("/{project_id}/members/{user_id}")
def remove_project_member(project_id: str, user_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] != models.RoleEnum.agency_admin:
        raise HTTPException(status_code=403, detail="Only admins can remove members")
        
    member = db.query(models.ProjectMember).filter(
        models.ProjectMember.project_id == project_id,
        models.ProjectMember.user_id == user_id,
        models.ProjectMember.agency_id == context["agency_id"]
    ).first()
    
    if not member:
        raise HTTPException(status_code=404, detail="Member not found in project")
        
    # Edge case: Removing a team member mid-task
    # Decide what happens to tasks assigned to an agency_member removed from a project
    # Implementation: Set assignee_id to NULL for any incomplete tasks
    tasks_to_unassign = db.query(models.Task).filter(
        models.Task.project_id == project_id,
        models.Task.assignee_id == user_id,
        models.Task.agency_id == context["agency_id"],
        models.Task.status != models.TaskStatusEnum.done
    ).all()
    
    for task in tasks_to_unassign:
        task.assignee_id = None
        
    db.delete(member)
    db.commit()
    return {"status": "success", "message": f"Member removed. {len(tasks_to_unassign)} tasks unassigned."}
