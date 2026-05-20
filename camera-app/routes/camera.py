"""
routes/camera.py — Camera capture and video upload endpoints.
"""
import os
import uuid
from flask import (Blueprint, render_template, request, jsonify,
                   session, current_app)
from werkzeug.utils import secure_filename

from utils.security import login_required
from utils.watermark import (embed_watermark_image, embed_watermark_video,
                              make_watermark_payload)
from utils.activity import log_action
from models.media import create_media

camera_bp = Blueprint("camera", __name__, url_prefix="/camera")


def _upload_dir():
    path = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(path, exist_ok=True)
    return path


@camera_bp.route("/")
@login_required
def camera():
    return render_template("camera.html")


@camera_bp.route("/capture", methods=["POST"])
@login_required
def capture():
    """Receive a photo blob from the browser, watermark it, and save."""
    if "photo" not in request.files:
        return jsonify({"error": "No photo file received"}), 400

    file = request.files["photo"]
    media_uuid = str(uuid.uuid4())
    user_id = session["user_id"]

    # Save temp copy
    tmp_name = f"tmp_{media_uuid}.jpg"
    tmp_path = os.path.join(_upload_dir(), tmp_name)
    file.save(tmp_path)

    # Final filename is always PNG (LSB-safe)
    final_name = f"{media_uuid}.png"
    final_path = os.path.join(_upload_dir(), final_name)

    watermark_data = make_watermark_payload(user_id, media_uuid)
    success = embed_watermark_image(tmp_path, watermark_data, final_path)
    os.remove(tmp_path)

    if not success:
        return jsonify({"error": "Image too small to embed watermark"}), 422

    file_size = os.path.getsize(final_path)
    media_id = create_media(
        owner_id=user_id,
        filename=final_name,
        original_name=file.filename or "capture.png",
        media_type="image",
        watermark_data=watermark_data,
        file_size=file_size,
    )
    log_action("upload", user_id=user_id, media_id=media_id,
               extra_data={"type": "image", "uuid": media_uuid})

    return jsonify({"success": True, "media_id": media_id, "filename": final_name})


@camera_bp.route("/upload-video", methods=["POST"])
@login_required
def upload_video():
    """Receive a recorded video blob, watermark it, and save."""
    if "video" not in request.files:
        return jsonify({"error": "No video file received"}), 400

    file = request.files["video"]
    media_uuid = str(uuid.uuid4())
    user_id = session["user_id"]

    ext = "webm"  # MediaRecorder default
    tmp_name = f"tmp_{media_uuid}.{ext}"
    tmp_path = os.path.join(_upload_dir(), tmp_name)
    file.save(tmp_path)

    final_name = f"{media_uuid}.{ext}"
    final_path = os.path.join(_upload_dir(), final_name)

    watermark_data = make_watermark_payload(user_id, media_uuid)
    embed_watermark_video(tmp_path, watermark_data, final_path)
    if os.path.exists(tmp_path) and tmp_path != final_path:
        os.remove(tmp_path)

    file_size = os.path.getsize(final_path)
    media_id = create_media(
        owner_id=user_id,
        filename=final_name,
        original_name=file.filename or "recording.webm",
        media_type="video",
        watermark_data=watermark_data,
        file_size=file_size,
    )
    log_action("upload", user_id=user_id, media_id=media_id,
               extra_data={"type": "video", "uuid": media_uuid})

    return jsonify({"success": True, "media_id": media_id, "filename": final_name})
