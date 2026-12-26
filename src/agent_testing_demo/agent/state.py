from dataclasses import dataclass
from typing import TypedDict

from ..domain.approval import Pending


class AgentState(TypedDict):
    request_text: str
    request_id: str
    thread_id: str
    requester: str
    raw_json: str
    decision: str
    pending: str
    grant: str
    provider_attempts: int
    tool_attempts: int
    steps_used: int
    status: str
    error_code: str
    events: list[str]
    result: str
    next_node: str


@dataclass(frozen=True)
class Outcome:
    status: str
    result: str
    error_code: str
    pending: Pending | None
    provider_attempts: int
    tool_attempts: int
    steps_used: int
    events: tuple[str, ...]


def project(state: AgentState) -> Outcome:
    pending = (
        Pending.model_validate_json(state["pending"]) if state["pending"] else None
    )
    return Outcome(
        state["status"],
        state["result"],
        state["error_code"],
        pending,
        state["provider_attempts"],
        state["tool_attempts"],
        state["steps_used"],
        tuple(state["events"]),
    )
