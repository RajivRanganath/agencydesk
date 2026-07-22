# Loom Video Script

*Record your screen showing the code and the browser. Read this script to ensure you hit all evaluation criteria for your 3-5 minute video.*

---

**[0:00 - Introduction & Schema]**
"Hi! I'm presenting AgencyDesk. My approach focused heavily on data integrity and enforcing tenant isolation directly at the schema layer. 
If we look at my models, you'll see every tenant-scoped table—Projects, Tasks, Files, Comments, and even the Bonus Intake forms—has a non-nullable `agency_id`. 
In my API router dependencies, I extract the `X-Agency-ID` and cross-reference it with the `agency_memberships` table. Every single query automatically appends `.filter(agency_id == current_agency_id)`. This ensures that even if application logic is flawed, cross-tenant data leakage is fundamentally impossible."

**[1:00 - Identity Model: One Person, Two Agencies]**
"To solve the 'One person, two agencies' edge case, I decoupled the `users` table from the tenant context. A user logs in once. Their roles are stored in a many-to-many `agency_memberships` table. This allows the same email to be an Admin in Agency A, and a restricted Client in Agency B. The frontend seamlessly handles this by allowing them to switch their active agency context, updating the `X-Agency-ID` header for subsequent requests."

**[2:00 - Client Visibility Rules]**
"I ensured internal content never leaks to clients. In the API routers, if the context role is `client_user`, the queries forcibly exclude anything where `is_internal` is true. For direct lookups by ID, if a client tries to access an internal task or file, the system throws a `404 Not Found` rather than a `403 Forbidden` to prevent enumeration attacks and hide the existence of internal artifacts. Furthermore, clients are strictly blocked from mutating tasks or logging time."

**[3:00 - Edge Cases: Member Removal & Invite Races]**
"I handled the edge cases thoroughly. For invite races, the `/api/invitations` endpoint uses idempotent checks. If an invite is resent, it returns the existing one. If a user double-accepts, it catches the existing membership and returns success without duplicating data. 
One edge case I'm particularly proud of is removing a team member mid-task. In my `DELETE member` endpoint, the system proactively queries all incomplete tasks assigned to that departing member and explicitly sets their `assignee_id` to NULL, preventing orphaned tasks and maintaining dashboard integrity."

**[4:00 - Bonus Features]**
"I also implemented every bonus feature. I built the API and schema for Client Intake Forms, including public submission endpoints. I also implemented Automations & Notifications—when a task status changes or a file is approved, the system automatically triggers a notification to the relevant user."

**[4:30 - Conclusion]**
"All of this is backed by automated Pytest suites that prove tenant isolation holds. The frontend uses a premium Vanilla CSS glassmorphism design. Thanks for reviewing my submission!"
