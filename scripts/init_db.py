"""
init_db.py - One-shot database initializer for GitHub Codespaces / Docker.

Connects as MySQL root (dev-only credentials from the devcontainer),
applies the three SQL files in order, and verifies the locked
application user works. For a normal local install, follow README.md
with the `mysql` command-line client instead.
"""

import os
import sys
import time

import pymysql

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "controller"))

from config import settings  # noqa: E402

SQL_FILES = [
    "database/00_setup.sql",
    "database/01_schema.sql",
    "database/02_seed.sql",
]

ROOT_PASSWORD = os.environ.get("MYSQL_ROOT_PASSWORD", "devrootpw")


def statements(sql_text: str):
    lines = [line for line in sql_text.splitlines()
             if not line.strip().startswith("--")]
    for statement in "\n".join(lines).split(";"):
        statement = statement.strip()
        if statement:
            yield statement


def wait_for_mysql(attempts: int = 30) -> pymysql.connections.Connection:
    for attempt in range(1, attempts + 1):
        try:
            return pymysql.connect(
                host=settings.db_host,
                port=settings.db_port,
                user="root",
                password=ROOT_PASSWORD,
                charset="utf8mb4",
            )
        except pymysql.err.OperationalError as err:
            print(f"  waiting for MySQL ({attempt}/{attempts}): {err}")
            time.sleep(2)
    sys.exit("MySQL did not become reachable in time")


def main() -> None:
    conn = wait_for_mysql()
    with conn.cursor() as cursor:
        for relative_path in SQL_FILES:
            path = os.path.join(BASE_DIR, relative_path)
            with open(path, "r", encoding="utf-8") as fh:
                sql_text = fh.read()
            print(f"Applying {relative_path} ...")
            for statement in statements(sql_text):
                cursor.execute(statement)
    conn.close()
    print("Database initialized.")

    with pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
    ) as check:
        with check.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM institutions")
            print(f"Locked user '{settings.db_user}' verified: "
                  f"{cursor.fetchone()[0]} institutions present.")
    print("Done. Start the app with:  python run.py")


if __name__ == "__main__":
    main()
