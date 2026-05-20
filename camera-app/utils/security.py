"""
utils/security.py — Token generation, expiry helpers, and route decorators.
"""
import secrets
import string
from datetime import datetime, timedelta
from functools import wraps
from flask import session, redirect, url_for, abort, current_app


# ── Token helpers ──────────────────────────────────────────────────────────────

def generate_token(length: int = 48) -> str:
    """Generate a cryptographically secure URL-safe token."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def make_expiry(hours: int = None) -> datetime:
    """Return a datetime `hours` from now (defaults to config value)."""
    if hours is None:
        hours = current_app.config.get("SHARE_LINK_EXPIRY_HOURS", 24)
    return datetime.utcnow() + timedelta(hours=hours)


def is_expired(expiry_dt) -> bool:
    """Return True if the given datetime has passed."""
    if isinstance(expiry_dt, str):
        expiry_dt = datetime.fromisoformat(expiry_dt)
    return datetime.utcnow() > expiry_dt


# ── Route decorators ───────────────────────────────────────────────────────────

def login_required(f):
    """Redirect unauthenticated users to the login page."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Abort with 403 if the logged-in user is not an admin."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated


def get_client_ip() -> str:
    """Return the real client IP, respecting common proxy headers."""
    from flask import request
    return (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or request.headers.get("X-Real-IP", "")
        or request.remote_addr
        or "unknown"
    )
