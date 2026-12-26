import pytest

from agent_testing_demo.domain.exceptions import ConflictError
from agent_testing_demo.domain.fixtures import seed
from agent_testing_demo.domain.models import Booking
from agent_testing_demo.policies.idempotency import Key
from agent_testing_demo.repositories.in_memory import InMemoryRepository


def test_replay() -> None:
    repo = InMemoryRepository(seed(), lambda: "new")
    booking = Booking(guest_alias="Pip", party_size=2, starts_at=seed()[0].starts_at)
    create = Key("A", "create", "req")
    cancel = Key("A", "cancel", "req")
    first = repo.create("A", booking, create)
    assert repo.create("A", booking, create) is first
    repo.create("B", booking, Key("B", "create", "req"))
    assert len(repo.snapshot()) == len(seed()) + 2
    done = repo.cancel("A", "new", cancel)
    assert repo.cancel("A", "new", cancel) is done
    before = repo.snapshot()
    with pytest.raises(ConflictError):
        repo.create("A", booking.model_copy(update={"party_size": 4}), create)
    with pytest.raises(ConflictError):
        repo.cancel("A", "A1", cancel)
    with pytest.raises(ConflictError):
        repo.cancel("B", "new", cancel)
    assert repo.snapshot() == before


pytestmark = pytest.mark.unit
