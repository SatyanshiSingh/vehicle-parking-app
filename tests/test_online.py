from datetime import date, datetime

import pytest

from parking import create_app
from parking.config import database_url
from parking.services import clock


@pytest.mark.parametrize("given, expected", [
    ("", "sqlite:///parking.sqlite3"),
    ("postgres://me:pw@host/db?sslmode=require",
     "postgresql+psycopg://me:pw@host/db?sslmode=require"),
    ("postgresql://me:pw@host/db", "postgresql+psycopg://me:pw@host/db"),
])
def test_database_url(monkeypatch, given, expected):
    monkeypatch.setenv("DATABASE_URL", given)
    assert database_url() == expected


def test_times_are_shown_in_india(app):
    late = datetime(2026, 1, 1, 19, 0)  # already the next day in India
    assert app.jinja_env.filters["local_time"](late) == "02 Jan 2026, 12:30 AM"
    assert clock.in_india(late).date() == date(2026, 1, 2)


def test_a_new_online_database_needs_an_admin_password(tmp_path):
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD"):
        create_app({
            "SECRET_KEY": "test", "ADMIN_PASSWORD": None,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'new.sqlite3'}",
        })
