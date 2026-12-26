from dataclasses import dataclass
from typing import Literal

from ..domain.exceptions import ConflictError


@dataclass(frozen=True)
class Key:
    tenant: str
    operation: Literal["create", "cancel"]
    request_id: str

    def check(self, tenant: str, operation: str) -> None:
        if not self.request_id.strip() or (self.tenant, self.operation) != (
            tenant,
            operation,
        ):
            raise ConflictError
