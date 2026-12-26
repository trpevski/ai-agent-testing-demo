import pytest

from agent_testing_demo.domain.approval import ApprovalDecision
from agent_testing_demo.domain.fixtures import actor, seed
from tests.support import CANCEL, CREATE, Rig, proposal


def test_lifecycle() -> None:
    read = proposal("lookup_reservation", reservation_id="new")
    rig = Rig(CREATE, read, proposal("cancel_reservation", reservation_id="new"), read)
    assert rig.graph.start("book", "1", "1").result == "new active"
    assert rig.graph.start("read", "2", "2").result == "new active"
    p = rig.graph.start("cancel", "3", "3")
    assert p.pending
    assert (
        rig.graph.resume(
            "3",
            ApprovalDecision(reference=p.pending.reference, choice="approve"),
            actor("manager"),
        ).result
        == "new cancelled"
    )
    assert rig.graph.start("read", "4", "4").result == "new cancelled"
    foreign = Rig(read, ctx=actor("other", "B"), repo=rig.repo)
    assert foreign.graph.start("read", "5", "5").status == "reservation_unavailable"
    assert [c[1].action for c in rig.calls + foreign.calls] == [
        "create_reservation",
        "lookup_reservation",
        "cancel_reservation",
        "lookup_reservation",
        "lookup_reservation",
    ]


def test_replays() -> None:
    rig = Rig(CREATE, CREATE, CREATE.replace("Pip", "Zig"), CANCEL, CANCEL)
    for t in ("1", "2"):
        assert rig.graph.start("create", t, "r").result == "new active"
    assert rig.graph.start("create", "3", "r").status == "conflict"
    assert len(rig.repo.snapshot()) == len(seed()) + 1
    for t in ("4", "5"):
        p = rig.graph.start("cancel", t, "r")
        assert p.pending
        out = rig.graph.resume(
            t,
            ApprovalDecision(reference=p.pending.reference, choice="approve"),
            actor("manager"),
        )
        assert out.result == "A1 cancelled"
    assert len(rig.calls) == 5 and rig.repo.lookup("A", "new").guest_alias == "Pip"


pytestmark = pytest.mark.integration
