"""Server-side guard on agent output. Runs on every AgentResponse, mock or LLM.

- the response must match the AgentResponse contract;
- every evidence id must exist in the state the agent was given (no invented
  evidence), every anatomy id in the registry, every study id in the state;
- offending references and commands are dropped and reported in `warnings`
  rather than failing the whole answer;
- view commands may not move to a timepoint after the state's asOf;
- every suggested action is forced to requiresClinicianReview = true;
- follow-up questions are trimmed, de-duplicated and capped at three.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from p4d import contracts
from p4d.anatomy import get_registry
from p4d.errors import P4DError


def _parse(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return parsed if parsed.tzinfo else None


def _timepoint_problems(command: dict[str, Any], as_of: str) -> list[str]:
    """A view may move back in time, never past the timepoint the agent reasoned at (no future leakage)."""
    limit = _parse(as_of)
    problems = []
    for field in ("timepoint", "comparisonTimepoint"):
        if field in command:
            when = _parse(command[field])
            if when is None:
                problems.append(f"unreadable {field} '{command[field]}'")
            elif limit is not None and when > limit:
                problems.append(f"{field} {command[field]} is after the current timepoint {as_of}")
    return problems


def validate_agent_response(response: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    registry = get_registry()
    known_evidence = {e["id"] for e in state["evidence"]}
    known_studies = {s["id"] for s in state["imagingStudies"]}
    known_questions = {q["id"] for q in state["clinicalQuestions"]}
    warnings: list[str] = list(response.get("warnings", []))

    def keep_evidence(ids: list[str], where: str) -> list[str]:
        unknown = [i for i in ids if i not in known_evidence]
        if unknown:
            warnings.append(f"Dropped unknown evidence ids from {where}: {', '.join(unknown)}")
        return [i for i in ids if i in known_evidence]

    response = {**response}
    response["evidenceIds"] = keep_evidence(response.get("evidenceIds", []), "response")
    response["claims"] = [
        {**c, "evidenceIds": keep_evidence(c.get("evidenceIds", []), "claim")} for c in response.get("claims", [])
    ]
    response["resolvedQuestions"] = [q for q in response.get("resolvedQuestions", []) if q in known_questions]
    response["suggestedActions"] = [
        {
            **a,
            "evidenceIds": keep_evidence(a.get("evidenceIds", []), f"action {a.get('id')}"),
            "clinicalQuestionIds": [q for q in a.get("clinicalQuestionIds", []) if q in known_questions],
            "requiresClinicianReview": True,
        }
        for a in response.get("suggestedActions", [])
    ]

    commands = []
    for command in response.get("visualCommands", []):
        problems = contracts.errors("VisualCommand", command)
        problems += [f"unknown anatomy '{a}'" for a in command.get("anatomyIds", []) if not registry.has(a)]
        if "studyId" in command and command["studyId"] not in known_studies:
            problems.append(f"unknown study '{command['studyId']}'")
        problems += [f"unknown evidence '{e}'" for e in command.get("evidenceIds", []) if e not in known_evidence]
        problems += _timepoint_problems(command, state["asOf"])
        if problems:
            warnings.append(f"Dropped visual command {command.get('id', '?')}: {'; '.join(problems)}")
        else:
            commands.append(command)
    response["visualCommands"] = commands

    # Follow-ups are suggestions only: trim, drop blanks and repeats, keep at most three.
    if "followUpQuestions" in response:
        follow_ups: list[str] = []
        for q in response["followUpQuestions"]:
            text = " ".join(str(q).split())[:200]
            if text and text.lower() not in {f.lower() for f in follow_ups}:
                follow_ups.append(text)
        response["followUpQuestions"] = follow_ups[:3]

    if warnings:
        response["warnings"] = warnings
    try:
        return contracts.validate("AgentResponse", response)
    except ValueError as exc:
        raise P4DError("agent_unavailable", f"Agent produced an invalid response: {exc}") from exc
