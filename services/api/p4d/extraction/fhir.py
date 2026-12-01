"""Reports from FHIR, findings back to FHIR.

Input: a patient's imaging `DiagnosticReport`s from the EHR (the signed text
is in `presentedForm`) become `RadiologyReport`s for the extractors.

Output: a `ReportExtraction` becomes one `Observation` per finding, shaped
like the finding Observations the authored cases carry (category imaging,
SNOMED or local code, body site, Present/Absent value, severity component,
`derivedFrom` the study, the Patient4D extensions), plus a `Device` for the
extractor and a `Provenance` that names it. Extracted Observations are
`preliminary` and tagged `extracted`, so every reader can tell them from
reviewed findings; nothing here edits the report itself. R4's
`Observation.derivedFrom` cannot point at a DiagnosticReport, so the report
is the `report` extension (and the Provenance's source entity); readers find
the findings with `Observation?derived-from=ImagingStudy/<id>&_tag=extracted`
or through the report's Provenance.

Only reports marked `HTEST` (test health data) are treated as synthetic; the
Claude extractor refuses anything else before it makes a request.
"""

from __future__ import annotations

import base64
import re
from typing import Any

from p4d import contracts
from p4d.anatomy import get_registry
from p4d.ehr.base import EHRAdapter, Resource
from p4d.fhir_terminology import CODESYSTEM_URL, P4D_BASE
from p4d.terminology import get_concept_map

P4D_EXT = f"{P4D_BASE}/StructureDefinition"
P4D_TAG = f"{P4D_BASE}/tag"
SNOMED = "http://snomed.info/sct"
UCUM = "http://unitsofmeasure.org"
HTEST = {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HTEST", "display": "test health data"}
OBS_CATEGORY = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "imaging"}]}
ASSERTION_VALUE = {
    "present": {"system": SNOMED, "code": "52101004", "display": "Present"},
    "absent": {"system": SNOMED, "code": "2667000", "display": "Absent"},
    "suspected": {"system": SNOMED, "code": "415684004", "display": "Suspected"},
}
SOURCE = "report_extraction"
# Units the model writes as people do -> UCUM. Anything else keeps its text only;
# a unit is never guessed into a code.
UCUM_CODES = {
    "%": "%", "mm": "mm", "cm": "cm", "m": "m", "mL": "mL", "ml": "mL", "L": "L", "kg": "kg", "g": "g", "mg": "mg",
    "mg/dL": "mg/dL", "pg/mL": "pg/mL", "ng/mL": "ng/mL", "mmol/L": "mmol/L", "mEq/L": "meq/L", "mm[Hg]": "mm[Hg]", "mmHg": "mm[Hg]",
    "m/s": "m/s", "cm/s": "cm/s", "ms": "ms", "s": "s", "cm2": "cm2", "cm3": "cm3", "mL/m2": "mL/m2", "g/m2": "g/m2",
    "bpm": "/min", "/min": "/min", "beats/min": "/min", "breaths/min": "/min", "mL/min/1.73m2": "mL/min/{1.73_m2}",
}


# ----------------------------------------------------------------- reports in


def _is_synthetic(resource: Resource) -> bool:
    return any(c.get("code") == "HTEST" for c in (resource.get("meta") or {}).get("security", []))


def _report_text(report: Resource) -> str | None:
    for form in report.get("presentedForm") or []:
        if form.get("contentType", "").startswith("text/plain") and form.get("data"):
            try:
                return base64.b64decode(form["data"]).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                continue
    return report.get("conclusion") or None


def _ref_id(reference: dict | None) -> str | None:
    ref = (reference or {}).get("reference") or ""
    return ref.rpartition("/")[2] or None


