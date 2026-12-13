"""Creates a demo admin user for a tenant. Run once after schema.sql."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from config import db
from utils.security import hash_password

TENANT_ID = 1          # University of Engineering (from schema seed)
ADMIN_NAME = "System Admin"
ADMIN_EMAIL = "admin@ue.edu"
ADMIN_PASSWORD = "Admin@123"   # change after first login

exists = db.query("SELECT id FROM users WHERE tenant_id=%s AND email=%s",
                  (TENANT_ID, ADMIN_EMAIL), one=True)
if exists:
    print("Admin already exists:", ADMIN_EMAIL)
else:
    db.execute(
        "INSERT INTO users (tenant_id, full_name, email, password_hash, role) "
        "VALUES (%s,%s,%s,%s,'admin')",
        (TENANT_ID, ADMIN_NAME, ADMIN_EMAIL, hash_password(ADMIN_PASSWORD)))
    print("Admin created. Login with", ADMIN_EMAIL, "/ password you set in this script.")
