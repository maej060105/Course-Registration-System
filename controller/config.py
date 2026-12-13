"""
config.py - Application configuration.

All settings come from the `.env` file (or the process environment);
no credential is ever hardcoded. `Env` is instantiated once here and
imported by the rest of the controller layer.
"""

import os

from env_loader import Env

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_env = Env(BASE_DIR)


class Settings:
    """Typed view over the .env file. Read-only after startup."""

    def __init__(self, env: Env):
        self.env = env
        # Database credentials live ONLY here (.env), never in code
        self.db_host = env.get("DB_HOST", "127.0.0.1")
        self.db_port = env.get_int("DB_PORT", 3306)
        self.db_name = env.get("DB_NAME", "course_registration")
        self.db_user = env.get("DB_USER", "course_app")
        self.db_password = env.get("DB_PASSWORD", "")
        # Server
        self.app_host = env.get("APP_HOST", "127.0.0.1")
        self.app_port = env.get_int("APP_PORT", 8000)
        # Application behaviour
        self.session_ttl_hours = env.get_int("SESSION_TTL_HOURS", 8)
        self.max_credit_hours = env.get_int("MAX_CREDIT_HOURS", 21)
        self.frontend_dir = os.path.join(
            BASE_DIR, env.get("FRONTEND_DIR", "frontend")
        )

    @property
    def env_file_path(self) -> str:
        return self.env.path


settings = Settings(_env)
