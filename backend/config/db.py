"""Database access layer.

All credentials are read from the project-root .env file - never hard-coded.
The application authenticates to MySQL with a least-privilege user that is
provisioned by database/setup_database.py.
"""

import os

from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "course_app"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "course_registration"),
}


def get_db_connection():
    """Return a new authenticated MySQL connection (dictionary cursors)."""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as exc:
        raise RuntimeError(f"Could not authenticate to the database: {exc}") from exc
