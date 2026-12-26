import os
from dataclasses import dataclass, field

from .domain.exceptions import PermanentProviderError


@dataclass(frozen=True)
class LiveSettings:
    model: str
    key: str = field(repr=False)

    @classmethod
    def load(cls, *, opt_in: bool) -> "LiveSettings":
        if not opt_in or os.getenv("RUN_LIVE_LLM") != "1":
            raise PermanentProviderError
        model = os.getenv("OPENAI_MODEL", "").strip()
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not model or not key:
            raise PermanentProviderError
        return cls(model, key)
