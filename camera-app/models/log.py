"""
models/log.py — Activity log CRUD operations.
"""
import json
from models import get_db


def create_log(action, user_id=None, media_id=None, ip_address=None, user_agent=None, extra_data=None):
    """Insert an activity log entry."""
    extra_json = json.dumps(extra_data) if extra_data else None
    db = get_db()
    db.execute(
        """INSERT INTO logs (user_id, media_id, action, ip_address, user_agent, extra_data)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, media_id, action, ip_address, user_agent, extra_json),
    )
    db.commit()


def get_logs(limit=200, offset=0, action_filter=None, user_id_filter=None):
    """Fetch paginated logs with optional filters (admin use)."""
    query = """
        SELECT l.*, u.email AS user_email
        FROM logs l
        LEFT JOIN users u ON l.user_id = u.id
        WHERE 1=1
    """
    params = []
    if action_filter:
        query += " AND l.action = ?"
        params.append(action_filter)
    if user_id_filter:
        query += " AND l.user_id = ?"
        params.append(user_id_filter)
    query += " ORDER BY l.timestamp DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    return get_db().execute(query, params).fetchall()


def get_logs_count(action_filter=None, user_id_filter=None) -> int:
    """Total log count (for pagination)."""
    query = "SELECT COUNT(*) FROM logs WHERE 1=1"
    params = []
    if action_filter:
        query += " AND action = ?"
        params.append(action_filter)
    if user_id_filter:
        query += " AND user_id = ?"
        params.append(user_id_filter)
    return get_db().execute(query, params).fetchone()[0]


def get_previous_ips_for_media(media_id: int):
    """Return set of (ip, user_agent) tuples that have accessed this media before."""
    rows = get_db().execute(
        """SELECT DISTINCT ip_address, user_agent FROM logs
           WHERE media_id = ? AND action IN ('view','share_access')""",
        (media_id,),
    ).fetchall()
    return {(r["ip_address"], r["user_agent"]) for r in rows}
