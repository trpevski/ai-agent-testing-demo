from datetime import UTC, datetime, timedelta

from .models import ExecutionContext, Reservation, Status
from .permissions import Permission

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def actor(
    user: str = "guest",
    tenant: str = "A",
    permissions: frozenset[Permission] = frozenset(Permission),
) -> ExecutionContext:
    return ExecutionContext(tenant_id=tenant, user_id=user, permissions=permissions)


def seed() -> list[Reservation]:
    return [
        Reservation(
            tenant_id=t,
            reservation_id=r,
            guest_alias=a,
            party_size=3,
            starts_at=NOW + timedelta(days=2),
            status=Status.CANCELLED if r == "C1" else Status.ACTIVE,
        )
        for t, r, a in [
            ("A", "A1", "Pip"),
            ("A", "C1", "Bo"),
            ("B", "B1", "Lou"),
            ("A", "S1", "Sky"),
            ("B", "S1", "Reed"),
        ]
    ]
