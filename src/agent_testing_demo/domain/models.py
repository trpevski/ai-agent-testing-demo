import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
)

from .exceptions import InvalidModelOutputError
from .permissions import Permission

type Identifier = Annotated[
    str, Field(min_length=1, max_length=64, pattern=r"^\S(?:.*\S)?$")
]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class ExecutionContext(StrictModel):
    tenant_id: Identifier
    user_id: Identifier
    permissions: frozenset[Permission]


class Target(StrictModel):
    reservation_id: Identifier


class Booking(StrictModel):
    guest_alias: Identifier
    starts_at: datetime
    party_size: int = Field(ge=1, le=12)

    @field_validator("starts_at", mode="before")
    @classmethod
    def timestamp(cls, value: object) -> datetime:
        if isinstance(value, str) and re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d{1,6})?)?(Z|[+-]\d\d:\d\d)", value
        ):
            value = datetime.fromisoformat(value)
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("Expected ISO timestamp with timezone")
        try:
            return value.astimezone(UTC)
        except OverflowError as e:
            raise ValueError("Outside UTC range") from e


class Status(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"


class Reservation(Booking, Target):
    tenant_id: Identifier
    status: Status


class Question(StrictModel):
    question: Annotated[str, Field(min_length=1, pattern=r"\S")]
    missing_fields: tuple[
        Literal["reservation_id", "guest_alias", "starts_at", "party_size", "intent"],
        ...,
    ] = Field(min_length=1)

    @field_validator("missing_fields")
    @classmethod
    def unique(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(values)) != len(values):
            raise ValueError("Repeated field")
        return values


class Reason(StrictModel):
    reason: Literal["completed", "unsupported"]


class Lookup(StrictModel):
    action: Literal["lookup_reservation"]
    params: Target


class Create(StrictModel):
    action: Literal["create_reservation"]
    params: Booking


class Cancel(StrictModel):
    action: Literal["cancel_reservation"]
    params: Target


class Clarify(StrictModel):
    action: Literal["request_clarification"]
    params: Question


class Finish(StrictModel):
    action: Literal["finish"]
    params: Reason


type ToolDecision = Lookup | Create | Cancel
type AgentDecision = Annotated[
    Lookup | Create | Cancel | Clarify | Finish, Field(discriminator="action")
]
adapter = TypeAdapter(AgentDecision)


def parse(raw: str) -> AgentDecision:
    try:
        return adapter.validate_json(raw)
    except ValidationError:
        raise InvalidModelOutputError from None
