from flask import current_app

from ..extensions import db
from ..models import User


def init_database():
    """Create any missing tables and make sure the admin exists."""
    db.create_all()
    if not db.session.scalar(db.select(User).filter_by(role="admin")):
        if not current_app.config["ADMIN_PASSWORD"]:
            raise RuntimeError("Set ADMIN_PASSWORD before the first run online.")
        admin = User(
            email=current_app.config["ADMIN_EMAIL"].lower(),
            full_name="Administrator",
            role="admin",
        )
        admin.set_password(current_app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()
