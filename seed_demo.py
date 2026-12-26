"""Fill an empty app with sample lots, users and bookings: python seed_demo.py"""
import sys
from datetime import timedelta

from parking import create_app
from parking.extensions import db
from parking.models import ParkingLot, User
from parking.services import accounts, billing, bookings, demo, lots

LOTS = [
    ("Dadar Road", "K. Gadgil Marg, Dadar West", "400028", 40, 15),
    ("Velachery", "100 Feet Road, Velachery", "600042", 30, 10),
    ("MG Road", "Trinity Circle, MG Road", "560001", 60, 12),
    ("Connaught Place", "Block C, Inner Circle", "110001", 80, 20),
    ("Park Street", "Near Park Hotel, Park Street", "700016", 50, 8),
]
# user, lot, vehicle, days ago, minutes parked. Oldest first, like real bookings.
VISITS = [
    (0, 0, "MH12AB1234", 13, 130), (3, 3, "DL08CA4521", 13, 95),
    (2, 2, "KA05MN7788", 12, 170), (4, 4, "WB02AK3109", 11, 60),
    (1, 1, "TN318888", 11, 300), (3, 3, "DL08CA4521", 10, 240),
    (0, 0, "MH12AB1234", 9, 130), (2, 2, "KA05MN7788", 9, 45),
    (4, 4, "WB02AK3109", 8, 200), (3, 3, "DL08CA4521", 7, 130),
    (0, 2, "MH12AB1234", 6, 55), (1, 1, "TN318888", 5, 180),
    (3, 3, "DL08CA4521", 5, 310), (2, 0, "KA05MN7788", 4, 150),
    (4, 4, "WB02AK3109", 4, 250), (1, 2, "TN318888", 3, 75),
    (3, 3, "DL08CA4521", 3, 175), (0, 0, "MH12AB1234", 2, 245),
    (2, 2, "KA05MN7788", 2, 220), (1, 1, "TN318888", 1, 400),
    (3, 3, "DL08CA4521", 1, 290), (4, 4, "WB02AK3109", 0, 110),
]
# user, lot, vehicle, minutes parked (None: booked, but not there yet)
OPEN = [
    (0, 0, "MH12AB1234", 70), (1, 0, "TN318888", None), (1, 1, "22BH1234AA", 15),
    (2, 2, "KA05MN7788", 135), (2, 2, "KA03HB2045", 40), (3, 3, "DL08CA4521", 205),
    (3, 3, "DL03CB9090", 90), (4, 3, "HR26DK8337", 25), (0, 3, "MH01CD5678", None),
    (4, 4, "WB02AK3109", 50),
]


def seed():
    if db.session.scalar(db.select(ParkingLot).limit(1)):
        sys.exit("The database already has lots, so nothing was added.")
    places = [
        lots.create_lot({
            "prime_location_name": name, "address": address, "pin_code": pin,
            "price_per_hour": str(price), "maximum_number_of_spots": str(size),
        })
        for name, address, pin, price, size in LOTS
    ]
    people = [
        db.session.scalar(db.select(User).filter_by(email=email))
        or accounts.register({
            "full_name": name, "email": email, "address": address, "pin_code": pin,
            "password": demo.DRIVER_PASSWORD, "confirm_password": demo.DRIVER_PASSWORD,
        })
        for name, email, address, pin in demo.DRIVERS
    ]
    for user, lot, vehicle, days, minutes in VISITS:
        visit = bookings.book(people[user], places[lot], {"vehicle_number": vehicle})
        bookings.park(visit)
        bookings.release(visit)
        visit.parking_timestamp -= timedelta(days=days, minutes=minutes)
        visit.leaving_timestamp -= timedelta(days=days)
        visit.booked_at = visit.parking_timestamp - timedelta(minutes=10)
        hours = billing.billed_hours(visit.parking_timestamp, visit.leaving_timestamp)
        visit.total_cost = hours * visit.price_per_hour
    for user, lot, vehicle, minutes in OPEN:
        booking = bookings.book(people[user], places[lot], {"vehicle_number": vehicle})
        if minutes is not None:
            bookings.park(booking)
            booking.parking_timestamp -= timedelta(minutes=minutes)
            booking.booked_at = booking.parking_timestamp - timedelta(minutes=10)
    db.session.commit()


if __name__ == "__main__":
    with create_app().app_context():
        seed()
    print("Sample data added. Pick a demo driver on the login page to try it.")
