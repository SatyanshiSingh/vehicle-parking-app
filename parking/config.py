import os
import re
import secrets
from pathlib import Path


def load_secret_key(instance_path):
    """Use SECRET_KEY from the environment, or create one and keep it in instance/."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    key_file = Path(instance_path) / "secret_key"
    if not key_file.exists():
        key_file.parent.mkdir(exist_ok=True)
        key_file.write_text(secrets.token_hex(32))
    return key_file.read_text().strip()


def database_url():
    """The online Postgres database from DATABASE_URL, or a local SQLite file."""
    url = os.environ.get("DATABASE_URL") or "sqlite:///parking.sqlite3"
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)


# Public: it is in the README, and the login page fills it in while it still works.
DEMO_ADMIN_PASSWORD = "admin123"


class Config:
    SQLALCHEMY_DATABASE_URI = database_url()
    # Online databases close idle connections, so check each one before using it.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    PASSWORD_HASH_METHOD = "scrypt"
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = "VERCEL" in os.environ  # Vercel always uses HTTPS

    # The admin is created with the database. These defaults are for local demos,
    # so an online database gets no default password.
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@parking.local")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD") or (
        None if os.environ.get("DATABASE_URL") else DEMO_ADMIN_PASSWORD
    )
