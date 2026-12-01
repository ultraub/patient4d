"""Streamed answers: thinking and steps as they happen, then the validated answer (no network)."""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from p4d import contracts
from p4d.agent import LLMAgent
from p4d.app import create_app
from p4d.errors import P4DError

from .conftest import PATIENT, load
from .test_llm_agent import request, tool_use

STAGE5 = "patient-states/stage-5-chest-ct.json"


def _event(kind, **fields):
    return SimpleNamespace(type=kind, **fields)


class FakeStream:
    def __init__(self, thinking: list[str], content: list):
        self.thinking, self.content = thinking, content

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def __aiter__(self):
        async def gen():
            if self.thinking:
                yield _event("content_block_start", content_block=SimpleNamespace(type="thinking"))
                for piece in self.thinking:
                    yield _event("content_block_delta", delta=SimpleNamespace(type="thinking_delta", thinking=piece))
            for block in self.content:
                yield _event("content_block_start", content_block=block)
        return gen()

    async def get_final_message(self):
        blocks = ([SimpleNamespace(type="thinking", thinking="".join(self.thinking), signature="sig")]
                  if self.thinking else []) + self.content
        return SimpleNamespace(content=blocks, stop_reason="tool_use", model="fake-model")


class FakeStreamingClient:
    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests: list[dict] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kwargs):
        self.requests.append(kwargs)
        return self.turns.pop(0)


async def test_thinking_and_steps_stream_before_the_answer():
    state = load(STAGE5)
    client = FakeStreamingClient(
        FakeStream(["Weighing the CT ", "against the echo."], [tool_use("highlight_anatomy", {"anatomy_ids": ["lung_left"]})]),
        FakeStream(["Ready to answer."], [tool_use("submit_answer", {"assessment": "Effusions persist.", "claims": [],
                                                                      "followUpQuestions": []})]),
    )
    events: list[dict] = []

    async def on_event(e):
        events.append(e)

    response = await LLMAgent(client=client, effort="low").respond(request(state), state, on_event=on_event)
    assert response["assessment"] == "Effusions persist."
    thinking = "".join(e["text"] for e in events if e["type"] == "thinking")
    assert "Weighing the CT against the echo." in thinking and "Ready to answer." in thinking
    assert [e["label"] for e in events if e["type"] == "step"] == ["Preparing the view: highlight left lung", "Writing the answer"]
    sent = client.requests[0]
    assert sent["thinking"] == {"type": "adaptive", "display": "summarized"}
    # The thinking block goes back to the model unchanged with the rest of the turn.
    assert client.requests[1]["messages"][-2]["content"][0].type == "thinking"


def test_stream_effort_defaults_to_high(monkeypatch):
    monkeypatch.delenv("CLAUDE_STREAM_EFFORT", raising=False)
    monkeypatch.delenv("CLAUDE_EFFORT", raising=False)
    agent = LLMAgent(client=FakeStreamingClient())
    assert (agent.effort, agent.stream_effort) == ("low", "high")


def _sse(response) -> list[dict]:
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


def _post(client: TestClient, version: int | None = None):
    version = version or client.get(f"/api/patients/{PATIENT}/state").json()["version"]
    return client.post("/api/agent/chat/stream", json={"patientId": PATIENT, "patientStateVersion": version,
                                                       "question": "Summarize the patient's current condition."})


def test_endpoint_streams_a_valid_answer_with_the_mock(client):
    response = _post(client)
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/event-stream")
    events = _sse(response)
    assert [e["type"] for e in events] == ["answer"]
    assert all(contracts.errors("AgentStreamEvent", e) == [] for e in events)
    assert events[0]["response"]["mode"] == "mock"


def test_endpoint_relays_agent_events_in_order():
    class StreamingAgent:
        mode = "llm"

        async def respond(self, request, state, on_event=None):
            await on_event({"type": "thinking", "text": "Considering the effusions."})
            await on_event({"type": "step", "label": "Checking the open clinical questions"})
            from p4d.agent import MockAgent
            return {**await MockAgent().respond(request, state), "mode": "llm"}

    events = _sse(_post(TestClient(create_app(agent=StreamingAgent()))))
    assert [e["type"] for e in events] == ["thinking", "step", "answer"]
    assert all(contracts.errors("AgentStreamEvent", e) == [] for e in events)


def test_unavailable_model_falls_back_and_other_errors_are_events():
    class Down:
        mode = "llm"

        async def respond(self, request, state, on_event=None):
            raise P4DError("agent_unavailable", "model timeout")

    class Broken:
        mode = "llm"

        async def respond(self, request, state, on_event=None):
            raise RuntimeError("boom")

    fallback = _sse(_post(TestClient(create_app(agent=Down()))))
    assert fallback[-1]["type"] == "answer" and fallback[-1]["response"]["mode"] == "mock"
    assert "scripted fallback" in fallback[-1]["response"]["warnings"][0]
    broken = _sse(_post(TestClient(create_app(agent=Broken()))))
    assert broken == [{"type": "error", "code": "internal", "message": "The copilot failed: boom"}]


def test_stale_question_is_refused_before_streaming(client):
    response = _post(client, version=99)
    assert response.status_code == 409 and response.json()["error"]["code"] == "stale_state"
