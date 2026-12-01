"""Read-only access from the agent to the FHIR record behind its evidence.

The agent reasons over the PatientState, but every evidence entry in that state
points at a FHIR resource (`evidence[].fhir`). This module fetches those
resources through the configured `EHRAdapter`: live from WintEHR's HAPI server
in `P4D_EHR_MODE=wintehr`, from the committed FHIR bundle in fixture mode.

Two uses:
- the `read_fhir_source` tool lets the model read a source in full (a note's
  text, a report's conclusion, an observation as recorded);
- `check()` confirms that the evidence an answer cites exists on the server.

Safety:
- Only evidence ids present in the state can be read. The API cuts the state to
  the selected timepoint, so this cannot reach anything later (no future
  leakage), and the agent cannot browse the record beyond its evidence.
- Read-only: the adapter has no write methods.
- Searches are cached per answer, one per resource type.
"""

from __future__ import annotations

import base64
import binascii
from typing import Any

from p4d.ehr.base import EHRAdapter
from p4d.errors import P4DError

MAX_TEXT = 4000

# Resource types the adapter can search for a patient.
_SEARCH = {
    "Observation": "get_observations",
    "Condition": "get_conditions",
    "DocumentReference": "get_clinical_documents",
    "DiagnosticReport": "get_diagnostic_reports",
    "ImagingStudy": "get_imaging_studies",
    "Encounter": "get_encounters",
}

READ_FHIR_SOURCE_TOOL: dict[str, Any] = {
    "name": "read_fhir_source",
    "description": (
        "Read the FHIR resource behind an evidence entry, as the EHR holds it (read-only). Use it to quote a "
        "clinical note or radiology report in full, or to check a value as recorded, when the state's summary "
        "is not enough. Only evidence ids that appear in the patient state can be read."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"evidence_id": {"type": "string", "description": "An id from patient_state.evidence[].id"}},
        "required": ["evidence_id"],
        "additionalProperties": False,
    },
}


def _decode(attachment: dict[str, Any]) -> str | None:
    if "data" in attachment:
        try:
            return base64.b64decode(attachment["data"]).decode("utf-8", errors="replace")[:MAX_TEXT]
        except (binascii.Error, ValueError):
            return None
    return None


def _concept(value: dict[str, Any] | None) -> str | None:
    if not value:
        return None
    return value.get("text") or next((c.get("display") or c.get("code") for c in value.get("coding", [])), None)


def summarize(resource: dict[str, Any]) -> dict[str, Any]:
    """The clinically relevant fields of a resource, without metadata noise."""
    out: dict[str, Any] = {"resourceType": resource.get("resourceType"), "id": resource.get("id")}
    for key in ("status", "effectiveDateTime", "issued", "date", "authoredOn", "started", "clinicalStatus"):
        if key in resource:
            out[key] = _concept(resource[key]) if isinstance(resource[key], dict) else resource[key]
    for key in ("code", "type", "medicationCodeableConcept"):
        if key in resource:
            out[key] = _concept(resource[key])
    if "valueQuantity" in resource:
        q = resource["valueQuantity"]
        out["value"] = f"{q.get('value')} {q.get('unit', '')}".strip()
    for key in ("valueString", "valueCodeableConcept"):
        if key in resource:
            out["value"] = _concept(resource[key]) if isinstance(resource[key], dict) else resource[key]
    if resource.get("component"):
        out["components"] = [
            {"code": _concept(c.get("code")), "value": f"{c.get('valueQuantity', {}).get('value')} "
                                                     f"{c.get('valueQuantity', {}).get('unit', '')}".strip()}
            for c in resource["component"]
        ]
    if resource.get("conclusion"):
        out["conclusion"] = resource["conclusion"][:MAX_TEXT]
    texts = [_decode(c.get("attachment", {})) for c in resource.get("content", [])]
    texts += [_decode(a) for a in resource.get("presentedForm", [])]
    if any(texts):
        out["text"] = "\n".join(t for t in texts if t)[:MAX_TEXT]
    return out


class FhirReader:
    """One per answer: caches searches and records what was read and checked."""

    def __init__(self, ehr: EHRAdapter, state: dict[str, Any]):
        self._ehr = ehr
        self._state = state
        self._evidence = {e["id"]: e for e in state.get("evidence", [])}
        self._cache: dict[str, dict[str, dict[str, Any]]] = {}
        self.sources: dict[str, dict[str, Any]] = {}  # evidenceId -> FhirSource (contract shape)

    async def _find(self, resource_type: str, resource_id: str) -> dict[str, Any] | None:
        if resource_type not in self._cache:
            method = getattr(self._ehr, _SEARCH[resource_type])
            self._cache[resource_type] = {r["id"]: r for r in await method(self._state["patientId"])}
        return self._cache[resource_type].get(resource_id)

    async def _lookup(self, evidence_id: str, read: bool) -> tuple[dict[str, Any] | None, str | None]:
        evidence = self._evidence.get(evidence_id)
        if evidence is None:
            return None, f"'{evidence_id}' is not an evidence id in the patient state at this timepoint"
        ref = evidence.get("fhir")
        if not ref:
            return None, f"'{evidence_id}' has no FHIR resource behind it"
        rtype, rid = ref["resourceType"], ref["id"]
        source = self.sources.setdefault(evidence_id, {
            "evidenceId": evidence_id, "resourceType": rtype, "resourceId": rid,
            "source": self._ehr.source, "status": "not_checked", "readByAgent": False,
        })
        source["readByAgent"] = source["readByAgent"] or read
        if rtype not in _SEARCH:
            source["status"] = "not_checked"
            return None, f"{rtype} resources cannot be read through the EHR adapter"
        try:
            resource = await self._find(rtype, rid)
        except P4DError as exc:
            source["status"] = "unavailable"
            return None, f"The EHR could not be reached: {exc.message}"
        source["status"] = "found" if resource else "not_found"
        return resource, None if resource else f"{rtype}/{rid} was not found in the EHR"

    async def read(self, evidence_id: str) -> dict[str, Any]:
        """Tool handler. Errors are returned as data so the model can carry on."""
        resource, problem = await self._lookup(evidence_id, read=True)
        if problem:
            return {"error": problem}
        return {"evidenceId": evidence_id, "ehr": self._ehr.source, "resource": summarize(resource)}

    async def check(self, evidence_ids: list[str]) -> list[dict[str, Any]]:
        """Confirm the cited evidence exists in the EHR; return every source read or checked."""
        for evidence_id in evidence_ids:
            if evidence_id not in self.sources:
                await self._lookup(evidence_id, read=False)
        return list(self.sources.values())
