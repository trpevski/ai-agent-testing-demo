from dataclasses import dataclass

from ..domain.models import ExecutionContext, Lookup, Reservation
from ..policies.authorization import authorize
from ..repositories.base import ReservationRepository


@dataclass
class LookupReservationTool:
    repo: ReservationRepository

    def run(self, ctx: ExecutionContext, decision: Lookup) -> Reservation:
        authorize(ctx, decision, expected=Lookup)
        return self.repo.lookup(ctx.tenant_id, decision.params.reservation_id)
