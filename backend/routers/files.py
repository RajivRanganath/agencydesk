from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, security, settings
import os
import shutil
import uuid
from typing import List

router = APIRouter()

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/{task_id}", response_model=schemas.FileOut)
def upload_file(task_id: str, file: UploadFile = File(...), is_internal: bool = False, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    if settings.DEMO_MODE:
        raise HTTPException(status_code=403, detail="File uploads are turned off in the live demo")

    # Check if they can access this task
    from routers.tasks import get_task
    task = get_task(task_id, db, context)
    
    # Client users cannot upload internal files
    if context["role"] == models.RoleEnum.client_user and is_internal:
        raise HTTPException(status_code=403, detail="Clients cannot create internal files")
    
    # The name on disk is random, so the uploaded name cannot pick a path or overwrite another file
    file_location = f"{UPLOAD_DIR}/{uuid.uuid4()}"
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
        
    new_file = models.FileAttachment(
        agency_id=context["agency_id"],
        task_id=task_id,
        uploaded_by_id=context["user"].id,
        filename=file.filename,
        file_path=file_location,
        is_internal=is_internal
    )
    db.add(new_file)
    db.commit()
    db.refresh(new_file)
    return new_file

@router.get("/", response_model=List[schemas.FileOut])
def list_files(status: models.FileStatusEnum = None, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    """Files on every task this person can see, for example ?status=pending."""
    from routers.tasks import visible_tasks
    task_ids = visible_tasks(db, context).with_entities(models.Task.id)
    query = db.query(models.FileAttachment).filter(
        models.FileAttachment.agency_id == context["agency_id"],
        models.FileAttachment.task_id.in_(task_ids)
    )
    if context["role"] == models.RoleEnum.client_user:
        query = query.filter(models.FileAttachment.is_internal == False)
    if status:
        query = query.filter(models.FileAttachment.status == status)
    return query.order_by(models.FileAttachment.filename).all()

@router.get("/{task_id}", response_model=List[schemas.FileOut])
def get_files(task_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    from routers.tasks import get_task
    task = get_task(task_id, db, context)
    
    query = db.query(models.FileAttachment).filter(
        models.FileAttachment.task_id == task_id,
        models.FileAttachment.agency_id == context["agency_id"]
    )
    
    if context["role"] == models.RoleEnum.client_user:
        query = query.filter(models.FileAttachment.is_internal == False)
        
    return query.all()

class FileStatusUpdate(schemas.BaseModel):
    status: models.FileStatusEnum

@router.put("/{file_id}/status", response_model=schemas.FileOut)
def update_file_status(file_id: str, status_update: FileStatusUpdate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    file = db.query(models.FileAttachment).filter(
        models.FileAttachment.id == file_id,
        models.FileAttachment.agency_id == context["agency_id"]
    ).first()
    
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
        
    # The file is only as visible as its task: checks the project, the client and internal tasks
    from routers.tasks import get_task
    get_task(file.task_id, db, context)

    # Check if client can access it
    if context["role"] == models.RoleEnum.client_user and file.is_internal:
        raise HTTPException(status_code=404, detail="File not found")
        
    # BONUS: Automations & Notifications
    if file.status != status_update.status:
        notif = models.Notification(
            agency_id=context["agency_id"],
            user_id=file.uploaded_by_id,
            message=f"File '{file.filename}' status updated to {status_update.status.value}"
        )
        db.add(notif)
        
    file.status = status_update.status
    db.commit()
    db.refresh(file)
    return file
