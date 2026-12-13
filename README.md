# Course Registration System

A multi-tenant **course registration system** built with **vanilla Python**
(standard library only, no Flask/Django) on the backend, **vanilla JavaScript /
HTML / CSS** on the frontend, and **MySQL** as the database.

```
Browser (frontend/ — vanilla JS, never touches MySQL)
        |  HTTP + JSON  (/api/...)
        v
Python controller backend  (controller/)
        |  SQL (credentials only from .env)
        v
MySQL  (dedicated, locked application user)
```

## Features

- **Login system for both end users (students) and admins** — one login page,
  server-side roles, PBKDF2-hashed passwords, HttpOnly session cookies.
- **Two-level multi-tenancy** — institutions are tenants; each tenant has its
  own departments, courses, students, and registrations. Every query is scoped
  by the tenant of the logged-in user, so tenants cannot see each other's data.
- **Student portal** — browse the course catalog, register and drop courses.
  Business rules enforced: seat capacity, timetable clash detection, maximum
  credit hours per term, no duplicate registrations.
- **Admin portal** — dashboard stats, manage departments, courses (full CRUD),
  students, and a registrations report with a course filter.
- **Locked database** — `database/00_setup.sql` creates a dedicated MySQL user
  with SELECT/INSERT/UPDATE/DELETE on a single schema only. The app
  authenticates as that user purely through code, reading credentials from
  `.env` — no credential is ever in the source code.

## Project structure (required hierarchy)

```
course-registration-system/
├── .devcontainer/              # GitHub Codespaces / Docker setup
│   ├── devcontainer.json
│   ├── docker-compose.yml      # app container + private MySQL 8 container
│   └── setup.sh                # first-run bootstrap (deps, .env, DB init)
├── scripts/
│   └── init_db.py              # applies the SQL files without mysql CLI
├── run.py                      # single entry point: python run.py
├── requirements.txt            # only pymysql (MySQL driver)
├── .env.example                # template - copy to .env and fill in
├── controller/                 # BACKEND (all Python, vanilla stdlib)
│   ├── app.py                  # HTTP server + API router + static files
│   ├── config.py               # settings loaded from .env
│   ├── env_loader.py           # vanilla .env parser
│   ├── database.py             # the ONLY module that talks to MySQL
│   ├── security.py             # PBKDF2 password hashing, tokens
│   ├── session_manager.py      # server-side sessions in MySQL
│   ├── http_utils.py           # JSON responses, errors, cookies
│   ├── auth_controller.py      # login / logout / me
│   ├── course_controller.py    # course catalog
│   ├── registration_controller.py  # student register / drop
│   └── admin_controller.py     # admin management endpoints
├── frontend/                   # FRONTEND (vanilla JS/HTML/CSS)
│   ├── index.html              # login page
│   ├── student.html            # student dashboard
│   ├── admin.html              # admin dashboard
│   ├── css/style.css
│   ├── js/                     # api.js, student.js, admin.js
│   └── components/auth/        # authentication lives here
│       ├── login-form.js       # login component
│       └── auth-guard.js       # page protection + logout
├── tests/
│   ├── smoke_test.py           # 50-check end-to-end suite (no MySQL needed)
│   └── fake_database.py        # in-memory DB stand-in used by the tests
├── database/                   # SQL run once, in this order
│   ├── 00_setup.sql            # creates DB + LOCKED application user
│   ├── 01_schema.sql           # tables
│   └── 02_seed.sql             # demo tenants / users / courses
└── docs/
    ├── DOCUMENTATION.md        # full project documentation
    └── PRESENTATION.md         # slide-by-slide presentation script
```

## Run it — Option A: GitHub Codespaces (nothing to install on your PC)

Because the backend needs Python **and** MySQL, plain GitHub Pages cannot
host it (Pages serves static files only, and the frontend must never touch
the database directly). GitHub Codespaces runs the whole stack in your
browser instead:

1. Open the repository on GitHub → click **Code → Codespaces →
   Create codespace on main**.
2. The first launch runs `.devcontainer/setup.sh` automatically:
   it installs `pymysql`, writes a `.env` pointed at the containerized
   MySQL, and creates the schema + locked DB user + demo data
   (`scripts/init_db.py`).
