"""Tool registry for the reasoning agent.

Each tool is a pure function over the PatientState handed to the agent, plus a
JSON Schema for its input, so the same registry feeds the mock agent today and
an LLM tool-calling loop later (`tool_definitions()` returns name /
description / input_schema entries in the shape LLM tool-use APIs take).

Read tools return data. View tools return VisualCommand dicts; action tools
return SuggestedAction dicts. No tool has side effects, and none can place an
order.
"""

from __future__ import annotations

import difflib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from p4d.anatomy import get_registry

State = dict[str, Any]
ANATOMY_ARRAY = {"type": "array", "items": {"type": "string"}, "minItems": 1}


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[..., Any]
    kind: str  # "read" | "view" | "action" | "retrieval"


def _obj(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required or [], "additionalProperties": False}


class ToolContext:
    """Collects the commands and actions an agent run produces, with stable ids."""

    def __init__(self, state: State):
        self.state = state
        self.visual_commands: list[dict[str, Any]] = []
        self.suggested_actions: list[dict[str, Any]] = []

    def _known(self, kind: str, ids: list[str]) -> list[str]:
        """Reject ids the state (or the anatomy registry) does not have, naming the closest real ones, so a
        model that mistypes an id gets a tool error it can correct instead of a silently dropped reference."""
        if kind == "evidence":
            known = [e["id"] for e in self.state["evidence"]]
        elif kind == "study":
            known = [s["id"] for s in self.state["imagingStudies"]]
        else:
            known = get_registry().ids()
        unknown = [i for i in ids if i not in known] if known else []
        if unknown:
            hints = {i: difflib.get_close_matches(i, known, n=2, cutoff=0.5) for i in unknown}
            detail = "; ".join(f"'{i}'" + (f" (did you mean {', '.join(repr(h) for h in m)}?)" if m else "") for i, m in hints.items())
            raise ValueError(f"unknown {kind} id {detail}. Use ids exactly as they appear in the patient state.")
        return ids

    def _command(self, action: str, **fields: Any) -> dict[str, Any]:
        command = {"id": f"vc-{len(self.visual_commands) + 1}", "action": action, **fields}
        self.visual_commands.append(command)
        return command

    # ---- read tools -----------------------------------------------------
    def get_patient_state(self) -> State:
        return self.state

    def get_clinical_timeline(self) -> list[dict[str, Any]]:
        return self.state["timeline"]

    def get_organ_state(self, anatomy_id: str) -> dict[str, Any] | None:
        organ = self.state["organs"].get(anatomy_id)
        if not organ:
            return None
        findings = [f for f in self.state["findings"] if f["id"] in organ["findingIds"]]
        return {**organ, "label": get_registry().label(anatomy_id), "findings": findings}

    def get_imaging_findings(self, study_id: str | None = None) -> list[dict[str, Any]]:
        return [
            f
            for f in self.state["findings"]
            if f["evidenceStatus"] == "imaging_derived" and (study_id is None or f.get("studyId") == study_id)
        ]

    def get_source_evidence(self, evidence_ids: list[str]) -> list[dict[str, Any]]:
        wanted = set(evidence_ids)
        return [e for e in self.state["evidence"] if e["id"] in wanted]

    def get_unresolved_questions(self) -> list[dict[str, Any]]:
        return [q for q in self.state["clinicalQuestions"] if q["status"] in ("unresolved", "partially_resolved")]

    # ---- retrieval tools (not implemented in the scaffold) --------------
    def retrieve_clinical_guideline(self, topic: str) -> dict[str, Any]:
        return {"available": False, "topic": topic, "note": "Guideline retrieval is not implemented (workstream 1)."}

    def retrieve_acr_appropriateness_criteria(self, clinical_scenario: str) -> dict[str, Any]:
        return {
            "available": False,
            "clinicalScenario": clinical_scenario,
            "note": "ACR Appropriateness Criteria retrieval is not implemented (workstream 1).",
        }

    # ---- view tools ------------------------------------------------------
    def highlight_anatomy(self, anatomy_ids: list[str]) -> dict[str, Any]:
        return self._command("highlight_anatomy", anatomyIds=self._known("anatomy", anatomy_ids))

    def focus_anatomy(self, anatomy_ids: list[str]) -> dict[str, Any]:
        return self._command("focus_anatomy", anatomyIds=self._known("anatomy", anatomy_ids))

    def open_imaging_study(self, study_id: str) -> dict[str, Any]:
        return self._command("open_study", studyId=self._known("study", [study_id])[0])

    def open_evidence(self, evidence_ids: list[str]) -> dict[str, Any]:
        return self._command("open_evidence", evidenceIds=self._known("evidence", evidence_ids))

    def set_layer(self, layer: str) -> dict[str, Any]:
        return self._command("set_layer", layer=layer)

    def compare_timepoints(self, timepoint: str, comparison_timepoint: str) -> dict[str, Any]:
        return self._command("compare_timepoints", timepoint=timepoint, comparisonTimepoint=comparison_timepoint)

    def set_timepoint(self, timepoint: str) -> dict[str, Any]:
        return self._command("set_timepoint", timepoint=timepoint)

    def show_uncertainty_for(self, anatomy_ids: list[str]) -> list[dict[str, Any]]:
        """The uncertainty overlay, with the camera on the structures in question (two existing commands)."""
        ids = self._known("anatomy", anatomy_ids)
        return [self._command("set_layer", layer="uncertainty"), self._command("focus_anatomy", anatomyIds=ids)]

    # ---- action tools ----------------------------------------------------
    def propose_investigation(
        self,
        action: str,
        rationale: str,
        clinical_question_ids: list[str],
        evidence_ids: list[str] | None = None,
        expected_information_gain: str | None = None,
    ) -> dict[str, Any]:
        self._known("evidence", evidence_ids or [])
        proposal = {
            "id": f"sa-{len(self.suggested_actions) + 1}",
            "action": action,
            "rationale": rationale,
            "clinicalQuestionIds": clinical_question_ids,
            "evidenceIds": evidence_ids or [],
            "requiresClinicianReview": True,
        }
        if expected_information_gain:
            proposal["expectedInformationGain"] = expected_information_gain
        self.suggested_actions.append(proposal)
        return proposal

    def call(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        tool = TOOLS[name]
        return tool.handler(self, **(arguments or {}))


_T = ToolContext
TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        Tool("get_patient_state", "The full patient state at the selected timepoint.", _obj({}), _T.get_patient_state, "read"),
        Tool("get_clinical_timeline", "Clinical and imaging events in order of availability.", _obj({}), _T.get_clinical_timeline, "read"),
        Tool("get_organ_state", "Severity, trajectory, assessment and findings for one anatomical structure.", _obj({"anatomy_id": {"type": "string"}}, ["anatomy_id"]), _T.get_organ_state, "read"),
        Tool("get_imaging_findings", "Imaging-derived findings, optionally for one study.", _obj({"study_id": {"type": "string"}}), _T.get_imaging_findings, "read"),
        Tool("get_source_evidence", "Source references (reports, spans, observations) for evidence ids.", _obj({"evidence_ids": {"type": "array", "items": {"type": "string"}}}, ["evidence_ids"]), _T.get_source_evidence, "read"),
        Tool("get_unresolved_questions", "Clinical questions that are unresolved or only partially resolved.", _obj({}), _T.get_unresolved_questions, "read"),
        Tool("retrieve_clinical_guideline", "Look up heart failure guideline text for a topic.", _obj({"topic": {"type": "string"}}, ["topic"]), _T.retrieve_clinical_guideline, "retrieval"),
        Tool("retrieve_acr_appropriateness_criteria", "Look up ACR Appropriateness Criteria for a clinical scenario.", _obj({"clinical_scenario": {"type": "string"}}, ["clinical_scenario"]), _T.retrieve_acr_appropriateness_criteria, "retrieval"),
        Tool("highlight_anatomy", "Highlight structures on the avatar.", _obj({"anatomy_ids": ANATOMY_ARRAY}, ["anatomy_ids"]), _T.highlight_anatomy, "view"),
        Tool("focus_anatomy", "Move the camera to structures on the avatar.", _obj({"anatomy_ids": ANATOMY_ARRAY}, ["anatomy_ids"]), _T.focus_anatomy, "view"),
        Tool("open_imaging_study", "Open a study in the imaging panel.", _obj({"study_id": {"type": "string"}}, ["study_id"]), _T.open_imaging_study, "view"),
        Tool("open_evidence", "Show source evidence in the evidence viewer.", _obj({"evidence_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, ["evidence_ids"]), _T.open_evidence, "view"),
        Tool("set_layer", "Switch the avatar overlay.", _obj({"layer": {"type": "string", "enum": ["severity", "trajectory", "uncertainty"]}}, ["layer"]), _T.set_layer, "view"),
        Tool("compare_timepoints", "Show the state at `timepoint` side by side with `comparison_timepoint` (what changed). Use timestamps from the state's `timeline` (or its `asOf`), never later than `asOf`.", _obj({"timepoint": {"type": "string"}, "comparison_timepoint": {"type": "string"}}, ["timepoint", "comparison_timepoint"]), _T.compare_timepoints, "view"),
        Tool("set_timepoint", "Show the patient as at an earlier timepoint (a timestamp from the state's `timeline`, never later than `asOf`).", _obj({"timepoint": {"type": "string"}}, ["timepoint"]), _T.set_timepoint, "view"),
        Tool("show_uncertainty_for", "Switch to the uncertainty overlay and move the camera to these structures: use when the answer is about what is unknown or not assessed for an organ.", _obj({"anatomy_ids": ANATOMY_ARRAY}, ["anatomy_ids"]), _T.show_uncertainty_for, "view"),
        Tool(
            "propose_investigation",
            "Propose an investigation or management consideration for clinician review. Never places an order.",
            _obj(
                {
                    "action": {"type": "string"},
                    "rationale": {"type": "string"},
                    "clinical_question_ids": {"type": "array", "items": {"type": "string"}},
                    "evidence_ids": {"type": "array", "items": {"type": "string"}},
                    "expected_information_gain": {"type": "string"},
                },
                ["action", "rationale", "clinical_question_ids"],
            ),
            _T.propose_investigation,
            "action",
        ),
    ]
}


def tool_definitions() -> list[dict[str, Any]]:
    """Tool list in the name / description / input_schema shape LLM tool-use APIs accept."""
    return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in TOOLS.values()]
