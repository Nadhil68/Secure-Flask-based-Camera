"""
models/share.py — Share link CRUD operations.
"""
from models import get_db


def create_share(media_id, shared_by, shared_to_email, token, admin_token, expiry) -> int:
    """Insert a new share record with pending admin approval."""
    db = get_db()
    cursor = db.execute(
        """INSERT INTO shares
           (media_id, shared_by, shared_to_email, token, admin_token, expiry, admin_approved)
           VALUES (?, ?, ?, ?, ?, ?, 0)""",
        (media_id, shared_by, shared_to_email, token, admin_token, expiry),
    )
    db.commit()
    return cursor.lastrowid


def get_share_by_token(token: str):
    """Look up a share by recipient token."""
    return get_db().execute(
        "SELECT * FROM shares WHERE token = ?", (token,)
    ).fetchone()


def get_share_by_admin_token(admin_token: str):
    """Look up a share by admin action token."""
    return get_db().execute(
        "SELECT * FROM shares WHERE admin_token = ?", (admin_token,)
    ).fetchone()


def get_shares_by_media(media_id: int):
    """All shares for a given media item."""
    return get_db().execute(
        "SELECT * FROM shares WHERE media_id = ? ORDER BY created_at DESC", (media_id,)
    ).fetchall()


def get_pending_shares():
    """All shares awaiting admin approval."""
    return get_db().execute(
        """SELECT s.*, m.original_name, u.email AS sender_email
           FROM shares s
           JOIN media m ON s.media_id = m.id
           JOIN users u ON s.shared_by = u.id
           WHERE s.admin_approved = 0
           ORDER BY s.created_at ASC"""
    ).fetchall()


def get_all_shares():
    """All shares with context (admin use)."""
    return get_db().execute(
        """SELECT s.*, m.original_name, u.email AS sender_email
           FROM shares s
           JOIN media m ON s.media_id = m.id
           JOIN users u ON s.shared_by = u.id
           ORDER BY s.created_at DESC"""
    ).fetchall()


def set_share_approval(share_id: int, status: int):
    """Update admin_approved: 1=approved, 2=denied."""
    db = get_db()
    db.execute(
        "UPDATE shares SET admin_approved = ? WHERE id = ?", (status, share_id)
    )
    db.commit()


def increment_access_count(share_id: int):
    """Increment the access counter for a share."""
    db = get_db()
    db.execute(
        "UPDATE shares SET access_count = access_count + 1 WHERE id = ?", (share_id,)
    )
    db.commit()
