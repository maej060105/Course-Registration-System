"""
fake_database.py - In-memory stand-in for controller/database.py used ONLY
by tests/smoke_test.py, so the full HTTP stack (router, sessions, auth,
business rules) can be exercised without a MySQL server.

It implements the exact query shapes the controllers use. It is NOT part
of the application.
"""

from datetime import datetime, timedelta

STATE = {
    "institutions": [
        {"id": 1, "code": "FAST", "name": "FAST National University"},
        {"id": 2, "code": "NUCES", "name": "National University of Computer Sciences"},
    ],
    "departments": [
        {"id": 1, "institution_id": 1, "code": "CS", "name": "Computer Science"},
        {"id": 2, "institution_id": 1, "code": "EE", "name": "Electrical Engineering"},
        {"id": 3, "institution_id": 2, "code": "CS", "name": "Computer Science"},
        {"id": 4, "institution_id": 2, "code": "BBA", "name": "Business Administration"},
    ],
    "users": [],
    "courses": [],
    "registrations": [],
    "sessions": {},
}
SEQ = {"users": 0, "courses": 0, "departments": 0, "registrations": 0}


def seed(hashed_admin: str, hashed_student: str) -> None:
    STATE["users"] = [
        {"id": 1, "institution_id": 1, "department_id": None, "role": "admin",
         "full_name": "System Administrator", "email": "admin@fast.edu",
         "password_hash": hashed_admin, "is_active": 1},
        {"id": 2, "institution_id": 1, "department_id": 1, "role": "student",
         "full_name": "Ali Raza", "email": "ali@fast.edu",
         "password_hash": hashed_student, "is_active": 1},
        {"id": 3, "institution_id": 2, "department_id": None, "role": "admin",
         "full_name": "System Administrator", "email": "admin@nuces.edu",
         "password_hash": hashed_admin, "is_active": 1},
        {"id": 4, "institution_id": 2, "department_id": 3, "role": "student",
         "full_name": "Sara Khan", "email": "sara@nuces.edu",
         "password_hash": hashed_student, "is_active": 1},
    ]
    STATE["courses"] = [
        {"id": 1, "institution_id": 1, "department_id": 1, "code": "CS101",
         "title": "Introduction to Programming", "credit_hours": 3, "capacity": 40,
         "instructor": "Dr. Ahmed", "meeting_days": "Mon,Wed",
         "start_time": "09:00", "end_time": "10:30", "is_active": 1},
        {"id": 2, "institution_id": 1, "department_id": 1, "code": "CS201",
         "title": "Data Structures", "credit_hours": 4, "capacity": 35,
         "instructor": "Dr. Bilal", "meeting_days": "Tue,Thu",
         "start_time": "09:00", "end_time": "10:30", "is_active": 1},
        {"id": 3, "institution_id": 1, "department_id": 1, "code": "CS301",
         "title": "Database Systems", "credit_hours": 3, "capacity": 30,
         "instructor": "Dr. Hina", "meeting_days": "Mon,Wed",
         "start_time": "11:00", "end_time": "12:30", "is_active": 1},
        {"id": 4, "institution_id": 1, "department_id": 2, "code": "EE101",
         "title": "Circuit Analysis", "credit_hours": 3, "capacity": 50,
         "instructor": "Dr. Owais", "meeting_days": "Tue,Thu",
         "start_time": "11:00", "end_time": "12:30", "is_active": 1},
        {"id": 5, "institution_id": 2, "department_id": 3, "code": "CS101",
         "title": "Programming Fundamentals", "credit_hours": 3, "capacity": 45,
         "instructor": "Dr. Naveed", "meeting_days": "Mon,Wed",
         "start_time": "09:00", "end_time": "10:30", "is_active": 1},
        {"id": 6, "institution_id": 2, "department_id": 3, "code": "CS210",
         "title": "Operating Systems", "credit_hours": 4, "capacity": 30,
         "instructor": "Dr. Sadia", "meeting_days": "Tue,Thu",
         "start_time": "13:00", "end_time": "14:30", "is_active": 1},
        {"id": 7, "institution_id": 2, "department_id": 4, "code": "BBA101",
         "title": "Principles of Management", "credit_hours": 3, "capacity": 60,
         "instructor": "Dr. Kamran", "meeting_days": "Mon,Wed",
         "start_time": "09:00", "end_time": "10:30", "is_active": 1},
    ]
    SEQ["users"] = 4
    SEQ["courses"] = 7
    SEQ["departments"] = 4
    SEQ["registrations"] = 0


