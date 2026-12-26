from collections import deque
from collections.abc import Iterable

from ..domain.exceptions import (
    ApplicationError,
    PermanentProviderError,
    ScriptExhaustedError,
    TransientProviderError,
)


class ScriptedModelProvider:
    def __init__(self, script: Iterable[str | Exception]):
        self._queue = deque(script)
        self._calls: list[str] = []

    @property
    def history(self) -> tuple[str, ...]:
        return tuple(self._calls)

    @property
    def call_count(self) -> int:
        return len(self._calls)

    def plan(self, request_text: str) -> str:
        self._calls.append(request_text)
        if not self._queue:
            raise ScriptExhaustedError
        item = self._queue.popleft()
        if isinstance(item, ApplicationError):
            raise item
        if isinstance(item, TimeoutError):
            raise TransientProviderError
        if isinstance(item, Exception):
            raise PermanentProviderError
        return item
