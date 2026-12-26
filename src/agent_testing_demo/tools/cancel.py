from dataclasses import dataclass

from ..domain.approval import Grant, require_grant
from ..domain.models import Cancel, ExecutionContext, Reservation
from ..policies.authorization import authorize
from ..policies.idempotency import Key
from ..repositories.base import ReservationRepository


@dataclass
class CancelReservationTool:
    repo: ReservationRepository

    def run(
        self,
        ctx: ExecutionContext,
        decision: Cancel,
        thread: str,
        request: str,
        grant: Grant | None,
    ) -> Reservation:
        authorize(ctx, decision, expected=Cancel)
        require_grant(ctx, decision, thread, request, grant)
        return self.repo.cancel(
            ctx.tenant_id,
            decision.params.reservation_id,
            Key(ctx.tenant_id, "cancel", request),
        )
