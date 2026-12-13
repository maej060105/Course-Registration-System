"""
security.py - Password hashing and token generation (vanilla stdlib).

Passwords are hashed with PBKDF2-HMAC-SHA256 and a per-user random
salt. Stored format:

    pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>

Nothing about the algorithm or salts is a secret; the secret inputs
are the user's password and the random salt.
"""

import hashlib
import hmac
import secrets

PBKDF2_ITERATIONS = 120_000
ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"{ALGORITHM}${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        expected = bytes.fromhex(hash_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def new_session_token() -> str:
    """256-bit random, URL-safe token kept server-side in `sessions`."""
    return secrets.token_urlsafe(32)
