USER = {
    "full_name": "Asha Rao", "email": "asha@example.com", "address": "1 Park Road",
    "pin_code": "400014", "password": "parking-pass", "confirm_password": "parking-pass",
}


def register(client, **changes):
    return client.post("/register", data={**USER, **changes})


def login(client, email="admin@parking.local", password="admin123"):
    return client.post("/login", data={"email": email, "password": password})


LOT = {
    "prime_location_name": "Dadar Road", "address": "K. Gadgil Marg",
    "pin_code": "400014", "price_per_hour": "20", "maximum_number_of_spots": "3",
}


def lot_form(**changes):
    return {**LOT, **{key: str(value) for key, value in changes.items()}}
