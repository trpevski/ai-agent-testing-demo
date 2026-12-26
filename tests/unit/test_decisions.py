import json

import pytest

from agent_testing_demo.domain.exceptions import InvalidModelOutputError
from agent_testing_demo.domain.models import parse


@pytest.mark.parametrize(
    ("tag", "params"),
    [
        ("lookup_reservation", {"reservation_id": "A1"}),
        ("cancel_reservation", {"reservation_id": "S1"}),
        (
            "create_reservation",
            {
                "party_size": 1,
                "guest_alias": "Pip",
                "starts_at": "2030-03-01T12:00:00Z",
            },
        ),
        ("finish", {"reason": "unsupported"}),
        (
            "request_clarification",
            {"question": "Time?", "missing_fields": ["starts_at"]},
        ),
    ],
)
def test_union(tag: str, params: dict[str, object]) -> None:
    def raw(p: dict[str, object]) -> str:
        return json.dumps({"action": tag, "params": p})

    assert parse(raw(params)).action == tag
    first = next(iter(params))
    for value in [
        "{",
        "{}",
        raw({}),
        raw({**params, first: False}),
        raw({**params, "tenant_id": "B"}),
        raw(params).replace(tag, "unknown"),
    ]:
        with pytest.raises(InvalidModelOutputError):
            parse(value)


pytestmark = pytest.mark.unit
