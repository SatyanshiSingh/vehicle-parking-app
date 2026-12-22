"""Fill an empty app with sample lots, users and bookings: python seed_demo.py"""
import sys
from datetime import timedelta

from parking import create_app
from parking.extensions import db
from parking.models import ParkingLot, User
from parking.services import accounts, billing, bookings, lots

LOTS = [
    ("Dadar Road", "K. Gadgil Marg, Dadar West", "400028", 40, 15),
    ("Velachery", "100 Feet Road, Velachery", "600042", 30, 10),
    ("MG Road", "Trinity Circle, MG Road", "560001", 60, 12),
]
USERS = [
    ("Asha Rao", "asha@example.com", "12 Lake View, Powai", "400076"),
    ("Imran Khan", "imran@example.com", "4 Temple Street, Adyar", "600020"),
]
PASSWORD = "parking-demo"
# user, lot, vehicle, days ago, minutes parked
VISITS = [
    (0, 0, "MH12AB1234", 9, 130), (0, 2, "MH12AB1234", 6, 55),
    (0, 0, "MH12AB1234", 2, 245), (1, 1, "TN318888", 5, 180),
    (1, 2, "TN318888", 3, 75), (1, 1, "TN318888", 1, 400),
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
            "password": PASSWORD, "confirm_password": PASSWORD,
        })
        for name, email, address, pin in USERS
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
    parked = bookings.book(people[0], places[0], {"vehicle_number": "MH12AB1234"})
    bookings.park(parked)
    parked.parking_timestamp -= timedelta(minutes=70)
    parked.booked_at -= timedelta(minutes=80)
    bookings.book(people[1], places[0], {"vehicle_number": "TN318888"})
    bookings.park(bookings.book(people[1], places[1], {"vehicle_number": "22BH1234AA"}))
    db.session.commit()


if __name__ == "__main__":
    with create_app().app_context():
        seed()
    print(f"Sample data added. Log in as asha@example.com with password {PASSWORD}")
