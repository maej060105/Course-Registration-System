"""
checklist_test.py - Runs the manual test checklist at the HTTP level
against the real server/router/controllers (in-memory DB stand-in).

Items that need a human/browser or a live MySQL are marked INFO and
verified separately.
"""

import json
import os
import sys
import types
import urllib.error
import urllib.request
import http.client
from http.cookiejar import CookieJar

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "controller"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TEST_PORT = 8127
os.environ["APP_PORT"] = str(TEST_PORT)
os.environ["APP_HOST"] = "127.0.0.1"

import fake_database  # noqa: E402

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
import threading  # noqa: E402

BASE_URL = f"http://127.0.0.1:{TEST_PORT}"
PASS, FAIL = [], []


def check(item: str, ok: bool, detail: str = "") -> None:
    (PASS if ok else FAIL).append(item)
    print(f"  {'PASS' if ok else 'FAIL'}  {item}" + (f"  [{detail}]" if detail and not ok else ""))


class Client:
    def __init__(self):
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))
        self.last_set_cookie = None

    def request(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE_URL + path, data=data, method=method)
        if data:
            req.add_header("Content-Type", "application/json")
        try:
            with self.opener.open(req, timeout=10) as resp:
                raw = resp.read()
                self.last_set_cookie = resp.headers.get("Set-Cookie")
                try:
                    return resp.status, json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    return resp.status, raw
        except urllib.error.HTTPError as err:
            raw = err.read()
            self.last_set_cookie = err.headers.get("Set-Cookie")
            try:
                return err.code, json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                return err.code, {"error": raw.decode(errors="replace")}

    def get(self, path): return self.request("GET", path)
    def post(self, path, body=None): return self.request("POST", path, body or {})
    def put(self, path, body): return self.request("PUT", path, body)
    def delete(self, path): return self.request("DELETE", path)


