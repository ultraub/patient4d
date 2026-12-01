"""Clinical reasoning agent boundary (workstream 1).

`LLMAgent` is imported lazily: it needs the `anthropic` package, which only
P4D_AGENT_MODE=llm requires. Mock mode must start without it.
"""

from typing import Any

from p4d.agent.base import Agent
from p4d.agent.mock_agent import MockAgent
from p4d.agent.validation import validate_agent_response

__all__ = ["Agent", "LLMAgent", "MockAgent", "validate_agent_response"]


def __getattr__(name: str) -> Any:
    if name == "LLMAgent":
        from p4d.agent.llm_agent import LLMAgent

        return LLMAgent
    raise AttributeError(f"module 'p4d.agent' has no attribute {name!r}")
