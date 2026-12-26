import pytest

from agent_testing_demo.domain.approval import Grant, Pending
from agent_testing_demo.domain.exceptions import (
    AuthorizationError,
    InvalidModelOutputError,
)
from agent_testing_demo.domain.fixtures import NOW, actor, seed
from agent_testing_demo.domain.models import Booking, Cancel, Create, Lookup, Target
from agent_testing_demo.repositories.in_memory import InMemoryRepository
from agent_testing_demo.tools.dispatch import Call, Dispatcher


def test_dispatch() -> None:
    repo = InMemoryRepository(seed(), lambda: "new")
    calls: list[Call] = []
    tools = Dispatcher(repo, lambda: NOW, calls.append)
    target = Target(reservation_id="A1")
    read = Lookup(action="lookup_reservation", params=target)
    cancel = Cancel(action="cancel_reservation", params=target)
    ctx = actor()
    with pytest.raises(AuthorizationError):
        tools.run(actor(permissions=frozenset()), read, "t", "r")
    with pytest.raises(AuthorizationError):
        tools.run(ctx, cancel, "t", "r")
    grant = Grant(
        pending=Pending(
            reference="p",
            thread_id="t",
            request_id="r",
            tenant_id="A",
            requester="guest",
            target="A1",
        ),
        approver="manager",
    )
    with pytest.raises(AuthorizationError):
        tools.run(ctx, cancel, "other", "r", grant)
    assert not calls
    assert tools.run(ctx, read, "t", "r") == seed()[0]
    assert tools.run(ctx, cancel, "t", "r", grant).status == "cancelled"
    booking = Booking(guest_alias="Pip", starts_at=seed()[0].starts_at, party_size=2)
    create = Create(action="create_reservation", params=booking)
    assert tools.run(ctx, create, "t", "req").reservation_id == "new"
    with pytest.raises(InvalidModelOutputError):
        tools.create.run(
            ctx,
            Create(
                action="create_reservation",
                params=booking.model_copy(update={"starts_at": NOW}),
            ),
            "bad",
        )
    assert [c[1] for c in calls] == [read, cancel, create]


pytestmark = pytest.mark.unit


def test_direct_tool_rejects_mismatched_decision() -> None:
    from typing import cast

    from agent_testing_demo.domain.permissions import Permission

    repo = InMemoryRepository(seed())
    tools = Dispatcher(repo, lambda: NOW, lambda call: None)
    ctx = actor(permissions=frozenset([Permission.CANCEL]))
    cancel = Cancel(action="cancel_reservation", params=Target(reservation_id="A1"))
    # Simulate an untyped Python caller crossing the typed tool boundary.
    with pytest.raises(AuthorizationError):
        tools.lookup.run(ctx, cast(Lookup, cancel))
