from collections.abc import Callable
from datetime import datetime

from ..domain.approval import Grant, require_grant
from ..domain.models import (
    Cancel,
    Create,
    ExecutionContext,
    Lookup,
    Reservation,
    ToolDecision,
)
from ..policies.authorization import authorize
from ..repositories.base import ReservationRepository
from .cancel import CancelReservationTool
from .create import CreateReservationTool
from .lookup import LookupReservationTool

type Call = tuple[str, ToolDecision, str, str]


class Dispatcher:
    def __init__(
        self,
        repo: ReservationRepository,
        clock: Callable[[], datetime],
        record: Callable[[Call], None],
    ):
        self.lookup = LookupReservationTool(repo)
        self.create = CreateReservationTool(repo, clock)
        self.cancel = CancelReservationTool(repo)
        self.record = record

    def run(
        self,
        ctx: ExecutionContext,
        decision: ToolDecision,
        thread: str,
        request: str,
        grant: Grant | None = None,
    ) -> Reservation:
        authorize(ctx, decision)
        if isinstance(decision, Cancel):
            require_grant(ctx, decision, thread, request, grant)
        self.record((ctx.tenant_id, decision, thread, request))
        if isinstance(decision, Lookup):
            return self.lookup.run(ctx, decision)
        if isinstance(decision, Create):
            return self.create.run(ctx, decision, request)
        return self.cancel.run(ctx, decision, thread, request, grant)
