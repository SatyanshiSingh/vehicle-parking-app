USER = {
    "full_name": "Asha Rao", "email": "asha@example.com", "address": "1 Park Road",
    "pin_code": "400014", "password": "parking-pass", "confirm_password": "parking-pass",
}


def register(client, **changes):
    return client.post("/register", data={**USER, **changes})


def login(client, email="admin@parking.local", password="admin123"):
    return client.post("/login", data={"email": email, "password": password})
