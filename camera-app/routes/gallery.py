"""
routes/gallery.py — Media listing, secure file serving, and watermark verification.
"""
import os
from flask import (Blueprint, render_template, session, abort,
                   send_from_directory, current_app, request, jsonify)

from utils.security import login_required
from utils.activity import log_action
from utils.watermark import extract_watermark_image, extract_watermark_video
from models.media import get_media_by_owner, get_media_by_id, delete_media
from models.share import get_shares_by_media

gallery_bp = Blueprint("gallery", __name__, url_prefix="/gallery")


@gallery_bp.route("/")
@login_required
def gallery():
    user_id = session["user_id"]
    media_list = get_media_by_owner(user_id)
    # Attach share count to each item
    enriched = []
    for m in media_list:
        shares = get_shares_by_media(m["id"])
        enriched.append({"media": m, "share_count": len(shares)})
    return render_template("gallery.html", items=enriched)


@gallery_bp.route("/delete/<int:media_id>", methods=["POST"])
@login_required
def delete(media_id):
    """Delete media owned by the current user."""
    media = get_media_by_id(media_id)
    if not media or media["owner_id"] != session["user_id"]:
        abort(403)

    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], media["filename"])
    if os.path.exists(file_path):
        os.remove(file_path)
    delete_media(media_id)
    log_action("delete", user_id=session["user_id"], media_id=media_id)
    return jsonify({"success": True})


@gallery_bp.route("/verify", methods=["GET", "POST"])
@login_required
def verify():
    """Watermark verification tool — upload a file to extract its watermark."""
    result = None
    if request.method == "POST":
        if "file" not in request.files:
            return render_template("watermark_verify.html", error="No file uploaded")
        f = request.files["file"]
        tmp_path = os.path.join(current_app.config["UPLOAD_FOLDER"], f"verify_{f.filename}")
        f.save(tmp_path)
        try:
            ext = f.filename.rsplit(".", 1)[-1].lower()
            if ext in {"mp4", "webm", "mov"}:
                result = extract_watermark_video(tmp_path)
            else:
                result = extract_watermark_image(tmp_path)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        if result is None:
            result = "No watermark found or watermark is corrupt."
    return render_template("watermark_verify.html", result=result)


# ── Protected File Serving ────────────────────────────────────────────────────

@gallery_bp.route("/media/<filename>")
@login_required
def serve_media(filename):
    """
    Serve media files only to the authenticated owner.
    Files are NOT in /static — they live in the uploads/ directory.
    """
    user_id = session["user_id"]
    # Find the media record by filename
    from models import get_db
    media = get_db().execute(
        "SELECT * FROM media WHERE filename = ?", (filename,)
    ).fetchone()

    if not media:
        abort(404)

    # Allow owner or admin
    if media["owner_id"] != user_id and session.get("role") != "admin":
        abort(403)

    log_action("view", user_id=user_id, media_id=media["id"])
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
