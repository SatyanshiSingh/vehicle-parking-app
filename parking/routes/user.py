from flask import Blueprint, render_template

from .access import user_required

bp = Blueprint("user", __name__, url_prefix="/my")


@bp.get("/")
@user_required
def dashboard():
    return render_template("user/dashboard.html")
