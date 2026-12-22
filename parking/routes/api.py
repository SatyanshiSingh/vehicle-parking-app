"""Read-only JSON API. It uses the same login session as the website."""
from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required

from ..extensions import db
from ..models import ParkingLot, ParkingSpot
from ..services import bookings, lots, summaries
from .access import admin_required

bp = Blueprint("api", __name__, url_prefix="/api")


def lot_json(lot):
    return {
        "id": lot.id,
        "prime_location_name": lot.prime_location_name,
        "address": lot.address,
        "pin_code": lot.pin_code,
        "price_per_hour": lot.price_per_hour,
        "maximum_number_of_spots": lot.maximum_number_of_spots,
        "available_spots": lot.available_count,
    }


@bp.get("/lots")
@login_required
def list_lots():
    term = request.args.get("q", "").strip()
    return jsonify([lot_json(lot) for lot in bookings.search_lots(term)])


@bp.get("/lots/<int:lot_id>")
@login_required
def show_lot(lot_id):
    return jsonify(lot_json(lots.get_lot(lot_id)))


@bp.get("/spots")
@admin_required
def list_spots():
    query = (
        db.select(ParkingSpot)
        .join(ParkingLot)
        .where(ParkingSpot.is_active, ParkingLot.is_active)
        .order_by(ParkingSpot.lot_id, ParkingSpot.number)
    )
    if "lot_id" in request.args:
        lot_id = request.args.get("lot_id", type=int)
        if lot_id is None:
            abort(400, "lot_id must be a number.")
        query = query.where(ParkingSpot.lot_id == lot_id)
    if "status" in request.args:
        if request.args["status"] not in ("A", "R", "O"):
            abort(400, "status must be A, R or O.")
        query = query.where(ParkingSpot.status == request.args["status"])
    return jsonify([
        {"id": s.id, "lot_id": s.lot_id, "number": s.number, "status": s.status}
        for s in db.session.scalars(query)
    ])


@bp.get("/summary")
@login_required
def summary():
    if current_user.is_admin:
        return jsonify(summaries.for_admin())
    return jsonify(summaries.for_user(current_user))
