# Patient4D: context for coding agents and developers

Read this first, then `docs/TEAM-PLAN.md` (who does what) and the brief for
your workstream in `docs/workstreams/`. `docs/TESTING.md` shows how to test
your part without WintEHR.

## What we are building

A clinician opens a patient in WintEHR, sees an interactive anatomical view of
the patient over time, introduces a new imaging study, watches it change what
is known and what is still uncertain, and asks a copilot that explains the
findings, highlights anatomy and names the open questions.

Demo case: a synthetic 64-year-old with new heart failure. Five stages:
presentation, chest radiograph, echocardiogram, response to diuresis, chest
CT. The demo script is `docs/demo/demo-script.md`; every workstream targets it.

## Architecture decisions (details in `docs/architecture/`)

1. **Separate repository, two hosts.** Patient4D lives here and runs as a
   standalone app for development. A WintEHR deployment includes it as a
   native module composed from `integrations/wintehr-module/`; nothing is
   committed to WintEHR (ADR 002: `05-adr-native-module.md`). The workspace
   must stay host-agnostic: no router imports, data only through the
   registered `DataSource`.
2. **WintEHR is the record of truth.** Patient4D reads FHIR from it and never
   writes clinical data back. The patient state is derived and recomputed.
3. **One shared patient state.** `PatientState` is the only representation of
   the patient. The avatar, copilot, timeline and imaging panel all read it.
   No module keeps its own copy of clinical facts.
4. **One backend process.** `services/api` is a single FastAPI app with one
   package per workstream. No database, no message broker, no extra services.
5. **Contracts first.** `packages/contracts/schemas/patient4d.schema.json` is
   the source of truth. TypeScript types are generated from it; Python
   validates against it. Every API body is one of its definitions.
6. **Refresh, not sockets.** Introducing evidence returns the new state
   version; the workspace reloads the state, and polls every 5 seconds for
   changes made elsewhere.
7. **The agent emits data, not code.** View changes are `VisualCommand`
   objects, validated on the server and again in the browser before a fixed
   interpreter applies them.

## Repository map and ownership

| Path | Owner | What it is |
|---|---|---|
| `packages/contracts/` | P5 + P2 review | schema, generated types, validators, anatomy registry |
| `packages/contracts/terminology/` | P2 + P4 (clinical review) | concept map: SNOMED CT, RadLex, RadElement and LOINC codes per concept |
| `fixtures/cases/` | P2 | the clinical course of the demo case (hand-authored) |
| `fixtures/imaging/` | P4 | imaging engine output per study (hand-authored until the pipeline exists) |
| `fixtures/` (the rest) | generated | `npm run fixtures`; never edit by hand |
| `services/api/p4d/agent/` + `apps/web/src/copilot/` | P1 | reasoning agent, tools, copilot panel |
| `services/api/p4d/clinical_state/` + `apps/web/src/clinical/`, `timeline/` | P2 | state engine, clinical panel, timeline |
| `apps/web/src/avatar/` | P3 | 3D avatar and reconstruction view |
| `services/api/p4d/imaging/` + `apps/web/src/imaging/` | P4 | imaging engine, imaging panel, image viewer |
| `services/api/p4d/ehr/`, `app.py`, `apps/web/src/workspace/`, `state/`, `data/`, `integrations/`, `tools/` | P5 | adapters, API, shell, shared state, WintEHR module (frontend tab + backend proxy) |

## The interfaces between modules

| Boundary | Contract | Scaffold implementation to replace |
|---|---|---|
| EHR -> Patient4D | `EHRAdapter` (`services/api/p4d/ehr/base.py`) | `FixtureEHRAdapter`, `WintEHRAdapter` (both real) |
| imaging -> clinical state | `ImagingEvidenceBundle` via `ImagingEngine` | `FixtureImagingEngine` reads `fixtures/imaging/` |
| record + imaging -> state | `PatientState` via `ClinicalStateEngine` | `ReferenceCaseEngine` (placeholder rules), `FhirStateEngine` (no findings) |
| state + question -> answer | `AgentRequest` -> `AgentResponse` via `Agent` | `MockAgent` (scripted templates) |
| agent -> view | `VisualCommand` | `validateVisualCommand` + `applyCommand` (real) |
| state -> avatar | `<PatientAvatar>` props | schematic primitives, placeholder GLB meshes |

