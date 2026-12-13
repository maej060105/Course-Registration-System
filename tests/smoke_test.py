"""
smoke_test.py - End-to-end HTTP test of the full backend stack.

Runs the real server, router, session management, and every controller
with an in-memory database stand-in (tests/fake_database.py), because the
CI sandbox cannot run a MySQL server. On a machine with MySQL, follow
README.md instead for a live test.

    python tests/smoke_test.py
"""

import json
import os
import sys
import types
import urllib.error
import urllib.request
from http.cookiejar import CookieJar

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROLLER_DIR = os.path.join(BASE_DIR, "controller")
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CONTROLLER_DIR)
sys.path.insert(0, TESTS_DIR)

TEST_PORT = 8123
os.environ["APP_PORT"] = str(TEST_PORT)
os.environ["APP_HOST"] = "127.0.0.1"

import fake_database  # noqa: E402

# Install the in-memory database stub before the controllers import it
stub = types.ModuleType("database")
stub.query_all = fake_database.query_all
stub.query_one = fake_database.query_one
stub.execute = fake_database.execute
stub.get_connection = lambda: None
sys.modules["database"] = stub

from security import hash_password  # noqa: E402

fake_database.seed(hash_password("Admin@123"), hash_password("Student@123"))

import app as app_module  # noqa: E402

from http.server import ThreadingHTTPServer

server = ThreadingHTTPServer(("127.0.0.1", TEST_PORT), app_module.Handler)

BASE_URL = f"http://127.0.0.1:{TEST_PORT}"

PASS = 0
FAIL = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


class Client:
    """Tiny cookie-aware HTTP client for the test."""

    def __init__(self):
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))

    def request(self, method: str, path: str, body: dict = None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE_URL + path, data=data, method=method)
        if data:
            req.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(req, timeout=10) as response:
                raw = response.read()
                try:
                    return response.status, json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    return response.status, raw
        except urllib.error.HTTPError as err:
            raw = err.read()
            try:
                return err.code, json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                return err.code, {"error": raw.decode(errors="replace")}

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, body=None):
        return self.request("POST", path, body if body is not None else {})

    def put(self, path, body):
        return self.request("PUT", path, body)

    def delete(self, path):
        return self.request("DELETE", path)


