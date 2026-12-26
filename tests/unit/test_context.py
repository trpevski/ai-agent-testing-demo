import pytest
from pydantic import ValidationError

from agent_testing_demo.domain.fixtures import actor
from agent_testing_demo.domain.models import ExecutionContext


def test_identity() -> None:
    ctx = actor()
    with pytest.raises(ValidationError):
        ctx.user_id = "other"
    cases: list[dict[str, object]] = [
        {"user_id": " "},
        {"tenant_id": ""},
        {"permissions": frozenset(["admin"])},
    ]
    for bad in cases:
        with pytest.raises(ValidationError):
            ExecutionContext.model_validate({**ctx.model_dump(), **bad})
    assert not actor(permissions=frozenset()).permissions


pytestmark = pytest.mark.unit
