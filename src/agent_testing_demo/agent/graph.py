import time
from collections.abc import Callable
from datetime import datetime
from typing import cast
from uuid import uuid4

from langchain_core.runnables import RunnableConfig, RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from ..domain.approval import ApprovalDecision
from ..domain.exceptions import AuthorizationError, BudgetError, ConflictError
from ..domain.models import ExecutionContext
from ..policies.retries import RetryPolicy, Sleeper
from ..providers.base import ModelProvider
from ..repositories.base import ReservationRepository
from ..tools.dispatch import Call, Dispatcher
from .nodes import Node, Nodes, end
from .routing import EDGES, route
from .state import AgentState, Outcome, project


def config(thread: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread}, "recursion_limit": 32}


class Workflow:
    def __init__(self, nodes: Nodes, saver: InMemorySaver):
        self._nodes = nodes
        builder = StateGraph(AgentState)
        handlers: dict[str, Node] = {
            "plan": nodes.plan,
            "validate": nodes.validate,
            "authorize": nodes.authorize,
            "approval": nodes.approval,
            "execute": nodes.execute,
            "retry": nodes.retry,
            "handle": nodes.handle,
        }
        for name, handler in handlers.items():
            builder.add_node(name, RunnableLambda(nodes.guarded(name, handler)))

        # First entry was reserved before interrupt. Only the resumed path returns.
        def wait(state: AgentState) -> dict[str, object]:
            update = nodes.wait(state)
            return update | {
                "steps_used": state["steps_used"] + 1,
                "events": [*state["events"], "resume"],
            }

        builder.add_node("wait", wait)
        builder.add_edge(START, "plan")
        for name, targets in EDGES.items():
            builder.add_conditional_edges(name, route, {k: k for k in [*targets, END]})
        self._graph = builder.compile(checkpointer=saver)

    def state(self, thread: str) -> AgentState:
        """Trusted diagnostic access for tests and evaluation only."""
        return cast(AgentState, self._graph.get_state(config(thread)).values)

    def start(self, text: str, thread: str, request: str) -> Outcome:
        if (
            not thread.strip()
            or not request.strip()
            or thread != thread.strip()
            or request != request.strip()
            or max(len(thread), len(request)) > 64
            or self.state(thread)
        ):
            raise ConflictError
        initial = AgentState(
            request_text=text,
            thread_id=thread,
            request_id=request,
            requester=self._nodes.ctx.model_dump_json(),
            decision="",
            raw_json="",
            pending="",
            grant="",
            provider_attempts=0,
            tool_attempts=0,
            steps_used=0,
            events=[],
            status="running",
            result="",
            error_code="",
            next_node="plan",
        )
        self._graph.invoke(initial, config(thread))
        return project(self.state(thread))

    def resume(
        self, thread: str, reply: ApprovalDecision, actor: ExecutionContext
    ) -> Outcome:
        state = self.state(thread)
        if (
            not state
            or state["status"] != "pending_approval"
            or state["thread_id"] != thread
        ):
            raise AuthorizationError
        self._nodes.check(state, reply, actor)
        if state["steps_used"] >= self._nodes.limit:
            self._graph.update_state(
                config(thread),
                end(BudgetError.code, error=BudgetError.code),
                as_node="handle",
            )
        else:
            self._graph.invoke(
                Command(
                    resume={
                        "actor": actor.model_dump_json(),
                        "reply": reply.model_dump_json(),
                    }
                ),
                config(thread),
            )
        return project(self.state(thread))


def build_graph(
    ctx: ExecutionContext,
    provider: ModelProvider,
    repo: ReservationRepository,
    clock: Callable[[], datetime],
    *,
    record: Callable[[Call], None] = lambda call: None,
    saver: InMemorySaver | None = None,
    reference: Callable[[], str] = lambda: uuid4().hex,
    policy: RetryPolicy | None = None,
    sleeper: Sleeper = time,
    limit: int = 20,
) -> Workflow:
    if not 0 <= limit <= 20:
        raise ValueError("Invalid budget")
    return Workflow(
        Nodes(
            ctx,
            provider,
            Dispatcher(repo, clock, record),
            clock,
            reference,
            policy or RetryPolicy(),
            sleeper,
            limit,
        ),
        saver or InMemorySaver(),
    )
