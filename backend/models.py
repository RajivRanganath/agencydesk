import uuid
from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, DateTime, Date, Enum as SQLEnum, text, event
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from database import Base
import enum
import datetime

class RoleEnum(str, enum.Enum):
    agency_admin = "agency_admin"
    agency_member = "agency_member"
    client_user = "client_user"

class TaskStatusEnum(str, enum.Enum):
    todo = "todo"
    in_progress = "in_progress"
    client_review = "client_review"
    done = "done"

class FileStatusEnum(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    needs_changes = "needs_changes"

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)

    memberships = relationship("AgencyMembership", back_populates="user")

class Agency(Base):
    __tablename__ = "agencies"
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)

    memberships = relationship("AgencyMembership", back_populates="agency")
    clients = relationship("Client", back_populates="agency")
    projects = relationship("Project", back_populates="agency")

class Client(Base):
    __tablename__ = "clients"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    name = Column(String, nullable=False)

    agency = relationship("Agency", back_populates="clients")
    projects = relationship("Project", back_populates="client")

class AgencyMembership(Base):
    __tablename__ = "agency_memberships"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    role = Column(SQLEnum(RoleEnum), nullable=False)
    client_id = Column(String, ForeignKey("clients.id"), nullable=True) # Required if role == client_user

    user = relationship("User", back_populates="memberships")
    agency = relationship("Agency", back_populates="memberships")
    client = relationship("Client")

    @property
    def agency_name(self):
        return self.agency.name

class Project(Base):
    __tablename__ = "projects"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    client_id = Column(String, ForeignKey("clients.id"), nullable=False)
    name = Column(String, nullable=False)
    color = Column(String, nullable=True)  # a name from the frontend palette, for example "green"

    agency = relationship("Agency", back_populates="projects")
    client = relationship("Client", back_populates="projects")
    tasks = relationship("Task", back_populates="project")
    members = relationship("ProjectMember", back_populates="project")

    @property
    def client_name(self):
        return self.client.name

class ProjectMember(Base):
    __tablename__ = "project_members"
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)

    project = relationship("Project", back_populates="members")
    user = relationship("User")

class Task(Base):
    __tablename__ = "tasks"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    status = Column(SQLEnum(TaskStatusEnum), default=TaskStatusEnum.todo)
    priority = Column(String, default="medium")
    assignee_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date = Column(Date, nullable=True)
    is_internal = Column(Boolean, default=False)

    project = relationship("Project", back_populates="tasks")
    assignee = relationship("User")
    time_entries = relationship("TimeEntry", back_populates="task")
    files = relationship("FileAttachment", back_populates="task")
    comments = relationship("Comment", back_populates="task")

    @property
    def project_name(self):
        return self.project.name

    @property
    def assignee_name(self):
        return self.assignee.full_name if self.assignee else None

class TimeEntry(Base):
    __tablename__ = "time_entries"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    note = Column(String, nullable=True)
    date = Column(Date, default=datetime.date.today)

    task = relationship("Task", back_populates="time_entries")
    user = relationship("User")

    @property
    def user_name(self):
        return self.user.full_name

class FileAttachment(Base):
    __tablename__ = "files"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    uploaded_by_id = Column(String, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    is_internal = Column(Boolean, default=False)
    status = Column(SQLEnum(FileStatusEnum), default=FileStatusEnum.pending)

    task = relationship("Task", back_populates="files")
    uploaded_by = relationship("User")

    @property
    def uploaded_by_name(self):
        return self.uploaded_by.full_name

    @property
    def task_title(self):
        return self.task.title

    @property
    def project_id(self):
        return self.task.project_id

    @property
    def project_name(self):
        return self.task.project.name

class Comment(Base):
    __tablename__ = "comments"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    task_id = Column(String, ForeignKey("tasks.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    content = Column(String, nullable=False)
    is_internal = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    task = relationship("Task", back_populates="comments")
    user = relationship("User")

    @property
    def user_name(self):
        return self.user.full_name

class Invitation(Base):
    __tablename__ = "invitations"
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, nullable=False)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False)
    role = Column(SQLEnum(RoleEnum), nullable=False)
    client_id = Column(String, ForeignKey("clients.id"), nullable=True)
    status = Column(String, default="pending") # pending, accepted

    agency = relationship("Agency")
    client = relationship("Client")

class IntakeForm(Base):
    __tablename__ = "intake_forms"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

class IntakeSubmission(Base):
    __tablename__ = "intake_submissions"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    form_id = Column(String, ForeignKey("intake_forms.id"), nullable=False)
    client_email = Column(String, nullable=False)
    client_name = Column(String, nullable=False)
    data_json = Column(String, nullable=False) # JSON payload
    status = Column(String, default="new") # new, reviewed, rejected

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(String, primary_key=True, default=generate_uuid)
    agency_id = Column(String, ForeignKey("agencies.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    message = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class DemoSandbox(Base):
    """One visitor's private copy of the sample data. Only used in demo mode, see demo.py."""
    __tablename__ = "demo_sandboxes"
    id = Column(String, primary_key=True)  # random, and known only to that visitor's browser
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    data_json = Column(String, nullable=False)  # ids of its agencies and users
