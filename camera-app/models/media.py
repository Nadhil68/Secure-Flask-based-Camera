"""
models/media.py — Media CRUD operations.
"""
import json
from models import get_db


def create_media(owner_id, filename, original_name, media_type, watermark_data, file_size) -> int:
    """Insert a media record and return its ID."""
    wm_json = json.dumps(watermark_data) if watermark_data else None
    db = get_db()
    cursor = db.execute(
        """INSERT INTO media (owner_id, filename, original_name, media_type, watermark_data, file_size)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (owner_id, filename, original_name, media_type, wm_json, file_size),
    )
    db.commit()
    return cursor.lastrowid


def get_media_by_id(media_id: int):
    """Fetch a single media record by ID."""
    return get_db().execute(
        "SELECT * FROM media WHERE id = ?", (media_id,)
    ).fetchone()


def get_media_by_owner(owner_id: int):
    """Fetch all media owned by a user, newest first."""
    return get_db().execute(
        "SELECT * FROM media WHERE owner_id = ? ORDER BY created_at DESC", (owner_id,)
    ).fetchall()


def get_all_media():
    """Return all media with owner email (admin use)."""
    return get_db().execute(
        """SELECT m.*, u.email AS owner_email
           FROM media m
           JOIN users u ON m.owner_id = u.id
           ORDER BY m.created_at DESC"""
    ).fetchall()


def delete_media(media_id: int):
    """Delete a media record."""
    db = get_db()
    db.execute("DELETE FROM media WHERE id = ?", (media_id,))
    db.commit()


def get_watermark_data(media_id: int):
    """Return the watermark JSON dict for a media item."""
    row = get_db().execute(
        "SELECT watermark_data FROM media WHERE id = ?", (media_id,)
    ).fetchone()
    if row and row["watermark_data"]:
        return json.loads(row["watermark_data"])
    return None
