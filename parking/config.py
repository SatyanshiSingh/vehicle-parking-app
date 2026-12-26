import os
import secrets
from pathlib import Path


def load_secret_key(instance_path):
    """Use SECRET_KEY from the environment, or create one and keep it in instance/."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    key_file = Path(instance_path) / "secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32))
    return key_file.read_text().strip()


# Public: it is in the README, and the login page fills it in while it still works.
DEMO_ADMIN_PASSWORD = "admin123"


class Config:
    SQLALCHEMY_DATABASE_URI = "sqlite:///parking.sqlite3"
    PASSWORD_HASH_METHOD = "scrypt"
    SESSION_COOKIE_SAMESITE = "Lax"

    # The admin is created with the database. These defaults are for local demos.
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@parking.local")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", DEMO_ADMIN_PASSWORD)
