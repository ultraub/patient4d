"""Agent contract.

An agent receives an AgentRequest plus the PatientState it must reason over
(already cut to the selected timepoint by the API layer, so it cannot see
future evidence) and returns an AgentResponse. It never fetches state itself
and never talks to the frontend: visual changes are VisualCommand data that
the workspace validates and interprets.
"""

from __future__ import annotations

from typing import Any, Protocol


class Agent(Protocol):
    mode: str  # "mock" | "llm"

    async def respond(self, request: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
        """Return an AgentResponse. Raise P4DError('agent_unavailable') when the model cannot be reached."""
        ...
