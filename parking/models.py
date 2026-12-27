from datetime import datetime, timezone

from flask import current_app
from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Index, text
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    """Current UTC time without tzinfo, which is how SQLite stores it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False, default="")
    pin_code = db.Column(db.String(6), nullable=False, default="")
    role = db.Column(db.String(10), nullable=False, default="user")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    reservations = db.relationship("Reservation", back_populates="user")

    __table_args__ = (CheckConstraint("role IN ('admin', 'user')", name="valid_role"),)

    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password, method=current_app.config["PASSWORD_HASH_METHOD"]
        )

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class ParkingLot(db.Model):
    __tablename__ = "parking_lots"

    id = db.Column(db.Integer, primary_key=True)
    prime_location_name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    pin_code = db.Column(db.String(6), nullable=False)
    price_per_hour = db.Column(db.Integer, nullable=False)  # whole rupees
    maximum_number_of_spots = db.Column(db.Integer, nullable=False)
    # Deleted lots are hidden, not erased, so past bookings keep their location.
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    all_spots = db.relationship(
        "ParkingSpot", back_populates="lot", order_by="ParkingSpot.number"
    )

    __table_args__ = (
        CheckConstraint("price_per_hour > 0", name="positive_price"),
        CheckConstraint("maximum_number_of_spots >= 0", name="valid_spot_count"),
    )

    @property
    def spots(self):
        return [spot for spot in self.all_spots if spot.is_active]

    @property
    def available_count(self):
        return sum(spot.status == ParkingSpot.AVAILABLE for spot in self.spots)

    @property
    def taken_count(self):
        return len(self.spots) - self.available_count


class ParkingSpot(db.Model):
    __tablename__ = "parking_spots"

    AVAILABLE = "A"
    RESERVED = "R"  # booked, but the vehicle has not arrived yet
    OCCUPIED = "O"

    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.ForeignKey("parking_lots.id"), nullable=False)
    number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(1), nullable=False, default=AVAILABLE)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    lot = db.relationship("ParkingLot", back_populates="all_spots")
    reservations = db.relationship("Reservation", back_populates="spot")

    __table_args__ = (
        db.UniqueConstraint("lot_id", "number", name="unique_spot_number"),
        CheckConstraint("status IN ('A', 'R', 'O')", name="valid_status"),
    )

    @property
    def open_reservation(self):
        return next((r for r in self.reservations if r.is_open), None)


class Reservation(db.Model):
    __tablename__ = "reservations"

    RESERVED = "reserved"
    PARKED = "parked"
    RELEASED = "released"
    CANCELLED = "cancelled"

    id = db.Column(db.Integer, primary_key=True)
    spot_id = db.Column(db.ForeignKey("parking_spots.id"), nullable=False, index=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    vehicle_number = db.Column(db.String(12), nullable=False)
    status = db.Column(db.String(10), nullable=False, default=RESERVED)
    booked_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    parking_timestamp = db.Column(db.DateTime)
    leaving_timestamp = db.Column(db.DateTime)
    # Copied from the lot at booking time, so later price edits don't change it.
    price_per_hour = db.Column(db.Integer, nullable=False)
    total_cost = db.Column(db.Integer)

    user = db.relationship("User", back_populates="reservations")
    spot = db.relationship("ParkingSpot", back_populates="reservations")

    # The database itself refuses two open bookings for one spot or one vehicle.
    __table_args__ = (
        CheckConstraint(
            "status IN ('reserved', 'parked', 'released', 'cancelled')",
            name="valid_reservation_status",
        ),
        Index(
            "one_open_booking_per_spot",
            "spot_id",
            unique=True,
            sqlite_where=text("status IN ('reserved', 'parked')"),
            postgresql_where=text("status IN ('reserved', 'parked')"),
        ),
        Index(
            "one_open_booking_per_vehicle",
            "vehicle_number",
            unique=True,
            sqlite_where=text("status IN ('reserved', 'parked')"),
            postgresql_where=text("status IN ('reserved', 'parked')"),
        ),
    )

    @property
    def is_open(self):
        return self.status in (self.RESERVED, self.PARKED)