def _next_id(table: str) -> int:
    SEQ[table] += 1
    return SEQ[table]


def _dept(dept_id):
    return next((d for d in STATE["departments"] if d["id"] == dept_id), None)


def _inst(inst_id):
    return next((i for i in STATE["institutions"] if i["id"] == inst_id), None)


def _course(course_id):
    return next((c for c in STATE["courses"] if c["id"] == course_id), None)


def _user(user_id):
    return next((u for u in STATE["users"] if u["id"] == user_id), None)


def _enrolled(course_id: int) -> int:
    return sum(1 for r in STATE["registrations"] if r["course_id"] == course_id)


def _user_view(user: dict) -> dict:
    inst = _inst(user["institution_id"])
    dept = _dept(user["department_id"]) if user["department_id"] else None
    return {
        "id": user["id"], "institution_id": user["institution_id"],
        "department_id": user["department_id"], "role": user["role"],
        "full_name": user["full_name"], "email": user["email"],
        "institution_name": inst["name"], "institution_code": inst["code"],
        "department_name": dept["name"] if dept else None,
    }


def _course_view(course: dict, with_department_id: bool = False) -> dict:
    dept = _dept(course["department_id"])
    view = {
        "id": course["id"], "code": course["code"], "title": course["title"],
        "credit_hours": course["credit_hours"], "capacity": course["capacity"],
        "instructor": course["instructor"], "meeting_days": course["meeting_days"],
        "start_time": course["start_time"], "end_time": course["end_time"],
        "enrolled": _enrolled(course["id"]),
        "department_code": dept["code"],
    }
    if with_department_id:
        view["department_id"] = course["department_id"]
    return view


def _registrations_for(student_id: int) -> list:
    rows = []
    for reg in STATE["registrations"]:
        if reg["student_id"] != student_id:
            continue
        course = _course(reg["course_id"])
        dept = _dept(course["department_id"])
        rows.append({
            "registration_id": reg["id"], "registered_at": reg["registered_at"],
            "course_id": course["id"], "code": course["code"],
            "title": course["title"], "credit_hours": course["credit_hours"],
            "meeting_days": course["meeting_days"],
            "start_time": course["start_time"], "end_time": course["end_time"],
            "department_code": dept["code"],
        })
    rows.sort(key=lambda r: r["code"])
    return rows


