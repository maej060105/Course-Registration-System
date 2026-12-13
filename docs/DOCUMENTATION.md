# Course Registration System — Project Documentation

Course project: multi-tenant course registration system.
Backend: vanilla Python (standard library). Frontend: vanilla JavaScript,
HTML, CSS. Database: MySQL. No AI, no web frameworks.

---

## 1. Overview

The system lets **students** register for courses offered by their
institution and lets **administrators** manage departments, courses,
students, and registration reports. Multiple institutions (tenants) share
one MySQL installation while their data stays fully isolated.

### Core flows

- **Login** — both end users (students) and admins sign in through one page.
  They pick their institution (tenant), enter email + password; the server
  verifies the PBKDF2 password hash, creates a server-side session, and
  issues an HttpOnly session cookie. The role stored **server-side**
  decides which dashboard loads.
- **Student** — view the course catalog of their institution with live seat
  counts; register for a course; drop a course. Registration is rejected
  when the course is full, when it clashes with an already-registered
  course's timetable, when credit hours would exceed the configured maximum,
  or when already registered.
- **Admin** — see counts (courses/departments/students/registrations); create
  and delete departments; create, edit, delete courses; add and remove
  students (their temp password is stored hashed); view the full
  registrations report filtered per course.

---

## 2. Architecture (required layering)

```
Frontend (browser)         Backend (Python)                Database
──────────────────         ─────────────────────           ──────
frontend/*.html       →    controller/app.py (router)
frontend/js/*.js           controller/*_controller.py
frontend/components/       controller/database.py    →     MySQL
auth/ (login, guard)            reads credentials from .env
```

Rules enforced by this design:

1. **The frontend never talks to the database.** The browser only calls
   `/api/...` JSON endpoints on the same origin. There is no DB driver, no
   connection string, and no credential anywhere in `frontend/`.
2. **All request handling lives in `controller/`** — one module per feature
   area (`auth_controller`, `course_controller`, `registration_controller`,
   `admin_controller`), plus cross-cutting modules (`security`,
   `session_manager`, `database`, `config`, `http_utils`).
3. **All authentication components live in `frontend/components/auth/`** —
   `login-form.js` (login page behaviour) and `auth-guard.js` (page
   protection, role redirect, logout).
4. **Credentials live only in `.env`** — loaded by the vanilla parser
   `controller/env_loader.py` and exposed through `controller/config.py`.
   No global variables; every module imports the `settings` object.

### Request lifecycle

1. `run.py` starts a `ThreadingHTTPServer` (stdlib `http.server`).
2. `Handler` in `controller/app.py` dispatches every request.
3. Paths outside `/api/` are served as static files from `frontend/`
   (with path-traversal protection).
4. API paths are matched against the `ROUTES` table (method, regex,
   handler, allowed roles). If a route requires a role, the session cookie
   is verified against the `sessions` table first; unauthorized requests
   get `401`, wrong role gets `403`.
5. The matched controller function receives a `RequestContext` with the
   authenticated user, parsed JSON body, and query parameters, then queries
   MySQL through `database.py` and returns JSON.

---

## 3. Multi-tenancy design (two levels)

- **Level 1 — institutions (tenants).** Every domain table carries
  `institution_id`. The tenant id always comes from the **server-side
  session**, never from client input, so a logged-in user of tenant A can
  never read or modify tenant B's rows, even by crafting requests.
- **Level 2 — departments.** Each tenant defines its own departments;
  courses and students belong to a department inside their tenant.
- Uniqueness is per tenant: `(institution_id, email)` for users and
  `(institution_id, code)` for courses/departments, so two tenants can both
  have `CS101`.
- Foreign keys use `ON DELETE CASCADE` within a tenant so removing a tenant
  entity cleans up its children.

---

## 4. Database design

### ERD (textual)

```
institutions 1 ──── n departments 1 ──── n courses
      │                                     │
      │ 1                                   │ 1
      │                                     │
      └──── n users 1 ──── n registrations n ┘
               │
               └─ 1:n sessions
```

