from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import ParkingLot, ParkingSpot, Reservation, utcnow
from .billing import billed_hours
from .lots import active_lots


def for_admin():
    """Revenue for every lot that earned money, and spot use for lots still open."""
    revenue = db.session.execute(
        db.select(
            ParkingLot.prime_location_name,
            ParkingLot.is_active,
            func.sum(Reservation.total_cost),
        )
        .join(ParkingSpot, ParkingSpot.lot_id == ParkingLot.id)
        .join(Reservation, Reservation.spot_id == ParkingSpot.id)
        .where(Reservation.status == Reservation.RELEASED)
        .group_by(ParkingLot.id)
        .order_by(func.sum(Reservation.total_cost).desc())
    ).all()

    def count(lot, status):
        return sum(spot.status == status for spot in lot.spots)

    spots = [
        {
            "lot": lot.prime_location_name,
            "available": count(lot, ParkingSpot.AVAILABLE),
            "reserved": count(lot, ParkingSpot.RESERVED),
            "occupied": count(lot, ParkingSpot.OCCUPIED),
        }
        for lot in active_lots()
    ]
    return {
        "total_revenue": sum(row[2] for row in revenue),
        "revenue": [
            {"lot": name if active else f"{name} (deleted)", "amount": amount}
            for name, active, amount in revenue
        ],
        "spots": spots,
        "daily": daily_revenue(),
    }


def daily_revenue(days=14):
    """Money taken on each of the last few days, by the day the vehicle left."""
    today = datetime.now().date()
    amounts = {today - timedelta(days=ago): 0 for ago in range(days - 1, -1, -1)}
    visits = db.session.execute(
        db.select(Reservation.leaving_timestamp, Reservation.total_cost).where(
            Reservation.status == Reservation.RELEASED,
            Reservation.leaving_timestamp >= utcnow() - timedelta(days=days),
        )
    )
    for left, cost in visits:
        day = left.replace(tzinfo=timezone.utc).astimezone().date()
        if day in amounts:
            amounts[day] += cost
    return [{"day": day.isoformat(), "amount": cost} for day, cost in amounts.items()]


def recent_bookings(limit=8):
    """The newest bookings from every user."""
    return db.session.scalars(
        db.select(Reservation)
        .options(
            joinedload(Reservation.user),
            joinedload(Reservation.spot).joinedload(ParkingSpot.lot),
        )
        .order_by(Reservation.id.desc())
        .limit(limit)
    ).all()


def for_user(user):
    """Finished visits, hours and spending, grouped by lot."""
    rows = db.session.execute(
        db.select(Reservation, ParkingLot)
        .join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)
        .join(ParkingLot, ParkingSpot.lot_id == ParkingLot.id)
        .where(
            Reservation.user_id == user.id,
            Reservation.status == Reservation.RELEASED,
        )
    ).all()
    by_lot = {}
    for booking, lot in rows:
        entry = by_lot.setdefault(
            lot.id,
            {"lot": lot.prime_location_name, "visits": 0, "hours": 0, "spent": 0},
        )
        entry["visits"] += 1
        entry["hours"] += billed_hours(
            booking.parking_timestamp, booking.leaving_timestamp
        )
        entry["spent"] += booking.total_cost
    lots = sorted(by_lot.values(), key=lambda entry: -entry["spent"])
    return {
        "visits": sum(entry["visits"] for entry in lots),
        "hours": sum(entry["hours"] for entry in lots),
        "spent": sum(entry["spent"] for entry in lots),
        "lots": lots,
    }
