"""
session_manager.py - Server-side login sessions stored in MySQL.

The browser only ever holds an opaque random token in an HttpOnly
cookie; everything meaningful (who, which tenant, which role, expiry)
lives server-side.
"""

from datetime import datetime, timedelta

from config import settings
from database import execute, query_one
from http_utils import unauthorized
from security import new_session_token

COOKIE_NAME = "session_token"

_USER_SELECT = """
SELECT u.id, u.institution_id, u.department_id, u.role, u.full_name,
       u.email, i.name AS institution_name, i.code AS institution_code,
       d.name AS department_name
FROM users u
JOIN institutions i ON i.id = u.institution_id
LEFT JOIN departments d ON d.id = u.department_id
WHERE u.id = %s AND u.is_active = 1
"""


def create_session(user_id: int) -> tuple:
    token = new_session_token()
    expires_at = datetime.utcnow() + timedelta(hours=settings.session_ttl_hours)
    execute(
        "INSERT INTO sessions (token, user_id, expires_at) VALUES (%s, %s, %s)",
        (token, user_id, expires_at),
    )
    return token, expires_at


def user_for_token(token: str):
    """Return the full user record for a valid, unexpired token, else None."""
    if not token:
        return None
    session = query_one(
        "SELECT user_id, expires_at FROM sessions WHERE token = %s",
        (token,),
    )
    if not session:
        return None
    if session["expires_at"] and session["expires_at"] < datetime.utcnow():
        destroy_session(token)
        return None
    return query_one(_USER_SELECT, (session["user_id"],))


def require_user(token: str) -> dict:
    user = user_for_token(token)
    if not user:
        raise unauthorized()
    return user


def destroy_session(token: str) -> None:
    if token:
        execute("DELETE FROM sessions WHERE token = %s", (token,))


def destroy_user_sessions(user_id: int) -> None:
    execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))
