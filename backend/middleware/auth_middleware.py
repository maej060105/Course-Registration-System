"""Authentication middleware.

JWT-based request guards used by every protected controller route:
  - token_required: validates the Bearer token and attaches request.user
  - admin_required: additionally enforces the admin role
"""

import os
from functools import wraps

import jwt
from flask import request, jsonify

JWT_SECRET = os.getenv("JWT_SECRET", "change_me_long_random_secret")
JWT_ALGORITHM = "HS256"
JWT_TTL_SECONDS = 60 * 60 * 24


def _decode_token():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise PermissionError("Authentication token is missing")
    token = header.split(" ", 1)[1].strip()
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise PermissionError("Session expired, please log in again") from exc
    except jwt.InvalidTokenError as exc:
        raise PermissionError("Invalid authentication token") from exc


def token_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        try:
            request.user = _decode_token()
        except PermissionError as exc:
            return jsonify({"message": str(exc)}), 401
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @wraps(view)
    @token_required
    def wrapper(*args, **kwargs):
        if request.user.get("role") != "admin":
            return jsonify({"message": "Admin privileges required"}), 403
        return view(*args, **kwargs)

    return wrapper
