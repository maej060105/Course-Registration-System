# Hotel Reservation System

A multi-tenant (multi-hotel) room booking platform.
**Backend:** pure Python (stdlib `http.server`, no Flask/framework) · **Frontend:** vanilla JavaScript · **Database:** MySQL

## Architecture

```
Browser (vanilla JS)  -->  Backend API (Python controllers)  -->  MySQL
```

The frontend NEVER connects to the database directly. All data access goes
through the backend controllers, and the only place a MySQL connection is
created is `backend/config/db.py`, using credentials loaded from `.env`.

```
hotel-reservation/
├── backend/
│   ├── app.py                  # stdlib HTTP server + route table
│   ├── wsgi.py                 # PythonAnywhere WSGI adapter (same controllers)
│   ├── config/env.py           # .env loader
│   ├── config/db.py            # the ONLY MySQL connection point (locked DB)
│   ├── controllers/            # auth, rooms, reservations, admin
│   ├── middleware/auth_middleware.py
│   ├── utils/security.py       # PBKDF2 hashing + HMAC-signed tokens
│   └── requirements.txt
├── frontend/
│   ├── index.html, login.html, register.html, guest.html, admin.html
│   ├── components/auth/        # auth.js, login.js, register.js
│   ├── js/                     # api.js, guest.js, admin.js
│   └── css/style.css
├── database/
│   ├── schema.sql              # tables, FKs, constraints, hotel seeds
│   └── seed_admin.py           # creates the admin account
├── docs/
│   ├── DOCUMENTATION.md
│   ├── PRESENTATION.md
│   └── DEPLOY_PYTHONANYWHERE.md
├── .devcontainer/              # GitHub Codespaces: auto MySQL + setup + run
├── .env.example
└── README.md
```

## Features

- **Multi-tenancy:** each hotel is a tenant; guests, rooms and reservations
  are scoped by `tenant_id` and can never cross hotels
- **Login systems:** guests self-register; admins are role-protected
  (`/api/admin/*` requires the admin role)
- **Booking rules:** date validation (no past check-in, check-out after
  check-in), overlap prevention per room, automatic price calculation
  (nights × price per night)
- **Admin:** add/delete rooms (delete blocked while bookings are active),
  view guests and all reservations of their hotel
- **Locked database:** dedicated least-privilege MySQL user; credentials only
  in `.env`; connection unlocked exclusively through backend code
- No AI anywhere; no web framework; no build step

## Requirements

- Python 3.9+ and MySQL 5.7+/8.0 (or MariaDB) — **or just open a GitHub Codespace** (zero install)

## Run in GitHub Codespaces (recommended)

1. Open this repository on GitHub → green **`<> Code`** → **Codespaces** → **Create codespace**
2. Wait for the setup to finish (~2-4 min). It installs MariaDB, imports the
   schema, generates `.env`, seeds the admin and starts the app automatically.
3. Click **Open in Browser** when the port 5000 popup appears.

Login: `admin@gph.com` / `Admin@123`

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
   Demo admin: `admin@gph.com` / `Admin@123` (change it in `database/seed_admin.py` before seeding).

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
  by the tenant embedded in the session token.
- **Roles:** guest and admin; role middleware protects `/api/admin/*`.
- **SQL injection:** all statements are parameterized.

## Adding group members as collaborators

1. Push this repository to your GitHub account.
2. On GitHub: **Settings → Collaborators → Add people** → enter their username.
3. They accept the invite from their email/notifications.

**Never commit `.env`** — it is already in `.gitignore`.
