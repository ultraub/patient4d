"""Reference clinical state engine for curated cases (fixtures/cases/<case>/case.json).

A small, declarative fold: released clinical events + imaging evidence bundles
-> one PatientState. It exists so the whole pipeline runs before workstream 2
delivers the real engine, and it documents the semantics the contract expects.

Rules implemented here are PLACEHOLDERS for the cardiology lead to replace:
- supersession: a later finding with the same concept replaces the earlier one;
- organ severity: the worst severity among present findings on the organ or
  its sub-structures; an organ with no findings is "unknown", never "normal";
- organ trajectory: only what a source states (worsening > improving > stable);
- question status: ordered rules in the case file keyed on finding concepts.

Standard codes are not part of these rules: each finding gets the reviewed
codes for its concept from the shared concept map (p4d.terminology).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from p4d import contracts
from p4d.anatomy import AnatomyRegistry
from p4d.clinical_state.base import DemoStep
from p4d.errors import P4DError
from p4d.imaging.base import ImagingEngine
from p4d.terminology import ConceptMap, get_concept_map

SEVERITY_ORDER = ["normal", "mild", "moderate", "severe"]
OPEN_STATUSES = {"unresolved", "partially_resolved"}


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


class ReferenceCaseEngine:
    def __init__(
        self,
        fixtures_dir: Path,
        imaging: ImagingEngine,
        registry: AnatomyRegistry,
        concepts: ConceptMap | None = None,
    ):
        self._imaging = imaging
        self._registry = registry
        self._concepts = concepts or get_concept_map()
        self._cases: dict[str, dict[str, Any]] = {}
        for path in sorted((fixtures_dir / "cases").glob("*/case.json")):
            case = json.loads(path.read_text())
            self._cases[case["patientId"]] = case

    def has_case(self, patient_id: str) -> bool:
        return patient_id in self._cases

    def _case(self, patient_id: str) -> dict[str, Any]:
        if patient_id not in self._cases:
            raise P4DError("patient_not_found", f"No curated case for patient '{patient_id}'")
        return self._cases[patient_id]

    def steps(self, patient_id: str) -> list[DemoStep]:
        case = self._case(patient_id)
        steps = [DemoStep(s["id"], "study", s["description"], s["availableAt"]) for s in case["studies"]]
        steps += [
            DemoStep(e["id"], "event", e["label"], e["availableAt"]) for e in case["events"] if e["release"] == "manual"
        ]
        return sorted(steps, key=lambda s: _ts(s.available_at))

    async def build(self, patient_id: str, released: list[str], at: str | None = None) -> dict[str, Any]:
        case = self._case(patient_id)
        released_set = set(released)
        cutoff = _ts(at) if at else None

        def visible(item: dict[str, Any]) -> bool:
            return cutoff is None or _ts(item["availableAt"]) <= cutoff

        events_all = [e for e in case["events"] if e["release"] == "initial" or e["id"] in released_set]
        studies_all = [s for s in case["studies"] if s["id"] in released_set]
        latest = max(_ts(i["availableAt"]) for i in [*events_all, *studies_all])
        events = [e for e in events_all if visible(e)]
        studies = [s for s in studies_all if visible(s)]

        evidence: dict[str, dict[str, Any]] = {}
        observations: list[dict[str, Any]] = []
        findings: list[dict[str, Any]] = []
        interventions: list[dict[str, Any]] = []
        timeline: list[dict[str, Any]] = []
        problem_defs: list[tuple[dict[str, Any], dict[str, Any]]] = []

        for event in events:
            stamps = {"observedAt": event["occurredAt"], "availableAt": event["availableAt"]}
            for ref in event.get("evidence", []):
                evidence[ref["id"]] = {**ref, **stamps, "synthetic": True}
            for obs in event.get("observations", []):
                evidence[obs["id"]] = {
                    "id": obs["id"],
                    "kind": "fhir_resource",
                    "label": f"{obs['label']}: {obs.get('value', obs.get('valueText', ''))} {obs.get('unit', '')}".strip(),
                    "fhir": {"resourceType": "Observation", "id": f"{patient_id}-{obs['id']}"},
                    **stamps,
                    "synthetic": True,
                }
                observations.append({**obs, **stamps, "evidenceIds": [obs["id"]]})
            for finding in event.get("findings", []):
                item = {k: v for k, v in finding.items() if k != "evidence"}
                findings.append({**item, **stamps, "evidenceIds": list(finding.get("evidence", []))})
            for intervention in event.get("interventions", []):
                ref_id = f"src-{intervention['id']}"
                evidence[ref_id] = {
                    "id": ref_id,
                    "kind": "fhir_resource",
                    "label": intervention["label"],
                    "fhir": intervention["fhir"],
                    **stamps,
                    "synthetic": True,
                }
                interventions.append(
                    {
                        "id": intervention["id"],
                        "label": intervention["label"],
                        "kind": intervention["kind"],
                        "startedAt": event["occurredAt"],
                        "availableAt": event["availableAt"],
                        "evidenceIds": [ref_id],
                    }
                )
            for problem in event.get("problems", []):
                problem_defs.append((problem, event))
            timeline.append(
                {
                    "id": f"tl-{event['id']}",
                    "kind": event["kind"],
                    "label": event["label"],
                    "occurredAt": event["occurredAt"],
                    "availableAt": event["availableAt"],
                }
            )

        imaging_studies: list[dict[str, Any]] = []
        geometry: dict[str, dict[str, Any]] = {}
        for study in studies:
            entry = {
                **study,
                "status": "available",
                "evidenceIds": [],
                "meshAssetIds": [],
                "synthetic": bool(case.get("synthetic")),
            }
            try:
                bundle = self._imaging.evidence_for(patient_id, study["id"])
            except P4DError as exc:
                # A failed imaging pipeline must not take the patient state down:
                # the study is listed as failed and contributes no findings.
                entry.update(status="failed", statusMessage=exc.message)
                bundle = {"evidence": [], "meshAssets": []}
            missing_meshes: list[str] = []
            for manifest in bundle["meshAssets"]:
                entry["meshAssetIds"].append(manifest["assetId"])
                try:
                    self._imaging.asset_path(manifest["assetId"])
                except P4DError:
                    missing_meshes.append(manifest["assetId"])
                    continue
                geometry[manifest["anatomyId"]] = {
                    "assetId": manifest["assetId"],
                    "assetUrl": manifest["url"],
                    "type": manifest["geometryType"],
                    "sourceStudyId": study["id"],
                    "acquisitionTime": study["performedAt"],
                    "registeredToAvatar": manifest["registeredToAvatar"],
                    "placeholder": manifest["placeholder"],
                }
            if missing_meshes:
                entry["statusMessage"] = "Mesh file missing for: " + ", ".join(missing_meshes)
            for item in bundle["evidence"]:
                source = item["sourceReference"]
                evidence[source["id"]] = {
                    **source,
                    "observedAt": study["performedAt"],
                    "availableAt": study["availableAt"],
                }
                entry["evidenceIds"].append(item["id"])
                finding = {
                    "id": f"f-{item['id']}",
                    "concept": item["concept"],
                    "label": item["label"],
                    "anatomyIds": item["anatomyIds"],
                    "assertion": item["assertion"],
                    "evidenceStatus": "imaging_derived",
                    "observedAt": study["performedAt"],
                    "availableAt": study["availableAt"],
                    "studyId": study["id"],
                    "evidenceIds": [source["id"]],
                }
                for optional in ("severity", "trajectory", "measurement"):
                    if optional in item:
                        finding[optional] = item[optional]
                findings.append(finding)
            imaging_studies.append(entry)
            timeline.append(
                {
                    "id": f"tl-{study['id']}",
                    "kind": "imaging",
                    "label": f"{study['description']} available",
                    "occurredAt": study["performedAt"],
                    "availableAt": study["availableAt"],
                    "studyId": study["id"],
                }
            )

        findings = self._supersede(findings)
        findings += self._infer(case, findings)
        for finding in findings:
            codes = self._concepts.codings("finding", finding["concept"])
            if codes:
                finding["codes"] = codes
        by_concept: dict[str, list[dict[str, Any]]] = {}
        for finding in findings:
            by_concept.setdefault(finding["concept"], []).append(finding)

        problems = [
            {
                "id": p["id"],
                "label": p["label"],
                "status": p["status"],
                **({"code": p["code"]} if "code" in p else {}),
                "onsetAt": event["occurredAt"],
                "availableAt": event["availableAt"],
                "findingIds": [f["id"] for c in p.get("findingConcepts", []) for f in by_concept.get(c, [])],
                "evidenceIds": list(p.get("evidence", [])),
            }
            for p, event in problem_defs
        ]
        questions = [self._question(q, by_concept) for q in case["questions"]]
        organs = self._organs(findings, questions, geometry)

        state = {
            "schemaVersion": contracts.schema_version(),
            "patientId": patient_id,
            "encounterId": case["encounterId"],
            "asOf": at or latest.isoformat().replace("+00:00", "Z"),
            "version": 1 + len(released),
            "isHistorical": bool(cutoff and cutoff < latest),
            "source": "fixture",
            "synthetic": bool(case.get("synthetic")),
            "demographics": case["demographics"],
            "observations": sorted(observations, key=lambda o: _ts(o["availableAt"])),
            "findings": findings,
            "problems": problems,
            "organs": organs,
            "imagingStudies": imaging_studies,
            "clinicalQuestions": questions,
            "interventions": interventions,
            "timeline": sorted(timeline, key=lambda t: _ts(t["availableAt"])),
            "evidence": list(evidence.values()),
        }
        return contracts.validate("PatientState", state)

    @staticmethod
    def _supersede(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        current: dict[str, dict[str, Any]] = {}
        for finding in sorted(findings, key=lambda f: _ts(f["availableAt"])):
            previous = current.get(finding["concept"])
            if previous:
                finding = {**finding, "supersedes": [*previous.get("supersedes", []), previous["id"]]}
            current[finding["concept"]] = finding
        return list(current.values())

    @staticmethod
    def _infer(case: dict[str, Any], findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        present = {f["concept"]: f for f in findings if f["assertion"] == "present"}
        inferred: list[dict[str, Any]] = []
        for rule in case.get("inferences", []):
            if not all(c in present for c in rule["whenAll"]):
                continue
            triggers = [present[c] for c in rule["whenAll"]]
            newest = max(triggers, key=lambda f: _ts(f["availableAt"]))
            finding = {
                "id": rule["id"],
                **rule["finding"],
                "evidenceStatus": "inferred",
                "observedAt": newest["observedAt"],
                "availableAt": newest["availableAt"],
                "evidenceIds": _dedupe([e for t in triggers for e in t["evidenceIds"]]),
            }
            source = present.get(rule.get("severityFrom", ""))
            if source and "severity" in source:
                finding["severity"] = source["severity"]
            inferred.append(finding)
            present[finding["concept"]] = finding  # later rules may build on earlier ones
        return inferred

    @staticmethod
    def _question(definition: dict[str, Any], by_concept: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
        question = {k: v for k, v in definition.items() if k != "rules"}
        question.update(status="unresolved", evidenceIds=[])
        for rule in definition.get("rules", []):
            if all(c in by_concept for c in rule["whenAll"]):
                question.update(rule["set"])
                question["evidenceIds"] = _dedupe(
                    question["evidenceIds"] + [e for c in rule["whenAll"] for f in by_concept[c] for e in f["evidenceIds"]]
                )
        return question

    def _organs(
        self,
        findings: list[dict[str, Any]],
        questions: list[dict[str, Any]],
        geometry: dict[str, dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        organs: dict[str, dict[str, Any]] = {}
        for anatomy_id in self._registry.ids():
            scope = self._registry.self_and_descendants(anatomy_id)
            own = [f for f in findings if scope & set(f["anatomyIds"])]
            open_questions = [q["id"] for q in questions if q["status"] in OPEN_STATUSES and scope & set(q["anatomyIds"])]
            graded = [f["severity"] for f in own if f["assertion"] in ("present", "suspected") and "severity" in f]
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
            organ = {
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
