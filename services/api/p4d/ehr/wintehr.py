"""WintEHR adapter: reads FHIR R4 from WintEHR's HAPI server.

WintEHR facts this relies on (verified against the WintEHR repo, 2026-11):
- FHIR is served at {host}/fhir (backend proxy) or directly by HAPI (:8888/fhir in dev).
- In the default training mode the FHIR endpoint needs no credentials. When
  WintEHR runs with SMART enforcement on, set P4D_FHIR_BEARER_TOKEN (or pass the
  launch token through) and it is sent as a Bearer header.
- The patient chart lives at {ui}/patients/{id}/clinical.
"""

from __future__ import annotations

from urllib.parse import urlsplit

import httpx

from p4d.ehr.base import Resource
from p4d.errors import P4DError

MAX_PAGES = 10


class WintEHRAdapter:
    source = "wintehr"

    def __init__(
        self,
        fhir_base_url: str,
        ui_url: str,
        bearer_token: str = "",
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._base = fhir_base_url.rstrip("/")
        self._ui = ui_url.rstrip("/")
        self._headers = {"Accept": "application/fhir+json"}
        if bearer_token:
            self._headers["Authorization"] = f"Bearer {bearer_token}"
        self._transport = transport  # tests inject httpx.MockTransport

    def _rebase(self, url: str) -> str:
        """Point a paging link back at the configured base URL.

        HAPI builds `next` links from its own advertised address (`hapi.fhir.server_address`),
        which can differ from the address this adapter reaches it on in both host and path:
        the internal host behind Docker (http://hapi-fhir:8080/fhir?_getpages=...), or a
        public name with a different path (https://host/fhir/R4?_getpages=...). A paging
        link is the FHIR base plus the `_getpages` query and nothing else, so only the
        query is kept.
        """
        if url.startswith(self._base + "?"):
            return url
        return f"{self._base}?{urlsplit(url).query}"

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(headers=self._headers, timeout=20.0, transport=self._transport)

    async def _get(self, client: httpx.AsyncClient, url: str, params: dict | None = None) -> dict:
        try:
            response = await client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise P4DError("ehr_unavailable", f"WintEHR FHIR server unreachable: {exc}") from exc
        if response.status_code == 404:
            raise P4DError("patient_not_found", f"Not found in WintEHR: {url}")
        if response.status_code >= 400:
            raise P4DError("ehr_unavailable", f"WintEHR FHIR error {response.status_code} for {url}")
        return response.json()

    async def _search(self, resource_type: str, params: dict) -> list[Resource]:
        resources: list[Resource] = []
        async with self._client() as client:
            bundle = await self._get(client, f"{self._base}/{resource_type}", {**params, "_count": "200"})
            for _ in range(MAX_PAGES):
                resources.extend(
                    e["resource"] for e in bundle.get("entry", []) if e.get("resource", {}).get("resourceType") == resource_type
                )
                next_url = next((link["url"] for link in bundle.get("link", []) if link.get("relation") == "next"), None)
                if not next_url:
                    break
                bundle = await self._get(client, self._rebase(next_url))
        return resources

    async def get_patient(self, patient_id: str) -> Resource:
        async with self._client() as client:
            return await self._get(client, f"{self._base}/Patient/{patient_id}")

    async def get_encounters(self, patient_id: str) -> list[Resource]:
        return await self._search("Encounter", {"patient": patient_id, "_sort": "-date"})

    async def get_observations(self, patient_id: str) -> list[Resource]:
        return await self._search("Observation", {"patient": patient_id, "_sort": "-date"})

    async def get_conditions(self, patient_id: str) -> list[Resource]:
        return await self._search("Condition", {"patient": patient_id})

    async def get_clinical_documents(self, patient_id: str) -> list[Resource]:
        return await self._search("DocumentReference", {"patient": patient_id})

    async def get_imaging_studies(self, patient_id: str) -> list[Resource]:
        return await self._search("ImagingStudy", {"patient": patient_id})

    async def get_imaging_study_by_uid(self, study_uid: str) -> Resource | None:
        uid = study_uid.removeprefix("urn:oid:")
        found = await self._search("ImagingStudy", {"identifier": f"urn:oid:{uid}"})
        return found[0] if found else None

    async def get_diagnostic_reports(self, patient_id: str) -> list[Resource]:
        return await self._search("DiagnosticReport", {"patient": patient_id})

    def chart_url(self, patient_id: str) -> str | None:
        return f"{self._ui}/patients/{patient_id}/clinical"
