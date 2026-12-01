"""FHIR-backed state engine for patients without a curated case.

Demographics, coded observations, conditions and imaging studies become a
PatientState, and imaging finding Observations (authored or extracted from
reports; p4d/clinical_state/fhir_findings.py) become its findings, with
organ severity from the shared rules. Clinical questions are still case
rules and stay empty here (unknown is not normal).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from p4d import contracts
from p4d.anatomy import AnatomyRegistry
from p4d.clinical_state.base import DemoStep
from p4d.clinical_state.fhir_findings import FindingReader, is_imaging_finding
from p4d.clinical_state.rules import organ_states, supersede
from p4d.ehr.base import EHRAdapter
from p4d.terminology import get_concept_map

LOINC = "http://loinc.org"
# LOINC code -> (concept, label). Read tolerantly: Synthea/WintEHR write blood
# pressure as an 85354-9 panel with components, not standalone observations.
OBSERVATION_CONCEPTS = {
    "8867-4": ("heart_rate", "Heart rate"),
    "9279-1": ("respiratory_rate", "Respiratory rate"),
    "2708-6": ("oxygen_saturation", "SpO2"),
    "59408-5": ("oxygen_saturation", "SpO2"),
    "8480-6": ("systolic_bp", "Systolic BP"),
    "8462-4": ("diastolic_bp", "Diastolic BP"),
    "29463-7": ("body_weight", "Body weight"),
    "33762-6": ("nt_probnp", "NT-proBNP"),
}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _loinc(codeable: dict[str, Any] | None) -> str | None:
    for coding in (codeable or {}).get("coding", []):
        if coding.get("system") == LOINC:
            return coding.get("code")
    return None


class FhirStateEngine:
    def __init__(self, adapter: EHRAdapter, registry: AnatomyRegistry):
        self._findings = FindingReader(registry, get_concept_map())
        self._adapter = adapter
        self._registry = registry

    def steps(self, patient_id: str) -> list[DemoStep]:
        return []

    async def build(self, patient_id: str, released: list[str], at: str | None = None) -> dict[str, Any]:
        patient = await self._adapter.get_patient(patient_id)
        cutoff = _iso(at)
        evidence: dict[str, dict[str, Any]] = {}
        observations: list[dict[str, Any]] = []

        def add_observation(resource: dict[str, Any], part: dict[str, Any], suffix: str = "") -> None:
            code = _loinc(part.get("code"))
            quantity = part.get("valueQuantity") or {}
            when = _iso(resource.get("effectiveDateTime") or resource.get("issued"))
            if code not in OBSERVATION_CONCEPTS or "value" not in quantity or not when:
                return
            if cutoff and when > cutoff:
                return
            concept, label = OBSERVATION_CONCEPTS[code]
            ref_id = f"fhir-Observation-{resource['id']}"
            evidence[ref_id] = {
                "id": ref_id,
                "kind": "fhir_resource",
                "label": label,
                "fhir": {"resourceType": "Observation", "id": resource["id"]},
                "observedAt": when,
                "availableAt": _iso(resource.get("issued")) or when,
            }
            observations.append(
                {
                    "id": f"obs-{resource['id']}{suffix}",
                    "concept": concept,
                    "label": label,
                    "code": {"system": LOINC, "code": code},
                    "value": quantity["value"],
                    "unit": quantity.get("unit", ""),
                    "interpretation": "unknown",
                    "observedAt": when,
                    "availableAt": _iso(resource.get("issued")) or when,
                    "evidenceIds": [ref_id],
                }
            )

        findings: list[dict[str, Any]] = []
        for resource in await self._adapter.get_observations(patient_id):
            if is_imaging_finding(resource):
                read = self._findings.finding(resource, cutoff)
                if read:
                    finding, refs = read
                    findings.append(finding)
                    for ref in refs:
                        evidence[ref["id"]] = ref
                continue
            add_observation(resource, resource)
            for index, component in enumerate(resource.get("component", [])):
                add_observation(resource, component, f"-c{index}")
        findings = supersede(findings)

        problems = []
        for condition in await self._adapter.get_conditions(patient_id):
            recorded = _iso(condition.get("recordedDate") or condition.get("onsetDateTime"))
            if cutoff and recorded and recorded > cutoff:
                continue
            label = (condition.get("code") or {}).get("text") or next(
                (c.get("display") for c in (condition.get("code") or {}).get("coding", []) if c.get("display")), None
            )
            if not label:
                continue
            clinical = next(
                (c.get("code") for c in (condition.get("clinicalStatus") or {}).get("coding", [])), "active"
            )
            ref_id = f"fhir-Condition-{condition['id']}"
            evidence[ref_id] = {
                "id": ref_id,
                "kind": "fhir_resource",
                "label": label,
                "fhir": {"resourceType": "Condition", "id": condition["id"]},
            }
            problems.append(
                {
                    "id": f"prob-{condition['id']}",
                    "label": label,
                    "status": "resolved" if clinical in ("resolved", "inactive", "remission") else "active",
                    "findingIds": [],
                    "evidenceIds": [ref_id],
                    **({"onsetAt": recorded} if recorded else {}),
                }
            )

        studies = []
        for study in await self._adapter.get_imaging_studies(patient_id):
            started = _iso(study.get("started"))
            if not started or (cutoff and started > cutoff):
                continue
            uid = next((i.get("value", "") for i in study.get("identifier", []) if i.get("value")), "")
            modality = next(
                (s.get("modality", {}).get("code") for s in study.get("series", []) if s.get("modality")), None
            ) or next((m.get("code") for m in study.get("modality", [])), "OT")
            entry = {
                "id": f"fhir-{study['id']}",
                "modality": modality,
                "description": study.get("description") or "Imaging study",
                "performedAt": started,
                "availableAt": started,
                "status": "available",
                "fhirImagingStudyId": study["id"],
                "viewer": {"kind": "wintehr_dicom", "note": "Open in the WintEHR Imaging tab."},
                "evidenceIds": [e for f in findings if f.get("studyId") == f"fhir-{study['id']}" for e in f["evidenceIds"][:1]],
                "meshAssetIds": [],
            }
            if uid:
                entry["dicom"] = {"studyInstanceUid": uid.removeprefix("urn:oid:")}
            studies.append(entry)

        names = patient.get("name") or [{}]
        display = " ".join([*names[0].get("given", []), names[0].get("family", "")]).strip() or "Unknown"
        demographics: dict[str, Any] = {
            "name": display,
            "sex": patient.get("gender") if patient.get("gender") in ("female", "male", "other") else "unknown",
        }
        if patient.get("birthDate"):
            demographics["birthDate"] = patient["birthDate"]
            try:
                born = date.fromisoformat(patient["birthDate"])
                today = date.today()
                demographics["ageYears"] = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
            except ValueError:
                pass

        state = {
            "schemaVersion": contracts.schema_version(),
            "patientId": patient_id,
            "asOf": cutoff or _now(),
            "version": 1 + len(released),
            "isHistorical": bool(cutoff),
            "source": "wintehr" if self._adapter.source == "wintehr" else "fixture",
            "demographics": demographics,
            "observations": sorted(observations, key=lambda o: o["observedAt"]),
            "findings": sorted(findings, key=lambda f: f["availableAt"]),
            "problems": problems,
            "organs": organ_states(findings, [], self._registry),
            "imagingStudies": studies,
            "clinicalQuestions": [],
            "interventions": [],
            "timeline": [
                {
                    "id": f"tl-{s['id']}",
                    "kind": "imaging",
                    "label": s["description"],
                    "occurredAt": s["performedAt"],
                    "availableAt": s["availableAt"],
                    "studyId": s["id"],
                }
                for s in sorted(studies, key=lambda s: s["performedAt"])
            ],
            "evidence": list(evidence.values()),
        }
        return contracts.validate("PatientState", state)
