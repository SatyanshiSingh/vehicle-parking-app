from datetime import timedelta

import pytest
from helpers import USER, login, lot_form, register

from parking.extensions import db
from parking.models import Reservation, User, utcnow
from parking.services import bookings, lots, summaries


@pytest.fixture
def clients(app):
    """An admin and a user. The user has one paid visit and one open booking."""
    admin, user = app.test_client(), app.test_client()
    login(admin)
    register(user)
    with app.app_context():
        account = db.session.scalar(db.select(User).filter_by(email=USER["email"]))
        lot = lots.create_lot(lot_form())
        visit = bookings.book(account, lot, {"vehicle_number": "TN318888"})
        bookings.park(visit)
        visit.parking_timestamp -= timedelta(minutes=90)
        db.session.commit()
        bookings.release(visit)
        bookings.book(account, lot, {"vehicle_number": "AP310921"})
        lots.create_lot(lot_form(prime_location_name="Wadala", pin_code="400031"))
    return admin, user


def test_summaries(clients):
    admin, user = clients
    data = admin.get("/api/summary").json
    assert data["total_revenue"] == 40
    assert data["revenue"] == [{"lot": "Dadar Road", "amount": 40}]
    assert data["spots"][0] == {
        "lot": "Dadar Road", "available": 2, "reserved": 1, "occupied": 0,
    }
    assert user.get("/api/summary").json == {
        "visits": 1, "hours": 2, "spent": 40,
        "lots": [{"lot": "Dadar Road", "visits": 1, "hours": 2, "spent": 40}],
    }
    assert admin.get("/admin/summary").status_code == 200
    assert user.get("/my/summary").status_code == 200


def test_dashboard_data(app, clients):
    with app.app_context():
        # An older visit counts on the day it ended, and a very old one not at all.
        old = db.session.get(Reservation, 1)
        for days, expected in [(0, 40), (3, 40), (30, 0)]:
            old.leaving_timestamp = utcnow() - timedelta(days=days)
            db.session.commit()
            daily = summaries.daily_revenue()
            assert len(daily) == 14
            assert sum(day["amount"] for day in daily) == expected
            if expected:
                assert daily[13 - days]["amount"] == 40
        newest = summaries.recent_bookings()
        assert [b.vehicle_number for b in newest] == ["AP310921", "TN318888"]
        assert len(summaries.recent_bookings(limit=1)) == 1


def test_deleted_lots_keep_their_revenue(app, clients):
    with app.app_context():
        lot = lots.get_lot(1)
        booking = next(s.open_reservation for s in lot.spots if s.open_reservation)
        bookings.cancel(booking)
        lots.delete_lot(lot)
        assert summaries.for_admin()["revenue"] == [
            {"lot": "Dadar Road (deleted)", "amount": 40}
        ]


@pytest.mark.parametrize("kind, term, found, missing", [
    ("location", "400031", "Wadala", "Dadar Road"),
    ("vehicle", "ap31 0921", "AP310921", "TN318888"),
    ("user", "asha@", "asha@example.com", "Nothing matches"),
    ("user", "2", "asha@example.com", "Nothing matches"),
    ("vehicle", "zzz", "Nothing matches", "AP310921"),
])
def test_admin_search(clients, kind, term, found, missing):
    page = clients[0].get("/admin/search", query_string={"by": kind, "q": term}).text
    assert found in page
    assert missing not in page


def test_api_lots_and_spots(clients):
    admin, user = clients
    assert [x["available_spots"] for x in user.get("/api/lots?q=dadar").json] == [2]
    assert user.get("/api/lots/2").json["prime_location_name"] == "Wadala"
    assert len(admin.get("/api/spots?lot_id=1&status=A").json) == 2


def test_api_errors_are_json(app, clients):
    admin, user = clients
    for response, code in [
        (app.test_client().get("/api/lots"), 401),
        (user.get("/api/spots"), 403),
        (user.get("/api/lots/99"), 404),
        (admin.get("/api/spots?status=X"), 400),
        (admin.get("/api/spots?lot_id=abc"), 400),
    ]:
        assert response.status_code == code
        assert "error" in response.json