def reports_from_fhir(reports: list[Resource], studies: list[Resource]) -> list[dict[str, Any]]:
    """RadiologyReports for the imaging DiagnosticReports that have text and a study."""
    modality_of = {
        s["id"]: next(
            (series.get("modality", {}).get("code") for series in s.get("series", []) if series.get("modality", {}).get("code")), None
        )
        for s in studies
    }
    out = []
    for dr in reports:
        study_id = next((sid for sid in (_ref_id(r) for r in dr.get("imagingStudy") or []) if sid), None)
        text = _report_text(dr)
        if not study_id or not text:
            continue
        report = {
            "id": dr["id"],
            "patientId": _ref_id(dr.get("subject")) or "",
            "studyId": study_id,
            "modality": modality_of.get(study_id) or "UNKNOWN",
            "description": (dr.get("code") or {}).get("text") or "",
            "performedAt": dr.get("effectiveDateTime") or dr.get("issued"),
            "text": text,
            "synthetic": _is_synthetic(dr),
        }
        report = {k: v for k, v in report.items() if v not in (None, "")}
        out.append(contracts.validate("RadiologyReport", report))
    return out


async def fetch_reports(adapter: EHRAdapter, patient_id: str) -> tuple[list[dict[str, Any]], dict[str, Resource]]:
    """The patient's imaging reports as RadiologyReports, plus the DiagnosticReport resources by id."""
    reports = await adapter.get_diagnostic_reports(patient_id)
    studies = await adapter.get_imaging_studies(patient_id)
    return reports_from_fhir(reports, studies), {r["id"]: r for r in reports}


# --------------------------------------------------------------- findings out


