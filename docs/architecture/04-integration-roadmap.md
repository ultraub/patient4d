# Integration roadmap

## The update workflow every workstream plugs into

```
introduce evidence            POST /api/imaging/ingest {patientId, studyId}
  -> imaging engine           ImagingEngine.evidence_for()  -> ImagingEvidenceBundle
  -> clinical state engine    ClinicalStateEngine.build()   -> PatientState, version + 1
  -> workspace                reloads GET /api/patients/{id}/state
  -> avatar, panels           re-render from the new PatientState
  -> clinician asks           POST /api/agent/chat {patientStateVersion, question}
  -> agent                    Agent.respond(request, state) -> AgentResponse
  -> server validation        validate_agent_response()
  -> browser validation       validateVisualCommand() -> applyCommand()
```

Mechanism: plain REST plus a reload. Introducing evidence returns the new
version and the workspace reloads at once; a 5-second poll picks up changes
made elsewhere. Server-sent events, FHIR Subscriptions and WintEHR's WebSocket
live updates were considered and not used for the hackathon: WintEHR has no
Subscriptions or SSE, and its WebSocket broadcast (every FHIR write made
through the WintEHR backend, to every session) adds a second moving part
without improving a single-user demo. It is the upgrade path once studies
arrive through WintEHR instead of the demo button: listen for `ImagingStudy`
and `DiagnosticReport` writes and call the same reload.

How the failure cases are handled today (each has a test):

| Case | Behaviour | Test |
|---|---|---|
| Duplicate ingest | `status: "duplicate"`, version unchanged | `test_duplicate_ingest_is_idempotent` |
| Missing mesh file | study stays available with a `statusMessage`; organ gets no geometry | `fixtures/errors/patient-state-missing-meshes.json` |
| Imaging processing failure | at ingest: `status: "failed"`, state untouched; in a state build: study marked `failed`, no findings from it | `fixtures/errors/patient-state-imaging-failed.json` |
| Stale agent request | HTTP 409 `stale_state`; the workspace reloads and asks the clinician to repeat | `test_stale_question_is_rejected` |
| Stale agent answer | flagged in the copilot; its view commands are not run | copilot harness, "Simulate newer patient state" |
| Patient or encounter switch | workspace state is reset; late responses for the old patient are dropped | `workspaceStore.ts` (`current()`) |
| Historical timepoint | state and agent see nothing with a later `availableAt` | `test_historical_view_cannot_see_future_evidence`, `test_agent_at_a_past_timepoint_cannot_cite_the_future` |
| LLM unavailable | scripted fallback answer, labelled, with a warning | `test_unavailable_llm_falls_back_to_labelled_mock` |
| Invalid view command | dropped with a reason, on the server and in the browser | `test_invalid_agent_output_is_sanitised_not_trusted`, `visualCommands.test.ts` |

## Dependencies between workstreams

| Consumer | Needs from | Contract | Until it is ready, use |
|---|---|---|---|
| P1 agent | P2 | `PatientState` | `fixtures/patient-states/stage-*.json` |
| P2 clinical state | P4 | `ImagingEvidenceBundle` | `fixtures/imaging/*.evidence.json` |
| P2 clinical state | P5 | `EHRAdapter` | `FixtureEHRAdapter` |
| P3 avatar | P2 | `PatientState.organs`, `findings` | state fixtures in `/harness/avatar` |
| P3 avatar | P4 | `MeshAssetManifest` + GLB | placeholder meshes in `fixtures/assets/meshes` |
| P3 avatar | P1 | `VisualCommand` | `fixtures/visual-commands/valid.json` |
| P4 imaging | P5 | imaging access in WintEHR | local files outside the repo |
| P5 integration | everyone | all of the above | the scaffold implementations |

Nobody is blocked on day one: every arrow has a fixture or a working stand-in.

## Handoffs

| # | From -> to | What is handed over | Ready when |
|---|---|---|---|
| H1 | P2 -> all | validated clinical course (`fixtures/cases/hf-001/case.json`) and regenerated fixtures | cardiology review done; `npm run check` green |
| H2 | P4 -> P2, P3 | imaging bundles from real reports; first real CT-derived GLB with a truthful manifest | bundle validates; `placeholder: false`; licence recorded |
| H3 | P2 -> P1, P3 | state engine deriving the demo state from FHIR | stage fixtures reproduced from the seeded WintEHR patient |
| H4 | P1 -> P5 | LLM agent behind `Agent` | passes the API tests with `P4D_AGENT_MODE=llm`; fallback still works |
| H5 | P3 -> P5 | anatomical avatar behind `<PatientAvatar>` | harness shows all layers and commands on the licensed model |
| H6 | P5 -> all | integrated build under WintEHR | demo script runs end to end from the WintEHR chart |

