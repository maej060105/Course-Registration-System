# Presentation Outline - Course Registration System

Suggested 10-12 slide deck for the project demo.

## Slide 1 - Title
- Project: University Course Registration System
- Team members, course, date
- Tech stack one-liner: ReactJS + Flask (Python) + MySQL

## Slide 2 - Problem statement
- Manual/unmanaged course registration causes overbooked sections, no
  per-department isolation, and no unified login for students and staff.
- Goal: a secure, multi-tenant web system where students register themselves
  and admins manage courses.

## Slide 3 - Guideline compliance
- Python for all non-database logic (Flask backend)
- Frontend > Backend > Database (browser never touches MySQL)
- Runs locally; all credentials in `.env` (git-ignored)
- Multi-tenancy, login for both roles, no AI integration
- Framework-structured project hierarchy

## Slide 4 - Architecture
- Diagram: Browser (ReactJS) >> Flask API (controllers + JWT middleware) >> MySQL
- Show the folder tree (backend/, frontend/, database/, docs/)

## Slide 5 - Database design
- ER sketch: tenants 1-N users, tenants 1-N courses, users N-M courses via
  registrations
- Highlight tenant_id scoping and the unique constraints

## Slide 6 - Multi-tenancy
- Each school = one tenant (School of Engineering, School of Business)
- Tenant embedded in the JWT; every query filtered by it server-side
- Demo: admin of ENG cannot see BUS courses

## Slide 7 - Authentication & security
- JWT login for students and admins, role-based routes
- Hashed passwords (PBKDF2), parameterized SQL
- "Locked database": least-privilege MySQL user provisioned by code
  (`database/setup_database.py`), credentials only in `.env`

## Slide 8 - Student features (live demo)
- Register account, login, search catalog, register/drop courses
- Live seat counts, full-course protection, credit total

## Slide 9 - Admin features (live demo)
- Statistics cards, add/edit/delete course, roster view, user list

## Slide 10 - Concurrency & business rules
- Capacity enforced inside a transaction with row locking (`FOR UPDATE`)
- One active registration per course; drop keeps history (status flag)

## Slide 11 - Challenges & future work
- Challenges: transactional seat locking, tenant scoping in every query
- Future work: waitlists, email notifications, grading/attendance modules

## Slide 12 - Repository & collaboration
- GitHub repo + collaborators
- How to run locally (two terminals + setup script)
