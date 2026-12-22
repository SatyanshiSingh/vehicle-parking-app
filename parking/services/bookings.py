from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, selectinload

from ..extensions import db
from ..models import ParkingLot, ParkingSpot, Reservation, utcnow
from . import billing, validation


class BookingError(Exception):
    """The booking can't be made or changed. The message is shown to the user."""


def like(term):
    """A LIKE pattern matching this text anywhere, with wildcards escaped."""
    for character in "\\%_":
        term = term.replace(character, "\\" + character)
    return f"%{term}%"


def search_lots(term):
    """Active lots whose location, address or pin code contains the search text."""
    query = (
        db.select(ParkingLot)
        .filter_by(is_active=True)
        .options(selectinload(ParkingLot.all_spots))
        .order_by(ParkingLot.prime_location_name, ParkingLot.id)
    )
    if term:
        pattern = like(term)
        query = query.where(or_(
            ParkingLot.prime_location_name.ilike(pattern, escape="\\"),
            ParkingLot.address.ilike(pattern, escape="\\"),
            ParkingLot.pin_code.like(pattern, escape="\\"),
        ))
    return db.session.scalars(query).all()


def history(user):
    return db.session.scalars(
        db.select(Reservation)
        .filter_by(user_id=user.id)
        .options(joinedload(Reservation.spot).joinedload(ParkingSpot.lot))
        .order_by(Reservation.id.desc())
    ).all()


def get_booking(user, booking_id):
    return db.first_or_404(
        db.select(Reservation).filter_by(id=booking_id, user_id=user.id)
    )


def book(user, lot, form):
    """Reserve the lowest-numbered free spot in the lot."""
    vehicle = validation.vehicle_number(form)
    lot_id, price, user_id = lot.id, lot.price_per_hour, user.id
    while spot_id := _first_free_spot(lot_id):
        # Someone else may take the spot between finding and claiming it.
        if not _move_spot(spot_id, ParkingSpot.AVAILABLE, ParkingSpot.RESERVED):
            db.session.rollback()
            continue
        booking = Reservation(
            spot_id=spot_id, user_id=user_id, vehicle_number=vehicle,
            price_per_hour=price,
        )
        db.session.add(booking)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise BookingError(f"{vehicle} already has an open booking.")
        return booking
    raise BookingError("This lot is full. Try another one.")


def park(booking):
    _move_booking(booking, Reservation.RESERVED, Reservation.PARKED,
                  parking_timestamp=utcnow())
    _move_spot(booking.spot_id, ParkingSpot.RESERVED, ParkingSpot.OCCUPIED)
    db.session.commit()


def cancel(booking):
    _move_booking(booking, Reservation.RESERVED, Reservation.CANCELLED)
    _move_spot(booking.spot_id, ParkingSpot.RESERVED, ParkingSpot.AVAILABLE)
    db.session.commit()


def release(booking):
    now = utcnow()
    _move_booking(booking, Reservation.PARKED, Reservation.RELEASED,
                  leaving_timestamp=now, total_cost=billing.cost(booking, now))
    _move_spot(booking.spot_id, ParkingSpot.OCCUPIED, ParkingSpot.AVAILABLE)
    db.session.commit()


def _first_free_spot(lot_id):
    return db.session.scalar(
        db.select(ParkingSpot.id)
        .join(ParkingLot)
        .where(
            ParkingLot.id == lot_id,
            ParkingLot.is_active,
            ParkingSpot.is_active,
            ParkingSpot.status == ParkingSpot.AVAILABLE,
        )
        .order_by(ParkingSpot.number)
        .limit(1)
    )


def _move_spot(spot_id, old, new):
    """Change a spot's status only if it still has the old one."""
    result = db.session.execute(
        db.update(ParkingSpot)
        .where(
            ParkingSpot.id == spot_id,
            ParkingSpot.is_active,
            ParkingSpot.status == old,
        )
        .values(status=new)
    )
    return result.rowcount == 1


def _move_booking(booking, old, new, **values):
    """Same check for bookings, so a double click can't release a spot twice."""
    result = db.session.execute(
        db.update(Reservation)
        .where(Reservation.id == booking.id, Reservation.status == old)
        .values(status=new, **values)
    )
    if result.rowcount != 1:
        db.session.rollback()
        raise BookingError("This booking has already changed. Check its latest status.")
