"""LLMAgent with a scripted fake Claude client: no network, no API key.

Covers the tool loop, the response shape, the server-side guard, wiring into
the app, and every path that must end in the labelled mock fallback.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient

from p4d import contracts
from p4d.agent import LLMAgent, validate_agent_response
from p4d.app import create_app
from p4d.errors import P4DError
from p4d.settings import Settings

from .conftest import PATIENT, load


def tool_use(name: str, args: dict, idx: int = 0) -> SimpleNamespace:
    return SimpleNamespace(type="tool_use", id=f"tu-{name}-{idx}", name=name, input=args)


def text(value: str) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=value)


def reply(*blocks, stop_reason: str = "tool_use") -> SimpleNamespace:
    return SimpleNamespace(content=list(blocks), stop_reason=stop_reason, model="fake-model")


class FakeClient:
    """Returns scripted responses in order and records every request."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.requests.append(kwargs)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


STAGE5 = "patient-states/stage-5-chest-ct.json"


def request(state: dict, question: str = "Why is this patient still hypoxic despite diuresis?", **extra) -> dict:
    return {"patientId": state["patientId"], "patientStateVersion": state["version"], "question": question, **extra}


async def test_tool_loop_builds_a_valid_response():
    state = load(STAGE5)
    client = FakeClient(
        reply(
            tool_use("open_imaging_study", {"study_id": "img-ct-1"}),
            tool_use("highlight_anatomy", {"anatomy_ids": ["lung_left", "lung_right"]}, 1),
            tool_use("propose_investigation", {
                "action": "Consider assessment of the pulmonary vasculature",
                "rationale": "The CT was non-contrast, so the pulmonary arteries are not assessed.",
                "clinical_question_ids": ["q-hypoxemia"],
            }, 2),
        ),
        reply(tool_use("submit_answer", {
            "assessment": "Hypoxemia persists despite diuresis.",
            "claims": [
                {"text": "CT shows compressive atelectasis.", "certainty": "established", "evidenceIds": ["src-img-ct-1-e2"]},
                {"text": "Atelectasis may contribute.", "certainty": "plausible", "evidenceIds": ["src-img-ct-1-e2"]},
            ],
        })),
    )
    agent = LLMAgent(client=client, model="fake-model")
    response = validate_agent_response(await agent.respond(request(state), state), state)

    assert contracts.errors("AgentResponse", response) == []
    assert response["mode"] == "llm"
    assert [c["action"] for c in response["visualCommands"]] == ["open_study", "highlight_anatomy"]
    assert response["suggestedActions"][0]["requiresClinicianReview"] is True
    assert response["evidenceIds"] == ["src-img-ct-1-e2"]
    assert not response.get("warnings")
    # The model got the tool results back, the state in context, and the configured model/effort.
    second = client.requests[1]
    assert second["model"] == "fake-model" and second["output_config"] == {"effort": agent.effort}
    assert second["messages"][-1]["content"][0]["type"] == "tool_result"
    assert '"patientId":"p4d-hf-001"' in second["messages"][0]["content"]
    assert agent.last_latency_s is not None


async def test_question_status_comes_from_the_state_not_the_model():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_answer", {"assessment": "Done.", "claims": []})))
    response = await LLMAgent(client=client).respond(request(state), state)
    assert response["resolvedQuestions"] == ["q-lv-function"]
    assert {q["id"] for q in response["remainingQuestions"]} == {"q-valves", "q-etiology", "q-hypoxemia", "q-renal"}


async def test_follow_up_questions_are_passed_through_cleaned_and_capped():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_answer", {
        "assessment": "ok", "claims": [],
        "followUpQuestions": ["  Are the pulmonary arteries assessed? ", "are the pulmonary arteries assessed?", "",
                              "What would a V/Q scan add?", "Is the effusion bilateral?", "A fourth one?"],
    })))
    response = validate_agent_response(await LLMAgent(client=client).respond(request(state), state), state)
    assert response["followUpQuestions"] == [
        "Are the pulmonary arteries assessed?", "What would a V/Q scan add?", "Is the effusion bilateral?"]
    tool = next(t for t in client.requests[0]["tools"] if t["name"] == "submit_answer")
    assert "followUpQuestions" in tool["input_schema"]["required"]


async def test_mock_follow_ups_do_not_repeat_the_question():
    from p4d.agent import MockAgent

    state = load(STAGE5)
    question = "What does the latest imaging study contribute?"
    response = validate_agent_response(await MockAgent().respond(request(state, question), state), state)
    assert response["followUpQuestions"] and question not in response["followUpQuestions"]


async def test_invented_evidence_is_dropped_by_the_guard():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_answer", {
        "assessment": "x", "claims": [{"text": "y", "certainty": "established", "evidenceIds": ["made-up-id"]}],
    })))
    response = validate_agent_response(await LLMAgent(client=client).respond(request(state), state), state)
    assert response["claims"][0]["evidenceIds"] == []
    assert any("made-up-id" in w for w in response["warnings"])


