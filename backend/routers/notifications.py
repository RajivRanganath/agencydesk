from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import models, schemas, security

router = APIRouter()

@router.get("/", response_model=List[schemas.NotificationOut])
def get_notifications(db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    return db.query(models.Notification).filter(
        models.Notification.user_id == context["user"].id,
        models.Notification.agency_id == context["agency_id"]
    ).order_by(models.Notification.created_at.desc()).all()

@router.put("/{notification_id}/read")
def mark_as_read(notification_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    notif = db.query(models.Notification).filter(
        models.Notification.id == notification_id,
        models.Notification.user_id == context["user"].id,
        models.Notification.agency_id == context["agency_id"]
    ).first()
    
    if notif:
        notif.is_read = True
        db.commit()
    return {"status": "success"}
