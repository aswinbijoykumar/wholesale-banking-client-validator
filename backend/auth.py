"""Lightweight in-memory session authentication for the internal tool.

A single set of credentials (from the environment / .env) gates the whole app.
On a successful login a random token is stored in memory and handed to the
browser as an HTTP-only cookie. Sessions reset whenever the server restarts.

Because sessions live in process memory this supports exactly one instance.
Running multiple replicas would scatter sessions across them and log users out
at random — move to a shared store (Redis, or a sessions table) before scaling.
"""
import secrets

from .config import settings

COOKIE_NAME = "kyc_session"
_sessions: dict[str, str] = {}


def _const_eq(a: str, b: str) -> bool:
    """Constant-time comparison, safe for non-ASCII credentials."""
    return secrets.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def verify_credentials(username: str, password: str) -> bool:
    """Verify username/password against configured admins in constant time."""
    admins = settings.get_admins()
    matched = False
    for admin_user, admin_pass in admins.items():
        # Always evaluate both sides so response time does not reveal which failed.
        user_ok = _const_eq(username, admin_user)
        pass_ok = _const_eq(password, admin_pass)
        if user_ok and pass_ok:
            matched = True
    return matched


def create_session(username: str = "") -> str:
    token = secrets.token_urlsafe(32)
    _sessions[token] = username or settings.AUTH_USERNAME
    return token


def get_session_user(token: str | None) -> str | None:
    if not token:
        return None
    return _sessions.get(token)


def is_valid(token: str | None) -> bool:
    return bool(token) and token in _sessions


def drop_session(token: str | None) -> None:
    if token:
        _sessions.pop(token, None)
