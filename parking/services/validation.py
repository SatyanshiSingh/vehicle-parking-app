"""Checks for submitted form data. Each returns clean values or raises FormError."""
import re

PIN_CODE = r"[1-9][0-9]{5}"
EMAIL = r"[^@\s]+@[^@\s]+\.[^@\s]+"
# Standard plates (MH12AB1234) and Bharat series plates (22BH1234AA).
VEHICLE = r"[A-Z]{2}[0-9]{1,2}[A-Z]{0,3}[0-9]{4}|[0-9]{2}BH[0-9]{4}[A-Z]{1,2}"
MIN_PASSWORD = 8


class FormError(Exception):
    """Holds a message for each field that failed, keyed by field name."""

    def __init__(self, errors):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


def _text(form, field, label, errors, max_length):
    value = " ".join(form.get(field, "").split())
    if not value:
        errors[field] = f"Enter {label}."
    elif len(value) > max_length:
        errors[field] = f"Use at most {max_length} characters."
    return value


def _pin_code(form, errors):
    value = form.get("pin_code", "").strip()
    if not re.fullmatch(PIN_CODE, value):
        errors["pin_code"] = "Enter a 6-digit pin code."
    return value


def _whole_number(form, field, low, high, errors):
    raw = form.get(field, "").strip()
    if re.fullmatch(r"[0-9]{1,6}", raw) and low <= int(raw) <= high:
        return int(raw)
    errors[field] = f"Enter a whole number from {low} to {high}."
    return None


def _finish(data, errors):
    if errors:
        raise FormError(errors)
    return data


def _profile_fields(form, errors):
    return {
        "full_name": _text(form, "full_name", "your full name", errors, 100),
        "address": _text(form, "address", "your address", errors, 255),
        "pin_code": _pin_code(form, errors),
    }


def registration(form):
    errors = {}
    data = _profile_fields(form, errors)
    data["email"] = form.get("email", "").strip().lower()
    if not re.fullmatch(EMAIL, data["email"]) or len(data["email"]) > 120:
        errors["email"] = "Enter a valid email address."
    data["password"] = form.get("password", "")
    if len(data["password"]) < MIN_PASSWORD:
        errors["password"] = f"Use at least {MIN_PASSWORD} characters."
    elif data["password"] != form.get("confirm_password", ""):
        errors["confirm_password"] = "The passwords don't match."
    return _finish(data, errors)


def profile(form):
    errors = {}
    data = _profile_fields(form, errors)
    data["new_password"] = form.get("new_password", "")
    if data["new_password"] and len(data["new_password"]) < MIN_PASSWORD:
        errors["new_password"] = f"Use at least {MIN_PASSWORD} characters."
    return _finish(data, errors)


def parking_lot(form):
    errors = {}
    data = {
        "prime_location_name": _text(
            form, "prime_location_name", "the location name", errors, 100
        ),
        "address": _text(form, "address", "the address", errors, 255),
        "pin_code": _pin_code(form, errors),
        "price_per_hour": _whole_number(form, "price_per_hour", 1, 10000, errors),
        "maximum_number_of_spots": _whole_number(
            form, "maximum_number_of_spots", 1, 500, errors
        ),
    }
    return _finish(data, errors)


def vehicle_number(form):
    value = re.sub(r"[\s-]", "", form.get("vehicle_number", "")).upper()
    if not re.fullmatch(VEHICLE, value):
        raise FormError({"vehicle_number": "Enter a valid number, like MH12AB1234."})
    return value
