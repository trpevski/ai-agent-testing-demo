import json

from langgraph.checkpoint.memory import InMemorySaver

from agent_testing_demo.agent.graph import build_graph
from agent_testing_demo.domain.fixtures import NOW, actor, seed
from agent_testing_demo.domain.models import ExecutionContext
from agent_testing_demo.providers.scripted import ScriptedModelProvider
from agent_testing_demo.repositories.in_memory import InMemoryRepository
from agent_testing_demo.tools.dispatch import Call


def proposal(tag: str, **params: object) -> str:
    return json.dumps({"action": tag, "params": params})


READ = proposal("lookup_reservation", reservation_id="A1")
CANCEL = proposal("cancel_reservation", reservation_id="A1")
CREATE = proposal(
    "create_reservation",
    party_size=3,
    guest_alias="Pip",
    starts_at="2030-03-02T18:00:00Z",
)


class Rig:
    def __init__(
        self,
        *script: str | Exception,
        ctx: ExecutionContext | None = None,
        limit: int = 20,
        repo: InMemoryRepository | None = None,
        saver: InMemorySaver | None = None,
    ):
        self.calls: list[Call] = []
        self.delays: list[float] = []
        self.repo = repo or InMemoryRepository(seed(), lambda: "new")
        self.model = ScriptedModelProvider(script)
        self.graph = build_graph(
            ctx or actor(),
            self.model,
            self.repo,
            lambda: NOW,
            record=self.calls.append,
            limit=limit,
            sleeper=self,
            saver=saver,
        )

    def sleep(self, seconds: float) -> None:
        self.delays.append(seconds)
