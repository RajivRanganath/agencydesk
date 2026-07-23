# AgencyDesk

**🎥 [Watch the Video Walkthrough](https://www.loom.com/share/a4865e5240594aff80f079e028c8f79a)**

A multi-tenant client and project management platform built for agency-client work.

## Setup Instructions (Run in < 10 mins)

### Prerequisites
- Python 3.9+
- Node.js 18+
- PostgreSQL (or configure the `DATABASE_URL` in `backend/database.py` to use an alternative)
  - Default URL used: `postgresql://localhost/agencydesk` (you can create a DB named `agencydesk` locally).
  - *Note: For the sake of a quick evaluation without requiring you to run a postgres instance, you can simply change `DATABASE_URL = "sqlite:///./agencydesk.db"` in `backend/database.py` if you prefer SQLite for testing.*

### 1. Backend Setup
Open a terminal and navigate to the project root:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
*(If `requirements.txt` is missing, dependencies are: `fastapi uvicorn sqlalchemy asyncpg alembic psycopg2-binary passlib[bcrypt] python-jose[cryptography] python-multipart pydantic-settings pytest httpx pytest-asyncio email-validator`)*

**Seed the Database:**
```bash
# This will drop existing tables, create new ones, and insert test data
python seed.py
```

**Run the Backend Server:**
```bash
uvicorn main:app --reload --port 8000
```
API Docs available at: [http://localhost:8000/docs](http://localhost:8000/docs)

### 2. Frontend Setup
Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```
The React app will be available at [http://localhost:5173](http://localhost:5173)

### 3. Running the Tests
To prove tenant isolation and client-visibility rules actually hold:
```bash
cd backend
source venv/bin/activate
export PYTHONPATH=.
pytest tests/test_isolation.py -v
```

## Seeded Users for Testing
- **Admin Agency 1**: `admin@agencyone.com` / `password`
- **Member Agency 1**: `member@agencyone.com` / `password`
- **Admin Agency 2**: `admin@agencytwo.com` / `password`
- **Shared Client User**: `contact@sharedclient.com` / `password` (has access to both agencies as a client)

Check out `DESIGN.md` for architectural decisions regarding multi-tenancy and edge cases.
