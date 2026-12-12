"""Authentication controller - login/registration for students and admins."""

import re
from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, request, jsonify
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash

from config.db import get_db_connection
from middleware.auth_middleware import JWT_SECRET, JWT_ALGORITHM, JWT_TTL_SECONDS, token_required

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _issue_token(user):
    payload = {
        "user_id": user["id"],
        "tenant_id": user["tenant_id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(seconds=JWT_TTL_SECONDS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _public_user(user):
    return {
        "id": user["id"],
        "tenant_id": user["tenant_id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "student_number": user.get("student_number"),
    }


@auth_bp.route("/api/tenants", methods=["GET"])
def list_tenants():
    """Public endpoint so the login/register screens can show the tenant list."""
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT id, name, code FROM tenants ORDER BY name")
                tenants = cur.fetchall()
        return jsonify({"tenants": tenants}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error while loading tenants"}), 500


@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    tenant_id = data.get("tenant_id")
    student_number = (data.get("student_number") or "").strip() or None

    if not full_name or not email or not password or not tenant_id:
        return jsonify({"message": "full_name, email, password and tenant_id are required"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"message": "Please provide a valid email address"}), 400
    if len(password) < 8:
        return jsonify({"message": "Password must be at least 8 characters long"}), 400

    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT id FROM tenants WHERE id = %s", (tenant_id,))
                if cur.fetchone() is None:
                    return jsonify({"message": "Unknown department (tenant) selected"}), 400
                cur.execute("SELECT id FROM users WHERE email = %s", (email,))
                if cur.fetchone() is not None:
                    return jsonify({"message": "An account with this email already exists"}), 409
                cur.execute(
                    "INSERT INTO users (tenant_id, full_name, email, password_hash, role, student_number) "
                    "VALUES (%s, %s, %s, %s, 'student', %s)",
                    (tenant_id, full_name, email, generate_password_hash(password), student_number),
                )
                conn.commit()
                cur.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cur.fetchone()
        return jsonify(
            {"message": "Registration successful", "token": _issue_token(user), "user": _public_user(user)}
        ), 201
    except (Error, RuntimeError):
        return jsonify({"message": "Database error during registration"}), 500


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cur.fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            return jsonify({"message": "Invalid email or password"}), 401
        return jsonify(
            {"message": "Login successful", "token": _issue_token(user), "user": _public_user(user)}
        ), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error during login"}), 500


@auth_bp.route("/api/auth/me", methods=["GET"])
@token_required
def me():
    try:
        with get_db_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT u.*, t.name AS tenant_name, t.code AS tenant_code "
                    "FROM users u JOIN tenants t ON t.id = u.tenant_id WHERE u.id = %s",
                    (request.user["user_id"],),
                )
                user = cur.fetchone()
        if user is None:
            return jsonify({"message": "User no longer exists"}), 404
        profile = _public_user(user)
        profile["tenant_name"] = user["tenant_name"]
        profile["tenant_code"] = user["tenant_code"]
        return jsonify({"user": profile}), 200
    except (Error, RuntimeError):
        return jsonify({"message": "Database error"}), 500
