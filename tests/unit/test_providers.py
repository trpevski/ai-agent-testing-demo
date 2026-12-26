import pytest

from agent_testing_demo.domain.exceptions import (
    PermanentProviderError,
    ScriptExhaustedError,
    TransientProviderError,
)
from agent_testing_demo.providers.base import ModelProvider
from agent_testing_demo.providers.scripted import ScriptedModelProvider


def test_fifo() -> None:
    p = ScriptedModelProvider([TimeoutError(), "{", ValueError()])
    model: ModelProvider = p
    for text, kind in [
        ("a", TransientProviderError),
        ("c", PermanentProviderError),
        ("d", ScriptExhaustedError),
    ]:
        with pytest.raises(kind):
            model.plan(text)
        if text == "a":
            assert model.plan("b") == "{"
    assert p.history == tuple("abcd") and p.call_count == 4
    q = ScriptedModelProvider(["one", "two"])
    assert [q.plan("x"), q.plan("y")] == ["one", "two"]


pytestmark = pytest.mark.unit
