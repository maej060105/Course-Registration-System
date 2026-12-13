"""
admin_controller.py - Admin endpoints.

Admins can only ever manage data inside their own institution
(tenant): departments, courses, students, and the registrations
report. Every query filters by the tenant id taken from the admin's
server-side session, never from client input.
"""

from http import HTTPStatus

from config import settings
from database import execute, query_all, query_one
from http_utils import (
    bad_request,
    conflict,
    not_found,
    require_fields,
    send_json,
)
from security import hash_password
from session_manager import destroy_user_sessions

VALID_DAYS = {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}
VALID_ROLES = {"admin", "student"}


def _tenant_id(ctx) -> int:
    return ctx.user["institution_id"]


def _int_field(data: dict, name: str, minimum: int, maximum: int) -> int:
    try:
        value = int(data.get(name))
    except (TypeError, ValueError):
        raise bad_request(f"{name} must be an integer")
    if not minimum <= value <= maximum:
        raise bad_request(f"{name} must be between {minimum} and {maximum}")
    return value


def _parse_days(raw: str) -> str:
    days = [d.strip().title() for d in str(raw).split(",") if d.strip()]
    if not days:
        raise bad_request("meeting_days must be a comma-separated list")
    for day in days:
        if day not in VALID_DAYS:
            raise bad_request(f"Invalid day '{day}'")
    return ",".join(days)


def _check_department(ctx, department_id: int) -> None:
    dept = query_one(
        "SELECT id FROM departments WHERE id = %s AND institution_id = %s",
        (department_id, _tenant_id(ctx)),
    )
    if not dept:
        raise not_found("Department not found in your institution")


# ---------------------------------------------------------------- stats
def stats(ctx) -> None:
    tenant = _tenant_id(ctx)
    counts = {}
    for label, table in (
        ("departments", "departments"),
        ("courses", "courses"),
        ("students", "users"),
        ("registrations", "registrations"),
    ):
        if table == "users":
            sql = f"SELECT COUNT(*) AS n FROM {table} WHERE institution_id = %s AND role = 'student'"
        elif table == "registrations":
            sql = (
                f"SELECT COUNT(*) AS n FROM {table} r "
                "JOIN users u ON u.id = r.student_id WHERE u.institution_id = %s"
            )
        else:
            sql = f"SELECT COUNT(*) AS n FROM {table} WHERE institution_id = %s"
        counts[label] = query_one(sql, (tenant,))["n"]
    send_json(ctx.handler, HTTPStatus.OK, counts)


# ---------------------------------------------------------- departments
def list_departments(ctx) -> None:
    rows = query_all(
        """SELECT d.id, d.code, d.name,
                  (SELECT COUNT(*) FROM courses c WHERE c.department_id = d.id) AS course_count,
                  (SELECT COUNT(*) FROM users u WHERE u.department_id = d.id AND u.role = 'student') AS student_count
           FROM departments d WHERE d.institution_id = %s ORDER BY d.code""",
        (_tenant_id(ctx),),
    )
    send_json(ctx.handler, HTTPStatus.OK, {"departments": rows})


def create_department(ctx) -> None:
    require_fields(ctx.body, "code", "name")
    code = ctx.body["code"].strip().upper()
    try:
        execute(
            "INSERT INTO departments (institution_id, code, name) VALUES (%s, %s, %s)",
            (_tenant_id(ctx), code, ctx.body["name"].strip()),
        )
    except Exception as exc:
        if getattr(exc, "args", [""])[0] and "Duplicate" in str(exc.args[0]):
            raise conflict("A department with this code already exists")
        raise
    send_json(ctx.handler, HTTPStatus.CREATED, {"message": "Department created"})


def delete_department(ctx, department_id: int) -> None:
    _check_department(ctx, department_id)
    courses = query_one(
        "SELECT COUNT(*) AS n FROM courses WHERE department_id = %s",
        (department_id,),
    )["n"]
    if courses:
        raise conflict("Delete or move the department's courses first")
    execute(
        "DELETE FROM departments WHERE id = %s AND institution_id = %s",
        (department_id, _tenant_id(ctx)),
    )
    send_json(ctx.handler, HTTPStatus.OK, {"message": "Department deleted"})


# --------------------------------------------------------------- courses
_COURSE_SELECT = """
SELECT c.id, c.code, c.title, c.credit_hours, c.capacity, c.instructor,
       c.meeting_days, c.department_id,
       TIME_FORMAT(c.start_time, '%%H:%%i') AS start_time,
       TIME_FORMAT(c.end_time, '%%H:%%i')   AS end_time,
       d.code AS department_code,
       (SELECT COUNT(*) FROM registrations r WHERE r.course_id = c.id) AS enrolled
FROM courses c
JOIN departments d ON d.id = c.department_id
WHERE c.institution_id = %s
"""


def list_courses(ctx) -> None:
    rows = query_all(
        _COURSE_SELECT + " ORDER BY d.code, c.code", (_tenant_id(ctx),)
    )
    send_json(ctx.handler, HTTPStatus.OK, {"courses": rows})