3. Start the app:

   ```bash
   python run.py
   ```

4. A popup offers to open the forwarded port **8000** in a browser tab —
   that is the full application (login page first). The MySQL container
   is private to your codespace and the dev-only root password lives in
   `.devcontainer/docker-compose.yml`; the application still connects
   through the **locked** `course_app` user via `.env`.

> The codespace's `.env` is created locally inside the codespace and is
> never committed. Stopping/deleting the codespace deletes its database —
> recreate it any time by re-running `.devcontainer/setup.sh`.

## Run it — Option B: locally

### 1. Requirements

- Python 3.10+ (`python3 --version`)
- MySQL 8+ or MariaDB 10.5+

### 2. Install the only dependency

```bash
pip install -r requirements.txt        # pymysql
```

### 3. Create the database and the locked application user

```bash
mysql -u root -p < database/00_setup.sql
mysql -u root -p < database/01_schema.sql
mysql -u root -p < database/02_seed.sql
```

### 4. Configure `.env` (never committed)

```bash
cp .env.example .env
# then edit .env: set DB_PASSWORD to the password from 00_setup.sql
```

All credentials (DB host/port/name/user/password, app host/port) live only in
`.env`. The backend reads them at startup through `controller/config.py` —
there are no global variables and no hardcoded credentials.

### 5. Start the server

```bash
python run.py
```

Open **http://127.0.0.1:8000** in your browser.

### Demo logins (from the seed data)

| Institution | Role    | Email             | Password      |
|-------------|---------|-------------------|---------------|
| FAST        | admin   | admin@fast.edu    | `Admin@123`   |
| FAST        | admin   | dean@fast.edu     | `Admin@123`   |
| FAST        | student | ali@fast.edu      | `Student@123` |
| FAST        | student | fatima@fast.edu   | `Student@123` |
| FAST        | student | usman@fast.edu    | `Student@123` |
| NUCES       | admin   | admin@nuces.edu   | `Admin@123`   |
| NUCES       | admin   | dean@nuces.edu    | `Admin@123`   |
| NUCES       | student | sara@nuces.edu    | `Student@123` |
| NUCES       | student | hamza@nuces.edu   | `Student@123` |
| NUCES       | student | ayesha@nuces.edu  | `Student@123` |

Need more accounts? Admins create them at runtime from the admin dashboard
(Students tab) — no SQL required.

Sign in as the FAST admin and you will only see FAST's courses and students;
sign in as a NUCES user and you will only see NUCES data — that is the
multi-tenancy isolation in action.

## API overview

Full reference with request/response examples: [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md).

| Method | Path                      | Who        | Purpose                        |
|--------|---------------------------|------------|--------------------------------|
| GET    | /api/institutions         | public     | tenant list for the login page |
| POST   | /api/auth/login           | public     | login (students + admins)      |
| POST   | /api/auth/logout          | logged in  | destroy session                |
| GET    | /api/auth/me              | logged in  | current user + role            |
| GET    | /api/courses              | logged in  | course catalog (own tenant)    |
| GET    | /api/registrations        | student    | my registrations               |
| POST   | /api/registrations/{id}   | student    | register for a course          |
| DELETE | /api/registrations/{id}   | student    | drop a course                  |
| GET/POST/PUT/DELETE | /api/admin/... | admin    | departments, courses, students, reports |

## Tests

An end-to-end test suite runs the real server, router, sessions, and every
controller against an in-memory database stand-in (usable without MySQL,
e.g. in CI):

```bash
python tests/smoke_test.py     # 50 checks: auth, roles, tenancy, rules, admin
```

For a live test against real MySQL, follow the walkthrough in
[docs/DOCUMENTATION.md §9](docs/DOCUMENTATION.md).

## Documentation & presentation

- [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) — architecture, ERD, API
  reference, security design, setup guide.
- [docs/PRESENTATION.md](docs/PRESENTATION.md) — slide-by-slide presentation
  script for the project demo.

## Team

See the GitHub **Collaborators** section of this repository for group members.
