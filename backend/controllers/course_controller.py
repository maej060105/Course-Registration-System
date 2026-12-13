"""Course controller: tenant-scoped course listing.
Handler signature: (user, body, params) -> (payload, status)."""
from config import db


def list_courses(user, body, params):
    tenant_id = user["tenant_id"]
    rows = db.query(
        "SELECT c.id, c.course_code, c.title, c.credit_hours, c.max_seats, c.semester, "
        "(SELECT COUNT(*) FROM registrations r "
        " WHERE r.course_id=c.id AND r.status='registered') AS enrolled "
        "FROM courses c WHERE c.tenant_id=%s ORDER BY c.course_code", (tenant_id,))
    return rows, 200
