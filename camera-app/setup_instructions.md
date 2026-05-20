# Secure Camera & Media Control System — Setup Guide

## Prerequisites
- Python 3.10 or higher
- pip
- (Optional) ffmpeg installed on PATH for video watermarking

---

## Step 1 — Clone / Extract the Project

```
cd camera-app
```

---

## Step 2 — Create a Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

---

## Step 3 — Install Python Dependencies

```bash
pip install -r requirements.txt
```

---

## Step 4 — Configure Environment Variables

```bash
# Copy the template
copy .env.example .env       # Windows
cp .env.example .env         # macOS / Linux
```

Edit `.env` and fill in:

| Variable | Description |
|---|---|
| `SECRET_KEY` | Random secret string (use `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `MAIL_USERNAME` | Your Gmail address |
| `MAIL_PASSWORD` | Gmail App Password (not your real password — [create one here](https://myaccount.google.com/apppasswords)) |
| `MAIL_DEFAULT_SENDER` | Same as `MAIL_USERNAME` |
| `ADMIN_EMAIL` | Email address that receives share-request notifications |
| `APP_URL` | Your server URL (e.g. `http://localhost:5000`) |

> **Email is optional.** If `MAIL_USERNAME` is left blank, the app runs without sending emails — all functionality still works, emails are just skipped.

---

## Step 5 — (Optional) Install ffmpeg for Video Watermarking

### Windows
```
winget install ffmpeg
```
or download from https://ffmpeg.org/download.html and add to PATH.

### macOS
```
brew install ffmpeg
```

### Linux
```
sudo apt install ffmpeg
```

> Without ffmpeg, video files are saved as-is and the watermark is stored only in the database.

---

## Step 6 — Run the Application

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Step 7 — Create Your First Admin Account

1. Register with the **exact email** you set as `ADMIN_EMAIL` in `.env`.
   That account is automatically granted the `admin` role.
2. All other registrations receive the `user` role.

---

## Project Structure

```
camera-app/
├── app.py                # Entry point
├── config.py             # Configuration
├── requirements.txt
├── .env                  # Your secrets (never commit this)
├── database/
│   └── schema.sql        # SQLite schema
├── models/               # Database layer
├── routes/               # Flask blueprints
├── utils/                # Watermarking, email, security, logging
├── static/
│   ├── css/style.css
│   └── js/
└── templates/            # Jinja2 HTML templates
```

---

## Feature Walkthrough

### Camera
- Visit **/camera** → click **Start Camera** → grant browser permissions
- Switch between **Photo** and **Video** modes
- Preview before saving; discard if not happy
- **Save & Watermark** embeds your user ID + timestamp invisibly

### Gallery
- All your captured media at **/gallery**
- Click a thumbnail to open in the lightbox
- 🔗 Share icon → enter recipient email → submit for admin approval
- 🗑 Delete removes from server

### Sharing Flow
1. User submits share request → admin receives approval email
2. Admin clicks **Approve** in email (or via dashboard) → recipient receives secure link
3. Recipient visits link → access is logged; owner receives first-access alert
4. Link auto-expires (default 24 hours)

### Watermark Verification
- Visit **/gallery/verify** → upload any image or video
- The app extracts and displays embedded watermark metadata

### Admin Dashboard
- Visit **/admin** (admin role required)
- Approve/deny pending shares
- Browse logs with action filters and live search
- View all media, users, and share records

---

## Security Limitations (Documented)

| Claim | Reality |
|---|---|
| Invisible watermarks | ✅ Embedded in image pixels (LSB) or video metadata |
| Prevents screenshots | ❌ Cannot stop OS-level screen capture |
| Prevents redistribution | ❌ Cannot DRM-protect files |
| Provides traceability | ✅ Watermark ties file back to original owner + timestamp |
| Expiring share links | ✅ Token-based, time-limited URLs |
| Access logging | ✅ IP, device, time, action all logged |
| New-device alerts | ✅ Compares IP/UA against previous accesses |

---

## Running in Production

1. Set `DEBUG=False` in your environment or modify `app.py`
2. Use a proper WSGI server: `pip install gunicorn && gunicorn app:create_app()`
3. Put behind Nginx with HTTPS
4. Set a strong `SECRET_KEY`
5. Restrict the `uploads/` directory to application access only

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Camera not working | Browser requires HTTPS (or localhost) for `getUserMedia` |
| Emails not sending | Check `MAIL_PASSWORD` is a Gmail App Password, not your account password |
| `ModuleNotFoundError` | Make sure virtual environment is activated and `pip install -r requirements.txt` ran |
| Video watermark missing | Install ffmpeg and ensure it's on PATH |
| Admin panel shows 403 | Register with the email matching `ADMIN_EMAIL` in `.env` |
