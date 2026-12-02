"""Suggested questions: what the clinician should consider asking at this timepoint.

The agent reads the PatientState (already cut to the selected timepoint) and
lists each concern it finds as a question (as many as the record raises, none if
nothing stands out), each grounded in evidence from the record:
something unexplained, a result that doesn't fit, what the latest study changes,
or information that is still missing. The copilot shows them; clicking one asks
it. They are prompts for the clinician, never findings and never orders, and
they do not change the clinical questions in the state.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from p4d import contracts
from p4d.agent.roles import ROLES
from p4d.agent.roles import known as known_role
from p4d.errors import P4DError

# No target count: the model lists each genuine concern. The ceiling only guards the panel against a runaway list.
MAX_SUGGESTIONS = 10
# What kind of concern each question is. Shown to the clinician as a labelled tag.
CATEGORIES = ("conflicting_data", "imaging", "labs_vitals", "missing_information", "treatment")
PRIORITIES = ("high", "medium", "low")

SUGGEST_INSTRUCTIONS = """\
Task: suggest the questions the treating clinician should be asking about this patient right now.

Read the patient state for this timepoint: findings, observations and their trends, imaging studies and \
their findings, notes, interventions and the open clinical questions. Then list every genuine concern, flag \
or open question a careful physician would want answered next, one question each. There is no target \
number: include each real concern and nothing to fill space. If the record raises only one, return one; if \
it raises none, return an empty list.

Give each a priority, and order the list highest priority first:
- `high`: could change immediate management or patient safety (an unexplained worsening, a possible missed \
diagnosis, a treatment that may be harming or failing).
- `medium`: affects the diagnosis or the plan during this admission.
- `low`: useful context that would not change what happens next.

Give each a category, the kind of concern it is:
- `conflicting_data`: findings or results that do not fit together, or a trend that contradicts the \
expected course.
- `imaging`: raised by an imaging study's findings, or by something that imaging has not yet assessed.
- `labs_vitals`: raised by a lab result or vital sign, its value or its trend.
- `missing_information`: something the record does not contain (history, a baseline, a result) that would \
change the assessment.
- `treatment`: whether the current treatment is working, adequate or safe.

Rules:
- Each question is written the way the clinician would ask it in the copilot, under 20 words, answerable \
by discussing this patient's record.
- Each has a one-sentence rationale naming what in the record prompts it, and the evidence ids it rests on \
(ids exactly as in `evidence[].id`; never invent one).
- Only what is in the state at this timepoint. Never refer to studies, results or events that are not in it.
- Questions, not orders or recommendations. Do not phrase a question as an instruction.
- Do not simply restate the open clinical questions; a question may build on one, but should add something.
- Unknown is not normal: if something has not been assessed, that can be the reason for a question.

Return them by calling `submit_suggestions` once."""

SUBMIT_SUGGESTIONS_TOOL: dict[str, Any] = {
    "name": "submit_suggestions",
    "description": "Return the suggested questions for the clinician. Call exactly once.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["questions"],
        "properties": {
            "questions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["question", "rationale", "priority", "category", "evidenceIds"],
                    "properties": {
                        "question": {"type": "string"},
                        "rationale": {"type": "string"},
                        "priority": {"type": "string", "enum": list(PRIORITIES)},
                        "category": {"type": "string", "enum": list(CATEGORIES)},
                        "evidenceIds": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
        },
    },
}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def build(state: dict[str, Any], mode: str, questions: list[dict[str, Any]], role: str | None = None) -> dict[str, Any]:
    """An AgentSuggestions payload, before the guard."""
    return {
        **({"role": role} if known_role(role) else {}),
        "patientId": state["patientId"],
        "patientStateVersion": state["version"],
        "asOf": state["asOf"],
        "generatedAt": _now(),
        "mode": mode,
        "questions": [
            {"id": f"sq-{i + 1}", "question": q.get("question", ""), "rationale": q.get("rationale", ""),
             "priority": q.get("priority", "medium"), "category": q.get("category", "missing_information"),
             "evidenceIds": list(q.get("evidenceIds", []))}
            for i, q in enumerate(questions)
            if isinstance(q, dict)
        ],
    }


def validate_suggestions(payload: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    """Server-side guard: drop invented evidence, blanks and repeats; order by priority (stable, so the model's
    order holds within a level); apply the ceiling; check the contract."""
    known = {e["id"] for e in state["evidence"]}
    warnings: list[str] = list(payload.get("warnings", []))
    seen: set[str] = set()
    questions = []
    for q in payload.get("questions", []):
        text = " ".join(str(q.get("question", "")).split())[:200]
        if not text or text.lower() in seen:
            continue
        seen.add(text.lower())
        unknown = [e for e in q.get("evidenceIds", []) if e not in known]
        if unknown:
            warnings.append(f"Dropped unknown evidence ids from a suggestion: {', '.join(unknown)}")
        questions.append({
            **q,
            "question": text,
            "rationale": " ".join(str(q.get("rationale", "")).split())[:400],
            "priority": q.get("priority") if q.get("priority") in PRIORITIES else "medium",
            "category": q.get("category") if q.get("category") in CATEGORIES else "missing_information",
            "evidenceIds": [e for e in dict.fromkeys(q.get("evidenceIds", [])) if e in known],
        })
    questions.sort(key=lambda q: PRIORITIES.index(q["priority"]))
    questions = [{**q, "id": f"sq-{i + 1}"} for i, q in enumerate(questions[:MAX_SUGGESTIONS])]
    result = {**payload, "questions": questions}
    if warnings:
        result["warnings"] = warnings
    try:
        return contracts.validate("AgentSuggestions", result)
    except ValueError as exc:
        raise P4DError("agent_unavailable", f"Agent produced invalid suggestions: {exc}") from exc


def mock_suggestions(state: dict[str, Any], role: str | None = None) -> dict[str, Any]:
    """Scripted stand-in: the latest study (framed for the role, when given), then every open clinical
    question. Not an LLM."""
    role = known_role(role)
    questions: list[dict[str, Any]] = []
    if state["imagingStudies"]:
        study = max(state["imagingStudies"], key=lambda s: s["availableAt"])
        ids = list(study.get("evidenceIds", []))[:3]
        text = (ROLES[role]["lead"].format(study=study["description"].lower()) if role
                else f"What does the {study['description'].lower()} change, and what does it leave open?")
        questions.append({"question": text,
                          "rationale": f"{study['description']} is the most recent study in the record.",
                          "priority": "high", "category": "imaging", "evidenceIds": ids})
    open_questions = [q for q in state["clinicalQuestions"] if q["status"] in ("unresolved", "partially_resolved")]
    rank = {"high": 0, "medium": 1, "low": 2}
    for q in sorted(open_questions, key=lambda q: rank.get(q.get("priority", "medium"), 1)):
        missing = q.get("missingInformation", [])
        questions.append({
            "question": q["question"],
            "rationale": ("Still open; missing: " + "; ".join(missing) + ".") if missing else "Still open in the record.",
            "priority": q.get("priority", "medium"),
            "category": "missing_information" if missing else "treatment",
            "evidenceIds": q.get("evidenceIds", [])[:3],
        })
    return build(state, "mock", questions[:MAX_SUGGESTIONS], role)
