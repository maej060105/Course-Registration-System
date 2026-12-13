"""Admin controller: manage courses and view students/registrations (tenant-scoped).
Handler signature: (user, body, params) -> (payload, status)."""
from config import db


def list_students(user, body, params):
    tid = user["tenant_id"]
    rows = db.query(
        "SELECT id, full_name, email, student_regno, created_at FROM users "
        "WHERE tenant_id=%s AND role='student' ORDER BY full_name", (tid,))
    return rows, 200


def all_registrations(user, body, params):
    tid = user["tenant_id"]
    rows = db.query(
        "SELECT r.id, r.status, r.registered_at, u.full_name, u.email, "
        "c.course_code, c.title FROM registrations r "
        "JOIN users u ON u.id=r.student_id JOIN courses c ON c.id=r.course_id "
        "WHERE r.tenant_id=%s ORDER BY r.registered_at DESC", (tid,))
    return rows, 200


def create_course(user, body, params):
    tid, admin_id = user["tenant_id"], user["user_id"]
    required = ["course_code", "title", "semester"]
    if any(not body.get(k) for k in required):
        return {"error": "course_code, title, semester are required"}, 400

    exists = db.query(
        "SELECT id FROM courses WHERE tenant_id=%s AND course_code=%s",
        (tid, body["course_code"]), one=True)
    if exists:
        return {"error": "Course code already exists"}, 409

    new_id, _ = db.execute(
        "INSERT INTO courses (tenant_id, course_code, title, credit_hours, max_seats, "
        "semester, created_by) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (tid, body["course_code"].upper(), body["title"],
         int(body.get("credit_hours", 3)), int(body.get("max_seats", 50)),
         body["semester"], admin_id))
    return {"message": "Course created", "course_id": new_id}, 201


def delete_course(user, body, params):
    tid = user["tenant_id"]
    course = db.query(
        "SELECT id FROM courses WHERE id=%s AND tenant_id=%s",
        (params["course_id"], tid), one=True)
    if not course:
        return {"error": "Course not found"}, 404

    active = db.query(
        "SELECT COUNT(*) AS n FROM registrations "
        "WHERE course_id=%s AND status='registered'", (course["id"],), one=True)
    if active["n"]:
        return {"error": "Cannot delete: students are still registered in this course"}, 409

    db.execute("DELETE FROM registrations WHERE course_id=%s", (course["id"],))
    db.execute("DELETE FROM courses WHERE id=%s", (course["id"],))
    return {"message": "Course deleted"}, 200
