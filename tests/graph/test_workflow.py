import pytest

from agent_testing_demo.domain.fixtures import seed
from agent_testing_demo.domain.models import parse
from tests.support import CREATE, READ, Rig, proposal


@pytest.mark.parametrize(
    ("raw", "expected"), [(READ, "A1 active"), (CREATE, "new active")]
)
def test_success(raw: str, expected: str) -> None:
    rig = Rig(raw)
    out = rig.graph.start("a", "t", "r")
    assert out.status == "completed" and out.result == expected
    assert out.events == (
        "plan",
        "validate",
        "authorize",
        "approval",
        "execute",
        "handle",
    )
    assert rig.model.call_count == out.provider_attempts == out.tool_attempts == 1
    assert rig.calls == [("A", parse(raw), "t", "r")]
    assert len(rig.repo.snapshot()) == len(seed()) + int(raw == CREATE)


@pytest.mark.parametrize(
    ("raw", "status"),
    [
        (
            proposal(
                "request_clarification", question="Time?", missing_fields=["starts_at"]
            ),
            "clarification",
        ),
        (
            proposal("create_reservation", guest_alias="Pip", party_size=3),
            "invalid_output",
        ),
        (proposal("finish", reason="completed"), "completed"),
        (proposal("unknown"), "invalid_output"),
        (CREATE.replace("2030", "2020"), "invalid_output"),
        (CREATE.replace("3,", "0,"), "invalid_output"),
    ],
)
def test_non_tools(raw: str, status: str) -> None:
    rig = Rig(raw)
    out = rig.graph.start("a", "t", "r")
    assert out.status == status and not rig.calls and rig.model.call_count == 1
    assert out.result == ("Time?" if status == "clarification" else "")
    assert rig.repo.snapshot() == tuple(seed())


pytestmark = pytest.mark.graph
