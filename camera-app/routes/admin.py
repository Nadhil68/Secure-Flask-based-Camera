"""
routes/admin.py — Admin dashboard: logs, media, users, and share management.
"""
from flask import Blueprint, render_template, abort, session, request, jsonify

from utils.security import admin_required
from utils.activity import log_action
from models.log import get_logs, get_logs_count
from models.media import get_all_media
from models.user import get_all_users
from models.share import get_pending_shares, get_all_shares

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    """Admin overview dashboard with summary statistics."""
    users = get_all_users()
    media = get_all_media()
    pending = get_pending_shares()
    recent_logs = get_logs(limit=10)
    stats = {
        "total_users": len(users),
        "total_media": len(media),
        "pending_shares": len(pending),
    }
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_logs=recent_logs,
        pending_shares=pending,
    )


@admin_bp.route("/logs")
@admin_required
def logs():
    """Paginated activity log viewer with filtering."""
    page = request.args.get("page", 1, type=int)
    per_page = 50
    action_filter = request.args.get("action") or None
    user_filter = request.args.get("user_id", type=int) or None

    total = get_logs_count(action_filter, user_filter)
    entries = get_logs(
        limit=per_page,
        offset=(page - 1) * per_page,
        action_filter=action_filter,
        user_id_filter=user_filter,
    )
    total_pages = (total + per_page - 1) // per_page
    actions = ["upload", "view", "share", "download", "share_access",
               "login", "logout", "register", "admin_approve", "admin_deny", "delete"]
    return render_template(
        "admin/logs.html",
        entries=entries,
        page=page,
        total_pages=total_pages,
        total=total,
        action_filter=action_filter,
        user_filter=user_filter,
        actions=actions,
    )


@admin_bp.route("/media")
@admin_required
def media():
    """View all media across all users."""
    all_media = get_all_media()
    return render_template("admin/media.html", media_list=all_media)


@admin_bp.route("/users")
@admin_required
def users():
    """View all registered users."""
    all_users = get_all_users()
    return render_template("admin/users.html", users=all_users)


@admin_bp.route("/shares")
@admin_required
def shares():
    """View all share records."""
    all_shares = get_all_shares()
    return render_template("admin/shares.html", shares=all_shares)
