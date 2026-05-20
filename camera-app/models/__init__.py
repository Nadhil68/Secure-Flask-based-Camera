"""
models/__init__.py — Database connection management.
Uses Flask's `g` object for per-request connections.
"""
import sqlite3
import os
from flask import g, current_app


def get_db():
    """Return the database connection for the current request context."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE_PATH"],
            detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close database connection at the end of a request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Create all tables from schema.sql (idempotent — uses IF NOT EXISTS)."""
    schema_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "database", "schema.sql"
    )
    conn = sqlite3.connect(app.config["DATABASE_PATH"])
    conn.execute("PRAGMA foreign_keys = ON")
    with open(schema_path, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def init_app(app):
    """Register teardown handler with the Flask app."""
    app.teardown_appcontext(close_db)
