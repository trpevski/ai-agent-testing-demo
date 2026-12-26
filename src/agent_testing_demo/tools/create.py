from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from ..domain.models import Create, ExecutionContext, Reservation
from ..domain.reservations import validate_booking
from ..policies.authorization import authorize
from ..policies.idempotency import Key
from ..repositories.base import ReservationRepository


@dataclass
class CreateReservationTool:
    repo: ReservationRepository
    clock: Callable[[], datetime]

    def run(self, ctx: ExecutionContext, decision: Create, request: str) -> Reservation:
        authorize(ctx, decision, expected=Create)
        validate_booking(decision.params, self.clock())
        return self.repo.create(
            ctx.tenant_id, decision.params, Key(ctx.tenant_id, "create", request)
        )
