from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..services import accounts, demo
from ..services.validation import FormError

bp = Blueprint("auth", __name__)


def home_url():
    return url_for("admin.dashboard" if current_user.is_admin else "user.dashboard")


@bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(home_url())
    return redirect(url_for("auth.login"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(home_url())
    # The card only changes what the page shows. The account decides what you can open.
    role = "admin" if request.args.get("as") == "admin" else "driver"
    drivers = demo.drivers() if role == "driver" else []
    picked = next((d for d in drivers if d.id == request.args.get("demo", type=int)), None)
    page = {"role": role, "drivers": drivers, "picked": picked}
    if request.method == "POST":
        user = accounts.authenticate(
            request.form.get("email", ""), request.form.get("password", "")
        )
        if user:
            login_user(user)
            return redirect(home_url())
        flash("That email and password don't match an account.", "danger")
        return render_template("auth/login.html", values=request.form, **page), 401
    values = {}
    if role == "admin":
        values = demo.admin_login()
    elif picked:
        values = demo.login_for(picked, demo.DRIVER_PASSWORD)
    return render_template(
        "auth/login.html", values=values, filled="password" in values, **page
    )


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(home_url())
    if request.method == "POST":
        try:
            login_user(accounts.register(request.form))
        except FormError as error:
            return render_template(
                "auth/register.html", values=request.form, errors=error.errors
            ), 400
        flash("Your account is ready.", "success")
        return redirect(home_url())
    return render_template("auth/register.html", values={}, errors={})


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        try:
            accounts.update_profile(current_user, request.form)
        except FormError as error:
            return render_template(
                "auth/profile.html", values=request.form, errors=error.errors
            ), 400
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    values = {
        "full_name": current_user.full_name,
        "address": current_user.address,
        "pin_code": current_user.pin_code,
    }
    return render_template("auth/profile.html", values=values, errors={})