def query_all(sql: str, params: tuple = ()) -> list:
    sql = " ".join(sql.split())

    # my registrations
    if "FROM registrations r JOIN courses c" in sql:
        return _registrations_for(params[0])

    # course catalog (student, active only) / admin course list
    if "JOIN departments d ON d.id = c.department_id" in sql and "c.department_id," in sql:
        rows = [_course_view(c, True) for c in STATE["courses"]
                if c["institution_id"] == params[0]]
        rows.sort(key=lambda r: (r["department_code"], r["code"]))
        return rows
    if "JOIN departments d ON d.id = c.department_id" in sql and sql.startswith("SELECT c.id"):
        rows = [_course_view(c) for c in STATE["courses"]
                if c["institution_id"] == params[0] and c["is_active"]]
        rows.sort(key=lambda r: r["code"])
        return rows

    # registered course ids of a student
    if "SELECT course_id FROM registrations" in sql:
        return [{"course_id": r["course_id"]}
                for r in STATE["registrations"] if r["student_id"] == params[0]]

    # institutions for the login dropdown
    if "SELECT code, name FROM institutions" in sql:
        return [{"code": i["code"], "name": i["name"]}
                for i in STATE["institutions"]]

    # registrations report
    if "FROM registrations r JOIN users u" in sql:
        rows = []
        course_filter = params[1] if len(params) > 1 else None
        for reg in STATE["registrations"]:
            student = _user(reg["student_id"])
            course = _course(reg["course_id"])
            if student["institution_id"] != params[0]:
                continue
            if course_filter and course["id"] != course_filter:
                continue
            dept = _dept(course["department_id"])
            rows.append({
                "id": reg["id"], "registered_at": reg["registered_at"],
                "student_name": student["full_name"],
                "student_email": student["email"],
                "course_code": course["code"], "course_title": course["title"],
                "department_code": dept["code"],
            })
        rows.sort(key=lambda r: (r["course_code"], r["student_name"]))
        return rows

    # departments list (admin)
    if "FROM departments d WHERE d.institution_id" in sql:
        rows = []
        for dept in STATE["departments"]:
            if dept["institution_id"] != params[0]:
                continue
            rows.append({
                "id": dept["id"], "code": dept["code"], "name": dept["name"],
                "course_count": sum(1 for c in STATE["courses"]
                                    if c["department_id"] == dept["id"]),
                "student_count": sum(1 for u in STATE["users"]
                                     if u["department_id"] == dept["id"]
                                     and u["role"] == "student"),
            })
        rows.sort(key=lambda r: r["code"])
        return rows

    # students list (admin)
    if "FROM users u LEFT JOIN departments d" in sql:
        rows = []
        for user in STATE["users"]:
            if user["institution_id"] != params[0] or user["role"] != "student":
                continue
            dept = _dept(user["department_id"]) if user["department_id"] else None
            rows.append({
                "id": user["id"], "full_name": user["full_name"],
                "email": user["email"], "is_active": user["is_active"],
                "department_id": user["department_id"],
                "department_code": dept["code"] if dept else None,
                "registration_count": sum(1 for r in STATE["registrations"]
                                          if r["student_id"] == user["id"]),
            })
        rows.sort(key=lambda r: r["full_name"])
        return rows

    # stats counts
    if "SELECT COUNT(*) AS n" in sql:
        if "FROM registrations r" in sql and "JOIN users u" in sql:
            return [{"n": sum(1 for r in STATE["registrations"]
                              if _user(r["student_id"])["institution_id"] == params[0])}]
        if "WHERE department_id" in sql:
            return [{"n": sum(1 for c in STATE["courses"]
                              if c["department_id"] == params[0])}]
        if "role = 'student'" in sql:
            return [{"n": sum(1 for u in STATE["users"]
                              if u["institution_id"] == params[0]
                              and u["role"] == "student")}]
        if "FROM courses" in sql and "institution_id" in sql:
            return [{"n": sum(1 for c in STATE["courses"]
                              if c["institution_id"] == params[0])}]
        if "FROM departments" in sql:
            return [{"n": sum(1 for d in STATE["departments"]
                              if d["institution_id"] == params[0])}]

    raise AssertionError(f"query_all: unhandled SQL: {sql[:120]}")


