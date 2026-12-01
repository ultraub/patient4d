"""Plain-language labels for what the agent is doing, streamed to the copilot while it works.

Each tool call the model makes becomes one step ("Looking at the left ventricle",
"Reading ED physician note from WintEHR"). Labels only describe; they carry no
clinical content beyond names already in the state.
"""

from __future__ import annotations

from typing import Any

from p4d.anatomy import get_registry


def _anatomy(ids: Any) -> str:
    registry = get_registry()
    labels = [registry.label(i).lower() if registry.has(i) else str(i)
              for i in (ids if isinstance(ids, list) else []) if i]
    if not labels:
        return "anatomy"
    return ", ".join(labels[:3]) + (f" and {len(labels) - 3} more" if len(labels) > 3 else "")


def step_label(name: str, args: dict[str, Any] | None, state: dict[str, Any], ehr_source: str | None = None) -> str:
    args = args or {}
    studies = {s["id"]: s["description"] for s in state.get("imagingStudies", [])}
    evidence = {e["id"]: e.get("label", e["id"]) for e in state.get("evidence", [])}
    match name:
        case "get_organ_state":
            return f"Looking at the {_anatomy([args.get('anatomy_id')])}"
        case "get_imaging_findings":
            study = studies.get(args.get("study_id", ""))
            return f"Reading the findings of the {study.lower()}" if study else "Reading the imaging findings"
        case "get_source_evidence":
            return "Reading the source evidence"
        case "get_unresolved_questions":
            return "Checking the open clinical questions"
        case "get_clinical_timeline":
            return "Reviewing the timeline"
        case "retrieve_clinical_guideline":
            return f"Looking up guidance: {args.get('topic', '')}".strip()
        case "retrieve_acr_appropriateness_criteria":
            return f"Checking ACR Appropriateness Criteria: {args.get('clinical_scenario', '')}".strip()
        case "read_fhir_source":
            where = "WintEHR" if ehr_source == "wintehr" else "the FHIR record"
            return f"Reading {evidence.get(args.get('evidence_id', ''), 'a source')} from {where}"
        case "propose_investigation":
            return f"Proposing for review: {args.get('action', 'an investigation')}"
        case "highlight_anatomy":
            return f"Preparing the view: highlight {_anatomy(args.get('anatomy_ids'))}"
        case "focus_anatomy":
            return f"Preparing the view: focus on {_anatomy(args.get('anatomy_ids'))}"
        case "show_uncertainty_for":
            return f"Preparing the view: what is unknown about {_anatomy(args.get('anatomy_ids'))}"
        case "open_imaging_study":
            return f"Preparing the view: open {studies.get(args.get('study_id', ''), 'a study').lower()}"
        case "open_evidence":
            return "Preparing the view: open the source"
        case "set_layer":
            return f"Preparing the view: {args.get('layer', '')} overlay".replace(":  ", ": ")
        case "compare_timepoints" | "set_timepoint":
            return "Preparing the view: compare timepoints" if name == "compare_timepoints" else "Preparing the view: earlier timepoint"
        case "submit_answer":
            return "Writing the answer"
        case _:
            return name.replace("_", " ").capitalize()
