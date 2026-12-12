"""Admin controller - tenant-scoped statistics and user management."""

from flask import Blueprint, request, jsonify
from mysql.connector import Error

from config.db import get_db_connection
from middleware.auth_middleware import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/admin/stats", methods=["GET"])
@admin_required
def stats():
    tenant_id = request.user["tenant_id"]
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT COUNT(*) AS students FROM users "
                    "WHERE tenant_id = %s AND role = 'student'",
                    (tenant_id,),
                )
                students = cur.fetchone()["students"]
                cur.execute(
                    "SELECT COUNT(*) AS courses FROM courses WHERE tenant_id = %s",
                    (tenant_id,),
                )
                courses = cur.fetchone()["courses"]
                cur.execute(
                    "SELECT COUNT(*) AS registrations FROM registrations r "
                    "JOIN courses c ON c.id = r.course_id "
                    "WHERE c.tenant_id = %s AND r.status = 'registered'",
                    (tenant_id,),
                )
                registrations = cur.fetchone()["registrations"]
                cur.execute(
                    "SELECT c.course_code, c.title, COUNT(r.id) AS enrolled "
                    "FROM courses c LEFT JOIN registrations r "
                    "  ON r.course_id = c.id AND r.status = 'registered' "
                    "WHERE c.tenant_id = %s "
                    "GROUP BY c.id, c.course_code, c.title ORDER BY enrolled DESC LIMIT 5",
                    (tenant_id,),
                )
                top_courses = cur.fetchall()
        return jsonify(
            {
                "students": students,
                "courses": courses,
                "registrations": registrations,
                "top_courses": top_courses,
            }
        ), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading statistics"}), 500


@admin_bp.route("/api/admin/users", methods=["GET"])
@admin_required
def list_users():
    tenant_id = request.user["tenant_id"]
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT u.id, u.full_name, u.email, u.role, u.student_number, u.created_at, "
                    "(SELECT COUNT(*) FROM registrations r "
                    " WHERE r.user_id = u.id AND r.status = 'registered') AS active_registrations "
                    "FROM users u WHERE u.tenant_id = %s ORDER BY u.role, u.full_name",
                    (tenant_id,),
                )
                users = cur.fetchall()
        return jsonify({"users": users}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading users"}), 500


@admin_bp.route("/api/courses/<int:course_id>/roster", methods=["GET"])
@admin_required
def course_roster(course_id):
    tenant_id = request.user["tenant_id"]
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT u.full_name, u.email, u.student_number, r.registered_at "
                    "FROM registrations r JOIN users u ON u.id = r.user_id "
                    "WHERE r.course_id = %s AND r.tenant_id = %s AND r.status = 'registered' "
                    "ORDER BY u.full_name",
                    (course_id, tenant_id),
                )
                roster = cur.fetchall()
        return jsonify({"roster": roster}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading the roster"}), 500
