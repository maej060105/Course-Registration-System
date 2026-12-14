# Documentation — Hotel Reservation System

## 1. Overview

A multi-tenant web platform where multiple hotels (tenants) share one
deployment while keeping their guests, rooms and reservations fully isolated.
Guests book/cancel rooms; hotel admins manage rooms and view reports for
their own hotel only.

- **Backend:** pure Python 3 (stdlib `http.server`); no web framework.
- **Frontend:** vanilla HTML/CSS/JavaScript; no build step, no framework.
- **Database:** MySQL 5.7+/8.0 (MariaDB works too), accessed only via backend.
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
backend/controllers/            auth, room, reservation, admin controllers
backend/middleware/             token + role authorization
backend/utils/security.py       PBKDF2 password hashing, HMAC tokens
frontend/components/auth/       login/register/auth-guard components
frontend/js/                    api layer + page logic (guest, admin)
frontend/css/                   styles
database/schema.sql             DDL + hotel seeds + GRANT template
database/seed_admin.py          admin bootstrap script
.devcontainer/                  Codespaces auto-setup (MySQL + app start)
docs/                           documentation, presentation, deployment guide
```

## 4. Database design (multi-tenancy)

| Table          | Purpose                              | Tenant scoping |
|----------------|--------------------------------------|----------------|
| `tenants`      | hotels                               | — (root)       |
| `users`        | guests + admins                      | `tenant_id` FK |
| `rooms`        | room inventory per hotel             | `tenant_id` FK |
| `reservations` | guest ↔ room bookings + status       | `tenant_id` FK |

Key constraints:
- `UNIQUE (tenant_id, email)` — same email may exist at two hotels.
- `UNIQUE (tenant_id, room_number)` — room numbers are per-hotel.
- `status ENUM('available','maintenance')` on rooms.
- `status ENUM('booked','cancelled')` on reservations.
- Foreign keys on every `tenant_id` / `guest_id` / `room_id`.

Every controller query filters by the `tenant_id` embedded in the session
token, so a user can never read or modify another hotel's data.

## 5. Business rules (booking)

1. `check_in` cannot be in the past; `check_out` must be after `check_in`.
2. The room must belong to the guest's hotel and be `available`.
3. **Overlap prevention:** a room cannot have two `booked` reservations whose
   date ranges intersect (`existing.check_in < new.check_out AND
   existing.check_out > new.check_in`).
4. `nights = check_out - check_in`; `total_price = nights × price_per_night`
   is computed server-side and stored.
5. Cancel = status flip to `cancelled` (only by the booking guest).
6. A room cannot be deleted while it has active/upcoming bookings.

## 6. API reference

All requests/responses are JSON. Authenticated calls send
`Authorization: Bearer <token>`.

| Method | Path                          | Role    | Description                        |
|--------|-------------------------------|---------|-------------------------------------|
| GET    | `/api/auth/tenants`           | public  | list hotels (dropdowns)             |
| POST   | `/api/auth/register`          | public  | guest signup (tenant-scoped)        |
| POST   | `/api/auth/login`             | public  | login, returns signed token         |
| GET    | `/api/rooms`                  | any     | hotel's rooms + booking flags       |
| GET    | `/api/reservations`           | guest   | my reservations                     |
| POST   | `/api/reservations`           | guest   | book a room for a date range        |
| DELETE | `/api/reservations/<id>`      | guest   | cancel a reservation                |
| GET    | `/api/admin/guests`           | admin   | guests of my hotel                  |
| GET    | `/api/admin/reservations`     | admin   | all reservations (my hotel)         |
| POST   | `/api/admin/rooms`            | admin   | add a room                          |
| DELETE | `/api/admin/rooms/<id>`       | admin   | delete a room (blocked if active bookings) |

Error responses: `{"error": "message"}` with 400/401/403/404/409 status codes.

## 7. Authentication & security

- **Password storage:** PBKDF2-HMAC-SHA256, 100,000 iterations, 16-byte
  random salt per user (`backend/utils/security.py`).
- **Sessions:** `base64(payload).hmac_sha256(payload)` tokens signed with
  `JWT_SECRET`; carry `user_id`, `tenant_id`, `role`, `exp` (12 h).
- **Authorization:** `middleware/auth_middleware.authorize()` runs before
  every controller; `/api/admin/*` requires `role=admin`; public routes
  (`roles=None`) skip authentication.
- **Locked database:** a dedicated MySQL user with only
  `SELECT/INSERT/UPDATE/DELETE` on the app schema. Credentials live only in
  `.env` (git-ignored). The DB is "unlocked" exclusively through
  `backend/config/db.py`.
- **SQL injection:** all statements are parameterized.
- **Frontend isolation:** no DB drivers, no direct DB calls in the browser.

## 8. Local setup

See `README.md` (Setup section). Summary: import `database/schema.sql`,
run the GRANT block, copy `.env.example` → `.env`, `pip install -r
backend/requirements.txt`, run `database/seed_admin.py`, then
`python backend/app.py` and open http://127.0.0.1:5000.

## 9. Cloud deployment

- **GitHub Codespaces:** zero-install — the `.devcontainer/` setup installs
  MariaDB, imports the schema, generates `.env`, seeds the admin and starts
  the app on port 5000 automatically.
- **PythonAnywhere:** documented in `docs/DEPLOY_PYTHONANYWHERE.md` (the WSGI
  adapter makes the same code run without changes).

## 10. Limitations / future work

- Room photos, amenities, per-room-type pricing seasons
- Check-in/check-out lifecycle beyond booked/cancelled
- Payment integration (requires paid keys in `.env`)
- Email confirmations (requires SMTP credentials in `.env`)
- Rate limiting on login endpoint
