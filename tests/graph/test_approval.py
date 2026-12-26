from typing import Literal

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from agent_testing_demo.domain.approval import ApprovalDecision
from agent_testing_demo.domain.exceptions import AuthorizationError
from agent_testing_demo.domain.fixtures import actor
from tests.support import CANCEL, Rig, proposal


@pytest.mark.parametrize("choice", ["approve", "reject"])
def test_resume(choice: Literal["approve", "reject"]) -> None:
    rig = Rig(CANCEL)
    before = rig.repo.snapshot()
    paused = rig.graph.start("cancel", "t", "r")
    assert (
        paused.status == "pending_approval"
        and paused.pending
        and paused.pending.target == "A1"
    )
    assert not rig.calls and before == rig.repo.snapshot()
    reply = ApprovalDecision(reference=paused.pending.reference, choice=choice)
    for invalid in [
        actor(),
        actor("boss", "B"),
        actor("boss", permissions=frozenset()),
    ]:
        with pytest.raises(AuthorizationError):
            rig.graph.resume("t", reply, invalid)
        assert not rig.calls and rig.graph.state("t")["status"] == "pending_approval"
    out = rig.graph.resume("t", reply, actor("boss"))
    assert out.provider_attempts == rig.model.call_count == 1 and out.pending is None
    with pytest.raises(AuthorizationError):
        rig.graph.resume("t", reply, actor("boss"))
    if choice == "approve":
        assert out.status == "completed" and out.events[-3:] == (
            "resume",
            "execute",
            "handle",
        )
        assert len(rig.calls) == 1 and rig.repo.lookup("A", "A1").status == "cancelled"
    else:
        assert (
            out.status == "rejected" and not rig.calls and rig.repo.snapshot() == before
        )


def test_interleaved() -> None:
    rig = Rig(
        CANCEL,
        proposal("cancel_reservation", reservation_id="S1"),
        saver=InMemorySaver(),
    )
    first = rig.graph.start("a", "one", "r1")
    second = rig.graph.start("b", "two", "r2")
    assert (
        first.pending
        and second.pending
        and first.pending.reference != second.pending.reference
    )
    reply = ApprovalDecision(reference=first.pending.reference, choice="approve")
    with pytest.raises(AuthorizationError):
        rig.graph.resume("two", reply, actor("boss"))
    rig.graph.resume("one", reply, actor("boss"))
    assert rig.graph.state("two")["status"] == "pending_approval"
    assert rig.repo.lookup("A", "S1").status == "active" and len(rig.calls) == 1


pytestmark = pytest.mark.graph


def test_different_requester_cannot_resume_shared_checkpoint() -> None:
    saver = InMemorySaver()
    rig = Rig(CANCEL, saver=saver)
    paused = rig.graph.start("cancel", "t", "r")
    assert paused.pending
    other = Rig(ctx=actor("other"), saver=saver, repo=rig.repo)
    reply = ApprovalDecision(reference=paused.pending.reference, choice="approve")
    with pytest.raises(AuthorizationError):
        other.graph.resume("t", reply, actor("boss"))
    assert not other.calls and rig.graph.state("t")["status"] == "pending_approval"
    assert rig.graph.resume("t", reply, actor("boss")).result == "A1 cancelled"