### Tables

| Table          | Purpose | Key columns |
|----------------|---------|-------------|
| `institutions` | tenants | `code` (unique), `name` |
| `departments`  | level-2 units inside a tenant | `institution_id`, unique `(institution_id, code)` |
| `users`        | admins and students | `role ENUM('admin','student')`, unique `(institution_id, email)`, `password_hash` |
| `courses`      | course offerings | unique `(institution_id, code)`, `credit_hours`, `capacity`, `meeting_days`, `start_time`, `end_time` |
| `registrations`| student ↔ course | unique `(student_id, course_id)`, FK cascade on both sides |
| `sessions`     | server-side login sessions | `token` (PK, 256-bit random), `expires_at` |

### Database locking (guideline: "database must be locked and authenticated,
authentication unlocked through code")

`database/00_setup.sql` creates a **dedicated application user**
(`course_app`) that has **only** `SELECT, INSERT, UPDATE, DELETE` on the one
application schema — no DDL, no access to other databases, connection count
capped. The application unlocks (authenticates with) this user at runtime
using the credentials it reads from `.env`; the password exists nowhere in
the codebase. Run the SQL files once as root:

```bash
mysql -u root -p < database/00_setup.sql     # database + locked user
mysql -u root -p < database/01_schema.sql    # tables
mysql -u root -p < database/02_seed.sql      # demo data
```

---

## 5. Security design

- **Password storage** — PBKDF2-HMAC-SHA256, 120,000 iterations, 16-byte
  random salt per user (`controller/security.py`). Verification uses a
  constant-time comparison. Plaintext passwords are never stored or logged.
- **Sessions** — the cookie holds only an opaque 256-bit token
  (`HttpOnly; SameSite=Lax`), so JavaScript cannot read it and CSRF risk is
  reduced. Session state (user, tenant, role, expiry) lives in MySQL;
  logout and student deletion revoke sessions server-side.
- **Authorization** — role checks happen in the router from server-side
  session data; students cannot call admin endpoints and vice versa.
- **Tenant isolation** — every query filters by the session's
  `institution_id`; IDs come from route parameters but are always combined
  with the tenant id in the WHERE clause.
- **SQL injection** — every query uses parameterized placeholders (`%s`);
  no string concatenation of user input.
- **XSS** — all user-provided values rendered in the frontend pass through
  an HTML-escaping helper.
- **Path traversal** — the static handler normalizes paths and rejects any
  request escaping `frontend/`.

---

## 6. API reference

Base URL: `http://127.0.0.1:8000`. All bodies and responses are JSON.
Authentication uses the `session_token` cookie set at login.

### Public

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET  | `/api/health` | — | `{"status":"ok"}` |
| GET  | `/api/institutions` | — | `{"institutions":[{"code","name"}]}` |
| POST | `/api/auth/login` | `{"institution_code","email","password"}` | `{"user":{...}}` + `Set-Cookie` |

Errors use `{"error": "message"}` with proper status codes
(400 bad input, 401 invalid credentials, 403 wrong role, 404 missing,
409 business-rule conflict).

### Any authenticated user

| Method | Path | Response |
|--------|------|----------|
| POST | `/api/auth/logout` | `{"message":"Logged out"}` |
| GET  | `/api/auth/me` | `{"user":{"id","role","full_name","email","institution_code",...}}` |
| GET  | `/api/courses` | `{"courses":[{...,"enrolled","registered"}]}` (own tenant only) |

### Student only

| Method | Path | Notes |
|--------|------|-------|
| GET    | `/api/registrations` | own registrations + `total_credits` |
| POST   | `/api/registrations/{course_id}` | 409 on full/clash/credit-limit/duplicate |
| DELETE | `/api/registrations/{course_id}` | drop |

### Admin only (own tenant)

