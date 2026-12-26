import pytest

from agent_testing_demo.domain.approval import ApprovalDecision
from agent_testing_demo.domain.exceptions import (
    PermanentProviderError,
    ToolExecutionError,
    ToolTimeoutError,
)
from agent_testing_demo.domain.fixtures import actor, seed
from agent_testing_demo.domain.models import Booking, Reservation
from agent_testing_demo.policies.idempotency import Key
from agent_testing_demo.repositories.in_memory import InMemoryRepository
from tests.support import CANCEL, CREATE, READ, Rig


class Faults(InMemoryRepository):
    def __init__(self, count: int):
        super().__init__(seed(), lambda: "new")
        self.count = count

    def lookup(self, tenant: str, reservation_id: str) -> Reservation:
        if self.count < 0:
            raise ToolExecutionError
        if self.count:
            self.count -= 1
            raise ToolTimeoutError
        return super().lookup(tenant, reservation_id)

    def create(self, tenant: str, booking: Booking, key: Key) -> Reservation:
        super().create(tenant, booking, key)
        raise ToolTimeoutError

    def cancel(self, tenant: str, reservation_id: str, key: Key) -> Reservation:
        super().cancel(tenant, reservation_id, key)
        raise ToolTimeoutError


@pytest.mark.parametrize(
    ("n", "status", "calls"),
    [(1, "completed", 2), (3, "retry_limit_exceeded", 3), (-1, "failed", 1)],
)
def test_read(n: int, status: str, calls: int) -> None:
    rig = Rig(READ, repo=Faults(n))
    out = rig.graph.start("a", "t", "r")
    assert out.status == status and rig.model.history == ("a",)
    assert len(rig.calls) == out.tool_attempts == calls and len(set(rig.calls)) == 1
    assert rig.delays == [0.1, 0.2][: calls - 1]
    assert rig.repo.snapshot() == tuple(seed())


@pytest.mark.parametrize(
    ("errors", "status", "count"),
    [
        ([TimeoutError()], "completed", 2),
        ([TimeoutError()] * 3, "retry_limit_exceeded", 3),
        ([PermanentProviderError()], "failed", 1),
    ],
)
def test_planning(errors: list[Exception], status: str, count: int) -> None:
    rig = Rig(*errors, READ)
    out = rig.graph.start("a", "t", "r")
    assert (
        out.status == status and out.provider_attempts == rig.model.call_count == count
    )
    assert len(rig.calls) == int(status == "completed") and len(rig.delays) == count - 1


@pytest.mark.parametrize("raw", [CREATE, CANCEL])
def test_lost_ack(raw: str) -> None:
    rig = Rig(raw, repo=Faults(0))
    out = rig.graph.start("a", "t", "r")
    if out.pending:
        out = rig.graph.resume(
            "t",
            ApprovalDecision(reference=out.pending.reference, choice="approve"),
            actor("boss"),
        )
    assert out.status == "outcome_unknown" and len(rig.calls) == 1 and not rig.delays
    assert rig.repo.snapshot() != tuple(seed())


def test_full_budget() -> None:
    rig = Rig(TimeoutError(), TimeoutError(), READ, repo=Faults(2))
    out = rig.graph.start("x", "t", "r")
    assert out.status == "completed" and out.steps_used == 14
    with pytest.raises(ValueError):
        Rig(READ, limit=21)


pytestmark = pytest.mark.graph
