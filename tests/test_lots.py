import pytest
from helpers import login, lot_form, register

from parking.extensions import db
from parking.models import ParkingLot, ParkingSpot
from parking.services import lots
from parking.services.validation import FormError


def numbers(lot):
    return [spot.number for spot in lot.spots]


def test_creating_a_lot_creates_its_spots(ctx):
    lot = lots.create_lot(lot_form())
    assert numbers(lot) == [1, 2, 3]
    assert lot.available_count == 3


@pytest.mark.parametrize("bad", [
    {"price_per_hour": 0}, {"price_per_hour": "12.5"}, {"pin_code": "0123"},
    {"maximum_number_of_spots": -1}, {"maximum_number_of_spots": 501},
    {"prime_location_name": "   "},
])
def test_bad_lot_details_are_refused(ctx, bad):
    with pytest.raises(FormError) as error:
        lots.create_lot(lot_form(**bad))
    assert list(error.value.errors) == list(bad)


def test_shrinking_removes_free_spots_and_growing_restores_them(ctx):
    lot = lots.create_lot(lot_form())
    lot.spots[2].status = ParkingSpot.OCCUPIED
    db.session.commit()
    lots.update_lot(lot, lot_form(maximum_number_of_spots=1))
    assert numbers(lot) == [3]
    lots.update_lot(lot, lot_form(maximum_number_of_spots=5))
    assert numbers(lot) == [1, 2, 3, 4, 5]
    assert lot.spots[2].status == ParkingSpot.OCCUPIED


def test_cannot_shrink_below_spots_in_use(ctx):
    lot = lots.create_lot(lot_form())
    for spot in lot.spots[:2]:
        spot.status = ParkingSpot.OCCUPIED
    db.session.commit()
    with pytest.raises(FormError):
        lots.update_lot(lot, lot_form(maximum_number_of_spots=1, price_per_hour=99))
    assert len(lot.spots) == 3
    assert lot.price_per_hour == 20


def test_lot_is_deleted_only_when_empty(ctx):
    lot = lots.create_lot(lot_form())
    lot.spots[0].status = ParkingSpot.RESERVED
    db.session.commit()
    with pytest.raises(lots.LotError):
        lots.delete_lot(lot)
    lot.spots[0].status = ParkingSpot.AVAILABLE
    db.session.commit()
    lots.delete_lot(lot)
    assert lots.active_lots() == []


def test_deleting_a_spot_updates_the_lot_size(ctx):
    lot = lots.create_lot(lot_form())
    lots.delete_spot(lot.spots[1])
    assert numbers(lot) == [1, 3]
    assert lot.maximum_number_of_spots == 2


def test_admin_pages(app):
    admin, user = app.test_client(), app.test_client()
    login(admin)
    register(user)
    assert admin.post("/admin/lots/new", data=lot_form()).status_code == 302
    page = admin.get("/admin/").text
    assert "Dadar Road" in page and "0 of 3 taken" in page
    assert "Spot 3, available" in admin.get("/admin/lots").text
    assert "Available" in admin.get("/admin/spots/1").text
    assert "asha@example.com" in admin.get("/admin/users").text
    assert admin.get("/admin/lots/1/edit").status_code == 200
    assert admin.get("/admin/lots/99/edit").status_code == 404
    assert user.post("/admin/lots/1/delete").status_code == 403
    assert admin.post("/admin/lots/1/delete").status_code == 302
    with app.app_context():
        assert not db.session.get(ParkingLot, 1).is_active
