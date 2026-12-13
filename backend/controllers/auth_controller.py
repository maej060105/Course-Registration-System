"""Auth controller: register, login, tenant list. All DB access here only.
Pure Python handlers: (user, body, params) -> (payload_dict, http_status)."""
from config import db
from utils.security import hash_password, verify_password, make_token


def list_tenants(user, body, params):
    return db.query("SELECT id, name, code FROM tenants ORDER BY name"), 200


def register(user, body, params):
    required = ["tenant_id", "full_name", "email", "password"]
    if any(not body.get(k) for k in required):
        return {"error": "tenant_id, full_name, email, password are required"}, 400

    tenant = db.query("SELECT id FROM tenants WHERE id=%s", (body["tenant_id"],), one=True)
    if not tenant:
        return {"error": "Unknown university (tenant)"}, 400

    exists = db.query(
        "SELECT id FROM users WHERE tenant_id=%s AND email=%s",
        (body["tenant_id"], body["email"].lower()), one=True)
    if exists:
        return {"error": "Email already registered at this university"}, 409

    user_id, _ = db.execute(
        "INSERT INTO users (tenant_id, full_name, email, password_hash, role, student_regno) "
        "VALUES (%s,%s,%s,%s,'student',%s)",
        (body["tenant_id"], body["full_name"].strip(), body["email"].lower(),
         hash_password(body["password"]), body.get("student_regno")))

    token = make_token({"user_id": user_id, "tenant_id": body["tenant_id"],
                        "role": "student", "name": body["full_name"]})
    return {"token": token, "role": "student"}, 201


def login(user, body, params):
    email, password = (body.get("email") or "").lower(), body.get("password") or ""
    tenant_id = body.get("tenant_id")
    if not email or not password or not tenant_id:
        return {"error": "tenant_id, email and password are required"}, 400

    row = db.query(
        "SELECT id, tenant_id, full_name, password_hash, role FROM users "
        "WHERE tenant_id=%s AND email=%s", (tenant_id, email), one=True)
    if not row or not verify_password(password, row["password_hash"]):
        return {"error": "Invalid email or password"}, 401

    token = make_token({"user_id": row["id"], "tenant_id": row["tenant_id"],
                        "role": row["role"], "name": row["full_name"]})
    return {"token": token, "role": row["role"], "name": row["full_name"]}, 200
