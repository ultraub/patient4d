"""Suggested questions for the clinician: endpoint, guard, mock and LLM paths (no network)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from p4d import contracts
from p4d.agent import LLMAgent
from p4d.agent.suggestions import mock_suggestions, validate_suggestions
from p4d.app import create_app
from p4d.errors import P4DError

from .conftest import PATIENT, load
from .test_llm_agent import FakeClient, reply, text, tool_use

STAGE1 = "patient-states/stage-1-presentation.json"
STAGE5 = "patient-states/stage-5-chest-ct.json"


def _ask(client: TestClient, **extra):
    version = client.get(f"/api/patients/{PATIENT}/state").json()["version"]
    return client.post("/api/agent/suggestions", json={"patientId": PATIENT, "patientStateVersion": version, **extra})


def test_endpoint_returns_valid_suggestions(client):
    response = _ask(client)
    assert response.status_code == 200
    body = response.json()
    assert contracts.errors("AgentSuggestions", body) == []
    assert body["mode"] == "mock" and 1 <= len(body["questions"]) <= 10


def test_stale_version_is_refused(client):
    response = client.post("/api/agent/suggestions", json={"patientId": PATIENT, "patientStateVersion": 99})
    assert response.status_code == 409 and response.json()["error"]["code"] == "stale_state"


def test_mock_suggestions_only_use_what_the_timepoint_has():
    stage1 = validate_suggestions(mock_suggestions(load(STAGE1)), load(STAGE1))
    assert not any(q["category"] == "imaging" for q in stage1["questions"])  # no imaging yet
    stage5 = validate_suggestions(mock_suggestions(load(STAGE5)), load(STAGE5))
    assert "computed tomography" in stage5["questions"][0]["question"].lower() or "ct" in stage5["questions"][0]["question"].lower()


def test_guard_drops_invented_evidence_repeats_and_applies_the_ceiling():
    state = load(STAGE5)
    raw = {"patientId": PATIENT, "patientStateVersion": state["version"], "generatedAt": "2026-12-01T00:00:00Z",
           "mode": "llm", "questions": [
               {"id": "x", "question": "Is the effusion bilateral?", "rationale": "r", "priority": "high",
                "category": "imaging", "evidenceIds": ["made-up", "obs-spo2-2"]},
               {"id": "y", "question": "  is the effusion   bilateral? ", "rationale": "r", "priority": "high",
                "category": "imaging", "evidenceIds": []},
               *({"id": f"z{i}", "question": f"Question {i}?", "rationale": "r", "priority": "bogus",
                  "category": "nonsense", "evidenceIds": []} for i in range(12)),
           ]}
    out = validate_suggestions(raw, state)
    assert len(out["questions"]) == 10
    assert out["questions"][0]["evidenceIds"] == ["obs-spo2-2"]
    assert [q["id"] for q in out["questions"]] == [f"sq-{i}" for i in range(1, 11)]
    assert out["questions"][1]["priority"] == "medium" and out["questions"][1]["category"] == "missing_information"
    assert any("made-up" in w for w in out["warnings"])


def test_guard_orders_by_priority_keeping_the_models_order_within_a_level():
    state = load(STAGE5)
    asked = [("low", "L1?"), ("high", "H1?"), ("medium", "M1?"), ("high", "H2?"), ("low", "L2?")]
    raw = {"patientId": PATIENT, "patientStateVersion": state["version"], "generatedAt": "2026-12-01T00:00:00Z",
           "mode": "llm", "questions": [{"id": q, "question": q, "rationale": "r", "priority": p,
                                          "category": "treatment", "evidenceIds": []} for p, q in asked]}
    out = validate_suggestions(raw, state)
    assert [q["question"] for q in out["questions"]] == ["H1?", "H2?", "M1?", "L1?", "L2?"]


async def test_an_empty_list_is_a_valid_answer():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_suggestions", {"questions": []})))
    out = validate_suggestions(await LLMAgent(client=client).suggest(state), state)
    assert out["questions"] == [] and contracts.errors("AgentSuggestions", out) == []


async def test_llm_suggestions_one_call_cached_per_version():
    state = load(STAGE5)
    questions = [{"question": "Were the pulmonary arteries assessed on the CT?", "rationale": "CT findings cover the "
                  "parenchyma only.", "priority": "high", "category": "imaging", "evidenceIds": ["obs-spo2-2"]}]
    client = FakeClient(reply(text("Thinking aloud.")), reply(tool_use("submit_suggestions", {"questions": questions})))
    agent = LLMAgent(client=client)
    out = validate_suggestions(await agent.suggest(state), state)
    assert out["mode"] == "llm" and out["questions"][0]["question"].startswith("Were the pulmonary arteries")
    assert [t["name"] for t in client.requests[0]["tools"]] == ["submit_suggestions"]
    assert len(client.requests) == 2  # one nudge after a text-only reply
    await agent.suggest(state)
    assert len(client.requests) == 2  # cached for the same version and timepoint


def test_unavailable_llm_falls_back_to_scripted_suggestions():
    class DownAgent:
        mode = "llm"

        async def respond(self, request, state):
            raise P4DError("agent_unavailable", "model timeout")

        async def suggest(self, state):
            raise P4DError("agent_unavailable", "model timeout")

    body = _ask(TestClient(create_app(agent=DownAgent()))).json()
    assert body["mode"] == "mock" and "scripted" in body["warnings"][0]


async def test_suggestions_are_tailored_to_the_role_and_cached_per_role():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_suggestions", {"questions": []})), reply(tool_use("submit_suggestions", {"questions": []})))
    agent = LLMAgent(client=client)
    out = validate_suggestions(await agent.suggest(state, role="radiologist"), state)
    assert out["role"] == "radiologist"
    assert "The clinician is a radiologist." in client.requests[0]["messages"][-1]["content"]
    await agent.suggest(state, role="radiologist")
    await agent.suggest(state, role="emergency")
    assert len(client.requests) == 2
    assert "emergency physician" in client.requests[1]["messages"][-1]["content"]


def test_unknown_role_is_ignored_and_mock_frames_the_lead_question():
    state = load(STAGE5)
    assert "role" not in mock_suggestions(state, role="surgeon")
    lead = mock_suggestions(state, role="emergency")["questions"][0]["question"]
    assert lead == "What here is most urgent, and what diagnosis must not be missed?"


def test_endpoint_passes_the_role(client):
    assert _ask(client, role="primary_care").json()["role"] == "primary_care"
    assert _ask(client, role="surgeon").status_code == 422
