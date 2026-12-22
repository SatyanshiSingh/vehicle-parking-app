import pytest

from parking import create_app
from parking.extensions import db


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "PASSWORD_HASH_METHOD": "pbkdf2:sha256:1",  # keeps tests quick
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.sqlite3'}",
            "ADMIN_EMAIL": "admin@parking.local",
            "ADMIN_PASSWORD": "admin123",
        }
    )
    yield app
    with app.app_context():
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
