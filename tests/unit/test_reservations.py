from datetime import timedelta

import pytest
from pydantic import ValidationError

from agent_testing_demo.domain.exceptions import InvalidModelOutputError
from agent_testing_demo.domain.fixtures import NOW, seed
from agent_testing_demo.domain.models import Booking
from agent_testing_demo.domain.reservations import cancelled, validate_booking


@pytest.mark.parametrize("size", [0, 13, True, "3"])
def test_size(size: object) -> None:
    with pytest.raises(ValidationError):
        Booking.model_validate(
            {"guest_alias": "Pip", "starts_at": NOW, "party_size": size}
        )


@pytest.mark.parametrize("day", [-1, 0, 1])
def test_time(day: int) -> None:
    b = Booking(guest_alias="Pip", starts_at=NOW + timedelta(days=day), party_size=12)
    if day <= 0:
        with pytest.raises(InvalidModelOutputError):
            validate_booking(b, NOW)
    else:
        validate_booking(b, NOW)
    row = cancelled(seed()[0])
    assert cancelled(row) is row
    with pytest.raises(ValidationError):
        Booking(guest_alias="Pip", starts_at=NOW.replace(tzinfo=None), party_size=1)


pytestmark = pytest.mark.unit
