import pytest

from agent_testing_demo.domain.exceptions import ReservationNotFoundError
from agent_testing_demo.domain.fixtures import seed
from agent_testing_demo.policies.idempotency import Key
from agent_testing_demo.repositories.base import ReservationRepository
from agent_testing_demo.repositories.in_memory import InMemoryRepository


def test_scoped_store() -> None:
    store: ReservationRepository = InMemoryRepository(seed())
    other = InMemoryRepository(seed())
    assert store.lookup("A", "S1").guest_alias != store.lookup("B", "S1").guest_alias
    with pytest.raises(ReservationNotFoundError):
        store.lookup("A", "B1")
    store.cancel("A", "S1", Key("A", "cancel", "req"))
    assert store.lookup("B", "S1") == other.lookup("B", "S1")
    assert store.lookup("A", "S1") != other.lookup("A", "S1")


pytestmark = pytest.mark.unit
