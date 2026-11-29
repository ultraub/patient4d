# Workstream 1: clinical reasoning agent

## Mission

Replace the scripted mock with an agent that reasons over the patient state,
answers the clinician with cited evidence, says what remains unknown,
proposes investigations for review, and drives the view through validated
commands.

## Scope

- An `Agent` implementation using an LLM with tool calling.
- The tool registry: real retrieval for heart failure guidance and ACR
  Appropriateness Criteria.
- Information-gap reasoning: is the missing information already in the
  record, and what would a study add.
- The copilot panel UI.

## You own

- `services/api/p4d/agent/` (`base.py`, `tools.py`, `mock_agent.py`, `validation.py`)
- `apps/web/src/copilot/`
- `fixtures/agent-responses/` is generated from the mock; add your own
  evaluation cases under `services/api/tests/`

Do not edit: other workstreams' directories, `app.py`, the schema (propose changes).

## Inputs

- `AgentRequest`: patient id, state version, question, optional selected
  anatomy, selected timepoint, conversation.
- A `PatientState` dict, already cut to the selected timepoint by the API.
  This is the only patient data you get. Do not fetch state yourself.

## Outputs

- `AgentResponse`: `assessment`, `claims` (each `established`, `plausible`
  or `speculative`, with `evidenceIds`), `resolvedQuestions`,
  `remainingQuestions`, `suggestedActions`, `visualCommands`, `mode: "llm"`.

## How to work without anyone else

```bash
npm run dev:api
curl -s localhost:8010/api/agent/tools            # tool definitions for your LLM call
curl -s -X POST localhost:8010/api/agent/chat -H 'content-type: application/json' \
  -d '{"patientId":"p4d-hf-001","patientStateVersion":1,"question":"Summarize"}'
```

Or with no server: load `fixtures/patient-states/stage-5-chest-ct.json` and
call your agent's `respond(request, state)` in a pytest. The UI side is
`/harness/copilot`, which renders any `AgentResponse` fixture.

To plug in: construct your agent in `Services.__init__` in
`services/api/p4d/app.py` where the comment marks it, selected by
`P4D_AGENT_MODE=llm`. Coordinate that one-line change with workstream 5.

## Starting points in the scaffold

- `tools.py`: 15 tools with JSON Schema inputs. `tool_definitions()` returns
  name / description / input_schema entries; `ToolContext.call(name, args)`
  executes one and collects view commands and proposals. Read tools are
  real; `retrieve_clinical_guideline` and
  `retrieve_acr_appropriateness_criteria` return `available: false`.
- `validation.py`: runs on every response. It drops evidence ids, anatomy
  ids and study ids that do not exist in the state and reports them in
  `warnings`. Keep it; it is the guard against invented evidence.
- `mock_agent.py`: shows the expected response shape. It remains the fallback.

## Tasks

1. Implement `LLMAgent.respond`: system prompt, tool loop over
   `tool_definitions()`, final structured `AgentResponse`. Raise
   `P4DError("agent_unavailable", ...)` on timeout or provider error so the
   fallback engages.
2. Make every claim carry evidence ids taken from tool results. A claim with
   no evidence must be `speculative` or omitted.
3. Implement the two retrieval tools over a small local corpus the team is
   licensed to use; return citations as `EvidenceReference` with
   `kind: "external"`.
4. Information-gain reasoning for "what does this study contribute" and
   "what should be considered next", using the open `clinicalQuestions`.
5. Prompt and test for the safety rules in `AGENTS.md`: plausible versus
   established, missing is not an order, unknown is not normal.
6. Improve the copilot panel as needed (streaming is optional).
7. An evaluation set: questions per stage with assertions on cited evidence
   and on what must not be claimed.

## Acceptance criteria

- With `P4D_AGENT_MODE=llm`, `npm run test:api` passes unchanged.
- Stage 5, "Why is this patient still hypoxic despite diuresis?": the answer
  cites the CT report and the day-3 observations, marks atelectasis as
  plausible not established, names the unassessed pulmonary vasculature,
  opens the CT and highlights lungs and pleura.
- Same question at a stage-4 timepoint: no mention of CT findings.
- No response contains an evidence id absent from the state (zero
  `warnings` about dropped evidence across the evaluation set).
- Every suggested action has `requiresClinicianReview: true` and a rationale
  tied to an open question.
- Provider failure produces the labelled fallback, not an error page.

## Explicitly deferred

Autonomous ordering or any write to the EHR; multi-agent orchestration;
fine-tuning; long-term conversation memory; open web search.

## Handoff (H4)

Agent merged behind `Agent`; environment variables documented in
`.env.example`; evaluation set in the test suite; a note on latency and cost
per question for the demo plan.

## Notes

- WintEHR has provider wrappers under its `ai-tools` module, but no tool
  calling or conversation support; they are not a base to build on.
- Only the synthetic case may be sent to an external model API.
