import pytest

import agent_testing_demo


@pytest.mark.unit
def test_package() -> None:
    assert agent_testing_demo.__name__ == "agent_testing_demo"
