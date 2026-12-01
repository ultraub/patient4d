"""The integration contract: ingest -> new state version -> agent answers against it."""

from __future__ import annotations

from fastapi.testclient import TestClient

from p4d import contracts
from p4d.app import create_app
from p4d.errors import P4DError

from .conftest import PATIENT, STEPS, load

HYPOXIA = "Why is this patient still hypoxic despite diuresis?"


def ask(client, version, question=HYPOXIA, **extra):
    return client.post("/api/agent/chat", json={"patientId": PATIENT, "patientStateVersion": version, "question": question, **extra})


def release_all(client):
    for step in STEPS:
        route, key = ("/api/imaging/ingest", "studyId") if step.startswith("img-") else ("/api/demo/release", "stepId")
        assert client.post(route, json={"patientId": PATIENT, key: step}).json()["status"] == "ingested"


def test_context_defaults_to_demo_patient(client):
    body = client.get("/api/context").json()
    assert contracts.errors("PatientContext", body) == [] and body["patientId"] == PATIENT


def test_full_demo_sequence(client):
    state = client.get(f"/api/patients/{PATIENT}/state").json()
    assert state["version"] == 1 and state["imagingStudies"] == []
    release_all(client)
    state = client.get(f"/api/patients/{PATIENT}/state").json()
    assert state["version"] == 5 and len(state["imagingStudies"]) == 3
    assert state == load("patient-states/stage-5-chest-ct.json")

    response = ask(client, 5).json()
    assert contracts.errors("AgentResponse", response) == []
    assert response["patientStateVersion"] == 5 and response["mode"] == "mock"
    actions = [c["action"] for c in response["visualCommands"]]
    assert "open_study" in actions and "highlight_anatomy" in actions
    assert {c["certainty"] for c in response["claims"]} == {"established", "plausible"}


def test_duplicate_ingest_is_idempotent(client):
    body = {"patientId": PATIENT, "studyId": "img-cxr-1"}
    first = client.post("/api/imaging/ingest", json=body).json()
    second = client.post("/api/imaging/ingest", json=body).json()
    assert (first["status"], second["status"]) == ("ingested", "duplicate")
    assert first["patientStateVersion"] == second["patientStateVersion"] == 2


def test_unknown_study_and_bad_bodies_return_api_errors(client):
    for response, code in [
        (client.post("/api/imaging/ingest", json={"patientId": PATIENT, "studyId": "img-nope"}), "study_not_found"),
        (client.post("/api/imaging/ingest", json={"patientId": PATIENT}), "invalid_request"),
        (client.post("/api/agent/chat", json={"patientId": PATIENT, "patientStateVersion": 1, "question": ""}), "invalid_request"),
        (client.get("/api/patients/nobody/state"), "patient_not_found"),
        (client.get("/api/assets/mesh-nope"), "asset_not_found"),
    ]:
        assert contracts.errors("ApiError", response.json()) == [], response.text
        assert response.json()["error"]["code"] == code
        assert response.status_code >= 400


def test_stale_question_is_rejected(client):
    client.post("/api/imaging/ingest", json={"patientId": PATIENT, "studyId": "img-cxr-1"})
    response = ask(client, 1)
    assert response.status_code == 409
    assert response.json()["error"]["details"] == {"currentVersion": 2, "requestVersion": 1}


def test_agent_at_a_past_timepoint_cannot_cite_the_future(client):
    release_all(client)
    response = ask(client, 5, selectedTimepoint="2026-11-23T09:00:00Z").json()
    assert "CT" not in response["assessment"]
    assert not any(c["action"] == "open_study" for c in response["visualCommands"])
    assert not any("img-ct-1" in e for e in response["evidenceIds"])


def test_invalid_agent_output_is_sanitised_not_trusted():
    bad = load("errors/agent-response-invalid-references.json")
    bad.pop("_comment")

    class BadAgent:
        mode = "mock"

        async def respond(self, request, state):
            return bad

    client = TestClient(create_app(agent=BadAgent()))
    release_all(client)
    response = ask(client, 5).json()
    assert [c["id"] for c in response["visualCommands"]] == ["vc-3"]
    assert response["evidenceIds"] == ["src-img-ct-1-e2"]
    assert len(response["warnings"]) >= 3


def test_unavailable_llm_falls_back_to_labelled_mock():
    class DownAgent:
        mode = "llm"

        async def respond(self, request, state):
            raise P4DError("agent_unavailable", "model timeout")

    client = TestClient(create_app(agent=DownAgent()))
    response = ask(client, 1, "Summarize the patient").json()
    assert response["mode"] == "mock" and "scripted fallback" in response["warnings"][0]


def test_mesh_asset_and_files_are_served(client):
    client.post("/api/imaging/ingest", json={"patientId": PATIENT, "studyId": "img-ct-1"})
    manifest = client.get("/api/assets/mesh-ct1-lung-right").json()
    assert contracts.errors("MeshAssetManifest", manifest) == [] and manifest["placeholder"] is True
    assert client.get("/api/assets/mesh-ct1-lung-right/file").content[:4] == b"glTF"
    assert client.get(f"/api/files/{manifest['url']}").status_code == 200
    evidence = client.get("/api/imaging/img-ct-1/evidence", params={"patientId": PATIENT}).json()
    assert contracts.errors("ImagingEvidenceBundle", evidence) == []


def test_demo_reset(client):
    release_all(client)
    reset = client.post("/api/demo/reset", json={"patientId": PATIENT}).json()
    # The version keeps increasing across a reset; it never goes back to an earlier number.
    assert reset["patientStateVersion"] == 6
    assert client.get(f"/api/patients/{PATIENT}/state").json()["version"] == 6
    assert all(not step["released"] for step in client.get("/api/demo/steps", params={"patientId": PATIENT}).json())


def test_version_is_never_reused_after_reset(client):
    # Release A, reset, release B: the two one-study states are different and must not share a version.
    first = client.post("/api/imaging/ingest", json={"patientId": PATIENT, "studyId": "img-cxr-1"}).json()
    client.post("/api/demo/reset", json={"patientId": PATIENT})
    second = client.post("/api/imaging/ingest", json={"patientId": PATIENT, "studyId": "img-echo-1"}).json()
    assert second["patientStateVersion"] > first["patientStateVersion"]
    # A question asked against the pre-reset state is stale, not answered against the new one.
    response = ask(client, first["patientStateVersion"])
    assert response.status_code == 409 and response.json()["error"]["code"] == "stale_state"


def test_reset_with_nothing_released_keeps_the_version(client):
    assert client.post("/api/demo/reset", json={"patientId": PATIENT}).json()["patientStateVersion"] == 1


def test_timepoint_must_be_a_timestamp_with_offset(client):
    for bad in ("2026-11-23T09:00:00", "yesterday", "2026-13-40T00:00:00Z"):
        response = client.get(f"/api/patients/{PATIENT}/state", params={"at": bad})
        assert response.status_code == 422, bad
        assert response.json()["error"]["code"] == "invalid_request"
    ok = client.get(f"/api/patients/{PATIENT}/state", params={"at": "2026-11-23T10:00:00+01:00"})
    assert ok.status_code == 200 and ok.json()["asOf"] == "2026-11-23T09:00:00Z"


def test_agent_rejects_a_timepoint_without_offset(client):
    response = ask(client, 1, selectedTimepoint="2026-11-23T09:00:00")
    assert response.status_code == 422 and response.json()["error"]["code"] == "invalid_request"
