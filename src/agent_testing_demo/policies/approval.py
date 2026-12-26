from ..domain.approval import ApprovalDecision, Grant, Pending
from ..domain.exceptions import AuthorizationError
from ..domain.models import Cancel, ExecutionContext
from ..domain.permissions import Permission


def resolve(
    p: Pending,
    decision: ApprovalDecision,
    actor: ExecutionContext,
    requester: ExecutionContext,
    thread: str,
    request: str,
    action: Cancel,
) -> Grant | None:
    if (
        p.reference != decision.reference
        or actor.tenant_id != requester.tenant_id
        or actor.user_id == requester.user_id
        or Permission.APPROVE not in actor.permissions
        or (p.thread_id, p.request_id, p.tenant_id, p.requester, p.target)
        != (
            thread,
            request,
            requester.tenant_id,
            requester.user_id,
            action.params.reservation_id,
        )
    ):
        raise AuthorizationError
    if decision.choice == "reject":
        return None
    return Grant(pending=p, approver=actor.user_id)
