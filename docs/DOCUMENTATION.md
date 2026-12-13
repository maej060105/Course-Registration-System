# Documentation — University Course Registration System

## 1. Overview

A multi-tenant web platform where multiple universities (tenants) share one
deployment while keeping their students, courses and registrations fully
isolated. Students register/drop courses; admins manage courses and view
reports for their own university only.

- **Backend:** pure Python 3 (stdlib `http.server`); no web framework.
- **Frontend:** vanilla HTML/CSS/JavaScript; no build step, no framework.
- **Database:** MySQL 5.7+/8.0, accessed only through the backend.
- **AI:** none — no AI or ML is used anywhere in the project.

## 2. Architecture

```
+------------------+        +---------------------------+        +---------+
| Browser          |  HTTP  | Backend (Python)          |  SQL   | MySQL   |
| vanilla JS pages | -----> | app.py / wsgi.py routing  | -----> | locked  |
| js/api.js layer  | <----- | controllers + middleware  | <----- | user    |
+------------------+  JSON  +---------------------------+        +---------+
```

- The browser only ever calls `/api/...` JSON endpoints (`frontend/js/api.js`).
- `backend/app.py` owns a declarative route table `(method, path, handler, roles)`
  and a shared `dispatch()` used by both the stdlib server and the WSGI adapter.
- `backend/wsgi.py` repackages the same dispatcher for PythonAnywhere.
- `backend/config/db.py` is the single MySQL entry point; credentials come
  from `.env` via `backend/config/env.py` (python-dotenv). No global config.
- `backend/middleware/auth_middleware.py` validates the signed session token
  and enforces roles before a controller runs.
- Controllers (`backend/controllers/`) contain all SQL.

## 3. Project hierarchy

```
backend/app.py                  server + route table + shared dispatch
backend/wsgi.py                 WSGI adapter for PythonAnywhere
backend/config/env.py           .env loader (never hardcoded credentials)
backend/config/db.py            locked-DB connection (unlock through code)
backend/controllers/            auth, course, registration, admin controllers
backend/middleware/             token + role authorization
backend/utils/security.py       PBKDF2 password hashing, HMAC tokens
frontend/components/auth/       login/register/auth-guard components
frontend/js/                    api layer + page logic
frontend/css/                   styles
database/schema.sql             DDL + tenant seeds + GRANT template
database/seed_admin.py          admin bootstrap script
docs/                           documentation, presentation, deployment guide
```

## 4. Database design (multi-tenancy)

| Table           | Purpose                                    | Tenant scoping |
|-----------------|--------------------------------------------|----------------|
| `tenants`       | universities                               | — (root)       |
| `users`         | students + admins                          | `tenant_id` FK |
| `courses`       | course catalog per university              | `tenant_id` FK |
| `registrations` | student ↔ course enrollment + status       | `tenant_id` FK |

Key constraints:
- `UNIQUE (tenant_id, email)` — same email may exist at two universities.
- `UNIQUE (tenant_id, course_code)` — course codes are per-university.
- `UNIQUE (student_id, course_id, status)` — prevents duplicate active
  registrations.
- Foreign keys on every `tenant_id` / `student_id` / `course_id`.

Every controller query filters by the `tenant_id` embedded in the session
token, so a user can never read or modify another university's data.

## 5. API reference

All requests/responses are JSON. Authenticated calls send
`Authorization: Bearer <token>`.

| Method | Path                          | Role    | Description                       |
|--------|-------------------------------|---------|-----------------------------------|
| GET    | `/api/auth/tenants`           | public  | list universities (dropdowns)     |
| POST   | `/api/auth/register`          | public  | student signup (tenant-scoped)    |
| POST   | `/api/auth/login`             | public  | login, returns signed token       |
| GET    | `/api/courses`                | any     | tenant's courses + seat counts    |
| GET    | `/api/registrations`          | student | my registrations                  |
| POST   | `/api/registrations`          | student | register in a course              |
| DELETE | `/api/registrations/<id>`     | student | drop a course                     |
| GET    | `/api/admin/students`         | admin   | students of my university         |
| GET    | `/api/admin/registrations`    | admin   | all registrations (my tenant)     |
| POST   | `/api/admin/courses`          | admin   | create a course                   |
| DELETE | `/api/admin/courses/<id>`     | admin   | delete a course (blocked if active regs) |

Error responses: `{"error": "message"}` with 400/401/403/404/409 status codes.

## 6. Authentication & security

- **Password storage:** PBKDF2-HMAC-SHA256, 100,000 iterations, 16-byte
  random salt per user (`backend/utils/security.py`).
- **Sessions:** `base64(payload).hmac_sha256(payload)` tokens signed with
  `JWT_SECRET`; carry `user_id`, `tenant_id`, `role`, `exp` (12 h).
- **Authorization:** `middleware/auth_middleware.authorize()` runs before
  every controller; `/api/admin/*` requires `role=admin`.
- **Locked database:** a dedicated MySQL user with only
  `SELECT/INSERT/UPDATE/DELETE` on the app schema. Credentials live only in
  `.env` (git-ignored). The DB is "unlocked" exclusively through
  `backend/config/db.py`.
- **SQL injection:** all statements are parameterized.
- **Frontend isolation:** no DB drivers, no direct DB calls in the browser.

## 7. Local setup

See `README.md` (Setup section). Summary: import `database/schema.sql`,
run the GRANT block, copy `.env.example` → `.env`, `pip install -r
backend/requirements.txt`, run `database/seed_admin.py`, then
`python backend/app.py` and open http://127.0.0.1:5000.

## 8. Cloud deployment

PythonAnywhere deployment is documented in `docs/DEPLOY_PYTHONANYWHERE.md`
(the WSGI adapter makes the same code run without changes).

## 9. Limitations / future work

- Course prerequisites, timetabling clash detection
- Grading / transcript module
- Password reset via email (requires SMTP credentials in `.env`)
- Rate limiting on login endpoint
