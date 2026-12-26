from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..models import Reservation, utcnow
from ..services import billing, bookings, lots, summaries
from ..services.validation import FormError
from .access import user_required

bp = Blueprint("user", __name__, url_prefix="/my")


@bp.get("/")
@user_required
def dashboard():
    term = request.args.get("q", "").strip()
    records = bookings.history(current_user)
    open_bookings = [r for r in records if r.is_open]
    return render_template(
        "user/dashboard.html",
        term=term,
        lots=bookings.search_lots(term),
        open_bookings=open_bookings,
        costs={r.id: billing.cost(r) for r in open_bookings},
        totals=summaries.for_user(current_user),
        past_bookings=[r for r in records if not r.is_open],
    )


@bp.route("/lots/<int:lot_id>/book", methods=["GET", "POST"])
@user_required
def book(lot_id):
    lot = lots.get_lot(lot_id)
    errors = {}
    if request.method == "POST":
        try:
            booking = bookings.book(current_user, lot, request.form)
        except FormError as error:
            errors = error.errors
        except bookings.BookingError as error:
            errors = {"vehicle_number": str(error)}
        else:
            flash(
                f"Spot {booking.spot.number} at {booking.spot.lot.prime_location_name} "
                "is yours. Mark it as parked when you arrive.", "success",
            )
            return redirect(url_for("user.dashboard"))
    page = render_template("user/book.html", lot=lot, values=request.form, errors=errors)
    return page, 400 if errors else 200


@bp.post("/bookings/<int:booking_id>/park")
@user_required
def park(booking_id):
    return change(booking_id, bookings.park, "Parked. The clock is running.")


@bp.post("/bookings/<int:booking_id>/cancel")
@user_required
def cancel(booking_id):
    return change(booking_id, bookings.cancel, "Booking cancelled. Nothing to pay.")


@bp.route("/bookings/<int:booking_id>/release", methods=["GET", "POST"])
@user_required
def release(booking_id):
    booking = bookings.get_booking(current_user, booking_id)
    if request.method == "POST":
        return change(booking_id, bookings.release, "Spot released.")
    if booking.status != Reservation.PARKED:
        flash("Only a parked vehicle can be released.", "warning")
        return redirect(url_for("user.dashboard"))
    now = utcnow()
    return render_template(
        "user/release.html",
        booking=booking,
        now=now,
        hours=billing.billed_hours(booking.parking_timestamp, now),
        cost=billing.cost(booking, now),
    )


@bp.get("/summary")
@user_required
def summary():
    return render_template("user/summary.html", data=summaries.for_user(current_user))


def change(booking_id, action, message):
    booking = bookings.get_booking(current_user, booking_id)
    try:
        action(booking)
    except bookings.BookingError as error:
        flash(str(error), "warning")
    else:
        if booking.total_cost is not None:
            message = f"{message} Total: ₹{booking.total_cost:,}."
        flash(message, "success")
    return redirect(url_for("user.dashboard"))
