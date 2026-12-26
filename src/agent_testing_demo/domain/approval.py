from typing import Literal

from .exceptions import AuthorizationError
from .models import Cancel, ExecutionContext, Identifier, StrictModel


class Pending(StrictModel):
    reference: Identifier
    thread_id: Identifier
    request_id: Identifier
    tenant_id: Identifier
    requester: Identifier
    target: Identifier


class ApprovalDecision(StrictModel):
    reference: Identifier
    choice: Literal["approve", "reject"]


class Grant(StrictModel):
    pending: Pending
    approver: Identifier


def require_grant(
    ctx: ExecutionContext,
    decision: Cancel,
    thread: str,
    request: str,
    grant: Grant | None,
) -> None:
    if not grant or grant.approver == ctx.user_id:
        raise AuthorizationError
    p = grant.pending
    if (p.tenant_id, p.requester, p.thread_id, p.request_id, p.target) != (
        ctx.tenant_id,
        ctx.user_id,
        thread,
        request,
        decision.params.reservation_id,
    ):
        raise AuthorizationError
