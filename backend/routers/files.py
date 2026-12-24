from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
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

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}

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

def get_visible_file(file_id: str, db: Session, context: dict):
    file = db.query(models.FileAttachment).filter(
        models.FileAttachment.id == file_id,
        models.FileAttachment.agency_id == context["agency_id"]
    ).first()

    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    # The file is only as visible as its task: checks the project, the client and internal tasks
    from routers.tasks import get_task
    get_task(file.task_id, db, context)

    if context["role"] == models.RoleEnum.client_user and file.is_internal:
        raise HTTPException(status_code=404, detail="File not found")
    return file

@router.get("/{file_id}/download")
def download_file(file_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    file = get_visible_file(file_id, db, context)
    if not os.path.isfile(file.file_path):
        raise HTTPException(status_code=404, detail="This file is not stored any more")
    # Only plain image types keep their type. Everything else is sent as unknown bytes, so an uploaded
    # page or script is never run by the browser.
    media_type = IMAGE_TYPES.get(os.path.splitext(file.filename)[1].lower(), "application/octet-stream")
    return FileResponse(file.file_path, media_type=media_type, filename=file.filename,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600"})

def move_task_after_decision(db: Session, file: models.FileAttachment, context: dict):
    """A decision on a file the client can see also moves its task along."""
    from routers.tasks import change_status
    task = file.task
    if file.is_internal or task.is_internal:
        return
    Status, FileStatus = models.TaskStatusEnum, models.FileStatusEnum
    if file.status == FileStatus.pending:
        # A decision was taken back
        change_status(db, task, Status.client_review, context)
    elif task.status == Status.client_review:
        if file.status == FileStatus.needs_changes:
            change_status(db, task, Status.in_progress, context)
        elif all(f.status == FileStatus.approved for f in task.files if not f.is_internal):
            change_status(db, task, Status.done, context)

class FileStatusUpdate(schemas.BaseModel):
    status: models.FileStatusEnum

@router.put("/{file_id}/status", response_model=schemas.FileOut)
def update_file_status(file_id: str, status_update: FileStatusUpdate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    file = get_visible_file(file_id, db, context)

    # BONUS: Automations & Notifications
    if file.status != status_update.status:
        notif = models.Notification(
            agency_id=context["agency_id"],
            user_id=file.uploaded_by_id,
            message=f"File '{file.filename}' status updated to {status_update.status.value}"
        )
        db.add(notif)
        file.status = status_update.status
        move_task_after_decision(db, file, context)

    db.commit()
    db.refresh(file)
    return file
