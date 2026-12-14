"""
App entry point - PURE PYTHON backend (no Flask/framework), stdlib http.server only.
Frontend -> Backend -> Database (frontend never touches DB).
"""
import sys, os, json, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.env import PORT
from controllers import auth_controller, room_controller, reservation_controller, admin_controller
from middleware.auth_middleware import authorize

# ---------------- Route table ----------------
# (method, path, handler, roles)  - roles=None means public
ROUTES = [
    ("GET",  "/api/auth/tenants",                  auth_controller.list_tenants,      None),
    ("POST", "/api/auth/register",                 auth_controller.register,          None),
    ("POST", "/api/auth/login",                    auth_controller.login,             None),
    ("GET",  "/api/rooms",                         room_controller.list_rooms,        []),
    ("GET",  "/api/reservations",                  reservation_controller.my_reservations, ["guest"]),
    ("POST", "/api/reservations",                  reservation_controller.book_room,       ["guest"]),
    ("DELETE", "/api/reservations/<res_id>",       reservation_controller.cancel_reservation, ["guest"]),
    ("GET",  "/api/admin/guests",                  admin_controller.list_guests,      ["admin"]),
    ("GET",  "/api/admin/reservations",            admin_controller.all_reservations, ["admin"]),
    ("POST", "/api/admin/rooms",                   admin_controller.create_room,      ["admin"]),
    ("DELETE", "/api/admin/rooms/<room_id>",       admin_controller.delete_room,      ["admin"]),
]

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")


def match_route(method, path):
    """Returns (handler, roles, params) or (None, None, None)."""
    parts = [p for p in path.split("/") if p]
    for r_method, r_path, handler, roles in ROUTES:
        if r_method != method:
            continue
        r_parts = [p for p in r_path.split("/") if p]
        if len(r_parts) != len(parts):
            continue
        params, ok = {}, True
        for rp, pp in zip(r_parts, parts):
            if rp.startswith("<"):
                key = rp[1:-1]
                if not pp.isdigit():
                    ok = False
                    break
                params[key] = int(pp)
            elif rp != pp:
                ok = False
                break
        if ok:
            return handler, roles, params
    return None, None, None


def dispatch(method, path, auth_header, body):
    """Shared API dispatcher (used by app.py and wsgi.py).
    Returns (payload_dict, http_status)."""
    handler, roles, params = match_route(method, path)
    if handler is None:
        return {"error": "Not found"}, 404
    user, error = authorize(auth_header, roles)
    if error:
        return {"error": error}, 401 if "login" in error else 403
    return handler(user, body, params)


class Handler(BaseHTTPRequestHandler):
    def _json(self, payload, status=200):
        body = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._json({}, 204)

    # ---------------- API ----------------
    def _handle_api(self, method):
        path = urlparse(self.path).path
        body = {}
        if method == "POST":
            length = int(self.headers.get("Content-Length", 0) or 0)
            if length:
                try:
                    body = json.loads(self.rfile.read(length).decode())
                except Exception:
                    return self._json({"error": "Invalid JSON body"}, 400)
        data, status = dispatch(method, path, self.headers.get("Authorization"), body)
        self._json(data, status)

    def do_GET(self):
        if urlparse(self.path).path.startswith("/api"):
            return self._handle_api("GET")
        self._serve_static()

    def do_POST(self):
        self._handle_api("POST")

    def do_DELETE(self):
        self._handle_api("DELETE")

    # ---------------- Static frontend ----------------
    def _serve_static(self):
        path = unquote(urlparse(self.path).path).lstrip("/") or "index.html"
        file_path = os.path.normpath(os.path.join(FRONTEND_DIR, path))
        if not file_path.startswith(FRONTEND_DIR) or not os.path.isfile(file_path):
            file_path = os.path.join(FRONTEND_DIR, "index.html")  # SPA fallback
        mime = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        with open(file_path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("[http]", fmt % args)


if __name__ == "__main__":
    print(f"Hotel Reservation backend running at http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
