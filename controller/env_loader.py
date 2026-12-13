"""
env_loader.py - Tiny vanilla `.env` file parser (no external packages).

Reads KEY=VALUE lines, supports `#` comments, blank lines, optional
single/double quotes, and `export KEY=VALUE`. Values are NOT expanded
into the environment globally; config.py exposes them explicitly.
"""

import os

_MISSING = object()


def load_env(path: str) -> dict:
    """Parse a .env file and return {KEY: value}. Missing file -> {}."""
    values = {}
    if not os.path.isfile(path):
        return values
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            else:
                # Strip trailing inline comments:  KEY=value  # note
                if " #" in value:
                    value = value.split(" #", 1)[0].rstrip()
            if key:
                values[key] = value
    return values


def find_env_file(start_dir: str) -> str:
    """Walk up from start_dir looking for a .env file."""
    current = os.path.abspath(start_dir)
    while True:
        candidate = os.path.join(current, ".env")
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.join(os.path.abspath(start_dir), ".env")
        current = parent


class Env:
    """Configuration access: .env file first, real environment second."""

    def __init__(self, start_dir: str = None):
        if start_dir is None:
            start_dir = os.path.dirname(os.path.abspath(__file__))
        self.path = find_env_file(start_dir)
        self.values = load_env(self.path)

    def get(self, key: str, default: str = "") -> str:
        if key in self.values:
            return self.values[key]
        value = os.environ.get(key, _MISSING)
        if value is _MISSING:
            return default
        return value

    def get_int(self, key: str, default: int) -> int:
        try:
            return int(self.get(key, str(default)))
        except (TypeError, ValueError):
            return default
