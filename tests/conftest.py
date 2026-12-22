import pytest

from parking import create_app
from parking.extensions import db


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.sqlite3'}",
            "ADMIN_EMAIL": "admin@parking.local",
            "ADMIN_PASSWORD": "admin123",
        }
    )
    with app.app_context():
        yield app
        db.session.remove()
        db.engine.dispose()
