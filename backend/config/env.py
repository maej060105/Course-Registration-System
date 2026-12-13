"""Loads environment variables from .env (never hardcoded, never in DB)."""
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))


def env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


DB_HOST = env("DB_HOST", "localhost")
DB_PORT = int(env("DB_PORT", "3306"))
DB_NAME = env("DB_NAME", "course_registration")
DB_USER = env("DB_USER")
DB_PASSWORD = env("DB_PASSWORD")
JWT_SECRET = env("JWT_SECRET", "dev_only_secret_change_me")
PORT = int(env("PORT", "5000"))