def main() -> int:
    server_thread_ready = server
    import threading
    threading.Thread(target=server.serve_forever, daemon=True).start()

    student = Client()
    admin = Client()
    intruder = Client()

    print("== static frontend ==")
    status, _ = student.get("/")
    check("GET / serves login page", status == 200)
    status, body = student.get("/student.html")
    check("GET /student.html served", status == 200 and
          (isinstance(body, bytes) and b"tab-courses" in body))
    status, _ = student.get("/css/style.css")
    check("GET /css/style.css served", status == 200)
    status, _ = student.get("/components/auth/auth-guard.js")
    check("GET /components/auth/auth-guard.js served", status == 200)
    status, _ = student.get("/../.env.example")
    check("path traversal blocked", status in (403, 404))

    print("== public api ==")
    status, body = student.get("/api/health")
    check("GET /api/health", status == 200 and body["status"] == "ok")
    status, body = student.get("/api/institutions")
    check("GET /api/institutions", status == 200 and
          {i["code"] for i in body["institutions"]} == {"FAST", "NUCES"})
    status, body = student.get("/api/courses")
    check("courses without login -> 401", status == 401)

    print("== login (both roles) ==")
    status, body = student.post("/api/auth/login", {
        "institution_code": "fast", "email": "ali@fast.edu",
        "password": "Student@123"})
    check("student login (lowercase code ok)", status == 200 and
          body["user"]["role"] == "student")
    status, body = admin.post("/api/auth/login", {
        "institution_code": "FAST", "email": "admin@fast.edu",
        "password": "Admin@123"})
    check("admin login", status == 200 and body["user"]["role"] == "admin")
    status, body = intruder.post("/api/auth/login", {
        "institution_code": "FAST", "email": "ali@fast.edu",
        "password": "wrong"})
    check("wrong password -> 401", status == 401)
    status, body = intruder.post("/api/auth/login", {
        "institution_code": "NUCES", "email": "ali@fast.edu",
        "password": "Student@123"})
    check("cross-tenant email rejected -> 401", status == 401)
    status, body = student.get("/api/auth/me")
    check("GET /api/auth/me", status == 200 and
          body["user"]["email"] == "ali@fast.edu")

    print("== course catalog & tenant isolation ==")
    status, body = student.get("/api/courses")
    fast_codes = {c["code"] for c in body["courses"]}
    check("student sees only FAST courses", status == 200 and
          fast_codes == {"CS101", "CS201", "CS301", "EE101"})
    status, body = admin.get("/api/admin/courses")
    check("admin course list works", status == 200 and
          all(c["department_code"] for c in body["courses"]))

    print("== registration rules ==")
    status, body = student.post("/api/registrations/2")   # CS201
    check("register CS201 -> 201", status == 201)
    status, body = student.post("/api/registrations/2")
    check("duplicate registration -> 409", status == 409)
    status, body = student.get("/api/registrations")
    check("my registrations lists CS201, 4 credits",
          status == 200 and body["total_credits"] == 4 and
          len(body["registrations"]) == 1)
    status, body = student.post("/api/registrations/999")
    check("unknown course -> 404", status == 404)
    status, body = student.post("/api/registrations/5")   # NUCES CS101
    check("cross-tenant course -> 404", status == 404)

    status, body = student.post("/api/registrations/1")   # FAST CS101
    check("register CS101 -> 201", status == 201)

    # timetable clash: CS150 overlaps CS101 (Mon/Wed 10:00-11:00 vs 09:00-10:30)
    status, body = admin.post("/api/admin/courses", {
        "code": "CS150", "title": "Discrete Math", "department_id": 1,
        "credit_hours": 3, "capacity": 25, "instructor": "Dr. Dani",
        "meeting_days": "Mon,Wed", "start_time": "10:00", "end_time": "11:00"})
    check("admin creates overlapping course CS150", status == 201)
    status, body = student.get("/api/courses")
    cs150 = next(c for c in body["courses"] if c["code"] == "CS150")
    status, body = student.post(f"/api/registrations/{cs150['id']}")
    check("timetable clash -> 409", status == 409 and "clash" in body["error"])

    # credit limit: drop CS201 (3 credits left), then stack 6-credit courses:
    # 3 + 6 + 6 + 6 = 21 is allowed, one more 6-credit course -> 409
    status, body = student.delete("/api/registrations/2")
    check("drop CS201", status == 200)
    heavy_slots = [("Fri", "08:00", "09:00"), ("Sat", "08:00", "09:00"),
                   ("Sun", "08:00", "09:00"), ("Sat", "10:00", "11:00")]
    for i, (day, start, end) in enumerate(heavy_slots):
        admin.post("/api/admin/courses", {
            "code": f"HEAVY{i}", "title": f"Heavy {i}", "department_id": 1,
            "credit_hours": 6, "capacity": 10, "meeting_days": day,
            "start_time": start, "end_time": end})
    status, body = student.get("/api/courses")
    heavy = [c["id"] for c in body["courses"] if c["code"].startswith("HEAVY")]
    status, _ = student.post(f"/api/registrations/{heavy[0]}")
    check("6-credit course ok (9 credits)", status == 201)
    status, _ = student.post(f"/api/registrations/{heavy[1]}")
    check("6-credit course ok (15 credits)", status == 201)
    status, _ = student.post(f"/api/registrations/{heavy[2]}")
    check("6-credit course ok (21 credits, at limit)", status == 201)
    status, body = student.post(f"/api/registrations/{heavy[3]}")
    check("credit limit exceeded -> 409 (21+6=27 > 21)",
          status == 409 and "Credit limit" in body["error"])

    # capacity: free 6 credits, fill a capacity-1 course, then a second
    # student tries the now-full course
    status, _ = student.delete(f"/api/registrations/{heavy[1]}")
    check("drop HEAVY1", status == 200)
    status, body = admin.post("/api/admin/courses", {
        "code": "TINY1", "title": "Tiny", "department_id": 2,
        "credit_hours": 1, "capacity": 1, "meeting_days": "Fri",
        "start_time": "14:00", "end_time": "15:00"})
    status, body = student.get("/api/courses")
    tiny = next(c for c in body["courses"] if c["code"] == "TINY1")
    status, _ = student.post(f"/api/registrations/{tiny['id']}")
    check("register capacity-1 course -> 201", status == 201)
    admin.post("/api/admin/students", {
        "full_name": "Cap Tester", "email": "cap@fast.edu",
        "password": "CapPass@123", "department_id": 2})
    capper = Client()
    capper.post("/api/auth/login", {"institution_code": "FAST",
                                    "email": "cap@fast.edu",
                                    "password": "CapPass@123"})
    status, body = capper.post(f"/api/registrations/{tiny['id']}")
    check("full course -> 409", status == 409 and "full" in body["error"])

    status, body = student.delete("/api/registrations/1")
    check("drop CS101", status == 200)
    status, body = student.delete("/api/registrations/1")
    check("drop again -> 404", status == 404)

    print("== role enforcement ==")
    status, body = student.get("/api/admin/stats")
    check("student calling admin API -> 403", status == 403)
    status, body = admin.get("/api/registrations")
    check("admin calling student API -> 403", status == 403)

    print("== admin management ==")
    status, body = admin.get("/api/admin/stats")
    check("stats", status == 200 and body["courses"] >= 7 and
          body["registrations"] >= 2)
    status, body = admin.post("/api/admin/departments",
                              {"code": "MTH", "name": "Mathematics"})
    check("create department", status == 201)
    status, body = admin.post("/api/admin/departments",
                              {"code": "MTH", "name": "Mathematics"})
    check("duplicate department -> 409", status == 409)
    status, body = admin.get("/api/admin/departments")
    mth = next(d for d in body["departments"] if d["code"] == "MTH")
    status, body = admin.delete(f"/api/admin/departments/{mth['id']}")
    check("delete empty department", status == 200)

    status, body = admin.post("/api/admin/students", {
        "full_name": "New Student", "email": "new@fast.edu",
        "password": "NewPass@123", "department_id": 1})
    check("admin creates student", status == 201)
    newcomer = Client()
    status, body = newcomer.post("/api/auth/login", {
        "institution_code": "FAST", "email": "new@fast.edu",
        "password": "NewPass@123"})
    check("new student can login with temp password", status == 200)

    status, body = admin.get("/api/admin/students")
    new_id = next(s["id"] for s in body["students"] if s["email"] == "new@fast.edu")
    status, body = admin.delete(f"/api/admin/students/{new_id}")
    check("delete student", status == 200)
    status, body = newcomer.get("/api/auth/me")
    check("deleted student session revoked -> 401", status == 401)

    status, body = admin.get("/api/admin/registrations")
    check("registrations report (own tenant only)", status == 200 and
          all(r["department_code"] for r in body["registrations"]))
    status, body = admin.put(f"/api/admin/courses/{cs150['id']}", {
        "code": "CS150", "title": "Discrete Mathematics",
        "department_id": 1, "credit_hours": 3, "capacity": 40,
        "instructor": "Dr. Dani", "meeting_days": "Tue,Thu",
        "start_time": "10:00", "end_time": "11:00"})
    check("admin edits course", status == 200)
    status, body = admin.delete(f"/api/admin/courses/{cs150['id']}")
    check("admin deletes course", status == 200)

    print("== cross-tenant isolation (NUCES) ==")
    nuces = Client()
    nuces.post("/api/auth/login", {"institution_code": "NUCES",
                                   "email": "sara@nuces.edu",
                                   "password": "Student@123"})
    status, body = nuces.get("/api/courses")
    codes = {c["code"] for c in body["courses"]}
    check("NUCES student sees only NUCES courses",
          status == 200 and codes == {"CS101", "CS210", "BBA101"})
    status, body = nuces.post("/api/registrations/1")  # FAST course id
    check("NUCES student cannot register FAST course -> 404", status == 404)

    print("== logout ==")
    status, body = student.post("/api/auth/logout")
    check("logout", status == 200)
    status, body = student.get("/api/auth/me")
    check("session gone after logout -> 401", status == 401)

    server.shutdown()
    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
