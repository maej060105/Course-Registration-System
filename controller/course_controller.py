"""
course_controller.py - Course catalog endpoints (student + admin).

Always scoped to the logged-in user's institution (tenant), so one
tenant can never list another tenant's courses.
"""

from http import HTTPStatus

from database import query_all
from http_utils import send_json

_COURSE_SELECT = """
SELECT c.id, c.code, c.title, c.credit_hours, c.capacity, c.instructor,
       c.meeting_days,
       TIME_FORMAT(c.start_time, '%%H:%%i') AS start_time,
       TIME_FORMAT(c.end_time, '%%H:%%i')   AS end_time,
       d.code  AS department_code,
       d.name  AS department_name,
       (SELECT COUNT(*) FROM registrations r WHERE r.course_id = c.id) AS enrolled
FROM courses c
JOIN departments d ON d.id = c.department_id
WHERE c.institution_id = %s AND c.is_active = 1
"""


def list_courses(ctx) -> None:
    courses = query_all(_COURSE_SELECT + " ORDER BY c.code", (ctx.user["institution_id"],))
    if ctx.user["role"] == "student":
        mine = {
            row["course_id"]
            for row in query_all(
                "SELECT course_id FROM registrations WHERE student_id = %s",
                (ctx.user["id"],),
            )
        }
        for course in courses:
            course["registered"] = course["id"] in mine
    send_json(ctx.handler, HTTPStatus.OK, {"courses": courses})
