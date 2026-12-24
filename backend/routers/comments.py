from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, security
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List

router = APIRouter()

class CommentCreate(BaseModel):
    task_id: str
    content: str = Field(min_length=1, max_length=5000)
    is_internal: bool = False

class CommentOut(BaseModel):
    id: str
    task_id: str
    user_id: str
    user_name: str
    content: str
    is_internal: bool
    created_at: datetime
    class Config:
        from_attributes = True

@router.post("/", response_model=CommentOut)
def create_comment(comment: CommentCreate, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    from routers.tasks import get_task
    task = get_task(comment.task_id, db, context)
    
    if context["role"] == models.RoleEnum.client_user and comment.is_internal:
        raise HTTPException(status_code=403, detail="Clients cannot create internal comments")
        
    new_comment = models.Comment(
        agency_id=context["agency_id"],
        task_id=comment.task_id,
        user_id=context["user"].id,
        content=comment.content,
        is_internal=comment.is_internal
    )
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)
    return new_comment

@router.get("/{task_id}", response_model=List[CommentOut])
def get_comments(task_id: str, db: Session = Depends(get_db), context: dict = Depends(security.get_current_agency_context)):
    from routers.tasks import get_task
    task = get_task(task_id, db, context)
    
    query = db.query(models.Comment).filter(
        models.Comment.task_id == task_id,
        models.Comment.agency_id == context["agency_id"]
    )
    
    if context["role"] == models.RoleEnum.client_user:
        query = query.filter(models.Comment.is_internal == False)
        
    return query.order_by(models.Comment.created_at).all()
