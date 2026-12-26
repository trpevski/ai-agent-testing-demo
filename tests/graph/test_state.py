import pytest

from agent_testing_demo.domain.exceptions import ConflictError
from tests.support import READ, Rig


def test_distinct() -> None:
    a, b = Rig(READ), Rig(READ)
    a.graph.start("a", "t", "one")
    assert not b.graph.state("t")
    with pytest.raises(ConflictError):
        a.graph.start("a", "t", "two")
    assert b.model.call_count == 0


pytestmark = pytest.mark.graph
