"""
http_utils.py - Small helpers shared by every controller:
JSON responses, request body parsing, cookies, and a typed AppError
that the router converts into a clean HTTP status + JSON message.
"""

import json
from http import HTTPStatus


class AppError(Exception):
    """Raise anywhere in a controller to return a clean JSON error."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def bad_request(message: str) -> AppError:
    return AppError(HTTPStatus.BAD_REQUEST, message)


def not_found(message: str = "Not found") -> AppError:
    return AppError(HTTPStatus.NOT_FOUND, message)


def forbidden(message: str = "Forbidden") -> AppError:
    return AppError(HTTPStatus.FORBIDDEN, message)


def unauthorized(message: str = "Authentication required") -> AppError:
    return AppError(HTTPStatus.UNAUTHORIZED, message)


def conflict(message: str) -> AppError:
    return AppError(HTTPStatus.CONFLICT, message)


def json_payload(handler) -> dict:
    """Parse the JSON request body (pre-drained by the dispatcher)."""
    raw = getattr(handler, "_request_body", None)
    if raw is None:
        length = int(handler.headers.get("Content-Length") or 0)
        raw = handler.rfile.read(length) if length > 0 else b""
    if not raw:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise bad_request("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise bad_request("Request body must be a JSON object")
    return data


def require_fields(data: dict, *fields: str) -> None:
    missing = [f for f in fields if not str(data.get(f) or "").strip()]
    if missing:
        raise bad_request(f"Missing required field(s): {', '.join(missing)}")


def send_json(handler, status: int, payload: dict, extra_headers: dict = None):
    body = json.dumps(payload, default=str).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    for name, value in (extra_headers or {}).items():
        handler.send_header(name, value)
    handler.end_headers()
    handler.wfile.write(body)


def read_cookies(handler) -> dict:
    cookies = {}
    raw = handler.headers.get("Cookie") or ""
    for part in raw.split(";"):
        name, _, value = part.strip().partition("=")
        if name:
            cookies[name] = value
    return cookies


def session_cookie(token: str, max_age_seconds: int) -> str:
    return (
        f"session_token={token}; Path=/; HttpOnly; SameSite=Lax; "
        f"Max-Age={max_age_seconds}"
    )


def clear_session_cookie() -> str:
    return "session_token=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
