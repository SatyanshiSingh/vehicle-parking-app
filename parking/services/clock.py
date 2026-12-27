"""Times are stored in UTC and shown in Indian time, wherever the app runs."""
from datetime import datetime, timedelta, timezone

INDIA = timezone(timedelta(hours=5, minutes=30))


def in_india(stored):
    return stored.replace(tzinfo=timezone.utc).astimezone(INDIA)


def today():
    return datetime.now(INDIA).date()
