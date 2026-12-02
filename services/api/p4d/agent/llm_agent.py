"""LLM clinical reasoning agent (workstream 1).

Claude with tool calling over the existing tool registry (`tools.py`). The
model reads the PatientState it is given (already cut to the selected
timepoint by the API), may call read / view / action tools, and finishes by
calling `submit_answer`. View commands and proposals are collected by
`ToolContext` exactly as for the mock, so the response shape and the
server-side guard (`validation.py`) are unchanged.

Configuration (environment, or a local untracked .env at the repo root):
  ANTHROPIC_API_KEY   required in llm mode
  CLAUDE_MODEL        default claude-sonnet-5-5
  CLAUDE_EFFORT       default low (low | medium | high)
  CLAUDE_STREAM_EFFORT  effort for streamed answers that show thinking, default high
  P4D_AGENT_TIMEOUT   seconds per model call, default 60

Any provider failure raises P4DError("agent_unavailable") so the API falls back
to the labelled mock answer instead of failing.
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import anthropic
from dotenv import load_dotenv

from p4d.agent.fhir_reader import READ_FHIR_SOURCE_TOOL, FhirReader
from p4d.agent.progress import step_label
from p4d.agent.prompts import SUBMIT_ANSWER_TOOL, SYSTEM_PROMPT
from p4d.agent.roles import answer_focus, suggest_focus
from p4d.agent.roles import known as known_role
from p4d.agent.suggestions import SUBMIT_SUGGESTIONS_TOOL, SUGGEST_INSTRUCTIONS
from p4d.agent.suggestions import build as build_suggestions
from p4d.agent.tools import TOOLS, ToolContext, tool_definitions
from p4d.agent.view_actions import derive_view_actions
from p4d.ehr.base import EHRAdapter
from p4d.errors import P4DError
from p4d.llm import default_client
from p4d.settings import REPO_ROOT

log = logging.getLogger(__name__)

# Receives streamed progress: {"type": "thinking", "text": ...} or {"type": "step", "label": ...}.
OnEvent = Callable[[dict[str, Any]], Awaitable[None]]

load_dotenv(REPO_ROOT / ".env", override=False)

OPEN = ("unresolved", "partially_resolved")
MAX_ROUNDS = 8
# Tools the model does not need: it already has the full state in context.
_SKIP_TOOLS = {"get_patient_state"}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _state_for_prompt(state: dict[str, Any]) -> str:
    """The state as the model sees it: everything clinical, without render-only geometry."""
    slim = {**state, "organs": {k: {f: v for f, v in o.items() if f != "geometry"} for k, o in state["organs"].items()}}
    observations = slim.get("observations", [])
    if len(observations) > 300:  # large FHIR-derived records: keep the newest
        slim["observations"] = observations[-300:]
        slim["observationsTruncated"] = len(observations) - 300
    return json.dumps(slim, separators=(",", ":"))


def _messages(request: dict[str, Any], state: dict[str, Any]) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": f"<patient_state>\n{_state_for_prompt(state)}\n</patient_state>"},
        {"role": "assistant", "content": "I have the patient state for this timepoint."},
    ]
    for turn in request.get("conversation", [])[-10:]:
        role = "user" if turn["role"] == "clinician" else "assistant"
        if messages[-1]["role"] == role:  # keep strict alternation
            messages[-1] = {"role": role, "content": f"{messages[-1]['content']}\n\n{turn['text']}"}
        else:
            messages.append({"role": role, "content": turn["text"]})
    context = []
    if focus := answer_focus(request.get("role")):
        context.append(focus)
    if request.get("selectedAnatomyId"):
        context.append(f"The clinician has selected anatomy `{request['selectedAnatomyId']}`.")
    context.append(f"Timepoint: {state['asOf']}" + (" (historical view)." if state.get("isHistorical") else "."))
    question = " ".join(context) + f"\n\nQuestion: {request['question']}"
    if messages[-1]["role"] == "user":
        messages[-1] = {"role": "user", "content": f"{messages[-1]['content']}\n\n{question}"}
    else:
        messages.append({"role": "user", "content": question})
    return messages


class LLMAgent:
    mode = "llm"

    def __init__(
        self,
        client: Any | None = None,
        model: str | None = None,
        effort: str | None = None,
        timeout: float | None = None,
        ehr: EHRAdapter | None = None,
    ):
        self._client = client  # tests inject a fake; the real one is created lazily
        self._ehr = ehr  # when set, the model may read the FHIR resources behind its evidence
        self.model = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
        self.effort = effort or os.getenv("CLAUDE_EFFORT", "low")
        # Streamed answers show the model's thinking. At low effort Sonnet 5.5 usually skips thinking on these
        # questions, so the streamed path defaults to high (first thinking in ~2-5 s, full answer ~11-17 s).
        self.stream_effort = effort or os.getenv("CLAUDE_STREAM_EFFORT", "high")
        self.timeout = timeout or float(os.getenv("P4D_AGENT_TIMEOUT", "60"))
        self.tools = [t for t in tool_definitions() if t["name"] not in _SKIP_TOOLS]
        if ehr is not None:
            self.tools.append(READ_FHIR_SOURCE_TOOL)
        self.tools.append(SUBMIT_ANSWER_TOOL)
        self.last_latency_s: float | None = None
        self._suggestion_cache: dict[tuple[str, int, str, str], dict[str, Any]] = {}

    def _get_client(self) -> Any:
        if self._client is None:
            if not os.getenv("ANTHROPIC_API_KEY"):
                raise P4DError("agent_unavailable", "ANTHROPIC_API_KEY is not set")
            self._client = default_client(timeout=self.timeout, max_retries=1)
        return self._client

    async def suggest(self, state: dict[str, Any], role: str | None = None) -> dict[str, Any]:
        """Suggested questions for the clinician at this timepoint (AgentSuggestions), tailored to their role
        when given. One model call, cached per state version, timepoint and role so reopening the panel
        costs nothing."""
        role = known_role(role)
        key = (state["patientId"], state["version"], state["asOf"], role or "")
        if key in self._suggestion_cache:
            return self._suggestion_cache[key]
        started = time.monotonic()
        messages: list[dict[str, Any]] = [
            {"role": "user", "content": f"<patient_state>\n{_state_for_prompt(state)}\n</patient_state>"},
            {"role": "assistant", "content": "I have the patient state for this timepoint."},
            {"role": "user", "content": f"Timepoint: {state['asOf']}.\n\n{SUGGEST_INSTRUCTIONS}{suggest_focus(role)}"},
        ]
        questions = None
        for _ in range(2):  # one nudge if the model answers in text
            response = await self._call(messages, tools=[SUBMIT_SUGGESTIONS_TOOL])
            block = next((b for b in response.content if b.type == "tool_use" and b.name == "submit_suggestions"), None)
            if block is not None and isinstance(block.input, dict):
                questions = block.input.get("questions", [])
                break
            messages += [{"role": "assistant", "content": response.content},
                         {"role": "user", "content": "Call submit_suggestions now."}]
        if questions is None:
            raise P4DError("agent_unavailable", "The model did not return suggestions")
        self.last_latency_s = round(time.monotonic() - started, 2)
        log.info("llm suggestions in %.2fs (model %s)", self.last_latency_s, self.model)
        payload = build_suggestions(state, self.mode, questions, role)
        self._suggestion_cache[key] = payload
        return payload

    def _kwargs(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        return {
            "model": self.model,
            "max_tokens": 8000,
            "system": SYSTEM_PROMPT,
            "tools": tools if tools is not None else self.tools,
            "messages": messages,
            "output_config": {"effort": self.effort},
            "cache_control": {"type": "ephemeral"},
            "betas": ["server-side-fallback-2026-07-01"],
            "fallbacks": "default",
        }

    async def _call(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> Any:
        try:
            response = await self._get_client().beta.messages.create(**self._kwargs(messages, tools))
        except anthropic.APIStatusError as exc:
            raise P4DError("agent_unavailable", f"Claude API error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:  # includes timeouts
            raise P4DError("agent_unavailable", "Claude API unreachable or timed out") from exc
        if response.stop_reason == "refusal":
            raise P4DError("agent_unavailable", "The model declined to answer")
        return response

    async def _call_streaming(self, messages: list[dict[str, Any]], on_event: OnEvent) -> Any:
        """Same request, streamed, with the model's thinking summaries passed to `on_event` as they arrive.
        Sonnet 5.5 thinks adaptively by default; `display: summarized` makes the thinking text visible
        (it is empty by default). Thinking blocks stay in `response.content` and go back unchanged."""
        kwargs = {**self._kwargs(messages), "output_config": {"effort": self.stream_effort},
                  "thinking": {"type": "adaptive", "display": "summarized"}}
        started_block = False
        try:
            async with self._get_client().beta.messages.stream(**kwargs) as stream:
                async for event in stream:
                    if event.type == "content_block_start" and getattr(event.content_block, "type", "") == "thinking":
                        if started_block:
                            await on_event({"type": "thinking", "text": "\n\n"})
                        started_block = True
                    elif event.type == "content_block_delta" and getattr(event.delta, "type", "") == "thinking_delta":
                        if event.delta.thinking:
                            await on_event({"type": "thinking", "text": event.delta.thinking})
                response = await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            raise P4DError("agent_unavailable", f"Claude API error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise P4DError("agent_unavailable", "Claude API unreachable or timed out") from exc
        if response.stop_reason == "refusal":
            raise P4DError("agent_unavailable", "The model declined to answer")
        return response

    async def respond(self, request: dict[str, Any], state: dict[str, Any],
                      on_event: OnEvent | None = None) -> dict[str, Any]:
        """Answer the question. With `on_event`, the model's thinking and each step it takes are streamed
        to it as they happen ({"type": "thinking", "text"} / {"type": "step", "label"})."""
        started = time.monotonic()
        tools = ToolContext(state)
        reader = FhirReader(self._ehr, state) if self._ehr is not None else None
        messages = _messages(request, state)
        answer: dict[str, Any] | None = None
        nudged = False

        for _ in range(MAX_ROUNDS):
            response = await (self._call_streaming(messages, on_event) if on_event else self._call(messages))
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if not tool_uses:
                text = "".join(b.text for b in response.content if b.type == "text").strip()
                if nudged:
                    answer = {"assessment": text or "No answer was produced.", "claims": []}
                    break
                nudged = True
                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": "Call submit_answer now with your final answer."})
                continue
            if response.stop_reason == "max_tokens":
                raise P4DError("agent_unavailable", "The model's answer was cut off")

            results = []
            for block in tool_uses:
                if on_event is not None:
                    await on_event({"type": "step", "label": step_label(
                        block.name, block.input if isinstance(block.input, dict) else {}, state,
                        self._ehr.source if self._ehr is not None else None)})
                if block.name == "submit_answer":
                    answer = block.input if isinstance(block.input, dict) else None
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": "Answer received."})
                    continue
                if block.name == READ_FHIR_SOURCE_TOOL["name"] and reader is not None:
                    out = await reader.read(str((block.input or {}).get("evidence_id", "")))
                    results.append({"type": "tool_result", "tool_use_id": block.id, "is_error": "error" in out,
                                    "content": json.dumps(out, default=str)})
                    continue
                if block.name not in TOOLS:
                    results.append({"type": "tool_result", "tool_use_id": block.id, "is_error": True,
                                    "content": f"Unknown tool {block.name}"})
                    continue
                try:
                    out = tools.call(block.name, block.input or {})
                    results.append({"type": "tool_result", "tool_use_id": block.id,
                                    "content": json.dumps(out, default=str)})
                except Exception as exc:  # a bad argument must not kill the answer
                    log.warning("tool %s failed: %s", block.name, exc)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "is_error": True,
                                    "content": f"Tool error: {exc}"})
            if answer is not None:
                break
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": results})

        if answer is None:
            raise P4DError("agent_unavailable", "The model did not finish within the tool-call limit")

        self.last_latency_s = round(time.monotonic() - started, 2)
        log.info("llm agent answered in %.2fs (model %s)", self.last_latency_s, self.model)
        claims = [
            {"text": c.get("text", ""), "certainty": c.get("certainty", "speculative"),
             "evidenceIds": list(dict.fromkeys(c.get("evidenceIds", [])))}
            for c in answer.get("claims", [])
            if isinstance(c, dict) and c.get("text")
        ]
        cited = list(dict.fromkeys(e for c in claims for e in c["evidenceIds"]))
        response: dict[str, Any] = {
            "id": f"ar-{uuid4().hex[:10]}",
            "patientId": state["patientId"],
            "patientStateVersion": state["version"],
            "asOf": state["asOf"],
            "generatedAt": _now(),
            "mode": self.mode,
            "assessment": answer.get("assessment", ""),
            "claims": claims,
            "evidenceIds": cited,
            # Question status belongs to the clinical state, not to the agent.
            "resolvedQuestions": [q["id"] for q in state["clinicalQuestions"] if q["status"] == "characterized"],
            "remainingQuestions": [q for q in state["clinicalQuestions"] if q["status"] in OPEN],
            "suggestedActions": tools.suggested_actions,
            # The model's view commands, plus any its citations call for (view_actions.py).
            "visualCommands": derive_view_actions(tools.visual_commands, cited, state),
            # Cleaned and capped by validate_agent_response.
            "followUpQuestions": [q for q in answer.get("followUpQuestions", []) if isinstance(q, str)],
        }
        if reader is not None:
            if on_event is not None:
                await on_event({"type": "step", "label": "Checking the cited sources in the EHR"})
            # Confirm in the EHR that what the answer cites exists there (one search per resource type).
            response["fhirSources"] = await reader.check(cited)
        return response
