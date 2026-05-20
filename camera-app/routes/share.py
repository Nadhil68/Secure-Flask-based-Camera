"""
routes/share.py — Share creation, recipient access, and admin approve/deny.
"""
from datetime import datetime
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, abort, jsonify, current_app, flash)

from utils.security import login_required, generate_token, make_expiry, is_expired, get_client_ip
from utils.activity import log_action, is_new_device
from utils.email_service import (send_share_request_to_admin, send_share_link_to_recipient,
                                  send_share_denied_to_user, send_first_access_alert,
                                  send_new_device_alert, send_reshare_alert)
from models.media import get_media_by_id
from models.share import (create_share, get_share_by_token, get_share_by_admin_token,
                           set_share_approval, increment_access_count)
from models.user import get_user_by_id

share_bp = Blueprint("share", __name__, url_prefix="/share")


@share_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    """Create a share request (goes to admin for approval)."""
    media_id = request.args.get("media_id", type=int)
    if not media_id:
        abort(400)

    media = get_media_by_id(media_id)
    if not media or media["owner_id"] != session["user_id"]:
        abort(403)

    if request.method == "POST":
        shared_to_email = request.form.get("email", "").strip().lower()
        if not shared_to_email:
            flash("Recipient email is required.", "error")
            return render_template("share.html", media=media)

        token = generate_token(56)
        admin_token = generate_token(56)
        expiry = make_expiry()

        share_id = create_share(
            media_id=media_id,
            shared_by=session["user_id"],
            shared_to_email=shared_to_email,
            token=token,
            admin_token=admin_token,
            expiry=expiry,
        )

        # Notify admin
        app_url = current_app.config["APP_URL"]
        approve_url = f"{app_url}/share/admin/{admin_token}/approve"
        deny_url = f"{app_url}/share/admin/{admin_token}/deny"
        share_row = get_share_by_token(token)
        send_share_request_to_admin(share_row, media, session["email"], approve_url, deny_url)

        # Alert owner about reshare event (if media already has shares)
        owner = get_user_by_id(session["user_id"])
        send_reshare_alert(owner["email"], media["original_name"], shared_to_email)

        log_action("share", user_id=session["user_id"], media_id=media_id,
                   extra_data={"shared_to": shared_to_email, "share_id": share_id})

        flash("Share request submitted! Admin will review and send the link.", "success")
        return redirect(url_for("gallery.gallery"))

    return render_template("share.html", media=media)


@share_bp.route("/access/<token>")
def access(token):
    """Recipient accesses a share link."""
    share = get_share_by_token(token)
    if not share:
        abort(404)

    if share["admin_approved"] == 0:
        return render_template("share_pending.html"), 202
    if share["admin_approved"] == 2:
        abort(403)
    if is_expired(share["expiry"]):
        abort(410)   # Gone — link expired

    media = get_media_by_id(share["media_id"])
    if not media:
        abort(404)

    # New device alert
    new_device = is_new_device(media["id"])

    # First access alert
    is_first = share["access_count"] == 0

    increment_access_count(share["id"])
    log_action("share_access", media_id=media["id"],
               extra_data={"token": token, "email": share["shared_to_email"]})

    if is_first:
        owner = get_user_by_id(media["owner_id"])
        send_first_access_alert(
            owner["email"], media["original_name"],
            share["shared_to_email"], get_client_ip(),
            datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        )
    if new_device:
        owner = get_user_by_id(media["owner_id"])
        from flask import request as req
        send_new_device_alert(
            owner["email"], media["original_name"],
            get_client_ip(), req.headers.get("User-Agent", ""),
        )

    media_url = url_for("share.serve_shared_media", token=token)
    return render_template("share_view.html", media=media, share=share, media_url=media_url)


@share_bp.route("/file/<token>")
def serve_shared_media(token):
    """Serve the actual media file to a valid share-link holder."""
    import os
    from flask import send_from_directory, current_app as ca
    share = get_share_by_token(token)
    if not share or share["admin_approved"] != 1 or is_expired(share["expiry"]):
        abort(403)
    media = get_media_by_id(share["media_id"])
    if not media:
        abort(404)
    return send_from_directory(ca.config["UPLOAD_FOLDER"], media["filename"])


@share_bp.route("/admin/<admin_token>/<action>")
def admin_action(admin_token, action):
    """One-click approve or deny from the admin email link."""
    if action not in ("approve", "deny"):
        abort(400)

    share = get_share_by_admin_token(admin_token)
    if not share:
        abort(404)

    if share["admin_approved"] != 0:
        return render_template("admin_action_done.html",
                               message="This request has already been processed.")

    media = get_media_by_id(share["media_id"])
    sender = get_user_by_id(share["shared_by"])
    app_url = current_app.config["APP_URL"]

    if action == "approve":
        set_share_approval(share["id"], 1)
        share_url = f"{app_url}/share/access/{share['token']}"
        expiry_str = share["expiry"] if isinstance(share["expiry"], str) else share["expiry"].isoformat()
        send_share_link_to_recipient(
            share["shared_to_email"], sender["email"],
            media["original_name"], share_url, expiry_str,
        )
        log_action("admin_approve", media_id=media["id"],
                   extra_data={"share_id": share["id"]})
        msg = f"✅ Share approved. Link sent to {share['shared_to_email']}."
    else:
        set_share_approval(share["id"], 2)
        send_share_denied_to_user(sender["email"], media["original_name"], share["shared_to_email"])
        log_action("admin_deny", media_id=media["id"],
                   extra_data={"share_id": share["id"]})
        msg = f"❌ Share denied. {sender['email']} has been notified."

    return render_template("admin_action_done.html", message=msg)
