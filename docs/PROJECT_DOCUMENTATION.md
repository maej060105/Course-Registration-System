# Project Documentation - University Course Registration System

## 1. Introduction

A web-based course registration system for a university. Students log in to
browse their school's course catalog and register for or drop courses; admins
log in to manage courses, view rosters and monitor registrations. The system is
multi-tenant: each school/department is an isolated tenant.

## 2. Architecture

The project follows a strict three-tier architecture. The frontend never
connects to the database - it only consumes the JSON API exposed by the Flask
backend, which is the sole consumer of MySQL.

```
+------------------+         +----------------------------+         +---------+
|  ReactJS browser |  HTTP   |  Flask backend             |  SQL    |  MySQL  |
|  (frontend/)     | ------->|  controllers/ + middleware | ------->|   8     |
|  UI + auth forms |  JSON   |  JWT auth + business rules |  (env)  |         |
+------------------+         +----------------------------+         +---------+
```

### Backend layering (framework structure)

- `app.py` - Flask application factory, registers all controller blueprints.
- `controllers/` - one blueprint per feature area; every route lives here.
- `middleware/auth_middleware.py` - `token_required` (validates the JWT and
  attaches `request.user`) and `admin_required` (role check) decorators.
- `config/db.py` - the only place a database connection is created; reads all
  credentials from `.env`.

### Frontend layering

- `src/api/client.js` - single fetch wrapper; adds the `Authorization: Bearer`
  header from the stored session token.
- `src/components/auth/` - `AuthContext` (session state), `LoginForm`,
  `RegisterForm`, `ProtectedRoute` (route guards incl. admin-only routes).
- `src/components/student/`, `src/components/admin/`, `src/components/common/`.

## 3. Database design (MySQL)

| Table            | Purpose | Key columns |
|------------------|---------|-------------|
| `tenants`        | One row per school/department (tenant) | `id`, `name`, `code` |
| `users`          | Students and admins | `tenant_id` (FK), `email` (unique), `password_hash`, `role` ENUM('student','admin'), `student_number` |
| `courses`        | Course catalog | `tenant_id` (FK), `course_code` (unique per tenant), `title`, `credits`, `capacity`, `instructor`, `schedule` |
| `registrations`  | One row per student per course | `tenant_id`, `user_id`, `course_id`, `status` ENUM('registered','dropped'), unique (`user_id`,`course_id`) |

### Multi-tenancy model

- Every tenant-owned row carries `tenant_id`.
- On login a JWT is issued containing `user_id`, `tenant_id` and `role`.
- Every controller query filters by the `tenant_id` from the verified token -
  never from client input - so one tenant can never read or modify another
  tenant's courses, users or registrations.
- Course codes are unique *per tenant* (`UNIQUE (tenant_id, course_code)`).

### Business rules enforced server-side

- Seat capacity: registration runs inside a transaction with
  `SELECT ... FOR UPDATE` on the course row; the active-registration count is
  compared against `capacity` before the insert, preventing overbooking.
- One active registration per student per course (unique key + upsert).
- Dropping a course sets `status = 'dropped'` (history is preserved).
- Courses with active registrations cannot be deleted.
- Duplicate emails are rejected; passwords must be at least 8 characters.

## 4. API reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET    | `/api/health` | - | Service check |
| GET    | `/api/tenants` | - | Tenant list for the register screen |
| POST   | `/api/auth/register` | - | Create student account |
| POST   | `/api/auth/login` | - | Issue JWT for student or admin |
| GET    | `/api/auth/me` | token | Current user profile |
| GET    | `/api/courses?q=` | token | Tenant course catalog (search) |
| GET    | `/api/courses/<id>` | token | Single course |
| POST   | `/api/courses` | admin | Create course (own tenant) |
| PUT    | `/api/courses/<id>` | admin | Update course |
| DELETE | `/api/courses/<id>` | admin | Delete course (if no active regs) |
| GET    | `/api/registrations/mine` | token | Own registrations |
| POST   | `/api/registrations` | token | Register for `{course_id}` (capacity-checked) |
| DELETE | `/api/registrations/<course_id>` | token | Drop a course |
| GET    | `/api/admin/stats` | admin | Tenant statistics + top courses |
| GET    | `/api/admin/users` | admin | Tenant user list |
| GET    | `/api/courses/<id>/roster` | admin | Registered students for a course |

## 5. Security model

- **Login system for both roles**: single login endpoint; the `role` claim in
  the JWT drives what the UI shows and what the API allows.
- **Passwords**: never stored in plain text - werkzeug PBKDF2 hashes with salt.
- **Database locked / unlocked through code**: the MySQL server is not exposed
  with shared credentials. `database/setup_database.py` is the only code path
  that uses root credentials (read from `.env`) to create the schema and a
  least-privilege app user limited to `SELECT, INSERT, UPDATE, DELETE` on the
  app database. The running backend authenticates with that user only.
- **Credentials in `.env`**: database credentials, JWT secret and ports live in
  the git-ignored `.env`; `.env.example` documents the required keys. The
  frontend `.env` only holds the API URL. No secrets are hard-coded and no
  global variables are used.
- **Token transport**: JWT in the `Authorization: Bearer` header; expired or
  invalid tokens are rejected with 401 by the middleware.
- **SQL injection**: all queries use parameterized statements.
- **No AI integration** anywhere in the stack.

## 6. Running locally

See `README.md` - in short:

1. `cp .env.example .env` and fill in MySQL credentials + JWT secret.
2. `pip install -r backend/requirements.txt`
3. `python database/setup_database.py`
4. `python backend/app.py` (backend on `127.0.0.1:5000`)
5. `cd frontend && npm install && npm start` (frontend on `localhost:3000`)

## 7. Repository & collaboration

- The project lives on GitHub at
  `maej060105/Course-Registration-System`.
- Group members are added as collaborators via
  **Repository > Settings > Collaborators > Add people** (owner action).
