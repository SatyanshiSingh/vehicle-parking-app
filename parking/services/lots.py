from sqlalchemy import func
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import ParkingLot, ParkingSpot
from . import validation
from .validation import FormError


class LotError(Exception):
    """A lot or spot can't be changed because a vehicle is using it."""


def active_lots():
    return db.session.scalars(
        db.select(ParkingLot)
        .filter_by(is_active=True)
        .options(selectinload(ParkingLot.all_spots))
        .order_by(ParkingLot.prime_location_name, ParkingLot.id)
    ).all()


def get_lot(lot_id):
    return db.first_or_404(db.select(ParkingLot).filter_by(id=lot_id, is_active=True))


def get_spot(spot_id):
    return db.first_or_404(db.select(ParkingSpot).filter_by(id=spot_id, is_active=True))


def create_lot(form):
    lot = ParkingLot(**validation.parking_lot(form))
    lot.all_spots = [
        ParkingSpot(number=number)
        for number in range(1, lot.maximum_number_of_spots + 1)
    ]
    db.session.add(lot)
    db.session.commit()
    return lot


def update_lot(lot, form):
    data = validation.parking_lot(form)
    change = data["maximum_number_of_spots"] - len(lot.spots)
    if change > 0:
        _add_spots(lot, change)
    elif change < 0:
        free = [s.id for s in lot.spots if s.status == ParkingSpot.AVAILABLE]
        to_remove = free[change:]
        if len(to_remove) < -change or not _retire(to_remove):
            db.session.rollback()
            in_use = lot.taken_count
            raise FormError({
                "maximum_number_of_spots": f"{in_use} spots are in use, "
                f"so the lot needs at least {in_use}."
            })
    for field, value in data.items():
        setattr(lot, field, value)
    db.session.commit()


def delete_lot(lot):
    if lot.taken_count or not _retire([spot.id for spot in lot.spots]):
        db.session.rollback()
        raise LotError("This lot has vehicles or bookings. Delete it once it's empty.")
    lot.is_active = False
    db.session.commit()


def delete_spot(spot):
    lot = spot.lot
    if len(lot.spots) == 1:
        raise LotError("This is the lot's only spot. Delete the lot instead.")
    if not _retire([spot.id]):
        db.session.rollback()
        raise LotError("This spot is in use, so it can't be deleted.")
    lot.maximum_number_of_spots = len(lot.spots)
    db.session.commit()


def _add_spots(lot, count):
    """Bring back removed spots first, then add new ones after the highest number."""
    removed = [spot for spot in lot.all_spots if not spot.is_active][:count]
    for spot in removed:
        spot.is_active = True
        spot.status = ParkingSpot.AVAILABLE
    highest = db.session.scalar(
        db.select(func.max(ParkingSpot.number)).filter_by(lot_id=lot.id)
    ) or 0
    for offset in range(1, count - len(removed) + 1):
        lot.all_spots.append(ParkingSpot(number=highest + offset))


def _retire(spot_ids):
    """Hide these spots, but only if all are still free.

    The check is part of the UPDATE, so a booking made a moment ago isn't lost.
    """
    result = db.session.execute(
        db.update(ParkingSpot)
        .where(
            ParkingSpot.id.in_(spot_ids),
            ParkingSpot.is_active,
            ParkingSpot.status == ParkingSpot.AVAILABLE,
        )
        .values(is_active=False)
    )
    db.session.expire_all()
    return result.rowcount == len(spot_ids)
