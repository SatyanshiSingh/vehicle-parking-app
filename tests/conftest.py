import os

import pytest

from parking import create_app
from parking.extensions import db


@pytest.fixture
def app(tmp_path):
    # Set TEST_DATABASE_URL to an empty Postgres database to test on that instead.
    online = os.environ.get("TEST_DATABASE_URL")
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "PASSWORD_HASH_METHOD": "pbkdf2:sha256:1",  # keeps tests quick
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": online or f"sqlite:///{tmp_path / 'test.sqlite3'}",
            "ADMIN_EMAIL": "admin@parking.local",
            "ADMIN_PASSWORD": "admin123",
        }
    )
    yield app
    with app.app_context():
        if online:
            db.drop_all()
        db.engine.dispose()


@pytest.fixture
def ctx(app):
    """For tests that call models or services directly, without HTTP requests.

    Request tests must not use this: Flask-Login caches the user per context, so
    a shared one would leak a login from one test client to another.
    """
    with app.app_context():
        yield app
        db.session.remove()
