"""Authentication middleware (pure Python): checks token + role for API routes."""
from utils.security import verify_token


def authorize(auth_header, roles):
    """Returns (user_payload, None) on success or (None, error_message).
    roles=None marks a public route: no token required."""
    if roles is None:
        return None, None
    if not auth_header or not auth_header.startswith("Bearer "):
        return None, "Unauthorized: login required"
    payload = verify_token(auth_header[7:])
    if not payload:
        return None, "Unauthorized: invalid or expired session"
    if roles and payload.get("role") not in roles:
        return None, "Forbidden: insufficient role"
    return payload, None