def _course_fields(ctx, data: dict) -> tuple:
    require_fields(data, "code", "title", "department_id", "meeting_days",
                   "start_time", "end_time")
    department_id = _int_field(data, "department_id", 1, 2**31 - 1)
    _check_department(ctx, department_id)
    credit_hours = _int_field(data, "credit_hours", 1, 6) if data.get("credit_hours") else 3
    capacity = _int_field(data, "capacity", 1, 999) if data.get("capacity") else 30
    start, end = str(data["start_time"]), str(data["end_time"])
    if len(start) == 5:
        start += ":00"
    if len(end) == 5:
        end += ":00"
    if start >= end:
        raise bad_request("start_time must be earlier than end_time")
    return (
        str(data["code"]).strip().upper(),
        str(data["title"]).strip(),
        department_id,
        credit_hours,
        capacity,
        str(data.get("instructor") or "").strip() or None,
        _parse_days(data["meeting_days"]),
        start,
        end,
    )


def create_course(ctx) -> None:
    fields = _course_fields(ctx, ctx.body)
    try:
        execute(
            """INSERT INTO courses
               (institution_id, code, title, department_id, credit_hours,
                capacity, instructor, meeting_days, start_time, end_time)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (_tenant_id(ctx),) + fields,
        )
    except Exception as exc:
        if "Duplicate" in str(exc.args[0]):
            raise conflict("A course with this code already exists")
        raise
    send_json(ctx.handler, HTTPStatus.CREATED, {"message": "Course created"})


def update_course(ctx, course_id: int) -> None:
    course = query_one(
        "SELECT id FROM courses WHERE id = %s AND institution_id = %s",
        (course_id, _tenant_id(ctx)),
    )
    if not course:
        raise not_found("Course not found")
    fields = _course_fields(ctx, ctx.body)
    execute(
        """UPDATE courses SET code = %s, title = %s, department_id = %s,
           credit_hours = %s, capacity = %s, instructor = %s,
           meeting_days = %s, start_time = %s, end_time = %s
           WHERE id = %s AND institution_id = %s""",
        fields + (course_id, _tenant_id(ctx)),
    )
    send_json(ctx.handler, HTTPStatus.OK, {"message": "Course updated"})


def delete_course(ctx, course_id: int) -> None:
    _, rowcount = execute(
        "DELETE FROM courses WHERE id = %s AND institution_id = %s",
        (course_id, _tenant_id(ctx)),
    )
    if rowcount == 0:
        raise not_found("Course not found")
    send_json(ctx.handler, HTTPStatus.OK, {"message": "Course deleted"})


# -------------------------------------------------------------- students
def list_students(ctx) -> None:
    rows = query_all(
        """SELECT u.id, u.full_name, u.email, u.is_active, u.department_id,
                  d.code AS department_code,
                  (SELECT COUNT(*) FROM registrations r WHERE r.student_id = u.id) AS registration_count
           FROM users u
           LEFT JOIN departments d ON d.id = u.department_id
           WHERE u.institution_id = %s AND u.role = 'student'
           ORDER BY u.full_name""",
        (_tenant_id(ctx),),
    )
    send_json(ctx.handler, HTTPStatus.OK, {"students": rows})


def create_student(ctx) -> None:
    require_fields(ctx.body, "full_name", "email", "password", "department_id")
    department_id = _int_field(ctx.body, "department_id", 1, 2**31 - 1)
    _check_department(ctx, department_id)
    email = str(ctx.body["email"]).strip().lower()
    if "@" not in email or "." not in email:
        raise bad_request("Please provide a valid email address")
    password = str(ctx.body["password"])
    if len(password) < 8:
        raise bad_request("Password must be at least 8 characters")
    try:
        execute(
            """INSERT INTO users
               (institution_id, department_id, role, full_name, email, password_hash)
               VALUES (%s, %s, 'student', %s, %s, %s)""",
            (_tenant_id(ctx), department_id,
             str(ctx.body["full_name"]).strip(), email, hash_password(password)),
        )
    except Exception as exc:
        if "Duplicate" in str(exc.args[0]):
            raise conflict("A user with this email already exists")
        raise
    send_json(ctx.handler, HTTPStatus.CREATED, {"message": "Student created"})


def delete_student(ctx, student_id: int) -> None:
    student = query_one(
        """SELECT id FROM users
           WHERE id = %s AND institution_id = %s AND role = 'student'""",
        (student_id, _tenant_id(ctx)),
    )
    if not student:
        raise not_found("Student not found")
    destroy_user_sessions(student_id)
    execute("DELETE FROM users WHERE id = %s", (student_id,))
    send_json(ctx.handler, HTTPStatus.OK, {"message": "Student deleted"})


# ---------------------------------------------------------- registrations
def list_registrations(ctx) -> None:
    course_filter = ctx.query.get("course_id")
    params = [_tenant_id(ctx)]
    sql = """
        SELECT r.id, r.registered_at,
               u.full_name AS student_name, u.email AS student_email,
               c.code AS course_code, c.title AS course_title,
               d.code AS department_code
        FROM registrations r
        JOIN users u     ON u.id = r.student_id
        JOIN courses c   ON c.id = r.course_id
        JOIN departments d ON d.id = c.department_id
        WHERE u.institution_id = %s
    """
    if course_filter:
        sql += " AND c.id = %s"
        params.append(int(course_filter))
    sql += " ORDER BY c.code, u.full_name"
    send_json(ctx.handler, HTTPStatus.OK, {"registrations": query_all(sql, tuple(params))})
