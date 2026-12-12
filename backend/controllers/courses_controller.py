"""Courses controller - catalog browsing and admin course management.

Every query is scoped by tenant_id taken from the JWT, which is how
multi-tenancy is enforced server-side.
"""

from flask import Blueprint, request, jsonify
from mysql.connector import Error

from config.db import get_db_connection
from middleware.auth_middleware import token_required, admin_required

courses_bp = Blueprint("courses", __name__)

COURSE_FIELDS = ("course_code", "title", "description", "credits", "capacity", "instructor", "schedule")


def _list_courses(tenant_id, search=None):
    query = (
        "SELECT c.*, "
        "(SELECT COUNT(*) FROM registrations r "
        " WHERE r.course_id = c.id AND r.status = 'registered') AS enrolled "
        "FROM courses c WHERE c.tenant_id = %s"
    )
    params = [tenant_id]
    if search:
        query += " AND (c.course_code LIKE %s OR c.title LIKE %s OR c.instructor LIKE %s)"
        like = f"%{search}%"
        params += [like, like, like]
    query += " ORDER BY c.course_code"
    with get_db_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(query, tuple(params))
            return cur.fetchall()


@courses_bp.route("/api/courses", methods=["GET"])
@token_required
def get_courses():
    search = (request.args.get("q") or "").strip() or None
    try:
        courses = _list_courses(request.user["tenant_id"], search)
        return jsonify({"courses": courses}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading courses"}), 500


@courses_bp.route("/api/courses/<int:course_id>", methods=["GET"])
@token_required
def get_course(course_id):
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT c.*, "
                    "(SELECT COUNT(*) FROM registrations r "
                    " WHERE r.course_id = c.id AND r.status = 'registered') AS enrolled "
                    "FROM courses c WHERE c.id = %s AND c.tenant_id = %s",
                    (course_id, request.user["tenant_id"]),
                )
                course = cur.fetchone()
        if course is None:
            return jsonify({"message": "Course not found"}), 404
        return jsonify({"course": course}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error"}), 500


def _validated_course_payload(data, partial=False):
    payload = {}
    for field in COURSE_FIELDS:
        if field in data:
            payload[field] = data[field]
    if not partial or payload:
        for required in ("course_code", "title"):
            if required not in payload or not str(payload[required]).strip():
                return None, f"{required} is required"
    if "capacity" in payload:
        try:
            payload["capacity"] = int(payload["capacity"])
            if payload["capacity"] < 1:
                return None, "capacity must be a positive number"
        except (TypeError, ValueError):
            return None, "capacity must be a number"
    if "credits" in payload:
        try:
            payload["credits"] = int(payload["credits"])
        except (TypeError, ValueError):
            return None, "credits must be a number"
    return payload, None


@courses_bp.route("/api/courses", methods=["POST"])
@admin_required
def create_course():
    payload, error = _validated_course_payload(request.get_json(silent=True) or {})
    if error:
        return jsonify({"message": error}), 400
    payload.setdefault("credits", 3)
    payload.setdefault("capacity", 30)
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "INSERT INTO courses (tenant_id, course_code, title, description, credits, capacity, "
                    "instructor, schedule) "
                    "VALUES (%(tenant_id)s, %(course_code)s, %(title)s, %(description)s, %(credits)s, "
                    "%(capacity)s, %(instructor)s, %(schedule)s)",
                    {"tenant_id": request.user["tenant_id"], **payload},
                )
                conn.commit()
                course_id = cur.lastrowid
        return jsonify({"message": "Course created", "course_id": course_id}), 201
    except Error as exc:
        if exc.errno == 1062:
            return jsonify({"message": "A course with this code already exists in your department"}), 409
        return jsonify({"message": "Database error while creating the course"}), 500


@courses_bp.route("/api/courses/<int:course_id>", methods=["PUT"])
@admin_required
def update_course(course_id):
    payload, error = _validated_course_payload(request.get_json(silent=True) or {}, partial=True)
    if error:
        return jsonify({"message": error}), 400
    if not payload:
        return jsonify({"message": "No fields to update"}), 400
    assignments = ", ".join(f"{field} = %({field})s" for field in payload)
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    f"UPDATE courses SET {assignments} WHERE id = %(id)s AND tenant_id = %(tenant_id)s",
                    {**payload, "id": course_id, "tenant_id": request.user["tenant_id"]},
                )
                if cur.rowcount == 0:
                    conn.rollback()
                    return jsonify({"message": "Course not found in your department"}), 404
                conn.commit()
        return jsonify({"message": "Course updated"}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while updating the course"}), 500


@courses_bp.route("/api/courses/<int:course_id>", methods=["DELETE"])
@admin_required
def delete_course(course_id):
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT COUNT(*) AS active FROM registrations "
                    "WHERE course_id = %s AND tenant_id = %s AND status = 'registered'",
                    (course_id, request.user["tenant_id"]),
                )
                if cur.fetchone()["active"] > 0:
                    return jsonify({"message": "Cannot delete a course that still has registered students"}), 409
                cur.execute(
                    "DELETE FROM courses WHERE id = %s AND tenant_id = %s",
                    (course_id, request.user["tenant_id"]),
                )
                if cur.rowcount == 0:
                    conn.rollback()
                    return jsonify({"message": "Course not found in your department"}), 404
                conn.commit()
        return jsonify({"message": "Course deleted"}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while deleting the course"}), 500
