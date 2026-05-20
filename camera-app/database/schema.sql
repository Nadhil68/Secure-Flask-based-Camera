-- Secure Camera & Media Control System — SQLite3 Schema
PRAGMA foreign_keys = ON;

-- ── Users ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    UNIQUE NOT NULL,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'user',   -- 'user' | 'admin'
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── Media ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS media (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id       INTEGER NOT NULL,
    filename       TEXT    NOT NULL,        -- UUID-based server filename
    original_name  TEXT,                   -- Original client filename
    media_type     TEXT    NOT NULL,        -- 'image' | 'video'
    watermark_data TEXT,                   -- JSON {user_id, timestamp, media_uuid}
    file_size      INTEGER DEFAULT 0,      -- bytes
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ── Shares ────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS shares (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    media_id         INTEGER NOT NULL,
    shared_by        INTEGER NOT NULL,
    shared_to_email  TEXT    NOT NULL,
    token            TEXT    UNIQUE NOT NULL,    -- Recipient access token
    admin_token      TEXT    UNIQUE,             -- One-click admin approve/deny
    expiry           DATETIME NOT NULL,
    admin_approved   INTEGER DEFAULT 0,          -- 0=pending 1=approved 2=denied
    access_count     INTEGER DEFAULT 0,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (media_id)   REFERENCES media(id) ON DELETE CASCADE,
    FOREIGN KEY (shared_by)  REFERENCES users(id) ON DELETE CASCADE
);

-- ── Activity Logs ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,        -- NULL for unauthenticated
    media_id    INTEGER,
    action      TEXT    NOT NULL,
    ip_address  TEXT,
    user_agent  TEXT,
    extra_data  TEXT,           -- JSON for extra context
    timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ── Indices ───────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_media_owner     ON media(owner_id);
CREATE INDEX IF NOT EXISTS idx_shares_token    ON shares(token);
CREATE INDEX IF NOT EXISTS idx_shares_media    ON shares(media_id);
CREATE INDEX IF NOT EXISTS idx_shares_pending  ON shares(admin_approved);
CREATE INDEX IF NOT EXISTS idx_logs_user       ON logs(user_id);
CREATE INDEX IF NOT EXISTS idx_logs_media      ON logs(media_id);
CREATE INDEX IF NOT EXISTS idx_logs_action     ON logs(action);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp  ON logs(timestamp);
