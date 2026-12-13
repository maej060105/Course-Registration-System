"""
auth_controller.py - Login / logout / current-user endpoints.

One login endpoint serves both end users (students) and admins; the
role stored server-side decides what each account may do. The tenant
(institution) is chosen at login and every later request is scoped to
it, which is what keeps the multi-tenant data isolated.
"""

from http import HTTPStatus

from database import query_one
from http_utils import (
    AppError,
    clear_session_cookie,
    require_fields,
    send_json,
    session_cookie,
    unauthorized,
)
from security import verify_password
from session_manager import COOKIE_NAME, create_session, destroy_session
from config import settings


def public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "role": user["role"],
        "full_name": user["full_name"],
        "email": user["email"],
        "institution_id": user["institution_id"],
        "institution_code": user["institution_code"],
        "institution_name": user["institution_name"],
        "department_id": user["department_id"],
        "department_name": user.get("department_name"),
    }


def login(ctx) -> None:
    require_fields(ctx.body, "institution_code", "email", "password")
    code = ctx.body["institution_code"].strip().upper()
    email = ctx.body["email"].strip().lower()
    password = str(ctx.body["password"])

    institution = query_one(
        "SELECT id, name FROM institutions WHERE UPPER(code) = %s", (code,)
    )
    if not institution:
        raise unauthorized("Unknown institution code")

    user = query_one(
        """SELECT u.*, i.name AS institution_name, i.code AS institution_code
           FROM users u JOIN institutions i ON i.id = u.institution_id
           WHERE u.institution_id = %s AND LOWER(u.email) = %s""",
        (institution["id"], email),
    )
    # Same generic message for unknown email / wrong password / disabled
    if not user or not user["is_active"] or not verify_password(
        password, user["password_hash"]
    ):
        raise unauthorized("Invalid credentials")

    token, expires_at = create_session(user["id"])
    payload = {
        "message": "Login successful",
        "user": public_user({**user, "department_name": None}),
    }
    send_json(
        ctx.handler,
        HTTPStatus.OK,
        payload,
        {
            "Set-Cookie": session_cookie(
                token, settings.session_ttl_hours * 3600
            )
        },
    )


def logout(ctx) -> None:
    destroy_session(ctx.token)
    send_json(
        ctx.handler,
        HTTPStatus.OK,
        {"message": "Logged out"},
        {"Set-Cookie": clear_session_cookie()},
    )


def me(ctx) -> None:
    send_json(ctx.handler, HTTPStatus.OK, {"user": public_user(ctx.user)})


def current_cookie_name() -> str:
    return COOKIE_NAME


# Re-exported so the router can catch login-form errors uniformly
AppError = AppError
