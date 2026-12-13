# University Course Registration System

A multi-tenant (multi-university) course registration platform.
**Backend:** pure Python (stdlib `http.server`, no Flask/framework) · **Frontend:** vanilla JavaScript · **Database:** MySQL

## Architecture

```
Browser (vanilla JS)  -->  Backend API (Python controllers)  -->  MySQL
```

The frontend NEVER connects to the database directly. All data access goes
through the backend controllers, and the only place a MySQL connection is
created is `backend/config/db.py`, using credentials loaded from `.env`.

```
course-registration/
├── backend/
│   ├── app.py                  # stdlib HTTP server + route table
│   ├── wsgi.py                 # PythonAnywhere WSGI adapter (same controllers)
│   ├── config/env.py           # .env loader
│   ├── config/db.py            # the ONLY MySQL connection point (locked DB)
│   ├── controllers/            # auth, courses, registrations, admin
│   ├── middleware/auth_middleware.py
│   ├── utils/security.py       # PBKDF2 hashing + HMAC-signed tokens
│   └── requirements.txt
├── frontend/
│   ├── index.html, login.html, register.html, student.html, admin.html
│   ├── components/auth/        # auth.js, login.js, register.js
│   ├── js/                     # api.js, student.js, admin.js
│   └── css/style.css
├── database/
│   ├── schema.sql              # tables, FKs, constraints, tenant seeds
│   └── seed_admin.py           # creates the admin account
├── docs/
│   ├── DOCUMENTATION.md
│   └── PRESENTATION.md
├── .env.example
└── README.md
```

## Requirements

- Python 3.9+
- MySQL 5.7+ / 8.0+

## Setup (local)

1. **Import the schema**
   ```bash
   mysql -u root -p < database/schema.sql
   ```
   Then run the `GRANT` block at the bottom of `database/schema.sql` (as root)
   to create the locked application user.

2. **Create `.env`** (copy from `.env.example`)
   ```bash
   cp .env.example .env
   ```
   Set `DB_PASSWORD` to the app user's password and `JWT_SECRET` to a long
   random string (`python -c "import secrets; print(secrets.token_hex(32))"`).

3. **Install dependencies, seed the admin, run**
   ```bash
   pip install -r backend/requirements.txt
   cd database && python seed_admin.py && cd ..
   cd backend && python app.py
   ```

4. Open **http://127.0.0.1:5000**
   Demo admin: `admin@ue.edu` / `Admin@123` (change it in `database/seed_admin.py` before seeding).

## Deploy on PythonAnywhere (free)

Full step-by-step guide: [docs/DEPLOY_PYTHONANYWHERE.md](docs/DEPLOY_PYTHONANYWHERE.md).
Short version: push to GitHub, clone on PythonAnywhere, create the MySQL DB,
create `.env`, run `seed_admin.py`, and point the web app's WSGI file at
`backend/wsgi.py`.

## Security model

- **Locked database:** MySQL runs with a dedicated least-privilege user
  (`SELECT, INSERT, UPDATE, DELETE` only). Credentials exist only in `.env`
  (git-ignored) and the connection is unlocked exclusively through code.
- **Passwords:** PBKDF2-SHA256, 100,000 iterations, per-user random salt.
- **Sessions:** HMAC-SHA256 signed tokens, 12-hour expiry, role claims.
- **Multi-tenancy:** every table is scoped by `tenant_id`; all queries filter
  by the tenant embedded in the session token, so university data never crosses.
- **Roles:** student and admin; role middleware protects `/api/admin/*`.

## Adding group members as collaborators

1. Push this repository to your GitHub account (see below).
2. On GitHub: **Settings → Collaborators → Add people** → enter their username.
3. They accept the invite from their email/notifications.

```bash
git init
git add .
git commit -m "University Course Registration System"
git branch -M main
git remote add origin https://github.com/<USERNAME>/course-registration.git
git push -u origin main
```

**Never commit `.env`** — it is already in `.gitignore`.
