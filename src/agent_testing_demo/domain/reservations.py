from datetime import datetime

from .exceptions import InvalidModelOutputError
from .models import Booking, Reservation, Status


def validate_booking(booking: Booking, now: datetime) -> None:
    if booking.starts_at <= now:
        raise InvalidModelOutputError


def cancelled(record: Reservation) -> Reservation:
    if record.status == Status.CANCELLED:
        return record
    return record.model_copy(update={"status": Status.CANCELLED})
