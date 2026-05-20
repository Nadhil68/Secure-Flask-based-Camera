"""
models/user.py — User CRUD operations.
"""
import bcrypt
from models import get_db


def create_user(email: str, password: str, role: str = "user") -> int:
    """Hash password and insert a new user. Returns new user ID."""
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
        (email.lower().strip(), pw_hash, role),
    )
    db.commit()
    return cursor.lastrowid


def get_user_by_email(email: str):
    """Fetch a user row by email (case-insensitive)."""
    return get_db().execute(
        "SELECT * FROM users WHERE email = ?", (email.lower().strip(),)
    ).fetchone()


def get_user_by_id(user_id: int):
    """Fetch a user row by primary key."""
    return get_db().execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def verify_password(user, password: str) -> bool:
    """Compare plaintext password against stored bcrypt hash."""
    return bcrypt.checkpw(password.encode(), user["password_hash"].encode())


def email_exists(email: str) -> bool:
    """Return True if email is already registered."""
    row = get_db().execute(
        "SELECT id FROM users WHERE email = ?", (email.lower().strip(),)
    ).fetchone()
    return row is not None


def get_all_users():
    """Return all users ordered by registration date (admin use)."""
    return get_db().execute(
        "SELECT id, email, role, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
