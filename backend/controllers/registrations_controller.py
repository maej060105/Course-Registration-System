"""Registrations controller - students register for and drop courses.

Enforces per-tenant scoping, seat capacity (row-locked inside a transaction)
and one registration row per course per student (status flips between
'registered' and 'dropped').
"""

from flask import Blueprint, request, jsonify
from mysql.connector import Error

from config.db import get_db_connection
from middleware.auth_middleware import token_required

registrations_bp = Blueprint("registrations", __name__)


@registrations_bp.route("/api/registrations/mine", methods=["GET"])
@token_required
def my_registrations():
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT r.id, r.course_id, r.status, r.registered_at, "
                    "c.course_code, c.title, c.credits, c.instructor, c.schedule "
                    "FROM registrations r JOIN courses c ON c.id = r.course_id "
                    "WHERE r.user_id = %s AND r.tenant_id = %s "
                    "ORDER BY r.status DESC, c.course_code",
                    (request.user["user_id"], request.user["tenant_id"]),
                )
                rows = cur.fetchall()
        return jsonify({"registrations": rows}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading registrations"}), 500


@registrations_bp.route("/api/registrations", methods=["POST"])
@token_required
def register_for_course():
    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")
    if not course_id:
        return jsonify({"message": "course_id is required"}), 400

    user_id = request.user["user_id"]
    tenant_id = request.user["tenant_id"]
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT id, capacity FROM courses WHERE id = %s AND tenant_id = %s FOR UPDATE",
                    (course_id, tenant_id),
                )
                course = cur.fetchone()
                if course is None:
                    conn.rollback()
                    return jsonify({"message": "Course not found in your department"}), 404
                cur.execute(
                    "SELECT COUNT(*) AS active FROM registrations "
                    "WHERE course_id = %s AND status = 'registered'",
                    (course_id,),
                )
                enrolled = cur.fetchone()["active"]
                if enrolled >= course["capacity"]:
                    conn.rollback()
                    return jsonify({"message": "This course is full"}), 409
                cur.execute(
                    "INSERT INTO registrations (tenant_id, user_id, course_id, status) "
                    "VALUES (%s, %s, %s, 'registered') "
                    "ON DUPLICATE KEY UPDATE status = 'registered', registered_at = CURRENT_TIMESTAMP",
                    (tenant_id, user_id, course_id),
                )
                conn.commit()
        return jsonify({"message": "Registered successfully"}), 201
    except (Error, RuntimeError):
        return jsonify({"message": "Database error during registration"}), 500


@registrations_bp.route("/api/registrations/<int:course_id>", methods=["DELETE"])
@token_required
def drop_course(course_id):
    user_id = request.user["user_id"]
    tenant_id = request.user["tenant_id"]
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "UPDATE registrations SET status = 'dropped' "
                    "WHERE user_id = %s AND course_id = %s AND tenant_id = %s AND status = 'registered'",
                    (user_id, course_id, tenant_id),
                )
                if cur.rowcount == 0:
                    conn.rollback()
                    return jsonify({"message": "No active registration found for this course"}), 404
                conn.commit()
        return jsonify({"message": "Course dropped"}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while dropping the course"}), 500
