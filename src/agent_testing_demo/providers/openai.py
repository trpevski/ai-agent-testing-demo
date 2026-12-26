"""Optional live transport. No SDK import or client initialization at collection."""

import json
from collections.abc import Callable
from importlib import import_module
from typing import Any

from ..config import LiveSettings
from ..domain.exceptions import (
    InvalidModelOutputError,
    PermanentProviderError,
    TransientProviderError,
)
from ..domain.models import Cancel, Clarify, Create, Finish, Lookup, StrictModel


class Envelope(StrictModel):
    decision: Lookup | Create | Cancel | Finish | Clarify


type Transport = Callable[[str, dict[str, Any]], str]


class OpenAIModelProvider:
    def __init__(self, transport: Transport):
        self.transport = transport

    @classmethod
    def live(cls, *, opt_in: bool) -> "OpenAIModelProvider":
        settings = LiveSettings.load(opt_in=opt_in)
        sdk = import_module("openai")
        client = sdk.OpenAI(api_key=settings.key, max_retries=0, timeout=15.0)

        def send(text: str, schema: dict[str, Any]) -> str:
            response = client.responses.create(
                model=settings.model,
                input=text,
                store=False,
                instructions="Propose one restaurant reservation action. Ask for missing fields. Use finish unsupported for other tasks. Never set identity, permissions or approval.",
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "reservation",
                        "schema": schema,
                        "strict": True,
                    }
                },
            )
            if any(
                getattr(part, "type", "") == "refusal"
                for output in response.output
                for part in getattr(output, "content", []) or []
            ):
                raise PermanentProviderError
            if response.status != "completed":
                raise InvalidModelOutputError
            return str(response.output_text)

        return cls(send)

    def plan(self, request_text: str) -> str:
        try:
            raw = self.transport(request_text, Envelope.model_json_schema())
        except (InvalidModelOutputError, PermanentProviderError):
            raise
        except Exception as exc:  # noqa: BLE001 - normalize optional SDK errors at transport boundary
            status = getattr(exc, "status_code", None)
            if getattr(exc, "code", None) != "insufficient_quota" and (
                isinstance(exc, (TimeoutError, ConnectionError))
                or type(exc).__name__ in {"APITimeoutError", "APIConnectionError"}
                or status in (408, 429, 500, 502, 503, 504)
            ):
                raise TransientProviderError from None
            raise PermanentProviderError from None
        try:
            data = json.loads(raw)
        except ValueError:
            raise InvalidModelOutputError from None
        if not isinstance(data, dict) or set(data) != {"decision"}:
            raise InvalidModelOutputError
        return json.dumps(data["decision"])