## Checkpoints

**Initial (done by this scaffold).** WintEHR reviewed; approach chosen;
repository scaffolded; contracts and fixtures in place; ownership documented;
standalone mode runs; mocked end-to-end workflow demonstrable.

**About 30%.** Agent answers from state fixtures with real tool calls (P1).
State engine returns standardized findings from FHIR for the demo patient
(P2). Avatar on a real anatomical model responds to fixture changes (P3).
Imaging returns evidence from real report text, or a first test mesh (P4).
Team can run the integrated workspace locally; WintEHR stack verified (P5).

**Halfway.** First complete workflow on real module code, fixtures allowed
for inputs: new imaging -> updated state -> revised uncertainty -> updated
avatar -> updated agent assessment. H1 and H2 complete.

**About 70 to 80%.** Demo patient read from WintEHR (H3). Real CT-derived
geometry visible (H2). Source images inspectable. Agent drives the view (H4).
Launched from the WintEHR chart (H6). Feature freeze is called here.

**Final.** Clinical and radiology review of every stage. Full run of
`docs/demo/demo-script.md` three times without intervention. Deployment
check on the demo machine. Fallbacks rehearsed (below).

## Integration sequence

1. Contracts and fixtures frozen for additive-only change (now).
2. Each workstream replaces its stand-in behind its interface, on its branch.
3. Merge to `main` daily through small pull requests; `npm run check` is the gate.
4. Integration owner swaps implementations in `Services` / `WorkspacePage`
   one at a time, in this order: imaging engine, state engine, avatar, agent.
5. WintEHR mode last, after the fixture-mode workflow is solid.

## Acceptance tests

Automated, in `npm run check`: schema and fixture validity, generated files
current, type-check, module import boundaries, 36 API tests, 34 web and
contract tests, production build.

Manual, per checkpoint: the demo script, in fixture mode and from WintEHR.

Scaffold acceptance (from the brief), all met in fixture mode: workspace
renders with every panel; fixtures can be switched (harnesses); findings
change with the fixture; the avatar receives updated state; question status
changes when imaging is introduced; mock agent answers are shown; a view
command updates the selection; imaging evidence opens through the evidence
dialog and the imaging panel; the full mock ingestion sequence runs.

## Critical risks and fallbacks

| Risk | Likelihood | Fallback |
|---|---|---|
| No licensed CT suitable for segmentation in time | medium | a public, permissively licensed chest CT segmented offline; if that fails, keep placeholder meshes clearly labelled and show segmentation as a recorded clip |
| Segmentation too slow or fails live | high if attempted live | precompute; the engine only reads files. Live segmentation is a stretch goal |
| LLM latency, outage or invalid output on stage | medium | automatic labelled mock fallback; validation drops bad commands; pre-warmed questions |
| WintEHR stack fails on the demo machine | medium | `npm run dev` in fixture mode is the complete demo without WintEHR; `npm run dev:mock` needs no backend at all |
| Licensed anatomical model unavailable or too heavy | medium | the schematic avatar already shows every layer and command |
| Contract churn breaks other workstreams | medium | additive-only rule, two-approval contract changes, CI on fixtures |
| Clinical inaccuracy in the synthetic case | medium | P2 and P4 review at H1 and at the final checkpoint; everything labelled synthetic |
| Overclaiming on stage | low | UI labels: synthetic, placeholder, mock, schematic, plausible versus established |
| WebGL unavailable on the presentation machine | low | structure list is fully usable without the canvas; check the machine at the 70% checkpoint |

## Open questions for the team

1. Which CT dataset, under which licence? (P4, before the 30% checkpoint)
2. Which anatomical model, under which licence? (P3, before the 30% checkpoint)
3. Which model API and key for the agent, and is the synthetic case cleared to be sent to it? (P1)
4. Is the demo run from a laptop (dev servers) or a deployed WintEHR? Decides whether the nginx route and a compose file are needed. (P5)
5. Does the clinical lead accept the placeholder severity, trajectory and supersession rules, or replace them before the halfway checkpoint? (P2)
