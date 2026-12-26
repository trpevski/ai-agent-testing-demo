"""Run reproducible reservation scenarios through the compiled application graph."""

import argparse
from dataclasses import dataclass

from .agent.graph import build_graph
from .agent.state import Outcome
from .domain.approval import ApprovalDecision
from .domain.exceptions import ToolTimeoutError
from .domain.fixtures import NOW, actor, seed
from .domain.models import Reservation
from .domain.permissions import Permission
from .providers.scripted import ScriptedModelProvider
from .repositories.in_memory import InMemoryRepository
from .tools.dispatch import Call

READ = '{"action":"lookup_reservation","params":{"reservation_id":"A1"}}'
CANCEL = '{"action":"cancel_reservation","params":{"reservation_id":"A1"}}'
CREATE = '{"action":"create_reservation","params":{"guest_alias":"Pip","party_size":3,"starts_at":"2030-03-02T18:00:00Z"}}'
INVALID = (
    '{"action":"lookup_reservation","params":{"reservation_id":"A1","tenant_id":"B"}}'
)


@dataclass(frozen=True)
class Scenario:
    proposal: str
    status: str
    calls: int
    result: str = ""
    effects: int = 0
    timeouts: int = 0


SCENARIOS = {
    "successful_lookup": Scenario(READ, "completed", 1, "A1 active"),
    "unauthorized_tool": Scenario(READ, "unauthorized", 0),
    "invalid_output": Scenario(INVALID, "invalid_output", 0),
    "retry_success": Scenario(READ, "completed", 2, "A1 active", timeouts=1),
    "retry_failure": Scenario(READ, "retry_limit_exceeded", 3, timeouts=3),
    "approval_workflow": Scenario(CANCEL, "completed", 1, "A1 cancelled", effects=1),
    "duplicate_protection": Scenario(CREATE, "completed", 2, "N1 active", effects=1),
}


class DemoStore(InMemoryRepository):
    def __init__(self, timeouts: int):
        super().__init__(seed(), lambda: "N1")
        self.timeouts = timeouts

    def lookup(self, tenant: str, reservation_id: str) -> Reservation:
        if self.timeouts:
            self.timeouts -= 1
            raise ToolTimeoutError
        return super().lookup(tenant, reservation_id)


class DemoSleeper:
    def sleep(self, seconds: float) -> None:
        print(f"Retry scheduled after {seconds:.1f}s (simulated)")


def run(name: str) -> int:
    scenario = SCENARIOS[name]
    repeats = 2 if name == "duplicate_protection" else 1
    provider = ScriptedModelProvider([scenario.proposal] * repeats)
    store = DemoStore(scenario.timeouts)
    before = set(store.snapshot())
    calls: list[Call] = []
    requester = (
        actor(permissions=frozenset()) if name == "unauthorized_tool" else actor()
    )
    graph = build_graph(
        requester,
        provider,
        store,
        lambda: NOW,
        record=calls.append,
        sleeper=DemoSleeper(),
    )

    def show(outcome: Outcome) -> int:
        effects = len(set(store.snapshot()) - before)
        tools = ", ".join(call[1].action for call in calls) or "none"
        print(
            f"{outcome.status} | result={outcome.result or '-'} | plans={provider.call_count} | tools={len(calls)} [{tools}] | changes={effects}"
        )
        return effects

    outcome = graph.start(name, "first", "booking-request")
    if name == "approval_workflow":
        changes = show(outcome)
        if (
            not outcome.pending
            or calls
            or changes
            or outcome.status != "pending_approval"
        ):
            return 1
        reply = ApprovalDecision(reference=outcome.pending.reference, choice="approve")
        outcome = graph.resume(
            "first",
            reply,
            actor("manager", permissions=frozenset([Permission.APPROVE])),
        )
    elif repeats == 2:
        if (
            show(outcome) != 1
            or outcome.result != scenario.result
            or outcome.status != "completed"
        ):
            return 1
        outcome = graph.start(name, "second", "booking-request")

    changes = show(outcome)
    return int(
        (outcome.status, outcome.result, len(calls), changes, provider.call_count)
        != (scenario.status, scenario.result, scenario.calls, scenario.effects, repeats)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS)
    return run(parser.parse_args(argv).scenario)


if __name__ == "__main__":
    raise SystemExit(main())
