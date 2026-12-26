import pytest

from agent_testing_demo.domain.exceptions import (
    ApplicationError,
    PermanentProviderError,
)


def test_codes() -> None:
    kinds = ApplicationError.__subclasses__() + PermanentProviderError.__subclasses__()
    assert len({k.code for k in kinds}) == len(kinds)
    assert all("private" not in k("private").code for k in kinds)


pytestmark = pytest.mark.unit
