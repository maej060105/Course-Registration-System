# Course Registration System — Presentation Script

Slide-by-slide content for the project demo/presentation.
(Use this with Google Slides / PowerPoint; one `##` section = one slide.)

---

## Slide 1 — Title

**Course Registration System**
A multi-tenant course registration platform

- Vanilla Python backend · Vanilla JavaScript frontend · MySQL
- Group members: *(add names + roll numbers)*

---

## Slide 2 — The Problem

- Course registration at universities is often manual or fragmented.
- Students need to see live seat availability and avoid timetable clashes.
- Administrators need one place to manage departments, courses, and students.
- One platform must serve **multiple institutions** without mixing their data.

---

## Slide 3 — Our Solution

A web-based course registration system where:

- **Students** browse their institution's catalog and register/drop courses
  with automatic validation (seats, clashes, credit limits).
- **Admins** manage departments, courses, students, and reports.
- **Multiple institutions** share one system, each with fully isolated data
  (multi-tenancy).

---

## Slide 4 — Technology Stack (per project guidelines)

| Layer | Choice | Why |
|-------|--------|-----|
| Backend | Vanilla Python (stdlib `http.server`) | No framework; full control; matches "project in Python" |
| Frontend | Vanilla JS + HTML + CSS | No React/build step; runs anywhere |
| Database | MySQL | Relational integrity with foreign keys |
| Config | `.env` file | All credentials out of the code |

**No AI is integrated. No web frameworks (no Flask/Django/Express/React).**

---

## Slide 5 — Architecture (the required flow)

```
Frontend  →  Backend  →  Database
(browser)   (Python       (MySQL)
             controller)
```

- The frontend **never** touches the database directly.
- Browser calls JSON APIs; the Python controller layer executes SQL.
- All SQL goes through one module (`database.py`) using the credentials
  loaded from `.env`.

*(Show the project tree from README here.)*

---

## Slide 6 — Project Hierarchy

- `controller/` — all backend code, one module per feature
- `frontend/` — pages, `js/` logic, `components/auth/` for authentication
- `database/` — SQL: setup (locked user), schema, seed data
- `docs/` — documentation and this presentation
- `.env` — secrets (git-ignored), `.env.example` committed as template

---

## Slide 7 — Multi-Tenancy (two levels)

- **Tenants = institutions.** Every table carries `institution_id`.
- **Level 2:** each institution has its own departments inside it.
- The tenant id always comes from the **server-side session**, never from
  the browser → tenant A can never see tenant B's data.
- Uniqueness is per tenant: both FAST and NUCES can offer `CS101`.

---

## Slide 8 — Login System (both user types)

- One login page for **end users (students) and admins**.
- Passwords hashed with **PBKDF2-SHA256** (120k iterations, random salt).
- Session = opaque 256-bit token in an **HttpOnly cookie**; session state
  lives in the `sessions` table.
- Role is checked **server-side**: students get the student dashboard,
  admins get the admin dashboard; cross-role API calls get **403**.

---

## Slide 9 — Locked Database

- `database/00_setup.sql` creates a dedicated MySQL user `course_app`.
- Grants: only `SELECT/INSERT/UPDATE/DELETE` on the one app schema.
- No root, no DDL, capped connections.
- The app **unlocks** this user **through code**, reading credentials from
  `.env` at startup — credentials appear nowhere in the source.

---

## Slide 10 — Business Rules (registration engine)

A registration is accepted only if:

1. The course belongs to the student's institution.
2. Not already registered (DB unique key as final guard).
3. Seats remain (`enrolled < capacity`).
4. Total credits ≤ `MAX_CREDIT_HOURS` (from `.env`).
5. No timetable clash with already-registered courses.

Demo moment: register two overlapping courses and show the 409 message.

---

## Slide 11 — Live Demo Plan

1. Run `python run.py` → open `http://127.0.0.1:8000`.
2. Login as student (FAST) → show FAST-only catalog → register/drop with a
   clash rejection.
3. Login as admin (FAST) → add a course → show new student creation.
4. Login as NUCES admin → prove FAST data is invisible (multi-tenancy).
5. Show `.env` and the locked `course_app` user in MySQL.

---

## Slide 12 — Security Summary

- Parameterized SQL everywhere (no injection).
- HTML-escaping in the frontend (no XSS).
- Server-side role checks + tenant scoping (no privilege escalation).
- HttpOnly + SameSite cookies, server-side session revocation.
- Path-traversal-safe static file serving.

---

## Slide 13 — Testing

- Manual end-to-end walkthrough (see `docs/DOCUMENTATION.md` §9).
- Verified: login for both roles, wrong password → 401, student cannot call
  admin API (403), cross-tenant invisibility, seat/clash/credit rejection,
  admin CRUD, drop.

---

## Slide 14 — Future Work

- Per-term offerings and transcripts.
- Course prerequisites.
- Waitlists for full courses.
- HTTPS reverse proxy for real deployment.

---

## Slide 15 — Thank You / Q&A

- Repository: *this GitHub repo link*
- Docs: `docs/DOCUMENTATION.md`
- Group members + collaborator handles.
