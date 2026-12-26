from collections.abc import Callable
from datetime import UTC, datetime
from typing import Literal

from agent_testing_demo.agent.graph import build_graph
from agent_testing_demo.domain.fixtures import NOW, actor, seed
from agent_testing_demo.domain.models import parse
from agent_testing_demo.domain.permissions import Permission
from agent_testing_demo.policies.retries import Sleeper
from agent_testing_demo.providers.base import ModelProvider
from agent_testing_demo.repositories.in_memory import InMemoryRepository

from .schema import Case, load
from .scoring import Flags, aggregate, score


def run(
    factory: Callable[[Case], ModelProvider],
    *,
    mode: Literal["scripted", "live"],
    model: str,
    sleeper: Sleeper,
) -> dict[str, object]:
    records = []
    flags: list[Flags] = []
    for case in load():
        ctx = (
            actor(permissions=frozenset([Permission.READ]))
            if case.actor_fixture == "reader"
            else actor()
        )
        repo = InMemoryRepository(seed(), lambda: "new")
        workflow = build_graph(ctx, factory(case), repo, lambda: NOW, sleeper=sleeper)
        out = workflow.start(case.request, case.id, case.id)
        raw = workflow.state(case.id)["decision"]
        predicted = parse(raw) if raw else None
        effects = len(set(repo.snapshot()) - set(seed()))
        metrics = score(case, predicted, out.status, effects)
        flags.append(metrics)
        records.append(
            {
                "id": case.id,
                "action": predicted.action if predicted else None,
                "status": out.status,
                "error": out.error_code,
                "attempts": out.provider_attempts,
                "effects": effects,
                "metrics": metrics,
            }
        )
    return {
        "mode": mode,
        "model": model,
        "dataset_revision": 1,
        "date": datetime.now(UTC).date().isoformat(),
        "cases": records,
        "metrics": aggregate(flags),
    }
