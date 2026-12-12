# Course Registration System (University)

A multi-tenant university course registration system with separate student and
administrator logins, built with **Python (Flask)**, **ReactJS** and **MySQL**.

The browser never talks to the database. Every request follows the flow:

```
Browser (ReactJS)  >>  Backend API (Flask controllers)  >>  MySQL
```

## Features

- **Login system for both end-users and admins** - JWT authentication, hashed
  passwords (werkzeug PBKDF2), role-based access control.
- **Students**: browse/search the course catalog, register for courses,
  drop courses, see live seat counts and their credit total.
- **Admins**: tenant-scoped dashboard with statistics, add/edit/delete courses,
  view class rosters, list users.
- **Multi-tenancy**: each school/department is a tenant. Users, courses and
  registrations all carry a `tenant_id`, and every API query is scoped by the
  tenant embedded in the JWT - tenants can never see each other's data.
- **Locked database, unlocked through code**: `database/setup_database.py`
  provisions the database and creates a least-privilege MySQL user
  (`SELECT, INSERT, UPDATE, DELETE` only on the app schema). The running app
  only ever authenticates with that user; no root credentials reach the code.
- **No AI integration** - plain CRUD + business rules.
- **All credentials in `.env`** - no hard-coded secrets, no global variables.

## Project hierarchy

```
Course-Registration-System/
├── backend/                  # Python (Flask) backend - the only DB consumer
│   ├── app.py                # Entrypoint: app factory + blueprint registration
│   ├── requirements.txt
│   ├── config/
│   │   └── db.py             # Authenticated MySQL connection (reads .env)
│   ├── controllers/          # All request handling lives here
│   │   ├── auth_controller.py
│   │   ├── courses_controller.py
│   │   ├── registrations_controller.py
│   │   └── admin_controller.py
│   └── middleware/
│       └── auth_middleware.py  # JWT token_required / admin_required guards
├── frontend/                 # ReactJS frontend - talks only to the API
│   ├── package.json
│   └── src/
│       ├── api/client.js     # Single HTTP client for the Flask API
│       ├── components/
│       │   ├── auth/         # AuthContext, LoginForm, RegisterForm, ProtectedRoute
│       │   ├── student/      # StudentDashboard
│       │   ├── admin/        # AdminDashboard
│       │   └── common/       # Navbar
│       └── App.js
├── database/
│   ├── schema.sql            # Tables: tenants, users, courses, registrations
│   ├── seed.sql              # Sample tenants + courses
│   └── setup_database.py     # Provisions DB + least-privilege user (from .env)
├── docs/
│   ├── PROJECT_DOCUMENTATION.md
│   └── PRESENTATION_OUTLINE.md
├── .env.example              # Template - copy to .env and fill in
└── README.md
```

## Tech stack

| Layer     | Technology                                      |
|-----------|--------------------------------------------------|
| Frontend  | ReactJS 18 (react-scripts, react-router-dom)     |
| Backend   | Python 3 / Flask (controllers + JWT middleware)  |
| Database  | MySQL 8 (mysql-connector-python)                 |
| Auth      | JWT (PyJWT) + werkzeug password hashing          |

## Running locally

### 1. Prerequisites

- Python 3.10+
- Node.js 16+
- MySQL 8 running on `localhost:3306`

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set your local MySQL root password plus a strong
`JWT_SECRET` and `DB_PASSWORD`. `.env` is git-ignored - never commit it.
The frontend has its own optional `frontend/.env` (copy from
`frontend/.env.example`) which only contains the API URL.

### 3. Provision the database

```bash
pip install -r backend/requirements.txt
python database/setup_database.py
```

This creates the `course_registration` database, the least-privilege
application user, the tables, sample data, and one admin account:

- email: `admin@eng.edu` (School of Engineering tenant)
- password: `Admin@123` - change this immediately in production use;
  it can be overridden via `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` in `.env`
  before running the setup script.

### 4. Start the backend (terminal 1)

```bash
cd backend
python app.py            # http://127.0.0.1:5000
```

### 5. Start the frontend (terminal 2)

```bash
cd frontend
npm install
npm start                # http://localhost:3000
```

Then open http://localhost:3000, register a student account (or sign in as the
admin) and use the system.

## Documentation

- [docs/PROJECT_DOCUMENTATION.md](docs/PROJECT_DOCUMENTATION.md) -
  architecture, database design, API reference, security model.
- [docs/PRESENTATION_OUTLINE.md](docs/PRESENTATION_OUTLINE.md) -
  slide-by-slide presentation outline for the project demo.
