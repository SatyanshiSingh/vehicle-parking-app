"""Sample drivers, and the demo logins that the login page can fill in."""
from flask import current_app

from ..config import DEMO_ADMIN_PASSWORD
from ..extensions import db
from ..models import User

# Public, like the admin one: seed_demo.py gives it to every sample driver.
DRIVER_PASSWORD = "parking-demo"
DRIVERS = [
    ("Asha Rao", "asha@example.com", "12 Lake View, Powai", "400076"),
    ("Imran Khan", "imran@example.com", "4 Temple Street, Adyar", "600020"),
    ("Meera Nair", "meera@example.com", "18 Hill Road, Indiranagar", "560038"),
    ("Kabir Sethi", "kabir@example.com", "7 Lodhi Estate", "110003"),
    ("Ritu Das", "ritu@example.com", "22 Lake Gardens", "700045"),
]


def drivers():
    """The sample drivers in this database. Real accounts are never listed."""
    emails = [email for _, email, _, _ in DRIVERS]
    return db.session.scalars(
        db.select(User).filter(User.email.in_(emails), User.role == "user").order_by(User.id)
    ).all()


def login_for(user, password):
    """What to fill in: no password once the account no longer uses the demo one."""
    if user.check_password(password):
        return {"email": user.email, "password": password}
    return {"email": user.email}


def admin_login():
    admin = db.session.scalar(
        db.select(User).filter_by(email=current_app.config["ADMIN_EMAIL"], role="admin")
    )
    values = login_for(admin, DEMO_ADMIN_PASSWORD) if admin else {}
    return values if "password" in values else {}
