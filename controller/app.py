"""
app.py - HTTP server, API router, and static file server.

Architecture enforced by the project guidelines:

    Browser (frontend/, vanilla JS, never touches MySQL directly)
        ->  HTTP /api/... JSON
            ->  controller/ (this Python backend)
                ->  MySQL (credentials only from .env)

Run from the project root:

    python run.py            (or:  python controller/app.py)
"""

import mimetypes
import os
import re
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from admin_controller import (
    create_course,
    create_department,
    create_student,
    delete_course,
    delete_department,
    delete_student,
    list_courses as admin_list_courses,
    list_departments,
    list_registrations as admin_list_registrations,
    list_students,
    stats,
    update_course,
)
from auth_controller import login, logout, me
from config import settings
from course_controller import list_courses
from database import query_all
from http_utils import (
    AppError,
    json_payload,
    read_cookies,
    send_json,
    unauthorized,
)
from registration_controller import drop, list_registrations, register
from session_manager import COOKIE_NAME, user_for_token


class RequestContext:
    """Everything a controller handler may need for one request."""

    def __init__(self, handler, user=None, token=None, body=None, query=None):
        self.handler = handler
        self.user = user
        self.token = token
        self.body = body if body is not None else {}
        self.query = query if query is not None else {}


class Route:
    def __init__(self, method, pattern, func, roles=None, body=False):
        self.method = method
        self.pattern = re.compile(pattern)
        self.func = func
        self.roles = roles      # None = public, else set of allowed roles
        self.body = body        # parse JSON body before calling


ROUTES = [
    # ---- public ----
    Route("GET",  r"^/api/health$", lambda ctx: send_json(
        ctx.handler, HTTPStatus.OK, {"status": "ok"})),
    Route("GET",  r"^/api/institutions$", lambda ctx: send_json(
        ctx.handler, HTTPStatus.OK,
        {"institutions": query_all(
            "SELECT code, name FROM institutions ORDER BY name")})),
    Route("POST", r"^/api/auth/login$", login, body=True),
    # ---- any authenticated user ----
    Route("POST", r"^/api/auth/logout$", logout),
    Route("GET",  r"^/api/auth/me$", me, roles={"student", "admin"}),
    Route("GET",  r"^/api/courses$", list_courses,
          roles={"student", "admin"}),
    # ---- student ----
    Route("GET",    r"^/api/registrations$", list_registrations,
          roles={"student"}),
    Route("POST",   r"^/api/registrations/(\d+)$", register,
          roles={"student"}),
    Route("DELETE", r"^/api/registrations/(\d+)$", drop, roles={"student"}),
    # ---- admin ----
    Route("GET",    r"^/api/admin/stats$", stats, roles={"admin"}),
    Route("GET",    r"^/api/admin/departments$", list_departments,
          roles={"admin"}),
    Route("POST",   r"^/api/admin/departments$", create_department,
          roles={"admin"}, body=True),
    Route("DELETE", r"^/api/admin/departments/(\d+)$", delete_department,
          roles={"admin"}),
    Route("GET",    r"^/api/admin/courses$", admin_list_courses,
          roles={"admin"}),
    Route("POST",   r"^/api/admin/courses$", create_course,
          roles={"admin"}, body=True),
    Route("PUT",    r"^/api/admin/courses/(\d+)$", update_course,
          roles={"admin"}, body=True),
    Route("DELETE", r"^/api/admin/courses/(\d+)$", delete_course,
          roles={"admin"}),
    Route("GET",    r"^/api/admin/students$", list_students, roles={"admin"}),
    Route("POST",   r"^/api/admin/students$", create_student,
          roles={"admin"}, body=True),
    Route("DELETE", r"^/api/admin/students/(\d+)$", delete_student,
          roles={"admin"}),
    Route("GET",    r"^/api/admin/registrations$", admin_list_registrations,
          roles={"admin"}),
]


class Handler(BaseHTTPRequestHandler):
    server_version = "CourseReg/1.0"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ logging
    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} "
              f"{fmt % args}")

    # ------------------------------------------------------------- static
    def _serve_static(self, path: str) -> None:
        relative = path.lstrip("/") or "index.html"
        full = os.path.normpath(os.path.join(settings.frontend_dir, relative))
        if not full.startswith(os.path.abspath(settings.frontend_dir)):
            self._send_error_json(HTTPStatus.FORBIDDEN, "Forbidden")
            return
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Not found")
            return
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as fh:
            content = fh.read()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_error_json(self, status: int, message: str) -> None:
        try:
            send_json(self, status, {"error": message})
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ------------------------------------------------------------ routing
    def _dispatch(self, method: str) -> None:
        # Always drain the request body up front: with HTTP/1.1
        # keep-alive, an unread body would leak into the next request
        # on the same connection and corrupt its request line
        # (e.g. a logout POST followed by "{}GET /index.html").
        self._request_body = b""
        length = int(self.headers.get("Content-Length") or 0)
        if length > 0:
            self._request_body = self.rfile.read(length)

        parsed = urlparse(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        if not path.startswith("/api/"):
            if method == "GET":
                self._serve_static(path)
            else:
                self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED,
                                      "Method not allowed")
            return

        for route in ROUTES:
            if route.method != method:
                continue
            match = route.pattern.match(path)
            if not match:
                continue
            try:
                self._run_route(route, match, query)
            except AppError as err:
                self._send_error_json(err.status, err.message)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception:
                traceback.print_exc()
                self._send_error_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    "Internal server error",
                )
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found")

    def _run_route(self, route: Route, match, query: dict) -> None:
        token = read_cookies(self).get(COOKIE_NAME)
        user = user_for_token(token)

        if route.roles is not None:
            if not user:
                raise unauthorized()
            if user["role"] not in route.roles:
                raise AppError(HTTPStatus.FORBIDDEN,
                               "Your role cannot access this endpoint")

        body = json_payload(self) if route.body else {}

        ctx = RequestContext(self, user=user, token=token, body=body,
                             query=query)
        args = [int(g) for g in match.groups()]
        route.func(ctx, *args)

    # ----------------------------------------------------------- verbs
    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")


def main() -> None:
    server = ThreadingHTTPServer((settings.app_host, settings.app_port),
                                 Handler)
    print("=" * 62)
    print(" Course Registration System")
    print(f"   Serving frontend : http://{settings.app_host}:{settings.app_port}/")
    print(f"   API base         : http://{settings.app_host}:{settings.app_port}/api")
    print(f"   MySQL            : {settings.db_user}@{settings.db_host}:"
          f"{settings.db_port}/{settings.db_name}")
    if os.path.isfile(settings.env_file_path):
        print(f"   Config file      : {settings.env_file_path}")
    else:
        print("   Config file      : MISSING! Copy .env.example to .env and"
              " fill in DB_PASSWORD, or DB login will fail.")
    print("=" * 62)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()


if __name__ == "__main__":
    main()
