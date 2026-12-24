from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from routers.projects import visible_projects
import models, schemas, security

router = APIRouter()

@router.get("/", response_model=List[schemas.TeamMemberOut])
def get_team(db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    """People in the current agency. Members only see project and client names from their own projects."""
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot see the team list")

    is_admin = context["role"] == models.RoleEnum.agency_admin
    projects = visible_projects(db, context).order_by(models.Project.name).all()
    project_names = {p.id: p.name for p in projects}
    client_ids = {p.client_id for p in projects}

    assigned = {}
    for row in db.query(models.ProjectMember).filter(models.ProjectMember.agency_id == context["agency_id"]):
        if row.project_id in project_names:
            assigned.setdefault(row.user_id, set()).add(row.project_id)

    people = []
    memberships = db.query(models.AgencyMembership).filter(
        models.AgencyMembership.agency_id == context["agency_id"]).join(models.User).order_by(models.User.full_name)
    for m in memberships:
        is_client = m.role == models.RoleEnum.client_user
        if is_client and not is_admin and m.client_id not in client_ids:
            continue
        if is_client:
            theirs = [p.id for p in projects if p.client_id == m.client_id]
        else:
            theirs = [p.id for p in projects if p.id in assigned.get(m.user_id, ())]
        people.append({
            "user_id": m.user_id, "full_name": m.user.full_name, "email": m.user.email, "role": m.role,
            "client_name": m.client.name if m.client else None, "projects": [project_names[i] for i in theirs],
            "project_ids": theirs,
        })
    return people
