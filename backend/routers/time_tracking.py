from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, security
from pydantic import BaseModel, Field
from datetime import date
from typing import List

router = APIRouter()

class TimeEntryCreate(BaseModel):
    task_id: str
    duration_minutes: int = Field(gt=0, le=24 * 60)
    note: str
    date: date

@router.post("/")
def log_time(entry: TimeEntryCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot log time")
    
    # Check if they can access this task
    from routers.tasks import get_task
    task = get_task(entry.task_id, db, context)
    
    new_entry = models.TimeEntry(
        agency_id=context["agency_id"],
        task_id=entry.task_id,
        user_id=context["user"].id,
        duration_minutes=entry.duration_minutes,
        note=entry.note,
        date=entry.date
    )
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)
    return new_entry

@router.get("/{task_id}", response_model=List[schemas.TimeEntryOut])
def get_time_entries(task_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    # Notes on time entries are written for the team, so clients do not get them
    if context["role"] == models.RoleEnum.client_user:
        raise HTTPException(status_code=403, detail="Clients cannot see time entries")

    from routers.tasks import get_task
    get_task(task_id, db, context)

    return db.query(models.TimeEntry).filter(
        models.TimeEntry.task_id == task_id,
        models.TimeEntry.agency_id == context["agency_id"]
    ).order_by(models.TimeEntry.date.desc(), models.TimeEntry.id).all()