def query_one(sql: str, params: tuple = ()):
    sql = " ".join(sql.split())

    # session lookup
    if "FROM sessions WHERE token" in sql:
        session = STATE["sessions"].get(params[0])
        if not session:
            return None
        return {"user_id": session["user_id"],
                "expires_at": session["expires_at"]}

    # full user record with institution/department names
    if "JOIN institutions i ON i.id = u.institution_id" in sql and "LEFT JOIN departments" in sql:
        user = _user(params[0])
        if not user or not user["is_active"]:
            return None
        return _user_view(user)

    # institution by code
    if "FROM institutions WHERE UPPER(code)" in sql:
        code = str(params[0]).upper()
        return next(({"id": i["id"], "name": i["name"]}
                     for i in STATE["institutions"] if i["code"] == code), None)

    # login: user by tenant + email
    if "FROM users u JOIN institutions i" in sql and "LOWER(u.email)" in sql:
        for user in STATE["users"]:
            if user["institution_id"] == params[0] and \
                    user["email"].lower() == str(params[1]).lower():
                inst = _inst(user["institution_id"])
                return {**user,
                        "institution_name": inst["name"],
                        "institution_code": inst["code"]}
        return None

    # course by id within tenant (student registration path)
    if "FROM courses c WHERE c.id" in sql and "is_active" in sql:
        course = _course(params[0])
        if not course or course["institution_id"] != params[1] or not course["is_active"]:
            return None
        return {**_course_view(course)}

    # department / course / student existence checks (admin)
    if "FROM departments WHERE id" in sql:
        dept = _dept(params[0])
        return {"id": dept["id"]} if dept and dept["institution_id"] == params[1] else None
    if "FROM courses WHERE id" in sql:
        course = _course(params[0])
        return {"id": course["id"]} if course and course["institution_id"] == params[1] else None
    if "FROM users WHERE id" in sql:
        user = _user(params[0])
        if user and user["institution_id"] == params[1] and user["role"] == "student":
            return {"id": user["id"]}
        return None
    if "SELECT COUNT(*) AS n FROM registrations WHERE course_id" in sql:
        return {"n": _enrolled(params[0])}
    if "SELECT COUNT(*) AS n FROM registrations r" in sql and "JOIN users u" in sql:
        return {"n": sum(1 for r in STATE["registrations"]
                         if _user(r["student_id"])["institution_id"] == params[0])}
    if "SELECT COUNT(*) AS n FROM departments WHERE institution_id" in sql:
        return {"n": sum(1 for d in STATE["departments"]
                         if d["institution_id"] == params[0])}
    if "SELECT COUNT(*) AS n FROM courses WHERE department_id" in sql:
        return {"n": sum(1 for c in STATE["courses"]
                         if c["department_id"] == params[0])}
    if "SELECT COUNT(*) AS n FROM courses WHERE institution_id" in sql:
        return {"n": sum(1 for c in STATE["courses"]
                         if c["institution_id"] == params[0])}
    if "role = 'student'" in sql and "FROM users" in sql:
        return {"n": sum(1 for u in STATE["users"]
                         if u["institution_id"] == params[0]
                         and u["role"] == "student")}

    raise AssertionError(f"query_one: unhandled SQL: {sql[:120]}")


