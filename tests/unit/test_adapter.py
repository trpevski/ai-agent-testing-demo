from typing import Any

import pytest

from agent_testing_demo.domain.exceptions import (
    InvalidModelOutputError,
    PermanentProviderError,
    TransientProviderError,
)
from agent_testing_demo.domain.models import parse
from agent_testing_demo.providers.openai import OpenAIModelProvider
from agent_testing_demo.providers.scripted import ScriptedModelProvider


def test_transport() -> None:
    raw = '{"action":"lookup_reservation","params":{"reservation_id":"A1"}}'
    calls = []

    def send(text: str, schema: dict[str, Any]) -> str:
        assert schema["type"] == "object" and "decision" in schema["required"]
        calls.append(text)
        return '{"decision":' + raw + "}"

    assert parse(OpenAIModelProvider(send).plan("find")) == parse(
        ScriptedModelProvider([raw]).plan("find")
    )
    assert calls == ["find"]


@pytest.mark.parametrize(
    ("value", "kind"),
    [
        (TimeoutError(), TransientProviderError),
        (ValueError("private"), PermanentProviderError),
        ("{}", InvalidModelOutputError),
        ("{", InvalidModelOutputError),
    ],
)
def test_errors(value: str | Exception, kind: type[Exception]) -> None:
    def send(text: str, schema: dict[str, Any]) -> str:
        if isinstance(value, Exception):
            raise value
        return value

    with pytest.raises(kind) as error:
        OpenAIModelProvider(send).plan("find")
    assert "private" not in str(error.value)


pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (429, "rate_limit_exceeded", TransientProviderError),
        (429, "insufficient_quota", PermanentProviderError),
        (401, "invalid_credentials", PermanentProviderError),
        (503, "unavailable", TransientProviderError),
    ],
)
def test_classifies_once(status: int, code: str, expected: type[Exception]) -> None:
    class TransportError(Exception):
        def __init__(self) -> None:
            self.status_code = status
            self.code = code

    invoked = []

    def send(text: str, schema: dict[str, Any]) -> str:
        invoked.append(text)
        raise TransportError

    with pytest.raises(expected):
        OpenAIModelProvider(send).plan("lookup")
    assert invoked == ["lookup"]


def test_sdk_contract_with_local_double(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from agent_testing_demo.providers import openai
    from tests.support import READ

    for key, value in (
        ("OPENAI_MODEL", "test-model"),
        ("OPENAI_API_KEY", "fixture"),
        ("RUN_LIVE_LLM", "1"),
    ):
        monkeypatch.setenv(key, value)

    response = SimpleNamespace(
        status="completed", output=[], output_text='{"decision":' + READ + "}"
    )

    def create(**options: Any) -> SimpleNamespace:
        assert options["model"] == "test-model" and options["store"] is False
        assert options["text"]["format"]["strict"] is True
        return response

    def client(**options: Any) -> SimpleNamespace:
        assert options["max_retries"] == 0 and options["timeout"] == 15
        return SimpleNamespace(responses=SimpleNamespace(create=create))

    monkeypatch.setattr(
        openai, "import_module", lambda name: SimpleNamespace(OpenAI=client)
    )
    model = OpenAIModelProvider.live(opt_in=True)
    assert parse(model.plan("lookup")) == parse(READ)
    response.status = "incomplete"
    with pytest.raises(InvalidModelOutputError):
        model.plan("lookup")
    response.output = [SimpleNamespace(content=[SimpleNamespace(type="refusal")])]
    with pytest.raises(PermanentProviderError):
        model.plan("lookup")
