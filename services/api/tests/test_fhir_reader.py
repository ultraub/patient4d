"""The agent's read-only access to the FHIR resources behind its evidence (no network)."""

from __future__ import annotations

import json

import httpx

from p4d import contracts
from p4d.agent import LLMAgent, validate_agent_response
from p4d.agent.fhir_reader import FhirReader
from p4d.ehr import FixtureEHRAdapter, WintEHRAdapter
from p4d.errors import P4DError

from .conftest import FIXTURES, load
from .test_llm_agent import FakeClient, reply, request, tool_use
from .test_wintehr_adapter import fake_hapi

STAGE1 = "patient-states/stage-1-presentation.json"
STAGE5 = "patient-states/stage-5-chest-ct.json"


async def test_reads_a_note_and_a_report_in_full():
    state = load(STAGE5)
    reader = FhirReader(FixtureEHRAdapter(FIXTURES), state)
    note = await reader.read("note-ed-1")
    assert note["resource"]["resourceType"] == "DocumentReference"
    assert "pitting edema" in note["resource"]["text"]  # decoded from the base64 attachment
    report = await reader.read("src-img-cxr-1-e1")
    assert "cardiac silhouette" in report["resource"]["conclusion"].lower()
    obs = await reader.read("obs-hr-1")
    assert obs["resource"]["value"] == "112 /min"


async def test_only_evidence_in_the_state_can_be_read_so_the_future_stays_out():
    stage1 = load(STAGE1)
    assert not any(e["id"].startswith("src-img-ct") for e in stage1["evidence"])
    reader = FhirReader(FixtureEHRAdapter(FIXTURES), stage1)
    future = next(e["id"] for e in load(STAGE5)["evidence"] if e["id"].startswith("src-img-ct"))
    assert "not an evidence id" in (await reader.read(future))["error"]
    assert "not an evidence id" in (await reader.read("Patient/anything"))["error"]
    assert reader.sources == {}


async def test_check_reports_found_missing_unreadable_and_unreachable():
    state = load(STAGE5)
    sources = {s["evidenceId"]: s for s in await FhirReader(FixtureEHRAdapter(FIXTURES), state).check(
        ["obs-hr-1", "note-ed-1", "src-int-furosemide"])}
    assert sources["obs-hr-1"]["status"] == "found" and sources["obs-hr-1"]["readByAgent"] is False
    assert sources["note-ed-1"]["status"] == "found"
    assert sources["src-int-furosemide"]["status"] == "not_checked"  # MedicationRequest: no adapter search

    class Empty(FixtureEHRAdapter):
        async def get_observations(self, patient_id):
            return []

    class Down(FixtureEHRAdapter):
        async def get_observations(self, patient_id):
            raise P4DError("ehr_unavailable", "refused")

    assert (await FhirReader(Empty(FIXTURES), state).check(["obs-hr-1"]))[0]["status"] == "not_found"
    assert (await FhirReader(Down(FIXTURES), state).check(["obs-hr-1"]))[0]["status"] == "unavailable"


async def test_wintehr_mode_reads_from_the_fhir_server():
    state = load(STAGE5)
    seen: list[str] = []

    def hapi(req: httpx.Request) -> httpx.Response:
        seen.append(req.url.path)
        return fake_hapi(req)

    adapter = WintEHRAdapter("http://wintehr.test/fhir", "http://wintehr.test", transport=httpx.MockTransport(hapi))
    out = await FhirReader(adapter, state).read("note-ed-1")
    assert out["ehr"] == "wintehr" and "pitting edema" in out["resource"]["text"]
    assert seen == ["/fhir/DocumentReference"]


async def test_llm_agent_reads_a_source_and_reports_what_it_checked():
    state = load(STAGE5)
    client = FakeClient(
        reply(tool_use("read_fhir_source", {"evidence_id": "note-ed-1"})),
        reply(tool_use("submit_answer", {
            "assessment": "The ED note documents orthopnea.", "followUpQuestions": [],
            "claims": [{"text": "Orthopnea is documented.", "certainty": "established",
                        "evidenceIds": ["note-ed-1", "obs-spo2-2"]}],
        })),
    )
    agent = LLMAgent(client=client, ehr=FixtureEHRAdapter(FIXTURES))
    assert any(t["name"] == "read_fhir_source" for t in agent.tools)
    response = validate_agent_response(await agent.respond(request(state), state), state)
    assert contracts.errors("AgentResponse", response) == []

    tool_result = client.requests[1]["messages"][-1]["content"][0]
    assert not tool_result["is_error"] and "pitting edema" in json.loads(tool_result["content"])["resource"]["text"]
    sources = {s["evidenceId"]: s for s in response["fhirSources"]}
    assert sources["note-ed-1"] == {"evidenceId": "note-ed-1", "resourceType": "DocumentReference",
                                    "resourceId": "p4d-hf-001-note-ed-1", "source": "fixture",
                                    "status": "found", "readByAgent": True}
    assert sources["obs-spo2-2"]["status"] == "found" and sources["obs-spo2-2"]["readByAgent"] is False


def test_without_an_ehr_the_tool_is_not_offered_and_nothing_is_reported():
    agent = LLMAgent(client=FakeClient())
    assert all(t["name"] != "read_fhir_source" for t in agent.tools)
