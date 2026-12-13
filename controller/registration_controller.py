"""
registration_controller.py - A student registers for and drops courses.

Business rules enforced here:
  1. Course must belong to the student's institution (tenant isolation)
  2. No duplicate registration (also enforced by a DB unique key)
  3. No over-capacity registration
  4. No timetable clash with already-registered courses
  5. Total credit hours may not exceed MAX_CREDIT_HOURS from .env
"""

from http import HTTPStatus

from config import settings
from database import execute, query_all, query_one
from http_utils import conflict, not_found, send_json

_MY_REGISTRATIONS = """
SELECT r.id AS registration_id, r.registered_at,
       c.id AS course_id, c.code, c.title, c.credit_hours,
       c.meeting_days,
       TIME_FORMAT(c.start_time, '%%H:%%i') AS start_time,
       TIME_FORMAT(c.end_time, '%%H:%%i')   AS end_time,
       d.code AS department_code
FROM registrations r
JOIN courses c     ON c.id = r.course_id
JOIN departments d ON d.id = c.department_id
WHERE r.student_id = %s
ORDER BY c.code
"""


def _to_minutes(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")[:2]
    return int(hours) * 60 + int(minutes)


def _days(day_string: str) -> set:
    return {d.strip().title() for d in day_string.split(",") if d.strip()}


def _clashes(new: dict, existing: dict) -> bool:
    if not (_days(new["meeting_days"]) & _days(existing["meeting_days"])):
        return False
    return _to_minutes(new["start_time"]) < _to_minutes(existing["end_time"]) and \
        _to_minutes(existing["start_time"]) < _to_minutes(new["end_time"])


def list_registrations(ctx) -> None:
    rows = query_all(_MY_REGISTRATIONS, (ctx.user["id"],))
    total_credits = sum(row["credit_hours"] for row in rows)
    send_json(
        ctx.handler,
        HTTPStatus.OK,
        {
            "registrations": rows,
            "total_credits": total_credits,
            "max_credit_hours": settings.max_credit_hours,
        },
    )


def register(ctx, course_id: int) -> None:
    course = query_one(
        """SELECT c.id, c.code, c.title, c.credit_hours, c.capacity,
                  c.meeting_days,
                  TIME_FORMAT(c.start_time, '%%H:%%i') AS start_time,
                  TIME_FORMAT(c.end_time, '%%H:%%i')   AS end_time
           FROM courses c
           WHERE c.id = %s AND c.institution_id = %s AND c.is_active = 1""",
        (course_id, ctx.user["institution_id"]),
    )
    if not course:
        raise not_found("Course not found in your institution")

    existing = query_all(_MY_REGISTRATIONS, (ctx.user["id"],))

    if any(row["course_id"] == course_id for row in existing):
        raise conflict("You are already registered in this course")

    enrolled = query_one(
        "SELECT COUNT(*) AS n FROM registrations WHERE course_id = %s",
        (course_id,),
    )
    if enrolled["n"] >= course["capacity"]:
        raise conflict("Course is full")

    new_credits = sum(r["credit_hours"] for r in existing) + course["credit_hours"]
    if new_credits > settings.max_credit_hours:
        raise conflict(
            f"Credit limit exceeded: this registration would total "
            f"{new_credits} of maximum {settings.max_credit_hours} credit hours"
        )

    for clash in existing:
        if _clashes(course, clash):
            raise conflict(
                f"Timetable clash with {clash['code']} "
                f"({clash['meeting_days']} {clash['start_time']}-{clash['end_time']})"
            )

    execute(
        "INSERT INTO registrations (student_id, course_id) VALUES (%s, %s)",
        (ctx.user["id"], course_id),
    )
    send_json(
        ctx.handler,
        HTTPStatus.CREATED,
        {"message": f"Registered in {course['code']} successfully"},
    )


def drop(ctx, course_id: int) -> None:
    _, rowcount = execute(
        "DELETE FROM registrations WHERE student_id = %s AND course_id = %s",
        (ctx.user["id"], course_id),
    )
    if rowcount == 0:
        raise not_found("You are not registered in this course")
    send_json(ctx.handler, HTTPStatus.OK, {"message": "Course dropped"})
