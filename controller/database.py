"""
database.py - MySQL access layer (the ONLY module that talks to MySQL).

Credentials are read from settings (loaded from `.env`). The dedicated
`course_app` MySQL user created by database/00_setup.sql is locked to
SELECT/INSERT/UPDATE/DELETE on a single schema, so even a bug in the
app cannot drop tables or touch other databases.
"""

import pymysql
import pymysql.cursors

from config import settings


def get_connection():
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )


def query_all(sql: str, params: tuple = ()) -> list:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()


def query_one(sql: str, params: tuple = ()):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()


def execute(sql: str, params: tuple = ()):
    """Run a write statement; returns (lastrowid, rowcount)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid, cursor.rowcount
