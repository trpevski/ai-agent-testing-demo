from collections.abc import Callable
from datetime import datetime

from langgraph.types import interrupt

from ..domain.approval import ApprovalDecision, Grant, Pending
from ..domain.exceptions import (
    ApplicationError,
    AuthorizationError,
    BudgetError,
    ConflictError,
    InvalidModelOutputError,
    ReservationNotFoundError,
    RetryLimitExceededError,
    ToolTimeoutError,
    UnknownOutcomeError,
)
from ..domain.models import (
    Cancel,
    Clarify,
    Create,
    ExecutionContext,
    Finish,
    Lookup,
    ToolDecision,
    parse,
)
from ..domain.reservations import validate_booking
from ..policies.approval import resolve
from ..policies.authorization import authorize
from ..policies.retries import Operation, RetryPolicy, Sleeper
from ..providers.base import ModelProvider
from ..tools.dispatch import Dispatcher
from .state import AgentState

type Update = dict[str, object]
type Node = Callable[[AgentState], Update]


def end(status: str, result: str = "", error: str = "") -> Update:
    return {
        "status": status,
        "result": result,
        "error_code": error,
        "pending": "",
        "grant": "",
        "raw_json": "",
        "next_node": "",
    }


def tool(s: AgentState) -> ToolDecision:
    action = parse(s["decision"])
    if not isinstance(action, (Create, Cancel, Lookup)):
        raise AuthorizationError
    return action


def operation(s: AgentState) -> Operation:
    if not s["decision"]:
        return "provider"
    return "lookup" if isinstance(tool(s), Lookup) else "mutation"


class Nodes:
    def __init__(
        self,
        ctx: ExecutionContext,
        provider: ModelProvider,
        dispatcher: Dispatcher,
        clock: Callable[[], datetime],
        reference: Callable[[], str],
        policy: RetryPolicy,
        sleeper: Sleeper,
        limit: int,
    ):
        self.ctx = ctx
        self.provider = provider
        self.dispatcher = dispatcher
        self.clock = clock
        self.reference = reference
        self.policy = policy
        self.sleeper = sleeper
        self.limit = limit

    def guarded(self, name: str, node: Node) -> Node:
        def run(state: AgentState) -> Update:
            steps = state["steps_used"] + 1
            if steps > self.limit:
                return end(BudgetError.code, error=BudgetError.code)
            counts: Update = {"steps_used": steps, "events": [*state["events"], name]}
            if name == "plan":
                counts["provider_attempts"] = state["provider_attempts"] + 1
            if name == "execute":
                if steps == self.limit:
                    return end(BudgetError.code, error=BudgetError.code)
                counts["tool_attempts"] = state["tool_attempts"] + 1
            try:
                update = node(state)
            except ApplicationError as error:
                update = self.failure(state, error)
            return counts | update

        return run

    def failure(self, s: AgentState, error: ApplicationError) -> Update:
        op = operation(s)
        if self.policy.retryable(op, error):
            return {"error_code": error.code, "next_node": "retry"}
        if isinstance(error, ToolTimeoutError) and op == "mutation":
            error = UnknownOutcomeError()
        if isinstance(
            error,
            (
                AuthorizationError,
                InvalidModelOutputError,
                ReservationNotFoundError,
                ConflictError,
                UnknownOutcomeError,
                BudgetError,
            ),
        ):
            return end(error.code, error=error.code)
        return end("failed", error=error.code)

    def plan(self, s: AgentState) -> Update:
        return {
            "raw_json": self.provider.plan(s["request_text"]),
            "next_node": "validate",
            "error_code": "",
        }

    def validate(self, s: AgentState) -> Update:
        decision = parse(s["raw_json"])
        data: Update = {
            "decision": decision.model_dump_json(),
            "raw_json": "",
            "next_node": "authorize",
        }
        if isinstance(decision, Create):
            # Retain valid structured output for scoring even on business rejection.
            try:
                validate_booking(decision.params, self.clock())
            except InvalidModelOutputError as exc:
                return data | end(exc.code, error=exc.code)
        if isinstance(decision, Clarify):
            return data | end("clarification", decision.params.question)
        if isinstance(decision, Finish):
            return data | end(decision.params.reason)
        return data

    def authorize(self, s: AgentState) -> Update:
        authorize(self.ctx, tool(s))
        return {"next_node": "approval"}

    def approval(self, s: AgentState) -> Update:
        action = tool(s)
        if not isinstance(action, Cancel):
            return {"next_node": "execute"}
        # interrupt discards the wait node's partial updates. Charge its first entry here.
        used = s["steps_used"] + 2
        if used > self.limit:
            raise BudgetError
        p = Pending(
            reference=self.reference(),
            thread_id=s["thread_id"],
            request_id=s["request_id"],
            tenant_id=self.ctx.tenant_id,
            requester=self.ctx.user_id,
            target=action.params.reservation_id,
        )
        return {
            "next_node": "wait",
            "pending": p.model_dump_json(),
            "status": "pending_approval",
            "steps_used": used,
            "events": [*s["events"], "approval", "wait"],
        }

    def check(
        self, s: AgentState, reply: ApprovalDecision, actor: ExecutionContext
    ) -> Grant | None:
        action = tool(s)
        if (
            not isinstance(action, Cancel)
            or s["requester"] != self.ctx.model_dump_json()
        ):
            raise AuthorizationError
        return resolve(
            Pending.model_validate_json(s["pending"]),
            reply,
            actor,
            self.ctx,
            s["thread_id"],
            s["request_id"],
            action,
        )

    def wait(self, s: AgentState) -> Update:
        p = Pending.model_validate_json(s["pending"])
        answer = interrupt(
            {
                "reference": p.reference,
                "action": "cancel_reservation",
                "target": p.target,
            }
        )
        grant = self.check(
            s,
            ApprovalDecision.model_validate_json(answer["reply"]),
            ExecutionContext.model_validate_json(answer["actor"]),
        )
        if not grant:
            return end("rejected")
        return {
            "next_node": "execute",
            "status": "running",
            "pending": "",
            "grant": grant.model_dump_json(),
        }

    def execute(self, s: AgentState) -> Update:
        grant = Grant.model_validate_json(s["grant"]) if s["grant"] else None
        row = self.dispatcher.run(
            self.ctx, tool(s), s["thread_id"], s["request_id"], grant
        )
        return {
            "result": f"{row.reservation_id} {row.status.value}",
            "next_node": "handle",
            "error_code": "",
        }

    def retry(self, s: AgentState) -> Update:
        op = operation(s)
        attempts = s["provider_attempts"] if op == "provider" else s["tool_attempts"]
        delay = self.policy.delay(op, attempts)
        if delay is None:
            return end(RetryLimitExceededError.code, error=RetryLimitExceededError.code)
        if s["steps_used"] + 1 + (2 if op == "lookup" else 1) > self.limit:
            raise BudgetError
        self.sleeper.sleep(delay)
        return {"next_node": "plan" if op == "provider" else "execute"}

    def handle(self, s: AgentState) -> Update:
        return end("completed", s["result"])