def execute(sql: str, params: tuple = ()):
    sql = " ".join(sql.split())

    if sql.startswith("INSERT INTO sessions"):
        token, user_id, expires_at = params
        STATE["sessions"][token] = {"user_id": user_id, "expires_at": expires_at}
        return None, 1

    if sql.startswith("DELETE FROM sessions WHERE token"):
        removed = STATE["sessions"].pop(params[0], None)
        return None, 1 if removed else 0

    if sql.startswith("DELETE FROM sessions WHERE user_id"):
        before = len(STATE["sessions"])
        STATE["sessions"] = {t: s for t, s in STATE["sessions"].items()
                             if s["user_id"] != params[0]}
        return None, before - len(STATE["sessions"])

    if sql.startswith("INSERT INTO registrations"):
        STATE["registrations"].append({
            "id": _next_id("registrations"),
            "student_id": params[0], "course_id": params[1],
            "registered_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        })
        return STATE["registrations"][-1]["id"], 1

    if sql.startswith("DELETE FROM registrations WHERE student_id"):
        before = len(STATE["registrations"])
        STATE["registrations"] = [r for r in STATE["registrations"]
                                  if not (r["student_id"] == params[0]
                                          and r["course_id"] == params[1])]
        return None, before - len(STATE["registrations"])

    if sql.startswith("INSERT INTO departments"):
        if any(d["institution_id"] == params[0] and d["code"] == params[1]
               for d in STATE["departments"]):
            raise Exception("(1062, \"Duplicate entry\")")
        SEQ["departments"] += 1
        STATE["departments"].append({
            "id": SEQ["departments"], "institution_id": params[0],
            "code": params[1], "name": params[2],
            "created_at": "now",
        })
        return SEQ["departments"], 1

    if sql.startswith("DELETE FROM departments"):
        before = len(STATE["departments"])
        STATE["departments"] = [d for d in STATE["departments"]
                                if not (d["id"] == params[0]
                                        and d["institution_id"] == params[1])]
        return None, before - len(STATE["departments"])

    if sql.startswith("INSERT INTO courses"):
        (inst_id, code, title, dept_id, credits, capacity,
         instructor, days, start, end) = params
        if any(c["institution_id"] == inst_id and c["code"] == code
               for c in STATE["courses"]):
            raise Exception("(1062, \"Duplicate entry\")")
        SEQ["courses"] += 1
        STATE["courses"].append({
            "id": SEQ["courses"], "institution_id": inst_id, "code": code,
            "title": title, "department_id": dept_id, "credit_hours": credits,
            "capacity": capacity, "instructor": instructor,
            "meeting_days": days, "start_time": start[:5], "end_time": end[:5],
            "is_active": 1,
        })
        return SEQ["courses"], 1

    if sql.startswith("UPDATE courses SET"):
        course = _course(params[-2])
        if not course or course["institution_id"] != params[-1]:
            return None, 0
        (_, title, dept_id, credits, capacity, instructor,
         days, start, end, course_id, inst_id) = params
        course.update(title=title, department_id=dept_id,
                      credit_hours=credits, capacity=capacity,
                      instructor=instructor, meeting_days=days,
                      start_time=start[:5], end_time=end[:5])
        return None, 1

    if sql.startswith("DELETE FROM courses"):
        before = len(STATE["courses"])
        removed_ids = [c["id"] for c in STATE["courses"]
                       if c["id"] == params[0] and c["institution_id"] == params[1]]
        STATE["courses"] = [c for c in STATE["courses"]
                            if c["id"] not in removed_ids]
        # real DB cascades via FOREIGN KEY ... ON DELETE CASCADE
        STATE["registrations"] = [r for r in STATE["registrations"]
                                  if r["course_id"] not in removed_ids]
        return None, before - len(STATE["courses"])

    if sql.startswith("INSERT INTO users"):
        if any(u["institution_id"] == params[0]
               and u["email"].lower() == str(params[3]).lower()
               for u in STATE["users"]):
            raise Exception("(1062, \"Duplicate entry\")")
        SEQ["users"] += 1
        STATE["users"].append({
            "id": SEQ["users"], "institution_id": params[0],
            "department_id": params[1], "role": "student",
            "full_name": params[2], "email": str(params[3]).lower(),
            "password_hash": params[4], "is_active": 1,
        })
        return SEQ["users"], 1

    if sql.startswith("DELETE FROM users WHERE id"):
        before = len(STATE["users"])
        STATE["users"] = [u for u in STATE["users"] if u["id"] != params[0]]
        STATE["registrations"] = [r for r in STATE["registrations"]
                                  if r["student_id"] != params[0]]
        return None, before - len(STATE["users"])

    raise AssertionError(f"execute: unhandled SQL: {sql[:120]}")


class FakeConnection:
    pass


def reset_state() -> None:
    STATE["registrations"] = []
    STATE["sessions"] = {}


def expire_session(token: str) -> None:
    if token in STATE["sessions"]:
        STATE["sessions"][token]["expires_at"] = datetime.utcnow() - timedelta(hours=1)
