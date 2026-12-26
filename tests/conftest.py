import os

import pytest

from agent_testing_demo.config import LiveSettings
from agent_testing_demo.domain.exceptions import PermanentProviderError
from tests.support import Rig

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--run-live", action="store_true")


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    live = [item for item in items if item.get_closest_marker("live_llm")]
    if not config.getoption("--run-live"):
        for item in live:
            item.add_marker(pytest.mark.skip(reason="requires explicit --run-live"))
        return
    if not live or len(live) != len(items) or config.getoption("-m") != "live_llm":
        raise pytest.UsageError("Select only tests/live with -m live_llm")
    try:
        LiveSettings.load(opt_in=True)
    except PermanentProviderError:
        raise pytest.UsageError(
            "Live evaluation requires explicit environment configuration"
        ) from None
    for item in live:
        item.add_marker(pytest.mark.enable_socket)


@pytest.fixture
def rig_factory() -> type["Rig"]:
    return Rig
