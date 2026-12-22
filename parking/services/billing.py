from ..models import utcnow

SECONDS_PER_HOUR = 3600


def billed_hours(start, end):
    """Every started hour counts, with a minimum of one."""
    seconds = max(0, int((end - start).total_seconds()))
    return max(1, -(-seconds // SECONDS_PER_HOUR))


def cost(reservation, until=None):
    """The final cost, or the cost so far. None if the vehicle never parked."""
    if reservation.total_cost is not None:
        return reservation.total_cost
    if reservation.parking_timestamp is None:
        return None
    end = reservation.leaving_timestamp or until or utcnow()
    return billed_hours(reservation.parking_timestamp, end) * reservation.price_per_hour
