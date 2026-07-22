import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, User, Agency, Client, AgencyMembership, Project, ProjectMember, Task, TimeEntry, FileAttachment, RoleEnum, TaskStatusEnum
from security import get_password_hash
from database import DATABASE_URL

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def seed_data():
    print("Creating tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    print("Seeding users...")
    user1 = User(email="admin@agencyone.com", password_hash=get_password_hash("password"), full_name="Admin One")
    user2 = User(email="member@agencyone.com", password_hash=get_password_hash("password"), full_name="Member One")
    user3 = User(email="admin@agencytwo.com", password_hash=get_password_hash("password"), full_name="Admin Two")
    client_contact = User(email="contact@sharedclient.com", password_hash=get_password_hash("password"), full_name="Shared Client Contact")
    
    db.add_all([user1, user2, user3, client_contact])
    db.commit()
    
    print("Seeding agencies...")
    agency1 = Agency(name="Agency One")
    agency2 = Agency(name="Agency Two")
    db.add_all([agency1, agency2])
    db.commit()
    
    print("Seeding clients...")
    client1 = Client(agency_id=agency1.id, name="Client of Agency One")
    client2 = Client(agency_id=agency2.id, name="Client of Agency Two")
    db.add_all([client1, client2])
    db.commit()
    
    print("Seeding memberships (Edge case: One person, two agencies)...")
    db.add(AgencyMembership(user_id=user1.id, agency_id=agency1.id, role=RoleEnum.agency_admin))
    db.add(AgencyMembership(user_id=user2.id, agency_id=agency1.id, role=RoleEnum.agency_member))
    db.add(AgencyMembership(user_id=user3.id, agency_id=agency2.id, role=RoleEnum.agency_admin))
    
    # Client contact exists in both agencies
    db.add(AgencyMembership(user_id=client_contact.id, agency_id=agency1.id, role=RoleEnum.client_user, client_id=client1.id))
    db.add(AgencyMembership(user_id=client_contact.id, agency_id=agency2.id, role=RoleEnum.client_user, client_id=client2.id))
    db.commit()
    
    print("Seeding projects...")
    p1 = Project(agency_id=agency1.id, client_id=client1.id, name="Website Redesign")
    p2 = Project(agency_id=agency2.id, client_id=client2.id, name="Marketing Campaign")
    db.add_all([p1, p2])
    db.commit()
    
    print("Adding project members...")
    db.add(ProjectMember(project_id=p1.id, user_id=user2.id, agency_id=agency1.id))
    db.commit()
    
    print("Seeding tasks (internal vs client-visible)...")
    t1 = Task(agency_id=agency1.id, project_id=p1.id, title="Client visible task", is_internal=False, assignee_id=user2.id)
    t2 = Task(agency_id=agency1.id, project_id=p1.id, title="Internal research (hidden)", is_internal=True, assignee_id=user2.id)
    t3 = Task(agency_id=agency2.id, project_id=p2.id, title="Agency Two Task", is_internal=False)
    db.add_all([t1, t2, t3])
    db.commit()
    
    print("Seeding time entries...")
    db.add(TimeEntry(agency_id=agency1.id, task_id=t1.id, user_id=user2.id, duration_minutes=120, note="Design work"))
    db.add(TimeEntry(agency_id=agency1.id, task_id=t2.id, user_id=user2.id, duration_minutes=60, note="Secret research"))
    db.commit()
    
    print("Seed complete!")
    db.close()

if __name__ == "__main__":
    seed_data()
