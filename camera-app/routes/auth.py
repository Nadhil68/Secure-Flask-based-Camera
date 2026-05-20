"""
routes/auth.py — Register, Login, Logout.
"""
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, current_app)
from models.user import create_user, get_user_by_email, verify_password, email_exists
from utils.activity import log_action

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("gallery.gallery"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("gallery.gallery"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("auth/register.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("auth/register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("auth/register.html")

        if email_exists(email):
            flash("Email already registered.", "error")
            return render_template("auth/register.html")

        # First registered user matching ADMIN_EMAIL gets admin role
        role = "admin" if email == current_app.config.get("ADMIN_EMAIL", "").lower() else "user"
        user_id = create_user(email, password, role)

        session["user_id"] = user_id
        session["email"] = email
        session["role"] = role

        log_action("register", user_id=user_id, extra_data={"email": email, "role": role})
        flash("Account created successfully!", "success")
        return redirect(url_for("gallery.gallery"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("gallery.gallery"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        if not user or not verify_password(user, password):
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html")

        session.permanent = True
        session["user_id"] = user["id"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        log_action("login", user_id=user["id"], extra_data={"email": email})
        flash(f"Welcome back, {email}!", "success")

        next_page = request.args.get("next")
        return redirect(next_page or url_for("gallery.gallery"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    user_id = session.get("user_id")
    if user_id:
        log_action("logout", user_id=user_id)
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
