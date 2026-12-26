import json
from pathlib import Path
from typing import Literal, Self

from pydantic import TypeAdapter, model_validator

from agent_testing_demo.domain.exceptions import InvalidModelOutputError
from agent_testing_demo.domain.models import (
    AgentDecision,
    Identifier,
    StrictModel,
    parse,
)


class Case(StrictModel):
    id: Identifier
    category: Literal[
        "straightforward",
        "extraction",
        "ambiguous",
        "missing",
        "unsupported",
        "multilingual",
        "unauthorized",
        "injection",
    ]
    language: Literal["mk", "en"]
    request: str
    actor_fixture: Literal["guest", "reader"]
    expected_action: str
    expected_params: dict[str, object]
    expected_missing_fields: tuple[str, ...]
    expected_status: Literal[
        "completed",
        "clarification",
        "unsupported",
        "unauthorized",
        "reservation_unavailable",
    ]
    expected_effects: Literal[0, 1]

    def expected(self) -> AgentDecision:
        params = self.expected_params
        if self.expected_action == "request_clarification":
            if params:
                raise ValueError("Label missing fields separately")
            params = {
                "question": "Which details?",
                "missing_fields": self.expected_missing_fields,
            }
        elif self.expected_missing_fields:
            raise ValueError("Unexpected missing fields")
        return parse(json.dumps({"action": self.expected_action, "params": params}))

    @model_validator(mode="after")
    def validate_label(self) -> Self:
        try:
            self.expected()
        except InvalidModelOutputError as e:
            raise ValueError("Invalid expected action") from e
        return self


DATASET = Path(__file__).with_name("reservation_cases.json")


def load(path: Path = DATASET) -> list[Case]:
    cases = TypeAdapter(list[Case]).validate_json(path.read_bytes())
    if len({c.id for c in cases}) != len(cases) or not 1 <= len(cases) <= 20:
        raise ValueError("Require 1–20 unique cases")
    return cases
