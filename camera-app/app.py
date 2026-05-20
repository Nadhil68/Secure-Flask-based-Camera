"""
app.py — Flask application factory and entry point.
"""
import os
from datetime import timedelta
from flask import Flask, render_template
from flask_mail import Mail

mail = Mail()


def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")
    app.permanent_session_lifetime = timedelta(days=7)

    # ── Extensions ──────────────────────────────────────────────────────────
    mail.init_app(app)

    # ── Database ────────────────────────────────────────────────────────────
    from models import init_db, init_app as db_init_app
    db_init_app(app)
    init_db(app)

    # Ensure upload directory exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # ── Blueprints ──────────────────────────────────────────────────────────
    from routes.auth import auth_bp
    from routes.camera import camera_bp
    from routes.gallery import gallery_bp
    from routes.share import share_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(camera_bp)
    app.register_blueprint(gallery_bp)
    app.register_blueprint(share_bp)
    app.register_blueprint(admin_bp)

    # ── Error Handlers ──────────────────────────────────────────────────────
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(410)
    def gone(e):
        return render_template("errors/410.html"), 410

    @app.errorhandler(413)
    def too_large(e):
        return render_template("errors/413.html"), 413

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True, host="0.0.0.0", port=5000)
