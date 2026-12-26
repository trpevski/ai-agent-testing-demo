import pytest

from agent_testing_demo.config import LiveSettings
from agent_testing_demo.domain.exceptions import PermanentProviderError


@pytest.mark.parametrize(
    "missing", ["flag", "RUN_LIVE_LLM", "OPENAI_MODEL", "OPENAI_API_KEY"]
)
def test_explicit(missing: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("RUN_LIVE_LLM", "OPENAI_MODEL", "OPENAI_API_KEY"):
        monkeypatch.setenv(k, " " if missing == k else "1")
    with pytest.raises(PermanentProviderError):
        LiveSettings.load(opt_in=missing != "flag")
    assert "private" not in repr(LiveSettings("demo", "private"))


pytestmark = pytest.mark.unit


def test_disabled_before_import(monkeypatch: pytest.MonkeyPatch) -> None:
    from agent_testing_demo.providers import openai

    def forbidden(name: str) -> None:
        raise AssertionError("SDK should not be loaded")

    monkeypatch.setattr(openai, "import_module", forbidden)
    monkeypatch.delenv("RUN_LIVE_LLM", raising=False)
    with pytest.raises(PermanentProviderError):
        openai.OpenAIModelProvider.live(opt_in=True)
