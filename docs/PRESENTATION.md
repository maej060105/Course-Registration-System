# Presentation Outline — Hotel Reservation System

(10 slides)

## Slide 1 — Title
**Hotel Reservation System**
Multi-tenant hotel booking platform
Python (pure stdlib backend) · Vanilla JavaScript · MySQL

## Slide 2 — Problem Statement
- Hotels manage bookings on paper or with per-hotel isolated software
- Guests cannot see live availability or book remotely
- Double-booking conflicts and manual price calculation cause errors
- Shared systems leak data between hotels

## Slide 3 — Objectives
- One deployment, many hotels (**multi-tenancy**)
- Strict **Frontend → Backend → Database** layering (browser never touches SQL)
- Separate **login systems** for guests and admins (role-based)
- **Locked, authenticated database** unlocked only through backend code
- Automatic price calculation and overlap-free booking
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
- Same code runs locally (`python app.py`), in Codespaces (devcontainer) or
  on PythonAnywhere (`wsgi.py`)

## Slide 6 — Multi-Tenancy Design
- `tenants` table = hotels; every row in `users`, `rooms`, `reservations`
  carries `tenant_id`
- Tenant ID travels inside the signed session token; every query filters on it
- Same email can exist at two hotels; data never crosses tenants

## Slide 7 — Security Model
- Passwords: PBKDF2-SHA256 ×100,000 + per-user salt
- Sessions: HMAC-SHA256 signed, 12-hour expiry, role claims
- Roles: `guest` / `admin`; admin APIs protected by middleware
- Dedicated least-privilege MySQL user; credentials only in `.env`
- All SQL parameterized (no injection)

## Slide 8 — Business Rules Demo Flow
1. Register a guest at a chosen hotel
2. Guest dashboard: room list with price → pick dates → Book
3. Server validates dates, blocks overlaps, computes total = nights × price
4. Cancel a booking; try booking the same dates again (blocked → proof)
5. Login as admin (separate role) → add/delete rooms, view guests + all
   reservations of their hotel; second hotel's admin sees different data

## Slide 9 — Testing & Deployment
- Tests: invalid login, past check-in, check-out before check-in,
  overlapping booking rejection, cross-tenant access denial, admin role
  enforcement, room delete with active bookings blocked
- Runs in GitHub Codespaces (devcontainer auto-setup) and on PythonAnywhere
- Source on GitHub with collaborator access for the group

## Slide 10 — Conclusion & Future Work
- Delivered: multi-tenant hotel reservation with clean 3-tier architecture
- Future: check-in/check-out lifecycle, seasonal pricing, payments,
  email confirmations, rate limiting
