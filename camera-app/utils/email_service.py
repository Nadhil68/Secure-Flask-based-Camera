"""
utils/email_service.py — Flask-Mail wrappers for all application emails.
All functions are no-ops when MAIL_USERNAME is not configured.
"""
from flask import current_app
from flask_mail import Message


def _get_mail():
    """Retrieve the Flask-Mail extension from the app context."""
    from app import mail
    return mail


def _send(subject: str, recipients: list, html: str):
    """Internal send helper. Silently skips if mail is not configured."""
    if not current_app.config.get("MAIL_USERNAME"):
        current_app.logger.warning("Mail not configured — skipping email: %s", subject)
        return
    try:
        msg = Message(subject=subject, recipients=recipients, html=html)
        _get_mail().send(msg)
    except Exception as exc:
        current_app.logger.error("Failed to send email '%s': %s", subject, exc)


# ── Email Templates ────────────────────────────────────────────────────────────

def send_share_request_to_admin(share, media, sender_email: str, approve_url: str, deny_url: str):
    """Notify admin that a user wants to share media — requires approval."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#6366f1">📤 New Share Request</h2>
      <p><b>{sender_email}</b> wants to share <b>{media['original_name']}</b>
         with <b>{share['shared_to_email']}</b>.</p>
      <p>Please approve or deny this request:</p>
      <a href="{approve_url}"
         style="background:#10b981;color:#fff;padding:10px 20px;border-radius:6px;text-decoration:none;margin-right:10px">
        ✅ Approve
      </a>
      <a href="{deny_url}"
         style="background:#ef4444;color:#fff;padding:10px 20px;border-radius:6px;text-decoration:none">
        ❌ Deny
      </a>
      <hr style="margin-top:30px">
      <small style="color:#666">Secure Camera & Media Control System</small>
    </div>"""
    admin_email = current_app.config.get("ADMIN_EMAIL", "")
    if admin_email:
        _send("Share Request Awaiting Approval", [admin_email], html)


def send_share_link_to_recipient(shared_to_email: str, sender_email: str,
                                  media_name: str, share_url: str, expiry_str: str):
    """Send approved share link to the recipient."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#6366f1">🔗 Media Shared With You</h2>
      <p><b>{sender_email}</b> has shared <b>{media_name}</b> with you.</p>
      <p>This link expires on <b>{expiry_str}</b>.</p>
      <a href="{share_url}"
         style="background:#6366f1;color:#fff;padding:12px 24px;border-radius:6px;text-decoration:none;display:inline-block;margin-top:10px">
        View Media
      </a>
      <hr style="margin-top:30px">
      <small style="color:#888">⚠️ This link is personal. Do not share it further.
      Accessing this media creates an audit trail.</small>
    </div>"""
    _send(f"{sender_email} shared a file with you", [shared_to_email], html)


def send_share_denied_to_user(user_email: str, media_name: str, shared_to_email: str):
    """Notify the share requester that admin denied their request."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#ef4444">❌ Share Request Denied</h2>
      <p>Your request to share <b>{media_name}</b> with <b>{shared_to_email}</b>
         was denied by the administrator.</p>
      <p>Please contact your administrator for more information.</p>
    </div>"""
    _send("Your share request was denied", [user_email], html)


def send_first_access_alert(owner_email: str, media_name: str, accessor_email: str,
                             ip: str, timestamp: str):
    """Alert media owner that someone accessed their shared media for the first time."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#f59e0b">👁 First Access Alert</h2>
      <p>Your media <b>{media_name}</b> was accessed for the first time.</p>
      <ul>
        <li><b>Accessor:</b> {accessor_email}</li>
        <li><b>IP Address:</b> {ip}</li>
        <li><b>Time:</b> {timestamp}</li>
      </ul>
    </div>"""
    _send(f"First access alert — {media_name}", [owner_email], html)


def send_new_device_alert(owner_email: str, media_name: str, ip: str, user_agent: str):
    """Alert owner when media is accessed from a new IP/device."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#ef4444">🚨 New Device Access Alert</h2>
      <p>Your media <b>{media_name}</b> was accessed from a <b>new device or IP</b>.</p>
      <ul>
        <li><b>IP:</b> {ip}</li>
        <li><b>Device:</b> {user_agent[:120]}</li>
      </ul>
      <p>If this was not you, please review your share links.</p>
    </div>"""
    _send(f"New device alert — {media_name}", [owner_email], html)


def send_reshare_alert(owner_email: str, media_name: str, reshared_to: str):
    """Notify owner when their media is shared again."""
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2 style="color:#6366f1">🔄 Reshare Event</h2>
      <p>Your media <b>{media_name}</b> was shared again to <b>{reshared_to}</b>.</p>
    </div>"""
    _send(f"Reshare event — {media_name}", [owner_email], html)
