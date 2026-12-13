"""
PythonAnywhere WSGI adapter.
Same route table + controllers as app.py, packaged as a WSGI app
(PythonAnywhere free tier does not allow listening on custom ports).
Run locally with python app.py; on PythonAnywhere point the web app's
WSGI file at this module's `application`.
"""
import sys, os, json, mimetypes
from urllib.parse import urlparse, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import ROUTES, match_route, FRONTEND_DIR, dispatch


def _json(start_response, payload, status=200):
    body = json.dumps(payload, default=str).encode()
    start_response(f"{status} {'OK' if status < 400 else 'Error'}", [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Access-Control-Allow-Origin", "*"),
        ("Access-Control-Allow-Headers", "Content-Type, Authorization"),
        ("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS"),
    ])
    return [body]


def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    if method == "OPTIONS":
        return _json(start_response, {}, 204)

    path = unquote(urlparse(environ["PATH_INFO"]).path)

    # ---- API ----
    if path.startswith("/api"):
        body = {}
        if method == "POST":
            try:
                raw = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0) or 0))
                body = json.loads(raw.decode()) if raw else {}
            except Exception:
                return _json(start_response, {"error": "Invalid JSON body"}, 400)
        data, status = dispatch(method, path, environ.get("HTTP_AUTHORIZATION"), body)
        return _json(start_response, data, status)

    # ---- Static frontend ----
    file_path = os.path.normpath(os.path.join(FRONTEND_DIR, path.lstrip("/") or "index.html"))
    if not file_path.startswith(FRONTEND_DIR) or not os.path.isfile(file_path):
        file_path = os.path.join(FRONTEND_DIR, "index.html")
    with open(file_path, "rb") as f:
        content = f.read()
    mime = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    start_response("200 OK", [("Content-Type", mime), ("Content-Length", str(len(content)))])
    return [content]
