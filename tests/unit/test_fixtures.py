import pytest

from tests.support import READ, Rig


def test_factory(rig_factory: type[Rig]) -> None:
    first, second = rig_factory(READ), rig_factory(READ)
    first.graph.start("a", "t", "r")
    assert not second.calls and not second.model.history and not second.graph.state("t")
    assert first.repo is not second.repo


pytestmark = pytest.mark.unit
