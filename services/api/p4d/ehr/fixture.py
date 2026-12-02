"""Fixture adapter: serves the synthetic FHIR bundle from fixtures/fhir. No EHR needed."""

from __future__ import annotations

import json
from pathlib import Path

from p4d.ehr.base import Resource
from p4d.errors import P4DError


class FixtureEHRAdapter:
    source = "fixture"

    def __init__(self, fixtures_dir: Path):
        self._resources: list[Resource] = []
        for path in sorted((fixtures_dir / "fhir").glob("*.bundle.json")):
            bundle = json.loads(path.read_text())
            self._resources.extend(e["resource"] for e in bundle.get("entry", []))

    def _for_patient(self, resource_type: str, patient_id: str) -> list[Resource]:
        ref = f"Patient/{patient_id}"
        return [
            r
            for r in self._resources
            if r["resourceType"] == resource_type
            and (r.get("subject", {}).get("reference") == ref or r.get("patient", {}).get("reference") == ref)
        ]

    async def get_patient(self, patient_id: str) -> Resource:
        for r in self._resources:
            if r["resourceType"] == "Patient" and r["id"] == patient_id:
                return r
        raise P4DError("patient_not_found", f"No fixture patient '{patient_id}'")

    async def get_encounters(self, patient_id: str) -> list[Resource]:
        return self._for_patient("Encounter", patient_id)

    async def get_observations(self, patient_id: str) -> list[Resource]:
        return self._for_patient("Observation", patient_id)

    async def get_conditions(self, patient_id: str) -> list[Resource]:
        return self._for_patient("Condition", patient_id)

    async def get_clinical_documents(self, patient_id: str) -> list[Resource]:
        return self._for_patient("DocumentReference", patient_id)

    async def get_imaging_studies(self, patient_id: str) -> list[Resource]:
        return self._for_patient("ImagingStudy", patient_id)

    async def get_imaging_study_by_uid(self, study_uid: str) -> Resource | None:
        uid = study_uid.removeprefix("urn:oid:")
        for r in self._resources:
            if r["resourceType"] == "ImagingStudy" and any(
                (i.get("value") or "").removeprefix("urn:oid:") == uid for i in r.get("identifier", [])
            ):
                return r
        return None

    async def get_diagnostic_reports(self, patient_id: str) -> list[Resource]:
        return self._for_patient("DiagnosticReport", patient_id)

    def chart_url(self, patient_id: str) -> str | None:
        return None
