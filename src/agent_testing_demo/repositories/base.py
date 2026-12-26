from typing import Protocol

from ..domain.models import Booking, Reservation
from ..policies.idempotency import Key


class ReservationRepository(Protocol):
    def lookup(self, tenant: str, reservation_id: str) -> Reservation: ...
    def create(self, tenant: str, booking: Booking, key: Key) -> Reservation: ...
    def cancel(self, tenant: str, reservation_id: str, key: Key) -> Reservation: ...
