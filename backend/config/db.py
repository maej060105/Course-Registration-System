"""
Single database entry point.
The database is LOCKED: it can only be unlocked through this code,
using credentials from the .env file. The frontend never connects
to the database directly (Frontend -> Backend -> Database).
"""
import pymysql
from config.env import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD


def get_connection():
    """Returns a new authenticated MySQL connection (DICT cursor)."""
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,          # from .env only
        password=DB_PASSWORD,  # from .env only
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def query(sql, params=None, one=False):
    """Run a SELECT and return rows."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            row = cur.fetchone() if one else cur.fetchall()
        return row
    finally:
        conn.close()


def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE. Returns (lastrow_id, affected)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            conn.commit()
            return cur.lastrowid, cur.rowcount
    finally:
        conn.close()
