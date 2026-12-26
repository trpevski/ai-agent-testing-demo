import pytest

from agent_testing_demo.domain.approval import ApprovalDecision, Pending
from agent_testing_demo.domain.exceptions import AuthorizationError
from agent_testing_demo.domain.fixtures import actor
from agent_testing_demo.domain.models import Cancel, Target
from agent_testing_demo.policies.approval import resolve


@pytest.mark.parametrize(
    "user", [actor(), actor("other", "B"), actor("other", permissions=frozenset())]
)
def test_invalid_actor(user: object) -> None:
    from agent_testing_demo.domain.models import ExecutionContext

    assert isinstance(user, ExecutionContext)
    p = Pending(
        reference="p",
        thread_id="t",
        request_id="req",
        tenant_id="A",
        requester="guest",
        target="A1",
    )
    with pytest.raises(AuthorizationError):
        resolve(
            p,
            ApprovalDecision(reference="p", choice="approve"),
            user,
            actor(),
            "t",
            "req",
            Cancel(action="cancel_reservation", params=Target(reservation_id="A1")),
        )


pytestmark = pytest.mark.unit
