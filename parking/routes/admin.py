from flask import Blueprint, render_template

from .access import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/")
@admin_required
def dashboard():
    return render_template("admin/dashboard.html")
