# AgencyDesk Design Document

## Schema Enforcement of Tenant Isolation
Tenant isolation is enforced deeply within the schema itself. Every tenant-specific table (`projects`, `tasks`, `time_entries`, `files`, `comments`) includes a non-nullable `agency_id` column. To ensure this is never bypassed by application error:
1. **API Middleware**: The `security.py` dependency intercepts the `X-Agency-ID` header, verifies the active user is a member of that agency via the `agency_memberships` table, and attaches it to the request context.
2. **Data Access Layer**: Every single database query strictly filters by `agency_id == context["agency_id"]`. There is no global "get all tasks" without an agency context.
3. **Database Level (Future-proofing)**: The architecture is built such that PostgreSQL Row-Level Security (RLS) can be trivially enabled using `SET LOCAL app.current_agency_id` in the DB session, further preventing accidental leaks even if application code is flawed.

## Blocking Clients from Internal Content
Clients are granted the `client_user` role in their `AgencyMembership`. Client visibility is enforced aggressively at the query level across all endpoints:
- In `routers/tasks.py` (and similarly for files/comments), if `context["role"] == RoleEnum.client_user`, the query is automatically appended with `.filter(models.Task.is_internal == False)`.
- If a client attempts to fetch an internal task directly via its ID, they receive a `404 Not Found` rather than a `403 Forbidden` to prevent enumeration attacks and hide the existence of internal artifacts.
- Clients are explicitly forbidden from mutating tasks or logging time.

## Identity Model: One Person, Two Agencies
To support the scenario where a single person is a client for two different agencies (or an admin in one and a client in another), the identity model explicitly decouples global authentication from tenant authorization:
- **`users` Table**: Acts as a global identity provider containing only `id`, `email`, and `password_hash`. A user has exactly one account and logs in once.
- **`agency_memberships` Table**: Represents a many-to-many relationship linking a user to an agency. Crucially, this table stores the `role` and an optional `client_id` for that specific agency.
This means the user `john@example.com` can log in globally, select "Agency A" from their dashboard (acting as a `client_user` for Client A), and then switch to "Agency B" (acting as an `agency_admin`), all without needing multiple accounts or complex syncing.

## Handling Edge Cases: Removing a Team Member Mid-Task
I am particularly proud of how the system handles the removal of an `agency_member` who is actively working on tasks. In `routers/projects.py`, the `DELETE /{project_id}/members/{user_id}` endpoint doesn't just delete the membership record. It proactively queries the `tasks` table for any incomplete tasks (`status != done`) assigned to that user within the project context, and sets their `assignee_id = NULL`. 
This guarantees that tasks are never left orphaned or assigned to users who can no longer access them, maintaining data integrity and ensuring accurate dashboard metrics.

## Timeline / Gantt View Architecture (Discuss Only)
While not built in this scope, adding a Timeline/Gantt view requires architectural enhancements to both schema and frontend:
- **Schema Updates**: The `tasks` table would need new columns: `start_date` (Date) and `estimated_hours` (Integer). A new `task_dependencies` table would model blockers (e.g., `predecessor_task_id`, `successor_task_id`, `dependency_type` like FS/SS).
- **API Considerations**: Fetching Gantt data often requires resolving complex acyclic graphs. The `GET /api/tasks` endpoint would either pre-resolve these dependency chains or send flat relational data for the client to construct the tree.
- **Frontend Approach**: Building a Gantt chart from scratch is notoriously complex due to zooming, dragging, and auto-scheduling algorithms. I would leverage an established library such as **dhtmlxGantt** or **Frappe Gantt**, wrapped inside a React component. The state management would need to handle optimistic UI updates during drag-and-drop operations, instantly reverting via the backend if an API call fails or if a dependency constraint is violated. Client visibility rules would still apply—internal tasks would simply vanish from a client's Gantt view, though care must be taken that this doesn't break their view of dependent client-visible tasks.