def _slug(term: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", term.lower()).strip("_") or "finding"


def device_id(extractor: dict[str, str]) -> str:
    return f"p4d-extractor-{_slug(extractor.get('name', 'unknown'))}"


def device_resource(extractor: dict[str, str]) -> Resource:
    name = extractor.get("model") or extractor.get("name", "unknown")
    return {
        "resourceType": "Device",
        "id": device_id(extractor),
        "meta": {"security": [HTEST]},
        "status": "active",
        "type": {"text": "Report finding extraction (software)"},
        "deviceName": [{"name": f"Patient4D report extraction: {name}", "type": "model-name"}],
        "version": [{"value": extractor["promptVersion"]}] if extractor.get("promptVersion") else [],
        "note": [{"text": "Extracts findings from radiology report text. Findings it writes are preliminary until reviewed."}],
    }


def _code(finding: dict[str, Any]) -> dict[str, Any]:
    concept = finding.get("concept")
    codings = get_concept_map().codings("finding", concept) if concept else []
    if not codings:
        codings = [{"system": CODESYSTEM_URL, "code": concept or _slug(finding["term"]), "display": finding["term"]}]
    return {"coding": codings, "text": finding["term"]}


def _body_site(finding: dict[str, Any]) -> dict[str, Any] | None:
    registry = get_registry()
    for anatomy_id in finding.get("anatomyIds", []):
        codings = registry.codings(anatomy_id)
        if codings:
            return {"coding": [{**codings[0], "display": registry.label(anatomy_id)}], "text": registry.label(anatomy_id)}
    if finding.get("anatomyText"):
        return {"text": finding["anatomyText"]}
    return None


def finding_observation(finding: dict[str, Any], extraction: dict[str, Any], report: Resource) -> Resource:
    extensions = [{"url": f"{P4D_EXT}/anatomy-id", "valueString": a} for a in finding.get("anatomyIds", [])]
    for key, ext in (("severity", "severity"), ("laterality", "laterality"), ("section", "report-section"), ("trajectory", "trajectory")):
        if finding.get(key) and finding[key] not in ("unknown", "unspecified", "not_applicable"):
            extensions.append({"url": f"{P4D_EXT}/{ext}", "valueString": finding[key]})
    extensions.append({"url": f"{P4D_EXT}/assertion", "valueString": finding["assertion"]})
    extensions.append({"url": f"{P4D_EXT}/source", "valueString": SOURCE})
    extensions.append({"url": f"{P4D_EXT}/evidence-id", "valueString": finding["id"]})
    extensions.append({"url": f"{P4D_EXT}/report-span", "valueString": f"{finding['span']['start']}-{finding['span']['end']}"})
    extensions.append({"url": f"{P4D_EXT}/report", "valueReference": {"reference": f"DiagnosticReport/{report['id']}"}})

    report_tags = [t for t in (report.get("meta") or {}).get("tag", []) if t.get("system") != P4D_TAG]
    obs: Resource = {
        "resourceType": "Observation",
        "id": f"{finding['id']}-extracted",
        "meta": {
            "tag": [*report_tags, {"system": P4D_TAG, "code": "extracted", "display": "Extracted from report text by software; not reviewed"}],
        },
        "extension": extensions,
        "status": "preliminary",
        "category": [OBS_CATEGORY],
        "code": _code(finding),
        "subject": report.get("subject") or {"reference": f"Patient/{extraction['patientId']}"},
        "effectiveDateTime": report.get("effectiveDateTime") or report.get("issued"),
        "issued": extraction["extractedAt"],
        "derivedFrom": list(report.get("imagingStudy") or []),
        "note": [{"text": finding["quote"]}],
    }
    if extraction.get("synthetic"):
        obs["meta"]["security"] = [HTEST]
    if not obs["derivedFrom"]:
        del obs["derivedFrom"]
    if report.get("encounter"):
        obs["encounter"] = report["encounter"]
    site = _body_site(finding)
    if site:
        obs["bodySite"] = site
    measurement = finding.get("measurement")
    if measurement:
        quantity: dict[str, Any] = {"value": measurement["value"], "unit": measurement["unit"]}
        ucum = UCUM_CODES.get(measurement["unit"])
        if ucum:
            quantity.update({"system": UCUM, "code": ucum})
        obs["valueQuantity"] = quantity
        if measurement.get("code"):
            obs["code"]["coding"].append(measurement["code"])
    elif finding["assertion"] in ASSERTION_VALUE:
        obs["valueCodeableConcept"] = {"coding": [ASSERTION_VALUE[finding["assertion"]]]}
    else:
        obs["dataAbsentReason"] = {"text": "assertion not stated in the report"}
    components = []
    if finding.get("severity") and finding["severity"] != "unknown":
        components.append(
            {"code": {"coding": [{"system": SNOMED, "code": "246112005", "display": "Severity"}]}, "valueCodeableConcept": {"text": finding["severity"]}}
        )
    if finding.get("trajectory") and finding["trajectory"] != "unknown":
        components.append({"code": {"text": "trajectory"}, "valueString": finding["trajectory"]})
    if components:
        obs["component"] = components
    return obs


def provenance_resource(extraction: dict[str, Any], report: Resource, observation_ids: list[str]) -> Resource:
    extractor = extraction["extractor"]
    parts = [
        extractor.get("model"),
        f"served by {extractor['servedBy']}" if extractor.get("servedBy") else None,
        f"prompt {extractor['promptVersion']}" if extractor.get("promptVersion") else None,
    ]
    detail = ", ".join(x for x in parts if x)
    return {
        "resourceType": "Provenance",
        "id": f"{report['id']}-extraction",
        "meta": {"security": [HTEST]} if extraction.get("synthetic") else {},
        "target": [{"reference": f"Observation/{oid}"} for oid in observation_ids],
        "recorded": extraction["extractedAt"],
        "activity": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "DERIVE"}]},
        "agent": [
            {
                "type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "assembler"}]},
                "who": {"reference": f"Device/{device_id(extractor)}"},
            }
        ],
        "entity": [{"role": "source", "what": {"reference": f"DiagnosticReport/{report['id']}"}}],
        "reason": [{"text": f"Findings extracted from report text by software ({extractor.get('name')}{': ' + detail if detail else ''}); not reviewed"}],
    }


def findings_to_fhir(extraction: dict[str, Any], report: Resource) -> list[Resource]:
    """Device, one Observation per finding, and the Provenance that ties them to the report."""
    observations = [finding_observation(f, extraction, report) for f in extraction["findings"]]
    resources: list[Resource] = [device_resource(extraction["extractor"]), *observations]
    if observations:
        resources.append(provenance_resource(extraction, report, [o["id"] for o in observations]))
    return resources


def transaction(resources: list[Resource]) -> Resource:
    """PUT each resource by its fixed id, so re-running an extraction updates in place.

    One resource per id: several reports share the extractor's Device, and
    HAPI rejects a transaction that names the same id twice."""
    seen: set[tuple[str, str]] = set()
    entries = []
    for r in resources:
        key = (r["resourceType"], r["id"])
        if key in seen:
            continue
        seen.add(key)
        entries.append({"resource": r, "request": {"method": "PUT", "url": f"{r['resourceType']}/{r['id']}"}})
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}
