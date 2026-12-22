from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import User
from . import validation
from .validation import FormError


def register(form):
    data = validation.registration(form)
    password = data.pop("password")
    user = User(**data, role="user")
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise FormError({"email": "An account with this email already exists."})
    return user


def authenticate(email, password):
    user = db.session.scalar(
        db.select(User).filter_by(email=email.strip().lower())
    )
    return user if user and user.check_password(password) else None


def update_profile(user, form):
    data = validation.profile(form)
    new_password = data.pop("new_password")
    if new_password:
        if not user.check_password(form.get("current_password", "")):
            raise FormError({"current_password": "Your current password is wrong."})
        user.set_password(new_password)
    for field, value in data.items():
        setattr(user, field, value)
    db.session.commit()
