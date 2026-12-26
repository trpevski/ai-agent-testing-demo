from collections.abc import Callable, Iterable
from uuid import uuid4

from ..domain.exceptions import ConflictError, ReservationNotFoundError
from ..domain.models import Booking, Reservation, Status
from ..domain.reservations import cancelled
from ..policies.idempotency import Key


class InMemoryRepository:
    """Serial demo store. No crash recovery or transactional guarantees."""

    def __init__(
        self,
        records: Iterable[Reservation] = (),
        new_id: Callable[[], str] = lambda: uuid4().hex,
    ):
        self._records = {(r.tenant_id, r.reservation_id): r for r in records}
        self._new_id = new_id
        self._ledger: dict[Key, tuple[Booking | str, Reservation]] = {}

    def snapshot(self) -> tuple[Reservation, ...]:
        return tuple(self._records.values())

    def lookup(self, tenant: str, reservation_id: str) -> Reservation:
        try:
            return self._records[tenant, reservation_id]
        except KeyError:
            raise ReservationNotFoundError from None

    def _replay(self, key: Key, value: Booking | str) -> Reservation | None:
        if key not in self._ledger:
            return None
        original, result = self._ledger[key]
        if original != value:
            raise ConflictError
        return result

    def create(self, tenant: str, booking: Booking, key: Key) -> Reservation:
        key.check(tenant, "create")
        if prior := self._replay(key, booking):
            return prior
        ref = self._new_id()
        if (tenant, ref) in self._records:
            raise ConflictError
        row = Reservation(
            **booking.model_dump(),
            tenant_id=tenant,
            reservation_id=ref,
            status=Status.ACTIVE,
        )
        self._records[tenant, ref] = row
        self._ledger[key] = (booking, row)
        return row

    def cancel(self, tenant: str, reservation_id: str, key: Key) -> Reservation:
        key.check(tenant, "cancel")
        if prior := self._replay(key, reservation_id):
            return prior
        row = cancelled(self.lookup(tenant, reservation_id))
        self._records[tenant, reservation_id] = row
        self._ledger[key] = (reservation_id, row)
        return row
