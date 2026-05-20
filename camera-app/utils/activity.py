"""
utils/activity.py — Centralised activity logging and alert helpers.
"""
from flask import request
from models.log import create_log, get_previous_ips_for_media
from utils.security import get_client_ip


def log_action(action: str, user_id=None, media_id=None, extra_data=None):
    """
    Write an entry to the logs table.

    Parameters
    ----------
    action     : str   — one of: upload, view, share, download, share_access,
                                  login, register, admin_approve, admin_deny
    user_id    : int   — logged-in user (None for anonymous)
    media_id   : int   — associated media item (optional)
    extra_data : dict  — any additional JSON-serialisable context
    """
    create_log(
        action=action,
        user_id=user_id,
        media_id=media_id,
        ip_address=get_client_ip(),
        user_agent=request.headers.get("User-Agent", "")[:512],
        extra_data=extra_data,
    )


def is_new_device(media_id: int) -> bool:
    """
    Return True if the current request's IP/UA combo has never accessed
    this media before (used to trigger new-device alerts).
    """
    known = get_previous_ips_for_media(media_id)
    current = (get_client_ip(), request.headers.get("User-Agent", "")[:512])
    return current not in known
