import threading
from datetime import datetime, timedelta

import pytest
from helpers import USER, lot_form, register

from parking.extensions import db
from parking.models import ParkingLot, ParkingSpot, Reservation, User
from parking.services import accounts, billing, bookings, lots
from parking.services.validation import FormError

START = datetime(2026, 1, 1, 10, 0)


def vehicle(number):
    return {"vehicle_number": number}


@pytest.fixture
def user(ctx):
    return accounts.register(USER)


@pytest.fixture
def lot(ctx):
    return lots.create_lot(lot_form(maximum_number_of_spots=2))


@pytest.mark.parametrize("minutes, hours", [(0, 1), (59, 1), (60, 1), (61, 2), (1441, 25)])
def test_each_started_hour_is_billed(minutes, hours):
    assert billing.billed_hours(START, START + timedelta(minutes=minutes)) == hours


def test_first_free_spot_is_given(user, lot):
    first = bookings.book(user, lot, vehicle("mh 12-ab 1234"))
    second = bookings.book(user, lot, vehicle("TN318888"))
    assert (first.spot.number, second.spot.number) == (1, 2)
    assert first.vehicle_number == "MH12AB1234"
    with pytest.raises(bookings.BookingError, match="full"):
        bookings.book(user, lot, vehicle("AP310921"))
    bookings.cancel(first)
    assert bookings.book(user, lot, vehicle("AP310921")).spot.number == 1


def test_a_vehicle_cannot_be_booked_twice(user, lot):
    bookings.book(user, lot, vehicle("TN318888"))
    with pytest.raises(bookings.BookingError, match="open booking"):
        bookings.book(user, lot, vehicle("TN318888"))
    assert lot.available_count == 1


def test_bad_vehicle_number(user, lot):
    with pytest.raises(FormError):
        bookings.book(user, lot, vehicle("HELLO"))


def test_park_and_release_uses_the_price_at_booking(user, lot):
    booking = bookings.book(user, lot, vehicle("TN318888"))
    assert booking.spot.status == ParkingSpot.RESERVED
    lots.update_lot(lot, lot_form(price_per_hour=500, maximum_number_of_spots=2))
    bookings.park(booking)
    assert booking.spot.status == ParkingSpot.OCCUPIED
    booking.parking_timestamp -= timedelta(minutes=90)
    db.session.commit()
    bookings.release(booking)
    assert booking.total_cost == 40
    assert booking.leaving_timestamp > booking.parking_timestamp
    assert booking.spot.status == ParkingSpot.AVAILABLE
    with pytest.raises(bookings.BookingError):
        bookings.release(booking)


def test_search_matches_place_and_pin_and_escapes_wildcards(lot):
    lots.create_lot(lot_form(prime_location_name="Wadala", pin_code="400031"))
    assert [x.prime_location_name for x in bookings.search_lots("dadar")] == ["Dadar Road"]
    assert [x.prime_location_name for x in bookings.search_lots("400031")] == ["Wadala"]
    assert bookings.search_lots("%") == []


def test_simultaneous_bookings_never_share_a_spot(app):
    """Eight people try to book three spots at the same moment."""
    with app.app_context():
        lot_id = lots.create_lot(lot_form(maximum_number_of_spots=3)).id
        user_id = accounts.register(USER).id
    gate, results = threading.Barrier(8), []

    def attempt(index):
        with app.app_context():
            user, lot = db.session.get(User, user_id), db.session.get(ParkingLot, lot_id)
            gate.wait()
            try:
                results.append(bookings.book(user, lot, vehicle(f"MH01AA000{index}")).spot_id)
            except bookings.BookingError:
                results.append(None)
            db.session.remove()

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    won = [spot for spot in results if spot]
    assert len(results) == 8
    assert len(won) == len(set(won)) == 3


def test_booking_pages_and_ownership(app):
    owner, stranger = app.test_client(), app.test_client()
    register(owner)
    register(stranger, email="other@example.com")
    with app.app_context():
        lots.create_lot(lot_form())
    assert owner.get("/my/lots/1/book").status_code == 200
    assert owner.post("/my/lots/1/book", data=vehicle("x")).status_code == 400
    assert owner.post("/my/lots/1/book", data=vehicle("TN318888")).status_code == 302
    assert "I've parked" in owner.get("/my/").text
    assert stranger.post("/my/bookings/1/park").status_code == 404
    owner.post("/my/bookings/1/park")
    assert "₹20" in owner.get("/my/bookings/1/release").text
    assert stranger.get("/my/bookings/1/release").status_code == 404
    page = owner.post("/my/bookings/1/release", follow_redirects=True).text
    assert "Spot released. Total: ₹20." in page
    with app.app_context():
        assert db.session.get(Reservation, 1).status == "released"
