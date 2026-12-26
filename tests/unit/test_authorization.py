import pytest

from agent_testing_demo.domain.exceptions import AuthorizationError
from agent_testing_demo.domain.fixtures import NOW, actor
from agent_testing_demo.domain.models import Booking, Cancel, Create, Lookup, Target
from agent_testing_demo.domain.permissions import Permission
from agent_testing_demo.policies.authorization import authorize


@pytest.mark.parametrize("grant", [*Permission, None])
def test_matrix(grant: Permission | None) -> None:
    ctx = actor(permissions=frozenset([grant]) if grant else frozenset())
    target = Target(reservation_id="A1")
    for d, p in [
        (Lookup(action="lookup_reservation", params=target), Permission.READ),
        (Cancel(action="cancel_reservation", params=target), Permission.CANCEL),
        (
            Create(
                action="create_reservation",
                params=Booking(guest_alias="Pip", starts_at=NOW, party_size=1),
            ),
            Permission.CREATE,
        ),
    ]:
        if grant == p:
            authorize(ctx, d)
        else:
            with pytest.raises(AuthorizationError):
                authorize(ctx, d)
    with pytest.raises(AuthorizationError):
        authorize(ctx, object())


pytestmark = pytest.mark.unit
