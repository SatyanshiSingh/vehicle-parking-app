import pytest
from sqlalchemy.exc import IntegrityError

from parking.extensions import db
from parking.models import ParkingLot, ParkingSpot, Reservation, User
from parking.services.setup import init_database


def test_admin_is_seeded_once(app):
    init_database()
    admins = db.session.scalars(db.select(User).filter_by(role="admin")).all()
    assert len(admins) == 1
    assert admins[0].check_password("admin123")
    assert admins[0].password_hash != "admin123"


def test_database_refuses_two_open_bookings_for_one_spot(app):
    lot = ParkingLot(
        prime_location_name="Dadar", address="Road", pin_code="400014",
        price_per_hour=20, maximum_number_of_spots=1,
    )
    spot = ParkingSpot(lot=lot, number=1)
    user = db.session.scalar(db.select(User))
    db.session.add_all([lot, spot])
    db.session.flush()

    def book(vehicle, status):
        db.session.add(Reservation(
            spot_id=spot.id, user_id=user.id, vehicle_number=vehicle,
            status=status, price_per_hour=20,
        ))
        db.session.flush()

    book("MH01AA0001", "released")
    book("MH01AA0002", "reserved")
    with pytest.raises(IntegrityError):
        book("MH01AA0003", "parked")


def test_foreign_keys_are_enforced(app):
    db.session.add(ParkingSpot(lot_id=999, number=1))
    with pytest.raises(IntegrityError):
        db.session.flush()
