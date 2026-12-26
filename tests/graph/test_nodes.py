import pytest

from agent_testing_demo.domain.exceptions import PermanentProviderError
from agent_testing_demo.domain.fixtures import actor
from tests.support import READ, Rig, proposal


@pytest.mark.parametrize(
    ("raw", "expected", "last"),
    [
        ("{", "invalid_output", "validate"),
        (proposal("finish", reason="unsupported"), "unsupported", "validate"),
        (READ, "unauthorized", "authorize"),
        (PermanentProviderError(), "failed", "plan"),
    ],
)
def test_stops(raw: str | Exception, expected: str, last: str) -> None:
    rig = Rig(raw, ctx=actor(permissions=frozenset()))
    out = rig.graph.start("a", "t", "r")
    assert out.status == expected and out.events[-1] == last
    assert not rig.calls and rig.model.history == ("a",)
    assert rig.graph.state("t")["raw_json"] == ""


pytestmark = pytest.mark.graph
