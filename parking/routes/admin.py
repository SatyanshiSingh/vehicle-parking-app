from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..extensions import db
from ..models import User
from ..services import billing, lots, summaries
from ..services.search import search as run_search
from ..services.validation import FormError
from .access import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/")
@admin_required
def dashboard():
    return render_template(
        "admin/dashboard.html",
        data=summaries.for_admin(),
        bookings=summaries.recent_bookings(),
        user_count=db.session.scalar(
            db.select(db.func.count(User.id)).filter_by(role="user")
        ),
    )


@bp.get("/lots")
@admin_required
def all_lots():
    return render_template("admin/lots.html", lots=lots.active_lots())


@bp.route("/lots/new", methods=["GET", "POST"])
@admin_required
def new_lot():
    values, errors = {}, {}
    if request.method == "POST":
        try:
            lot = lots.create_lot(request.form)
        except FormError as error:
            values, errors = request.form, error.errors
        else:
            flash(f"{lot.prime_location_name} added.", "success")
            return redirect(url_for("admin.all_lots"))
    page = render_template("admin/lot_form.html", lot=None, values=values, errors=errors)
    return page, 400 if errors else 200


@bp.route("/lots/<int:lot_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_lot(lot_id):
    lot = lots.get_lot(lot_id)
    values, errors = {
        "prime_location_name": lot.prime_location_name,
        "address": lot.address,
        "pin_code": lot.pin_code,
        "price_per_hour": lot.price_per_hour,
        "maximum_number_of_spots": lot.maximum_number_of_spots,
    }, {}
    if request.method == "POST":
        try:
            lots.update_lot(lot, request.form)
        except FormError as error:
            values, errors = request.form, error.errors
        else:
            flash(f"{lot.prime_location_name} updated.", "success")
            return redirect(url_for("admin.all_lots"))
    page = render_template("admin/lot_form.html", lot=lot, values=values, errors=errors)
    return page, 400 if errors else 200


@bp.route("/lots/<int:lot_id>/delete", methods=["GET", "POST"])
@admin_required
def delete_lot(lot_id):
    lot = lots.get_lot(lot_id)
    if request.method == "POST":
        name = lot.prime_location_name
        try:
            lots.delete_lot(lot)
            flash(f"{name} deleted.", "success")
        except lots.LotError as error:
            flash(str(error), "danger")
        return redirect(url_for("admin.all_lots"))
    return render_template("admin/lot_delete.html", lot=lot)


@bp.get("/spots/<int:spot_id>")
@admin_required
def spot(spot_id):
    spot = lots.get_spot(spot_id)
    booking = spot.open_reservation
    return render_template(
        "admin/spot.html",
        spot=spot,
        booking=booking,
        cost=billing.cost(booking) if booking else None,
    )


@bp.post("/spots/<int:spot_id>/delete")
@admin_required
def delete_spot(spot_id):
    spot = lots.get_spot(spot_id)
    try:
        lots.delete_spot(spot)
        flash(f"Spot {spot.number} deleted.", "success")
    except lots.LotError as error:
        flash(str(error), "danger")
    return redirect(url_for("admin.all_lots"))


@bp.get("/users")
@admin_required
def users():
    people = db.session.scalars(
        db.select(User).filter_by(role="user").order_by(User.id)
    ).all()
    return render_template("admin/users.html", users=people)


@bp.get("/search")
@admin_required
def search():
    kind = request.args.get("by", "location")
    if kind not in ("location", "vehicle", "user"):
        kind = "location"
    term = request.args.get("q", "").strip()
    return render_template(
        "admin/search.html", kind=kind, term=term, results=run_search(kind, term)
    )


@bp.get("/summary")
@admin_required
def summary():
    return render_template("admin/summary.html", data=summaries.for_admin())
