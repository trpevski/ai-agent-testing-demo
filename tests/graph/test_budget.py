import pytest

from agent_testing_demo.domain.approval import ApprovalDecision
from agent_testing_demo.domain.fixtures import actor
from tests.support import CANCEL, READ, Rig


@pytest.mark.parametrize("limit", [0, 1, 2, 3, 4, 5])
def test_limits(limit: int) -> None:
    rig = Rig(READ, limit=limit)
    out = rig.graph.start("a", "t", "r")
    assert out.status == "budget_exceeded" and out.steps_used <= limit and not rig.calls
    assert rig.model.call_count == int(limit > 0)


@pytest.mark.parametrize("limit", [5, 6, 7, 8, 20])
def test_resume_budget(limit: int) -> None:
    rig = Rig(CANCEL, limit=limit)
    p = rig.graph.start("cancel", "t", "r")
    assert p.pending and p.steps_used == 5
    out = rig.graph.resume(
        "t",
        ApprovalDecision(reference=p.pending.reference, choice="approve"),
        actor("boss"),
    )
    assert out.steps_used <= limit and out.status == (
        "completed" if limit >= 8 else "budget_exceeded"
    )
    assert len(rig.calls) == int(limit >= 8)
    assert rig.graph.state("t")["status"] == out.status


pytestmark = pytest.mark.graph


def test_no_delay_when_attempt_would_exceed_budget() -> None:
    rig = Rig(TimeoutError(), READ, limit=2)
    out = rig.graph.start("find", "t", "r")
    assert out.status == "budget_exceeded" and not rig.delays and not rig.calls
    assert out.steps_used == 2 and out.provider_attempts == 1


def test_twentieth_entry_is_last_available_slot() -> None:
    from agent_testing_demo.agent.nodes import Nodes
    from agent_testing_demo.domain.fixtures import NOW
    from agent_testing_demo.policies.retries import RetryPolicy
    from agent_testing_demo.tools.dispatch import Dispatcher

    rig = Rig(READ)
    rig.graph.start("find", "t", "r")
    state = rig.graph.state("t")
    nodes = Nodes(
        actor(),
        rig.model,
        Dispatcher(rig.repo, lambda: NOW, rig.calls.append),
        lambda: NOW,
        lambda: "p",
        RetryPolicy(),
        rig,
        20,
    )
    state["steps_used"] = 19
    assert nodes.guarded("handle", nodes.handle)(state)["steps_used"] == 20
    state["steps_used"] = 20
    assert nodes.guarded("plan", nodes.plan)(state)["status"] == "budget_exceeded"
    assert rig.model.call_count == 1
