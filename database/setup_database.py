"""
Course Registration System - database provisioning script.

The database stays "locked": there are no shared or public credentials. This
script uses the MySQL root credentials from the .env file to provision the
database, create a least-privilege application user, and load the schema and
seed data. The application itself only ever authenticates with the
least-privilege user, whose credentials live in .env - so database access is
unlocked exclusively through this code path.

Usage (from the project root):
    python database/setup_database.py
"""

import os
import sys

from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

import mysql.connector  # noqa: E402  (imported after .env is loaded)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "course_registration")
DB_ROOT_USER = os.getenv("DB_ROOT_USER", "root")
DB_ROOT_PASSWORD = os.getenv("DB_ROOT_PASSWORD", "")
DB_USER = os.getenv("DB_USER", "course_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

SEED_ADMIN_TENANT_CODE = "ENG"
SEED_ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@eng.edu")
SEED_ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "Admin@123")


def root_connection(database=None):
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_ROOT_USER,
        password=DB_ROOT_PASSWORD,
        database=database,
    )


def create_database():
    with root_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    print(f"[ok] database `{DB_NAME}` present")


def create_app_user():
    if not DB_USER or not DB_PASSWORD:
        sys.exit("[error] DB_USER / DB_PASSWORD missing in .env")
    with root_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s",
                (DB_USER, DB_PASSWORD),
            )
            cur.execute("ALTER USER %s@'localhost' IDENTIFIED BY %s", (DB_USER, DB_PASSWORD))
            cur.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{DB_NAME}`.* TO %s@'localhost'",
                (DB_USER,),
            )
            cur.execute("FLUSH PRIVILEGES")
    print(f"[ok] least-privilege user `{DB_USER}` provisioned (SELECT/INSERT/UPDATE/DELETE only)")


def run_sql_file(filename):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(path, "r", encoding="utf-8") as fh:
        statements = [s.strip() for s in fh.read().split(";") if s.strip()]
    with root_connection(database=DB_NAME) as conn:
        with conn.cursor() as cur:
            for statement in statements:
                cur.execute(statement)
        conn.commit()
    print(f"[ok] executed {filename}")


def seed_admin():
    from werkzeug.security import generate_password_hash

    with root_connection(database=DB_NAME) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM tenants WHERE code = %s", (SEED_ADMIN_TENANT_CODE,))
            row = cur.fetchone()
            if row is None:
                sys.exit("[error] tenants missing - run schema.sql and seed.sql first")
            tenant_id = row[0]
            cur.execute("SELECT id FROM users WHERE email = %s", (SEED_ADMIN_EMAIL,))
            if cur.fetchone() is None:
                cur.execute(
                    "INSERT INTO users (tenant_id, full_name, email, password_hash, role) "
                    "VALUES (%s, %s, %s, %s, 'admin')",
                    (
                        tenant_id,
                        "System Administrator",
                        SEED_ADMIN_EMAIL,
                        generate_password_hash(SEED_ADMIN_PASSWORD),
                    ),
                )
        conn.commit()
    print(f"[ok] admin account ready: {SEED_ADMIN_EMAIL}")


def main():
    if not DB_ROOT_PASSWORD:
        print("[warn] DB_ROOT_PASSWORD is empty in .env - continuing (some local servers allow it)")
    create_database()
    create_app_user()
    run_sql_file("schema.sql")
    run_sql_file("seed.sql")
    seed_admin()
    print("\nSetup complete. Start the backend with:  python backend/app.py")


if __name__ == "__main__":
    main()
