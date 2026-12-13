# Presentation Outline — University Course Registration System

(10 slides)

## Slide 1 — Title
**University Course Registration System**
Multi-tenant course registration platform
Python (pure stdlib backend) · Vanilla JavaScript · MySQL

## Slide 2 — Problem Statement
- Universities run registration manually or with per-campus isolated software
- Students face long queues, seat conflicts and no live seat visibility
- Admins lack a central, per-university view of enrollments
- Shared systems leak data between institutions

## Slide 3 — Objectives
- One deployment, many universities (**multi-tenancy**)
- Strict **Frontend → Backend → Database** layering (browser never touches SQL)
- Separate **login systems** for students and admins (role-based)
- **Locked, authenticated database** unlocked only through backend code
- All credentials in `.env`; no AI anywhere

## Slide 4 — Technology Stack
| Layer     | Technology                                      |
|-----------|--------------------------------------------------|
| Frontend  | Vanilla HTML/CSS/JS, fetch-based API layer       |
| Backend   | Python 3 stdlib `http.server` + WSGI adapter     |
| Database  | MySQL (PyMySQL driver, parameterized SQL)        |
| Auth      | PBKDF2 password hashing, HMAC-signed tokens      |
| Config    | python-dotenv (`.env`, git-ignored)              |

## Slide 5 — System Architecture
- Browser calls `/api/...` JSON endpoints only (`frontend/js/api.js`)
- Route table in `backend/app.py` → `middleware` → `controllers`
- `backend/config/db.py` is the single, code-only unlock point for MySQL
- Same code runs locally (`python app.py`) or on PythonAnywhere (`wsgi.py`)

## Slide 6 — Multi-Tenancy Design
- `tenants` table = universities; every row in `users`, `courses`,
  `registrations` carries `tenant_id`
- Tenant ID travels inside the signed session token; every query filters on it
- Same email can exist at two universities; data never crosses tenants

## Slide 7 — Security Model
- Passwords: PBKDF2-SHA256 ×100,000 + per-user salt
- Sessions: HMAC-SHA256 signed, 12-hour expiry, role claims
- Roles: `student` / `admin`; admin APIs protected by middleware
- Dedicated least-privilege MySQL user; credentials only in `.env`
- All SQL parameterized (no injection)

## Slide 8 — Demo Flow
1. Register a student at a chosen university
2. Student dashboard: course list with live seat counts → Register/Drop
3. Login as admin (separate role) → create/delete courses
4. Admin views students + all registrations of their university
5. Show a second tenant's admin sees different data (isolation proof)

## Slide 9 — Testing & Deployment
- Manual API tests: invalid login, duplicate registration, full course,
  cross-tenant access denial, role enforcement on admin routes
- Deployed on PythonAnywhere via the WSGI adapter (free tier)
- Source on GitHub with collaborator access for the group

## Slide 10 — Conclusion & Future Work
- Delivered: multi-tenant registration with clean 3-tier architecture
- Future: prerequisites & timetable clash detection, email password reset,
  transcripts, rate limiting
