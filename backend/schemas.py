from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime
from models import RoleEnum, TaskStatusEnum, FileStatusEnum

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str

class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    class Config:
        orm_mode = True
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None
    agency_id: Optional[str] = None
    role: Optional[str] = None
    client_id: Optional[str] = None

class AgencyMembershipOut(BaseModel):
    id: str
    agency_id: str
    agency_name: str
    role: RoleEnum
    client_id: Optional[str]
    class Config:
        orm_mode = True
        from_attributes = True

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserOut
    memberships: List[AgencyMembershipOut]

class TaskCreate(BaseModel):
    project_id: str
    title: str
    description: Optional[str] = None
    status: TaskStatusEnum = TaskStatusEnum.todo
    priority: str = "medium"
    assignee_id: Optional[str] = None
    due_date: Optional[date] = None
    is_internal: bool = False

class TaskPatch(BaseModel):
    """Only the fields that are sent are changed. The status can be left out, but not emptied."""
    status: TaskStatusEnum = None
    assignee_id: Optional[str] = None
    due_date: Optional[date] = None

class TaskOut(BaseModel):
    id: str
    project_id: str
    project_name: str
    title: str
    description: Optional[str]
    status: TaskStatusEnum
    priority: str
    assignee_id: Optional[str]
    assignee_name: Optional[str]
    due_date: Optional[date]
    is_internal: bool
    class Config:
        orm_mode = True
        from_attributes = True

class ProjectOut(BaseModel):
    id: str
    name: str
    client_id: str
    client_name: str
    color: Optional[str]
    class Config:
        from_attributes = True

class IntakeFormCreate(BaseModel):
    title: str
    description: Optional[str] = None
    
class IntakeSubmissionCreate(BaseModel):
    client_email: EmailStr
    client_name: str
    data_json: str

class NotificationOut(BaseModel):
    id: str
    message: str
    is_read: bool
    created_at: datetime
    class Config:
        from_attributes = True

class DashboardStats(BaseModel):
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    client_review_tasks: int
    done_tasks: int
    total_hours_logged: float

class InviteCreate(BaseModel):
    email: EmailStr
    role: RoleEnum
    client_id: Optional[str] = None

class TimeEntryOut(BaseModel):
    id: str
    user_name: str
    duration_minutes: int
    note: Optional[str]
    date: date
    class Config:
        from_attributes = True

class FileOut(BaseModel):
    id: str
    task_id: str
    task_title: str
    project_id: str
    project_name: str
    filename: str
    uploaded_by_name: str
    is_internal: bool
    status: FileStatusEnum
    class Config:
        from_attributes = True

class TeamMemberOut(BaseModel):
    user_id: str
    full_name: str
    email: str
    role: RoleEnum
    client_name: Optional[str]
    projects: List[str]
    project_ids: List[str]

class DemoLogin(BaseModel):
    account: str
    sandbox: Optional[str] = None  # from an earlier demo sign-in, to open the same copy as someone else
    today: Optional[date] = None  # the date where the visitor is

class DemoLoginResponse(LoginResponse):
    sandbox: str
