"""Scripted stand-in for the reasoning agent. NOT an LLM and NOT clinical AI.

It composes answers from the PatientState with fixed templates so the
workspace, the visual-command path and the stale-response handling can be
built and demonstrated before workstream 1 delivers the real agent. Every
response carries mode="mock", which the UI displays.

It only restates what is in the state. Anything it cannot ground in a finding
it reports as unknown.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from p4d.agent.suggestions import mock_suggestions
from p4d.agent.tools import ToolContext

OPEN = ("unresolved", "partially_resolved")


def _present(state: dict[str, Any], concept: str) -> dict[str, Any] | None:
    return next((f for f in state["findings"] if f["concept"] == concept and f["assertion"] == "present"), None)


def _claim(text: str, certainty: str, *findings: dict[str, Any] | None) -> dict[str, Any]:
    ids = list(dict.fromkeys(e for f in findings if f for e in f["evidenceIds"]))
    return {"text": text, "certainty": certainty, "evidenceIds": ids}


class MockAgent:
    mode = "mock"

    async def respond(self, request: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
        tools = ToolContext(state)
        question = request["question"].lower()
        latest_study = "What does the latest imaging study contribute?"
        unknown = "What is still unknown about this patient?"
        summary = "Summarize the patient's current condition."
        if "hypox" in question or "oxygen" in question:
            assessment, claims = self._hypoxemia(state, tools)
            follow_ups = [latest_study, unknown] if state["imagingStudies"] else [unknown]
        elif any(word in question for word in ("contribut", "add", "new", "change")) and state["imagingStudies"]:
            assessment, claims = self._latest_study(state, tools)
            follow_ups = [unknown, summary]
        else:
            assessment, claims = self._summary(state, tools, request.get("selectedAnatomyId"))
            follow_ups = [latest_study, unknown] if state["imagingStudies"] else [unknown]
        follow_ups = [q for q in follow_ups if q.lower() != question.strip().lower()]
        self._propose(state, tools)

        open_questions = tools.call("get_unresolved_questions")
        return {
            "id": f"ar-{uuid4().hex[:10]}",
            "patientId": state["patientId"],
            "patientStateVersion": state["version"],
            "asOf": state["asOf"],
            "generatedAt": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "mode": self.mode,
            "assessment": assessment,
            "claims": claims,
            "evidenceIds": list(dict.fromkeys(e for c in claims for e in c["evidenceIds"])),
            "resolvedQuestions": [q["id"] for q in state["clinicalQuestions"] if q["status"] == "characterized"],
            "remainingQuestions": open_questions,
            "suggestedActions": tools.suggested_actions,
            "visualCommands": tools.visual_commands,
            "followUpQuestions": follow_ups,
        }

    async def suggest(self, state: dict[str, Any], role: str | None = None) -> dict[str, Any]:
        """Scripted suggested questions (AgentSuggestions)."""
        return mock_suggestions(state, role)

    # ---- answer templates -------------------------------------------------
    def _hypoxemia(self, state: dict[str, Any], tools: ToolContext) -> tuple[str, list[dict[str, Any]]]:
        hypoxemia = _present(state, "hypoxemia")
        if not hypoxemia:
            return "The record does not document hypoxemia at this timepoint.", []
        congestion = _present(state, "pulmonary_congestion")
        discordance = _present(state, "decongestion_hypoxemia_discordance")
        weight = _present(state, "weight_decrease")
        atelectasis = _present(state, "compressive_atelectasis")
        effusion = _present(state, "pleural_effusion")

        claims = [_claim(hypoxemia["label"] + ".", "established", hypoxemia)]
        anatomy = list(hypoxemia["anatomyIds"])
        parts = [hypoxemia["label"] + "."]
        if discordance:
            claims.append(_claim("Systemic congestion is improving (weight and edema) while the oxygen requirement is not.", "established", weight, hypoxemia))
            parts.append("Systemic congestion is improving, so congestion alone no longer accounts for it.")
        elif congestion:
            claims.append(_claim("Pulmonary congestion is a plausible contributor.", "plausible", congestion))
            parts.append("Pulmonary congestion is a plausible contributor; the response to decongestion is not yet known.")
        if atelectasis:
            claims.append(_claim("CT shows residual pleural effusions with compressive lower-lobe atelectasis.", "established", atelectasis, effusion))
            claims.append(_claim("The atelectasis may contribute to the hypoxemia. The record does not establish that it is the cause.", "plausible", atelectasis))
            parts.append("CT shows residual effusions with compressive lower-lobe atelectasis, which may contribute. This is a plausible explanation, not an established cause.")
            anatomy += atelectasis["anatomyIds"] + (effusion["anatomyIds"] if effusion else [])
            tools.call("open_imaging_study", {"study_id": atelectasis["studyId"]})
            tools.call("open_evidence", {"evidence_ids": atelectasis["evidenceIds"]})
        elif discordance:
            parts.append("No cross-sectional chest imaging is available, so the lungs and pleura are not characterized beyond the admission radiograph.")
        tools.call("set_layer", {"layer": "uncertainty"})
        tools.call("highlight_anatomy", {"anatomy_ids": list(dict.fromkeys(anatomy))})

        open_item = next((q for q in state["clinicalQuestions"] if q["id"] == "q-hypoxemia" and q["status"] in OPEN), None)
        if open_item and open_item.get("missingInformation"):
            parts.append("Still unknown: " + "; ".join(open_item["missingInformation"]) + ".")
        return " ".join(parts), claims

    def _latest_study(self, state: dict[str, Any], tools: ToolContext) -> tuple[str, list[dict[str, Any]]]:
        study = max(state["imagingStudies"], key=lambda s: s["availableAt"])
        findings = tools.call("get_imaging_findings", {"study_id": study["id"]})
        if study["status"] != "available" or not findings:
            return f"{study['description']} has no structured findings available ({study.get('statusMessage', study['status'])}).", []
        claims = [_claim(f["label"] + ".", "established", f) for f in findings]
        tools.call("open_imaging_study", {"study_id": study["id"]})
        tools.call("highlight_anatomy", {"anatomy_ids": list(dict.fromkeys(a for f in findings for a in f["anatomyIds"]))})
        touched = [
            q for q in state["clinicalQuestions"] if set(q["evidenceIds"]) & {e for f in findings for e in f["evidenceIds"]}
        ]
        text = f"{study['description']} adds: " + "; ".join(f["label"] for f in findings) + "."
        if touched:
            text += " Questions it informs: " + "; ".join(f"{q['question']} ({q['status'].replace('_', ' ')})" for q in touched) + "."
        return text, claims

    def _summary(self, state: dict[str, Any], tools: ToolContext, anatomy_id: str | None) -> tuple[str, list[dict[str, Any]]]:
        findings = [f for f in state["findings"] if f["assertion"] == "present"]
        if anatomy_id and anatomy_id in state["organs"]:
            organ = tools.call("get_organ_state", {"anatomy_id": anatomy_id})
            findings = [f for f in organ["findings"] if f["assertion"] == "present"]
            tools.call("focus_anatomy", {"anatomy_ids": [anatomy_id]})
            if not findings:
                return f"{organ['label']}: no findings in the record at this timepoint. It has not been assessed, which is not the same as normal.", []
        rank = {"severe": 0, "moderate": 1, "mild": 2}
        findings = sorted(findings, key=lambda f: rank.get(f.get("severity", ""), 3))[:6]
        claims = [
            _claim(f["label"] + ".", "plausible" if f["evidenceStatus"] == "inferred" else "established", f) for f in findings
        ]
        open_count = len(tools.call("get_unresolved_questions"))
        if findings:
            tools.call("highlight_anatomy", {"anatomy_ids": list(dict.fromkeys(a for f in findings for a in f["anatomyIds"]))})
        text = "Key findings: " + "; ".join(f["label"] for f in findings) + "." if findings else "No findings recorded."
        return f"{text} {open_count} clinical question(s) remain open.", claims

    def _propose(self, state: dict[str, Any], tools: ToolContext) -> None:
        """Fixed illustrative proposals keyed on open questions. Placeholder for guideline-grounded reasoning."""
        questions = {q["id"]: q for q in state["clinicalQuestions"] if q["status"] in OPEN}
        has_ct = any(s["modality"] == "CT" and s["status"] == "available" for s in state["imagingStudies"])
        if "q-lv-function" in questions:
            tools.call("propose_investigation", {
                "action": "Consider transthoracic echocardiography",
                "rationale": "Ventricular function is not characterized in the record.",
                "clinical_question_ids": ["q-lv-function", "q-valves"],
                "expected_information_gain": "Ejection fraction, chamber size and valve function.",
            })
        if "q-hypoxemia" in questions and _present(state, "decongestion_hypoxemia_discordance") and not has_ct:
            tools.call("propose_investigation", {
                "action": "Consider cross-sectional chest imaging",
                "rationale": "Oxygen requirement is not improving with decongestion and the lungs and pleura are characterized only by the admission radiograph.",
                "clinical_question_ids": ["q-hypoxemia"],
                "evidence_ids": _present(state, "decongestion_hypoxemia_discordance")["evidenceIds"],
                "expected_information_gain": "Parenchymal and pleural causes of persistent hypoxemia.",
            })
        if "q-renal" in questions:
            tools.call("propose_investigation", {
                "action": "Check whether creatinine and electrolytes are already in the record before ordering",
                "rationale": "Renal function during diuresis is not present in the available data.",
                "clinical_question_ids": ["q-renal"],
            })
