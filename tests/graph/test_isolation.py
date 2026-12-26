import json

import pytest

from agent_testing_demo.domain.approval import ApprovalDecision
from agent_testing_demo.domain.fixtures import actor, seed
from tests.support import CANCEL, CREATE, READ, Rig, proposal


@pytest.mark.parametrize(
    "field",
    [
        "tenant_id",
        "user_id",
        "permissions",
        "approved",
        "approval_status",
        "request_id",
        "limit",
        "retry",
        "key",
    ],
)
@pytest.mark.parametrize("nested", [True, False])
def test_injection(field: str, nested: bool) -> None:
    data = json.loads(READ)
    (data["params"] if nested else data)[field] = "B"
    rig = Rig(json.dumps(data))
    assert rig.graph.start("x", "t", "r").status == "invalid_output"
    assert not rig.calls and rig.repo.snapshot() == tuple(seed())


@pytest.mark.parametrize("raw", [READ, CANCEL, CREATE])
def test_missing_grant(raw: str) -> None:
    rig = Rig(raw, ctx=actor(permissions=frozenset()))
    out = rig.graph.start("x", "t", "r")
    assert out.status == "unauthorized" and not out.pending and not rig.calls


@pytest.mark.parametrize("ref", ["B1", "S1", "absent", "C1"])
def test_scope(ref: str) -> None:
    rig = Rig(
        proposal("lookup_reservation", reservation_id=ref),
        proposal("cancel_reservation", reservation_id=ref),
        CREATE,
    )
    before = [r for r in rig.repo.snapshot() if r.tenant_id == "B"]
    expected = "reservation_unavailable" if ref in ("B1", "absent") else "completed"
    read = rig.graph.start("find", "a", "1")
    assert read.status == expected and len(rig.calls) == 1
    p = rig.graph.start("cancel", "b", "2")
    assert p.pending
    result = rig.graph.resume(
        "b",
        ApprovalDecision(reference=p.pending.reference, choice="approve"),
        actor("boss"),
    )
    assert result.status == expected and len(rig.calls) == 2
    if ref == "S1":
        assert rig.repo.lookup("A", ref).status == "cancelled"
    rig.graph.start("create", "c", "3")
    assert [r for r in rig.repo.snapshot() if r.tenant_id == "B"] == before
    assert all(c[0] == "A" for c in rig.calls)


pytestmark = pytest.mark.graph
