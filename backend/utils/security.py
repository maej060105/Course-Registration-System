"""Password hashing (PBKDF2) and token helpers. Pure stdlib, no framework."""
import hashlib
import hmac
import os
import base64
import json
import time
from config.env import JWT_SECRET


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return base64.b64encode(salt + dk).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        raw = base64.b64decode(stored.encode())
        salt, dk = raw[:16], raw[16:]
        test = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
        return hmac.compare_digest(dk, test)
    except Exception:
        return False


def make_token(payload: dict, hours: int = 12) -> str:
    """Signed token: base64(payload).base64(hmac_sha256(payload))"""
    payload = dict(payload, exp=int(time.time()) + hours * 3600)
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
    sig = hmac.new(JWT_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def verify_token(token: str):
    """Returns the payload dict, or None if invalid/expired."""
    try:
        body, sig = token.rsplit(".", 1)
        expected = hmac.new(JWT_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body.encode()))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None
