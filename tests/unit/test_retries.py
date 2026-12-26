import pytest

from agent_testing_demo.domain.exceptions import (
    AuthorizationError,
    PermanentProviderError,
    ToolTimeoutError,
    TransientProviderError,
)
from agent_testing_demo.policies.retries import Operation, RetryPolicy


@pytest.mark.parametrize("op", ["provider", "lookup", "mutation"])
def test_retry(op: Operation) -> None:
    policy = RetryPolicy()
    assert policy.retryable(op, ToolTimeoutError()) == (op == "lookup")
    assert policy.retryable(op, TransientProviderError()) == (op == "provider")
    for e in [AuthorizationError(), PermanentProviderError()]:
        assert not policy.retryable(op, e)
    assert [policy.delay(op, n) for n in range(1, 4)] == (
        [None] * 3 if op == "mutation" else [0.1, 0.2, None]
    )


pytestmark = pytest.mark.unit
