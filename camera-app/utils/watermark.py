"""
utils/watermark.py — Invisible watermarking for images (LSB steganography)
                     and video (metadata tagging via ffmpeg or DB-only fallback).

LIMITATIONS (documented):
  - LSB watermarks in JPEG images will be destroyed by JPEG re-compression.
    To preserve watermarks, images are stored as PNG internally.
  - Video watermarking via ffmpeg metadata is readable with standard tools
    but cannot survive re-encoding / format conversion.
  - Neither method prevents screen capture or redistribution.
    The system provides TRACEABILITY, not copy-prevention.
"""
from __future__ import annotations
import json
import struct
import subprocess
import shutil
import os
from datetime import datetime
from typing import Optional
from PIL import Image


# ── Image Watermarking (LSB Steganography) ────────────────────────────────────

def embed_watermark_image(input_path: str, watermark_data: dict, output_path: str) -> bool:
    """
    Embed `watermark_data` dict into `input_path` using LSB steganography.
    Output is always saved as PNG to prevent JPEG compression loss.

    Returns True on success, False if the image is too small for the payload.
    """
    img = Image.open(input_path).convert("RGB")
    payload = json.dumps(watermark_data, separators=(",", ":")).encode("utf-8")

    # Prefix with 4-byte big-endian length
    data = struct.pack(">I", len(payload)) + payload
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)

    pixels = list(img.getdata())
    if len(bits) > len(pixels) * 3:
        return False  # Image too small

    new_pixels = []
    bit_idx = 0
    for r, g, b in pixels:
        if bit_idx < len(bits):
            r = (r & 0xFE) | bits[bit_idx]; bit_idx += 1
        if bit_idx < len(bits):
            g = (g & 0xFE) | bits[bit_idx]; bit_idx += 1
        if bit_idx < len(bits):
            b = (b & 0xFE) | bits[bit_idx]; bit_idx += 1
        new_pixels.append((r, g, b))

    img.putdata(new_pixels)
    img.save(output_path, format="PNG")
    return True


def extract_watermark_image(image_path: str) -> Optional[dict]:
    """
    Attempt to extract an LSB watermark from an image.
    Returns the watermark dict on success, or None if not found / corrupt.
    """
    try:
        img = Image.open(image_path).convert("RGB")
        pixels = list(img.getdata())

        bits = []
        for r, g, b in pixels:
            bits.extend([r & 1, g & 1, b & 1])

        # Read 4-byte length header
        length = 0
        for bit in bits[:32]:
            length = (length << 1) | bit

        if length <= 0 or length > 100_000:
            return None

        payload_bits = bits[32: 32 + length * 8]
        if len(payload_bits) < length * 8:
            return None

        payload_bytes = bytearray()
        for i in range(0, len(payload_bits), 8):
            byte = 0
            for bit in payload_bits[i: i + 8]:
                byte = (byte << 1) | bit
            payload_bytes.append(byte)

        return json.loads(payload_bytes.decode("utf-8"))
    except Exception:
        return None


# ── Video Watermarking ────────────────────────────────────────────────────────

def embed_watermark_video(input_path: str, watermark_data: dict, output_path: str) -> bool:
    """
    Embed watermark into video metadata using ffmpeg.
    Falls back to copying the file if ffmpeg is not available.
    Returns True if ffmpeg was used, False if DB-only fallback was used.
    """
    if not shutil.which("ffmpeg"):
        # Fallback: copy file as-is; watermark stored in DB only
        import shutil as sh
        sh.copy2(input_path, output_path)
        return False

    comment = json.dumps(watermark_data, separators=(",", ":"))
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-metadata", f"comment={comment}",
        "-metadata", f"copyright=SecureCameraApp-{watermark_data.get('media_uuid', '')}",
        "-codec", "copy",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    return result.returncode == 0


def extract_watermark_video(video_path: str) -> Optional[dict]:
    """
    Extract watermark from video metadata using ffprobe.
    Returns dict on success, or None.
    """
    if not shutil.which("ffprobe"):
        return None
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        return None
    try:
        info = json.loads(result.stdout)
        comment = info.get("format", {}).get("tags", {}).get("comment", "")
        if comment:
            return json.loads(comment)
    except Exception:
        pass
    return None


# ── Unified Helper ─────────────────────────────────────────────────────────────

def make_watermark_payload(user_id: int, media_uuid: str) -> dict:
    """Build the standard watermark dict embedded in every media file."""
    return {
        "user_id": user_id,
        "media_uuid": media_uuid,
        "timestamp": datetime.utcnow().isoformat(),
        "system": "SecureCameraApp",
    }