Swap an implementation in `services/api/p4d/app.py` (`Services`) or by
changing one import in `apps/web/src/workspace/WorkspacePage.tsx`.

## Commands

```bash
npm run setup          # once
npm run dev            # API :8010 + web :5180 (fixture mode, mock agent)
npm run dev:mock       # web only, no backend
npm run check          # what CI runs; must pass before every pull request
npm run fixtures       # after editing fixtures/cases or fixtures/imaging
npm run contracts:generate   # after editing the schema
npm run test:api       # pytest only
npm run test:web       # vitest only
```

## Conventions

- JSON field names are camelCase everywhere, in TypeScript and Python alike.
  Python handles payloads as dicts validated with `p4d.contracts.validate`.
- Anatomy is addressed only by ids from `packages/contracts/anatomy/registry.json`.
- Standard codes come only from `packages/contracts/terminology/concept-map.csv`:
  SNOMED CT is the primary code, RadLex and RadElement sit alongside it, and
  LOINC codes measurements and procedures. A new finding concept or anatomy id
  needs a row there (CI checks). RadLex reaches OMOP as a custom vocabulary
  (`npm run omop:radlex -- --radlex-version <release>`).
- Report extraction and mapping (`npm run reports:extract`, docs in
  `docs/workstreams/report-mapping.md`): the model extracts findings with
  verified quotes and never assigns codes; candidates come from a read-only
  search of the OMOP vocabulary; a person accepts codes into the concept map.
- Timestamps are ISO 8601 UTC. `observedAt` is when something happened;
  `availableAt` is when the record knew it. Filtering by time uses `availableAt`.
- Backend: async I/O with `httpx`, thin routes, errors raised as `P4DError`
  with a code from the `ApiError` contract.
- Frontend: React 18, TypeScript, MUI 5 (same as WintEHR), zustand for the
  shared store, React Three Fiber 8 for 3D. Give every MUI `Box` an explicit
  `component` prop: with React Three Fiber's JSX types loaded, a bare `Box`
  exceeds TypeScript's union limit (error TS2590).
- A new npm package for the workspace is added in two places:
  `apps/web/package.json` and `integrations/wintehr-module/frontend/package.json`
  (React, MUI and Emotion only ever as `peerDependencies` there).
- Every surface handles loading, error, empty and success.
- User-facing text is plain and clinical. No marketing language.

## Clinical safety rules (not negotiable)

- **Unknown is not normal.** A structure with no findings is `unknown` /
  `not_assessed` and is drawn as a grey wireframe, never as healthy.
- **Severity and uncertainty are separate.** Do not fold one into the other.
- **Every finding has provenance.** `evidenceIds` must resolve to
  `PatientState.evidence`. Inferred findings are marked `inferred` and list
  the findings they came from.
- **No future leakage.** A state requested `at` a time contains nothing with a
  later `availableAt`, and the agent only ever receives that state.
- **Answering one question does not close its neighbours.** Characterizing the
  ventricle does not resolve the cause of the cardiomyopathy.
- **Missing information is not an order.** The agent first says whether the
  record already has it.
- **Suggestions are for clinician review.** `requiresClinicianReview` is
  always true. Nothing in Patient4D places an order or writes to the EHR.
- **Plausible is not established.** Agent claims carry `certainty`.
- **Nothing is fabricated.** No invented evidence ids, guideline citations or
  terminology codes. If it is not in the state or a retrieved source, say so.
- **Generic geometry is labelled.** Schematic and placeholder shapes say what
  they are. Imaging-derived meshes are shown in isolation unless truly
  registered to the avatar (`registeredToAvatar`).

## Data governance

- Synthetic data only, in this repository and in any WintEHR instance used.
- Imaging must be licensed for this use; record the dataset and licence in
  the mesh manifest `provenance`. No DICOM or volumes in git.
- Only the synthetic demo case may be sent to an external model API. Keep API
  keys in environment variables.

## Definition of done for the hackathon

Launch from the WintEHR chart with patient context; state built from WintEHR
data for the demo patient; avatar with severity, trajectory and uncertainty;
timeline with replay; radiograph, echo and CT evidence integrated; at least
one mesh genuinely derived from CT; findings linked to source reports and
images; the agent answering from the state with highlighted anatomy and
opened evidence; uncertainty visibly refined after each study.

Deferred on purpose: physiological simulation, whole-body patient-specific
reconstruction, image registration across modalities, autonomous ordering,
multi-agent systems, production-grade interoperability.
