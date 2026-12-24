# AgencyDesk

A multi-tenant client and project management platform built for agency-client work.

## Live Demo

Demo: https://agencydesk-c1c6.onrender.com

Pick a role under "Open the demo as" on the sign-in page. No sign-up is needed. The free server sleeps when nobody is using it, so the first visit can take a minute or two.

- **Agency admin**: sees every project and internal task of Northlight Studio.
- **Team member**: sees only the projects they are assigned to.
- **Client**: works with both agencies and never sees internal tasks. Switch agency at the top of the page.
- **Other agency admin**: sees only Harbour Digital's data.

The demo runs on PostgreSQL with sample data. All changes are thrown away when the server restarts, and every 6 hours while it runs. File uploads are turned off.

Run the same demo on your own machine with Docker, then open [http://localhost:7860](http://localhost:7860):

```bash
docker build -t agencydesk-demo .
docker run --rm -p 7860:7860 agencydesk-demo
```

The image listens on `PORT` (7860 by default) and needs no other service. `render.yaml` sets it up on Render. For a Hugging Face Docker Space, copy `deploy/huggingface-README.md` over `README.md` in the Space's own repository, because Hugging Face reads its settings from the top of that file.

`DEMO_MODE=1` (set in the Dockerfile) turns on the demo buttons and **replaces everything in the database with sample data**. Do not set it for a database you want to keep.

## Setup Instructions (Run in < 10 mins)

### Prerequisites
- Python 3.10+
- Node.js 20.19+ or 22.12+
- PostgreSQL is optional for local development. Without a `DATABASE_URL`, the backend uses a local SQLite file (`backend/agencydesk.db`).

### 1. Backend Setup
Open a terminal and navigate to the project root:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
**To use PostgreSQL** (skip this for SQLite), create a database and set these in the same terminal:
```bash
createdb agencydesk
export DATABASE_URL=postgresql://localhost/agencydesk
alembic upgrade head
```

**Seed the Database:**
```bash
# This will drop existing tables, create new ones, and insert test data
python seed.py
```

**Run the Backend Server:**
```bash
uvicorn main:app --reload --port 8000
```
Sign-in tokens are signed with `SECRET_KEY`. If it is not set, a random key is made on every start, so a restart (or a reload) signs you out. Set it to stay signed in: `export SECRET_KEY=any-long-random-text`.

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
The tests check tenant isolation, role permissions and client visibility across every router:
```bash
cd backend
source venv/bin/activate
pytest
```
They use in-memory SQLite. To run them on PostgreSQL, set `TEST_DATABASE_URL` to an empty database (it gets wiped).

## Seeded Users for Testing
- **Admin, Northlight Studio**: `admin@agencyone.com` / `password`
- **Member, Northlight Studio**: `member@agencyone.com` / `password`
- **Admin, Harbour Digital**: `admin@agencytwo.com` / `password`
- **Member, Harbour Digital**: `member@agencytwo.com` / `password`
- **Shared Client User**: `contact@sharedclient.com` / `password` (has access to both agencies as a client)

Check out `DESIGN.md` for architectural decisions regarding multi-tenancy and edge cases.
