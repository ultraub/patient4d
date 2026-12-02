"""The adapter contract. Methods return plain FHIR R4 resources (dicts)."""

from __future__ import annotations

from typing import Any, Protocol

Resource = dict[str, Any]


class EHRAdapter(Protocol):
    source: str  # "fixture" | "wintehr"

    async def get_patient(self, patient_id: str) -> Resource: ...

    async def get_encounters(self, patient_id: str) -> list[Resource]: ...

    async def get_observations(self, patient_id: str) -> list[Resource]: ...

    async def get_conditions(self, patient_id: str) -> list[Resource]: ...

    async def get_clinical_documents(self, patient_id: str) -> list[Resource]: ...

    async def get_imaging_studies(self, patient_id: str) -> list[Resource]: ...

    async def get_imaging_study_by_uid(self, study_uid: str) -> Resource | None:
        """The ImagingStudy whose identifier is this DICOM study UID, or None."""
        ...

    async def get_diagnostic_reports(self, patient_id: str) -> list[Resource]: ...

    def chart_url(self, patient_id: str) -> str | None:
        """Browser link back to the source record, or None when there is no host EHR."""
        ...
