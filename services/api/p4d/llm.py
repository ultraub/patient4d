"""One structured-output call to Claude, shared by the mapping steps.

The answer is constrained to a JSON schema (structured outputs), so it always
parses unless the model declined or was cut off; those cases come back as a
problem string, never as an exception the caller has to guess about.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

MODEL = "claude-opus-5-5"


@dataclass
class StructuredAnswer:
    data: dict[str, Any] | None
    served_by: str
    problem: str | None = None


def default_client() -> Any:
    import anthropic  # optional dependency: pip install -e '.[extraction]'

    return anthropic.AsyncAnthropic()


async def structured_call(
    client: Any,
    *,
    system: list[dict[str, Any]] | str,
    user: str,
    schema: dict[str, Any],
    model: str = MODEL,
    effort: str = "high",
    max_tokens: int = 16000,
) -> StructuredAnswer:
    response = await client.beta.messages.create(
        model=model,
        max_tokens=max_tokens,
        # Server-side refusal fallback: a declined request is retried on another model within the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=system,
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": user}],
    )
    if response.stop_reason == "refusal":
        return StructuredAnswer(None, response.model, "the model declined")
    if response.stop_reason == "max_tokens":
        return StructuredAnswer(None, response.model, "the answer was cut off (max_tokens)")
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        return StructuredAnswer(json.loads(text), response.model)
    except ValueError:
        return StructuredAnswer(None, response.model, "the answer was not valid JSON")
