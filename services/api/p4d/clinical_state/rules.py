"""Rules shared by every state engine: supersession and organ state.

These are PLACEHOLDERS for the cardiology lead to replace (see
reference_engine.py). They live here so the curated-case engine and the
FHIR engine agree, and a clinical change is made once.

- supersession: a later finding with the same concept on the same anatomy
  replaces the earlier one in the current view;
- organ severity: the worst severity among present or suspected findings on
  the organ or its sub-structures; only absent findings -> normal; no
  findings -> unknown (never normal);
- organ trajectory: only what a source states (worsening > improving > stable).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from p4d.anatomy import AnatomyRegistry

SEVERITY_ORDER = ["normal", "mild", "moderate", "severe"]
OPEN_STATUSES = {"unresolved", "partially_resolved"}


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


def supersede(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the latest finding per (concept, anatomy); it lists the ids it replaces."""
    current: dict[tuple[str, frozenset[str]], dict[str, Any]] = {}
    for finding in sorted(findings, key=lambda f: _ts(f["availableAt"])):
        key = (finding["concept"], frozenset(finding.get("anatomyIds", [])))
        previous = current.get(key)
        if previous:
            finding = {**finding, "supersedes": [*previous.get("supersedes", []), previous["id"]]}
        current[key] = finding
    return list(current.values())


def organ_states(
    findings: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    registry: AnatomyRegistry,
    geometry: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    geometry = geometry or {}
    organs: dict[str, dict[str, Any]] = {}
    for anatomy_id in registry.ids():
        scope = registry.self_and_descendants(anatomy_id)
        own = [f for f in findings if scope & set(f["anatomyIds"])]
        open_questions = [q["id"] for q in questions if q["status"] in OPEN_STATUSES and scope & set(q["anatomyIds"])]
        graded = [f["severity"] for f in own if f["assertion"] in ("present", "suspected") and f.get("severity") in SEVERITY_ORDER]
        if graded:
            severity = max(graded, key=SEVERITY_ORDER.index)
        elif own and all(f["assertion"] == "absent" for f in own):
            severity = "normal"
        else:
            severity = "unknown"
        stated = {f["trajectory"] for f in own if "trajectory" in f}
        trajectory = next((t for t in ("worsening", "improving", "stable") if t in stated), "unknown")
        if not own:
            assessment = "not_assessed"
        elif open_questions:
            assessment = "partially_assessed"
        else:
            assessment = "assessed"
        organ: dict[str, Any] = {
            "anatomyId": anatomy_id,
            "severity": severity,
            "trajectory": trajectory,
            "assessment": assessment,
            "findingIds": [f["id"] for f in own],
            "unresolvedQuestionIds": open_questions,
        }
        if anatomy_id in geometry:
            organ["geometry"] = geometry[anatomy_id]
        organs[anatomy_id] = organ
    return organs
