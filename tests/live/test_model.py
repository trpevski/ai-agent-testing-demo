import json
import time
from pathlib import Path

import pytest

from agent_testing_demo.config import LiveSettings
from agent_testing_demo.providers.openai import OpenAIModelProvider
from evaluations.runner import run


@pytest.mark.live_llm
def test_model(request: pytest.FixtureRequest) -> None:
    enabled = request.config.getoption("--run-live") is True
    settings = LiveSettings.load(opt_in=enabled)
    provider = OpenAIModelProvider.live(opt_in=enabled)
    report = run(lambda case: provider, mode="live", model=settings.model, sleeper=time)
    Path("evaluation-results.json").write_text(json.dumps(report, indent=2))
    assert report["cases"]