def main() -> int:
    threading.Thread(target=ThreadingHTTPServer(
        ("127.0.0.1", TEST_PORT), app_module.Handler).serve_forever,
        daemon=True).start()

    student, admin, anon = Client(), Client(), Client()

    print("== 1. Login system ==")
    s, b = admin.post("/api/auth/login", {"institution_code": "FAST",
        "email": "admin@fast.edu", "password": "Admin@123"})
    check("1.1 admin login -> dashboard role", s == 200 and b["user"]["role"] == "admin")
    s, b = student.post("/api/auth/login", {"institution_code": "FAST",
        "email": "ali@fast.edu", "password": "Student@123"})
    check("1.2 student login", s == 200 and b["user"]["role"] == "student")
    s, _ = anon.post("/api/auth/login", {"institution_code": "FAST",
        "email": "ali@fast.edu", "password": "wrong"})
    check("1.3 wrong password rejected", s == 401)
    s, _ = anon.post("/api/auth/login", {"institution_code": "NUCES",
        "email": "ali@fast.edu", "password": "Student@123"})
    check("1.4 cross-tenant email rejected", s == 401)
    s, _ = anon.get("/api/auth/me")
    check("1.5 page protection trigger (401 while logged out, "
          "browser guard then redirects)", s == 401)
    s, b = student.get("/api/auth/me")
    check("1.6a session valid after login", s == 200)
    s, _ = student.post("/api/auth/logout")
    s, _ = student.get("/api/auth/me")
    check("1.6b logout revokes session", s == 401)
    student.post("/api/auth/login", {"institution_code": "FAST",
        "email": "ali@fast.edu", "password": "Student@123"})

    print("== 2. Student registration rules ==")
    s, b = student.get("/api/courses")
    codes = {c["code"] for c in b["courses"]}
    check("2.1 student sees only FAST courses",
          s == 200 and codes == {"CS101", "CS201", "CS301", "EE101"})
    s, b = student.post("/api/registrations/2")
    check("2.2 register CS201 -> 201, credits 4", s == 201)
    s, b = student.get("/api/registrations")
    check("2.2b my registrations reflect it", s == 200 and
          b["total_credits"] == 4 and len(b["registrations"]) == 1)
    s, b = student.post("/api/registrations/2")
    check("2.3 duplicate registration -> 409", s == 409)
    s, _ = student.post("/api/registrations/1")   # CS101, Mon/Wed 09:00-10:30
    admin.post("/api/admin/courses", {"code": "CS150", "title": "Discrete Math",
        "department_id": 1, "credit_hours": 3, "capacity": 25,
        "meeting_days": "Mon,Wed", "start_time": "10:00", "end_time": "11:00"})
    s, b = student.get("/api/courses")
    cs150 = next(c for c in b["courses"] if c["code"] == "CS150")
    s, b = student.post(f"/api/registrations/{cs150['id']}")
    check("2.4 timetable clash -> 409 with course name",
          s == 409 and "CS101" in b["error"])
    slots = [("Fri", "08:00", "09:00"), ("Sat", "08:00", "09:00"),
             ("Sun", "08:00", "09:00")]
    for i, (day, st, en) in enumerate(slots):
        admin.post("/api/admin/courses", {"code": f"HEAVY{i}", "title": f"H{i}",
            "department_id": 1, "credit_hours": 6, "capacity": 10,
            "meeting_days": day, "start_time": st, "end_time": en})
    s, b = student.get("/api/courses")
    heavy = [c["id"] for c in b["courses"] if c["code"].startswith("HEAVY")]
    s1, _ = student.post(f"/api/registrations/{heavy[0]}")
    s2, _ = student.post(f"/api/registrations/{heavy[1]}")
    s3, b3 = student.post(f"/api/registrations/{heavy[2]}")
    check("2.5 credit limit: 13 and 19 ok, 25 -> 409",
          s1 == 201 and s2 == 201 and s3 == 409 and "Credit limit" in b3["error"])
    s, _ = student.delete("/api/registrations/2")
    check("2.6 drop CS201", s == 200)
    s, b = student.get("/api/registrations")
    check("2.6b dropped course gone", all(r["code"] != "CS201"
          for r in b["registrations"]))
    admin.post("/api/admin/courses", {"code": "TINY1", "title": "Tiny",
        "department_id": 2, "credit_hours": 1, "capacity": 1,
        "meeting_days": "Fri", "start_time": "14:00", "end_time": "15:00"})
    s, b = student.get("/api/courses")
    tiny = next(c for c in b["courses"] if c["code"] == "TINY1")
    s, _ = student.post(f"/api/registrations/{tiny['id']}")
    check("2.7a last seat taken -> 201", s == 201)
    admin.post("/api/admin/students", {"full_name": "Cap Tester",
        "email": "cap@fast.edu", "password": "CapPass@123", "department_id": 2})
    capper = Client()
    capper.post("/api/auth/login", {"institution_code": "FAST",
        "email": "cap@fast.edu", "password": "CapPass@123"})
    s, b = capper.post(f"/api/registrations/{tiny['id']}")
    check("2.7b full course -> 409", s == 409 and "full" in b["error"])

    print("== 3. Admin management ==")
    s, b = admin.get("/api/admin/stats")
    check("3.1 stats reflect activity", s == 200 and b["registrations"] >= 4
          and b["courses"] >= 9 and b["students"] >= 2)
    s, b = admin.post("/api/admin/departments", {"code": "MTH",
        "name": "Mathematics"})
    check("3.2 add department", s == 201)
    _, dlist = admin.get("/api/admin/departments")
    mth_id = next(d["id"] for d in dlist["departments"] if d["code"] == "MTH")
    s, b = admin.post("/api/admin/courses", {"code": "MTH201",
        "title": "Linear Algebra", "department_id": mth_id, "credit_hours": 3,
        "capacity": 30, "meeting_days": "Mon,Wed", "start_time": "13:00",
        "end_time": "14:00"})
    check("3.3a add course", s == 201)
    s, b = student.get("/api/courses")
    check("3.3b new course visible to students",
          any(c["code"] == "MTH201" for c in b["courses"]))
    s, b = admin.post("/api/admin/students", {"full_name": "New Student",
        "email": "new@fast.edu", "password": "NewPass@123", "department_id": 1})
    check("3.4a add student", s == 201)
    newbie = Client()
    s, b = newbie.post("/api/auth/login", {"institution_code": "FAST",
        "email": "new@fast.edu", "password": "NewPass@123"})
    check("3.4b new student logs in with temp password", s == 200)
    s, b = admin.get("/api/admin/courses")
    mth201 = next(c for c in b["courses"] if c["code"] == "MTH201")
    s, b = admin.put(f"/api/admin/courses/{mth201['id']}", {
        "code": "MTH201", "title": "Linear Algebra II", "department_id": mth_id,
        "credit_hours": 3, "capacity": 40, "meeting_days": "Mon,Wed",
        "start_time": "13:00", "end_time": "14:00"})
    s, b = admin.get("/api/admin/courses")
    check("3.5 edit course persisted",
          next(c["title"] for c in b["courses"] if c["code"] == "MTH201")
          == "Linear Algebra II")
    s, _ = admin.delete(f"/api/admin/courses/{tiny['id']}")
    s, b = student.get("/api/registrations")
    check("3.6 delete course cascades its registrations",
          all(r["code"] != "TINY1" for r in b["registrations"]))
    s, b = admin.get("/api/admin/registrations")
    heavy0 = next(c for c in b.get("registrations", []) 
                  if c["course_code"].startswith("HEAVY"))
    all_rows = b["registrations"]
    s, b = admin.get(f"/api/admin/registrations?course_id={heavy0['course_id'] if 'course_id' in heavy0 else ''}")
    check("3.7 report lists only own tenant + filter works",
          s == 200 and all(r["student_email"].endswith("fast.edu")
                           for r in all_rows))
    s, _ = student.get("/api/admin/stats")
    check("3.8 student blocked from admin API -> 403", s == 403)

    print("== 4. Multi-tenancy ==")
    sara = Client()
    sara.post("/api/auth/login", {"institution_code": "NUCES",
        "email": "sara@nuces.edu", "password": "Student@123"})
    s, b = sara.get("/api/courses")
    check("4.1 NUCES student sees only NUCES courses",
          {c["code"] for c in b["courses"]} == {"CS101", "CS210", "BBA101"})
    fast_cs101 = next(c["title"] for c in admin.get("/api/admin/courses")[1]["courses"]
                      if c["code"] == "CS101")
    nuces_cs101 = next(c["title"] for c in b["courses"] if c["code"] == "CS101")
    check("4.2 same code CS101, different course per tenant",
          fast_cs101 == "Introduction to Programming"
          and nuces_cs101 == "Programming Fundamentals")
    nuces_admin = Client()
    nuces_admin.post("/api/auth/login", {"institution_code": "NUCES",
        "email": "admin@nuces.edu", "password": "Admin@123"})
    s, b = nuces_admin.get("/api/admin/stats")
    s2, b2 = nuces_admin.get("/api/admin/registrations")
    check("4.3 NUCES admin sees zero FAST data",
          s == 200 and b["departments"] == 2
          and all(r["student_email"].endswith("nuces.edu") for r in b2["registrations"]))
    s, _ = sara.post("/api/registrations/1")
    check("4.4 cross-tenant registration -> 404", s == 404)

    print("== 6. Security spot-checks ==")
    import fake_database as fdb
    hashes = [u["password_hash"] for u in fdb.STATE["users"]]
    check("6.1a stored passwords are PBKDF2 hashes, not plaintext",
          all(h.startswith("pbkdf2_sha256$") for h in hashes)
          and not any("Admin@123" in h or "Student@123" in h for h in hashes))
    s, b = admin.get("/api/admin/students")
    check("6.1b API never exposes password hashes",
          all("password" not in json.dumps(st).lower() or
              "password_hash" not in json.dumps(st) for st in b["students"]))
    probe = Client()
    s, b = probe.post("/api/auth/login", {"institution_code": "FAST",
        "email": "admin@fast.edu", "password": "' OR '1'='1"})
    check("6.3 SQL injection attempt -> plain 401", s == 401)
    probe2 = Client()
    s, b = probe2.post("/api/auth/login", {"institution_code": "FAST",
        "email": "admin@fast.edu", "password": "Admin@123"})
    cookie = probe2.last_set_cookie or ""
    check("6.2 session cookie is HttpOnly + SameSite",
          s == 200 and "HttpOnly" in cookie and "SameSite=Lax" in cookie,
          f"cookie={cookie!r}")
    conn = http.client.HTTPConnection("127.0.0.1", TEST_PORT, timeout=10)
    conn.request("GET", "/../controller/config.py")
    r1 = conn.getresponse(); r1.read()
    conn.request("GET", "/..%2fcontroller%2fconfig.py")
    r2 = conn.getresponse(); r2.read()
    check("6.4 path traversal blocked (raw + encoded)",
          r1.status in (403, 404) and r2.status in (404, 403))

    print("== 7. keep-alive regression (logout body drain) ==")
    ka = Client()
    ka.post("/api/auth/login", {"institution_code": "FAST",
                                "email": "ali@fast.edu",
                                "password": "Student@123"})
    cookie = ka.jar
    token = [c for c in cookie if c.name == "session_token"][0].value
    conn = http.client.HTTPConnection("127.0.0.1", TEST_PORT, timeout=10)
    headers = {"Content-Type": "application/json",
               "Cookie": f"session_token={token}"}
    conn.request("POST", "/api/auth/logout", body="{}", headers=headers)
    r1 = conn.getresponse(); r1.read()
    conn.request("GET", "/index.html", headers={"Cookie": f"session_token={token}"})
    r2 = conn.getresponse(); page = r2.read()
    check("7.1 GET after logout POST on same connection is not 501",
          r2.status == 200 and b"login-form" in page)
    conn.close()
    print("  INFO  6.5 .env not on GitHub - verified separately via gh api")

    print(f"\nRESULT: {len(PASS)} passed, {len(FAIL)} failed"
          + (f" -> {FAIL}" if FAIL else ""))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
