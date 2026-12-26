from dataclasses import dataclass
from typing import Literal, Protocol

from ..domain.exceptions import (
    ApplicationError,
    ToolTimeoutError,
    TransientProviderError,
)


class Sleeper(Protocol):
    def sleep(self, seconds: float) -> None: ...


type Operation = Literal["provider", "lookup", "mutation"]


@dataclass(frozen=True)
class RetryPolicy:
    def retryable(self, operation: Operation, error: ApplicationError) -> bool:
        return (
            operation == "provider" and isinstance(error, TransientProviderError)
        ) or (operation == "lookup" and isinstance(error, ToolTimeoutError))

    def delay(self, operation: Operation, attempt: int) -> float | None:
        if operation == "mutation" or attempt not in (1, 2):
            return None
        return attempt / 10
