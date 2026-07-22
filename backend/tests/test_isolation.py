import pytest
from fastapi.testclient import TestClient
from main import app
from database import Base, get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import models
from security import get_password_hash

# Use SQLite for tests to avoid needing a running Postgres instance
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    user1 = models.User(email="admin_a@test.com", password_hash=get_password_hash("test"), full_name="Admin A")
    user2 = models.User(email="admin_b@test.com", password_hash=get_password_hash("test"), full_name="Admin B")
    client_user = models.User(email="client@test.com", password_hash=get_password_hash("test"), full_name="Client")
    db.add_all([user1, user2, client_user])
    db.commit()
    
    agency_a = models.Agency(name="Agency A")
    agency_b = models.Agency(name="Agency B")
    db.add_all([agency_a, agency_b])
    db.commit()
    
    client_a = models.Client(agency_id=agency_a.id, name="Client A")
    db.add(client_a)
    db.commit()
    
    db.add(models.AgencyMembership(user_id=user1.id, agency_id=agency_a.id, role=models.RoleEnum.agency_admin))
    db.add(models.AgencyMembership(user_id=user2.id, agency_id=agency_b.id, role=models.RoleEnum.agency_admin))
    db.add(models.AgencyMembership(user_id=client_user.id, agency_id=agency_a.id, role=models.RoleEnum.client_user, client_id=client_a.id))
    
    p_a = models.Project(agency_id=agency_a.id, client_id=client_a.id, name="Project A")
    db.add(p_a)
    db.commit()
    
    t_internal = models.Task(agency_id=agency_a.id, project_id=p_a.id, title="Internal Task", is_internal=True)
    t_visible = models.Task(agency_id=agency_a.id, project_id=p_a.id, title="Visible Task", is_internal=False)
    db.add_all([t_internal, t_visible])
    db.commit()
    
    yield
    Base.metadata.drop_all(bind=engine)

def get_token(email):
    response = client.post("/api/auth/login", data={"username": email, "password": "test"})
    return response.json()["access_token"]

def test_tenant_isolation():
    token_b = get_token("admin_b@test.com")
    db = TestingSessionLocal()
    agency_b = db.query(models.Agency).filter(models.Agency.name == "Agency B").first()
    agency_a = db.query(models.Agency).filter(models.Agency.name == "Agency A").first()
    project_a = db.query(models.Project).filter(models.Project.name == "Project A").first()
    
    # Try to access Agency A's projects as Admin B (logging in with Agency B context)
    response = client.get("/api/projects/", headers={"Authorization": f"Bearer {token_b}", "X-Agency-ID": agency_b.id})
    assert response.status_code == 200
    assert len(response.json()) == 0 # Admin B sees no projects in Agency B
    
    # Try to access Agency A's projects directly using Agency A's ID
    response = client.get(f"/api/tasks/?project_id={project_a.id}", headers={"Authorization": f"Bearer {token_b}", "X-Agency-ID": agency_a.id})
    assert response.status_code == 403 # Not a member of Agency A
    
    # Try to forge X-Agency-ID but access Project A (which belongs to Agency A)
    response = client.get(f"/api/tasks/?project_id={project_a.id}", headers={"Authorization": f"Bearer {token_b}", "X-Agency-ID": agency_b.id})
    assert response.status_code == 404 # Project not found in Agency B context

def test_client_visibility():
    token_client = get_token("client@test.com")
    db = TestingSessionLocal()
    agency_a = db.query(models.Agency).filter(models.Agency.name == "Agency A").first()
    
    # List tasks - should only see visible tasks
    response = client.get("/api/tasks/", headers={"Authorization": f"Bearer {token_client}", "X-Agency-ID": agency_a.id})
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Visible Task"
    
    # Try to access internal task directly by ID
    internal_task = db.query(models.Task).filter(models.Task.title == "Internal Task").first()
    response = client.get(f"/api/tasks/{internal_task.id}", headers={"Authorization": f"Bearer {token_client}", "X-Agency-ID": agency_a.id})
    assert response.status_code == 404 # Hidden as 404
