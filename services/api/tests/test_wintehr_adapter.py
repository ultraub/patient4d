"""WintEHR-integrated mode against a fake FHIR server built from the synthetic bundle (no network)."""

from __future__ import annotations

import httpx
import pytest

from p4d import contracts
from p4d.anatomy import get_registry
from p4d.clinical_state import FhirStateEngine
from p4d.ehr import FixtureEHRAdapter, WintEHRAdapter
from p4d.errors import P4DError

from .conftest import FIXTURES, PATIENT, load


def fake_hapi(request: httpx.Request) -> httpx.Response:
    resources = [e["resource"] for e in load("fhir/hf-001.bundle.json")["entry"]]
    parts = request.url.path.removeprefix("/fhir/").split("/")
    if len(parts) == 2:
        match = [r for r in resources if r["resourceType"] == parts[0] and r["id"] == parts[1]]
        return httpx.Response(200, json=match[0]) if match else httpx.Response(404, json={"resourceType": "OperationOutcome"})
    patient = request.url.params.get("patient")
    entries = [
        {"resource": r}
        for r in resources
        if r["resourceType"] == parts[0] and r.get("subject", {}).get("reference") == f"Patient/{patient}"
    ]
    return httpx.Response(200, json={"resourceType": "Bundle", "type": "searchset", "entry": entries})


@pytest.fixture
def adapter():
    return WintEHRAdapter("http://wintehr.test/fhir", "http://wintehr.test", transport=httpx.MockTransport(fake_hapi))


async def test_adapter_reads_fhir_and_links_back_to_the_chart(adapter):
    assert (await adapter.get_patient(PATIENT))["id"] == PATIENT
    assert len(await adapter.get_imaging_studies(PATIENT)) == 3
    assert len(await adapter.get_diagnostic_reports(PATIENT)) == 3
    assert adapter.chart_url(PATIENT) == f"http://wintehr.test/patients/{PATIENT}/clinical"
    with pytest.raises(P4DError) as missing:
        await adapter.get_patient("nobody")
    assert missing.value.code == "patient_not_found"


async def test_unreachable_wintehr_is_reported_as_ehr_unavailable():
    def refuse(request):
        raise httpx.ConnectError("refused")

    adapter = WintEHRAdapter("http://wintehr.test/fhir", "http://wintehr.test", transport=httpx.MockTransport(refuse))
    with pytest.raises(P4DError) as error:
        await adapter.get_patient(PATIENT)
    assert error.value.code == "ehr_unavailable"


async def test_generic_engine_builds_a_valid_state_without_inventing_findings(adapter):
    state = await FhirStateEngine(adapter, get_registry()).build(PATIENT, [])
    contracts.validate("PatientState", state)
    assert state["source"] == "wintehr" and state["findings"] == [] and state["clinicalQuestions"] == []
    concepts = {o["concept"] for o in state["observations"]}
    # Blood pressure is read out of the 85354-9 panel components.
    assert {"heart_rate", "systolic_bp", "diastolic_bp", "nt_probnp", "body_weight"} <= concepts
    assert all(o["severity"] == "unknown" for o in state["organs"].values())
    assert {s["modality"] for s in state["imagingStudies"]} == {"CR", "US", "CT"}
    assert all(not s["dicom"]["studyInstanceUid"].startswith("urn:") for s in state["imagingStudies"])


async def test_fixture_and_wintehr_adapters_agree(adapter):
    fixture = FixtureEHRAdapter(FIXTURES)
    for method in ("get_observations", "get_conditions", "get_imaging_studies", "get_diagnostic_reports", "get_clinical_documents"):
        live = {r["id"] for r in await getattr(adapter, method)(PATIENT)}
        local = {r["id"] for r in await getattr(fixture, method)(PATIENT)}
        assert live == local and live, method


async def test_paging_links_with_an_internal_host_are_rebased():
    """HAPI behind Docker without server_address set returns next links on its
    internal host (seen on wintehrdev: http://hapi-fhir:8080/fhir?_getpages=...)."""
    seen: list[str] = []

    def paged_hapi(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        if request.url.host != "wintehr.test":
            raise httpx.ConnectError("nodename nor servname provided")
        if "_getpages" in request.url.params:
            return httpx.Response(200, json={"resourceType": "Bundle", "entry": [
                {"resource": {"resourceType": "Observation", "id": "o2"}}]})
        return httpx.Response(200, json={
            "resourceType": "Bundle",
            "entry": [{"resource": {"resourceType": "Observation", "id": "o1"}}],
            "link": [{"relation": "next",
                      "url": "http://hapi-fhir:8080/fhir?_getpages=abc&_getpagesoffset=200&_count=200"}],
        })

    adapter = WintEHRAdapter("http://wintehr.test/fhir", "http://wintehr.test", transport=httpx.MockTransport(paged_hapi))
    assert [o["id"] for o in await adapter.get_observations(PATIENT)] == ["o1", "o2"]
    assert seen[1] == "http://wintehr.test/fhir?_getpages=abc&_getpagesoffset=200&_count=200"


async def test_paging_links_with_a_different_public_path_are_rebased():
    """HAPI advertising a public address with its own path (seen on wintehrdev after
    hapi.fhir.server_address was set to https://host/fhir/R4): the link's path must not
    be carried over, or the adapter asks the internal host for /fhir/R4 and gets 404."""
    seen = []

    def handler(request):
        seen.append(str(request.url))
        if "_getpages" in request.url.params:
            return httpx.Response(200, json={"resourceType": "Bundle", "entry": []})
        return httpx.Response(200, json={
            "resourceType": "Bundle",
            "entry": [{"resource": {"resourceType": "Observation", "id": "o1"}}],
            "link": [{"relation": "next",
                      "url": "https://public.example.org/fhir/R4?_getpages=abc&_getpagesoffset=200&_count=200"}],
        })

    adapter = WintEHRAdapter("http://hapi-fhir:8080/fhir", "http://wintehr.test", transport=httpx.MockTransport(handler))
    resources = await adapter.get_observations("p1")
    assert [r["id"] for r in resources] == ["o1"]
    assert seen[1] == "http://hapi-fhir:8080/fhir?_getpages=abc&_getpagesoffset=200&_count=200"
