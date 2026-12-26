from typing import Protocol


class ModelProvider(Protocol):
    def plan(self, request_text: str) -> str: ...