async def test_bad_tool_arguments_are_returned_as_errors_not_raised():
    state = load(STAGE5)
    client = FakeClient(
        reply(tool_use("get_organ_state", {"wrong_arg": 1})),
        reply(tool_use("submit_answer", {"assessment": "ok", "claims": []})),
    )
    response = await LLMAgent(client=client).respond(request(state), state)
    assert response["assessment"] == "ok"
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["is_error"] is True


async def test_text_only_reply_is_nudged_to_submit():
    state = load(STAGE5)
    client = FakeClient(
        reply(text("Thinking out loud"), stop_reason="end_turn"),
        reply(tool_use("submit_answer", {"assessment": "final", "claims": []})),
    )
    response = await LLMAgent(client=client).respond(request(state), state)
    assert response["assessment"] == "final"
    assert client.requests[1]["messages"][-1]["content"].startswith("Call submit_answer")


async def test_conversation_and_selection_reach_the_model():
    state = load(STAGE5)
    client = FakeClient(reply(tool_use("submit_answer", {"assessment": "ok", "claims": []})))
    req = request(state, "And the left lung?", selectedAnatomyId="lung_left",
                  conversation=[{"role": "clinician", "text": "Summarize."}, {"role": "agent", "text": "Summary."}])
    await LLMAgent(client=client).respond(req, state)
    msgs = client.requests[0]["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant", "user"]
    assert "lung_left" in msgs[-1]["content"] and "And the left lung?" in msgs[-1]["content"]


def _api_error(status: int) -> anthropic.APIStatusError:
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.APIStatusError("boom", response=httpx.Response(status, request=req), body=None)


@pytest.mark.parametrize("failure", [
    _api_error(529),
    anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com")),
    reply(text(""), stop_reason="refusal"),
])
async def test_provider_failures_raise_agent_unavailable(failure):
    state = load(STAGE5)
    with pytest.raises(P4DError) as exc:
        await LLMAgent(client=FakeClient(failure)).respond(request(state), state)
    assert exc.value.code == "agent_unavailable"


async def test_missing_api_key_is_agent_unavailable(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    state = load(STAGE5)
    with pytest.raises(P4DError) as exc:
        await LLMAgent().respond(request(state), state)
    assert exc.value.code == "agent_unavailable"


def test_llm_mode_is_wired_and_falls_back_without_a_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = TestClient(create_app(Settings(agent_mode="llm")))
    assert client.get("/api/health").json()["agentMode"] == "llm"
    response = client.post("/api/agent/chat", json={"patientId": PATIENT, "patientStateVersion": 1,
                                                     "question": "Summarize"}).json()
    assert response["mode"] == "mock" and "scripted fallback" in response["warnings"][0]


def test_llm_agent_end_to_end_through_the_api():
    state_client = FakeClient(reply(tool_use("submit_answer", {
        "assessment": "Presentation suggests heart failure.",
        "claims": [{"text": "NT-proBNP is elevated.", "certainty": "established", "evidenceIds": ["obs-bnp-1"]}],
    })))
    client = TestClient(create_app(agent=LLMAgent(client=state_client)))
    response = client.post("/api/agent/chat", json={"patientId": PATIENT, "patientStateVersion": 1,
                                                     "question": "Summarize"}).json()
    assert response["mode"] == "llm" and response["evidenceIds"] == ["obs-bnp-1"]


# ---- startup without the LLM SDK -----------------------------------------
# The documented container installs from pyproject.toml, but a deployment that
# missed the new dependencies must still start in mock mode (it did not, once).

_BLOCK_LLM_SDK = (
    "import sys; sys.modules['anthropic'] = None; sys.modules['dotenv'] = None\n"
)


def _run_without_llm_sdk(code: str, mode: str) -> subprocess.CompletedProcess:
    import os

    env = {**os.environ, "P4D_AGENT_MODE": mode}
    return subprocess.run([sys.executable, "-c", _BLOCK_LLM_SDK + code], env=env,
                          capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])


def test_mock_mode_starts_without_the_llm_sdk():
    result = _run_without_llm_sdk("import p4d.app as a; print(a.app.state.services.agent.mode)", "mock")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "mock"


def test_llm_mode_without_the_sdk_fails_with_a_clear_message():
    result = _run_without_llm_sdk("import p4d.app", "llm")
    assert result.returncode != 0
    assert "P4D_AGENT_MODE=llm needs the LLM agent's dependencies" in result.stderr


def test_role_frames_the_question_and_unknown_roles_are_ignored():
    from p4d.agent.llm_agent import _messages
    state = load(STAGE5)
    framed = _messages(request(state, role="primary_care"), state)[-1]["content"]
    assert "primary care physician" in framed and framed.rstrip().endswith("despite diuresis?")
    assert "The clinician is" not in _messages(request(state, role="surgeon"), state)[-1]["content"]
