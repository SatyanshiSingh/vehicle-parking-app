from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import ParkingSpot, Reservation, User
from .bookings import like, search_lots


def search(kind, term):
    """Admin search. `kind` is 'location', 'vehicle' or 'user'."""
    if not term:
        return []
    if kind == "location":
        return search_lots(term)
    pattern = like(term)
    if kind == "vehicle":
        plate = like(term.upper().replace(" ", "").replace("-", ""))
        return db.session.scalars(
            db.select(Reservation)
            .where(Reservation.vehicle_number.like(plate, escape="\\"))
            .options(
                joinedload(Reservation.user),
                joinedload(Reservation.spot).joinedload(ParkingSpot.lot),
            )
            .order_by(Reservation.id.desc())
            .limit(100)
        ).all()
    matches = [
        User.full_name.ilike(pattern, escape="\\"),
        User.email.ilike(pattern, escape="\\"),
    ]
    if term.isascii() and term.isdigit() and len(term) < 10:
        matches.append(User.id == int(term))
    return db.session.scalars(
        db.select(User).where(User.role == "user", or_(*matches)).order_by(User.id)
    ).all()
