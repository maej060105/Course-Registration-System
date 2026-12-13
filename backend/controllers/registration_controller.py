"""Registration controller: students register/drop courses within their tenant.
Handler signature: (user, body, params) -> (payload, status)."""
from config import db


def my_registrations(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    rows = db.query(
        "SELECT r.id, r.status, r.registered_at, c.course_code, c.title, c.credit_hours "
        "FROM registrations r JOIN courses c ON c.id=r.course_id "
        "WHERE r.student_id=%s AND r.tenant_id=%s ORDER BY r.registered_at DESC", (uid, tid))
    return rows, 200


def register_course(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    course_id = body.get("course_id")
    if not course_id:
        return {"error": "course_id required"}, 400

    course = db.query(
        "SELECT id, max_seats FROM courses WHERE id=%s AND tenant_id=%s",
        (course_id, tid), one=True)
    if not course:
        return {"error": "Course not found in your university"}, 404

    count = db.query(
        "SELECT COUNT(*) AS n FROM registrations WHERE course_id=%s AND status='registered'",
        (course_id,), one=True)
    if count["n"] >= course["max_seats"]:
        return {"error": "Course is full"}, 409

    already = db.query(
        "SELECT id FROM registrations WHERE student_id=%s AND course_id=%s AND status='registered'",
        (uid, course_id), one=True)
    if already:
        return {"error": "Already registered in this course"}, 409

    new_id, _ = db.execute(
        "INSERT INTO registrations (tenant_id, student_id, course_id) VALUES (%s,%s,%s)",
        (tid, uid, course_id))
    return {"message": "Registered", "registration_id": new_id}, 201


def drop_course(user, body, params):
    uid, tid = user["user_id"], user["tenant_id"]
    _, affected = db.execute(
        "UPDATE registrations SET status='dropped' "
        "WHERE id=%s AND student_id=%s AND tenant_id=%s AND status='registered'",
        (params["reg_id"], uid, tid))
    if not affected:
        return {"error": "Registration not found"}, 404
    return {"message": "Course dropped"}, 200