| Method | Path | Purpose |
|--------|------|---------|
| GET    | `/api/admin/stats` | counts for the dashboard |
| GET/POST | `/api/admin/departments` | list / create |
| DELETE | `/api/admin/departments/{id}` | delete (blocked while courses exist) |
| GET/POST | `/api/admin/courses` | list / create |
| PUT/DELETE | `/api/admin/courses/{id}` | edit / delete |
| GET/POST | `/api/admin/students` | list / create (hashed temp password) |
| DELETE | `/api/admin/students/{id}` | delete student + sessions |
| GET    | `/api/admin/registrations?course_id=` | registrations report |

---

## 7. Registration business rules

When a student registers for a course, `registration_controller.py` checks,
in order:

1. Course exists **in the student's institution** and is active (else 404).
2. Not already registered (else 409).
3. `enrolled < capacity` (else 409 "Course is full").
4. `(current credits + course credits) ≤ MAX_CREDIT_HOURS` from `.env`
   (else 409).
5. No timetable clash: for each existing registration, the day sets must
   not intersect, or the time ranges must not overlap (else 409, naming the
   conflicting course).
6. Insert; the database unique key `(student_id, course_id)` is the final
   safety net against races.

---

## 8. Configuration (`.env`)

| Key | Meaning | Example |
|-----|---------|---------|
| `DB_HOST`, `DB_PORT`, `DB_NAME` | where MySQL runs | `127.0.0.1`, `3306`, `course_registration` |
| `DB_USER`, `DB_PASSWORD` | the locked application user | `course_app`, `********` |
| `APP_HOST`, `APP_PORT` | where the backend serves | `127.0.0.1`, `8000` |
| `SESSION_TTL_HOURS` | session lifetime | `8` |
| `MAX_CREDIT_HOURS` | per-student credit cap | `21` |
| `FRONTEND_DIR` | static folder served | `frontend` |

Copy `.env.example` → `.env` and edit. `.env` is in `.gitignore` and is never
committed.

---

## 9. Testing walkthrough (manual)

1. `python run.py` → visit `http://127.0.0.1:8000`.
2. Login as `ali@fast.edu / Student@123` (institution FAST) → student
   dashboard shows only FAST courses.
3. Register `CS201`, then try `CS101` (clashes Mon/Wed 09:00) → 409 clash
   message shown in the red alert.
4. Drop `CS201`, register `CS101` → succeeds.
5. Logout, login as `admin@fast.edu / Admin@123` → admin dashboard shows
   only FAST data; add a department, add a course, add a student.
6. Login as the new student with the temp password → register works.
7. Login as `admin@nuces.edu` → none of the FAST data appears.

---

## 10. Running without a local install (GitHub Codespaces)

`.devcontainer/` defines a two-container environment: the Python app plus a
private MySQL 8 container. On `Code → Codespaces → Create codespace`,
GitHub builds it and runs `.devcontainer/setup.sh`, which:

1. installs `pymysql`,
2. writes `.env` (not committed) with `DB_HOST=db`, `DB_USER=course_app`,
   `DB_PASSWORD=change_this_strong_password`,
3. runs `scripts/init_db.py`, which applies `database/00..02_*.sql` in
   order through pymysql (no `mysql` CLI needed) and verifies the locked
   `course_app` user can read the seeded data.

Then `python run.py` serves the app on forwarded port 8000. The MySQL
container and its data exist only inside the codespace. Plain GitHub Pages
cannot host this project because Pages is static-only — the Python
controller layer and MySQL must run somewhere, and the architecture
requires the frontend to reach the database only through them.

## 11. Limitations & possible extensions

- One term/semester implicitly (no term table yet) — adding `terms` and
  dating registrations would allow per-term transcripts.
- Prerequisites not modeled — a `course_prerequisites` table plus one check
  in `registration_controller` would add them.
- CORS is unnecessary by design (same-origin), but could be added if the
  frontend were hosted separately.
- For deployment beyond localhost, put HTTPS in front (reverse proxy) and
  rotate `DB_PASSWORD` regularly.
