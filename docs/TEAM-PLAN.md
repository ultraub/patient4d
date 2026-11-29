# Team plan: who does what, and where to start

Status as of 2026-11-29. Read this first; your full brief is in
`docs/workstreams/`.

## Where the project stands

**Working today**

- The whole demo runs with no WintEHR and no AI model: `npm run dev`, then
  introduce the radiograph, echo, day-3 reassessment and CT, and ask the
  copilot. Every panel updates from one shared patient state.
- Shared contracts (one JSON Schema), the synthetic heart failure case, and
  a harness page per workstream.
- Patient4D runs inside WintEHR as a native chart tab on a real server. It
  is included per deployment; nothing of ours is committed to WintEHR.

**Stand-ins you are replacing**

| Stand-in | What it really is | Replaced by |
|---|---|---|
| Copilot answers | scripted templates over the patient state (`mode: "mock"`) | P1 |
| Clinical state rules and the case content | placeholder rules; case drafted by a non-clinician | P2 |
| Avatar | spheres and capsules laid out as a diagram | P3 |
| "Imaging-derived" meshes and source images | placeholder ellipsoids and placeholder graphics | P4 |
| Imaging findings | hand-written from synthetic report text | P4 |

Everything that is synthetic, mocked or a placeholder is labelled as such on
screen. Keep it that way until it is real.

## The five workstreams

### P1: clinical reasoning agent

- **Focus:** an LLM agent with tool calling that answers from the patient
  state, cites evidence ids, separates established from plausible, and
  drives the view with `VisualCommand`s.
- **Start with:**
  1. `services/api/p4d/agent/tools.py` and `mock_agent.py` to see the tool
     registry and the response shape.
  2. Implement `LLMAgent.respond` behind `Agent`; raise
     `P4DError("agent_unavailable")` on provider failure so the fallback works.
  3. An evaluation set: one question per stage, asserting cited evidence and
     what must not be claimed.
- **Work in:** `services/api/p4d/agent/`, `apps/web/src/copilot/`
- **Test without anyone else:** pytest against
  `fixtures/patient-states/stage-*.json`; `/harness/copilot` for the panel.
- **Decide early:** which model API, and confirm only the synthetic case is
  ever sent to it.
- **Brief:** `docs/workstreams/1-clinical-agent.md`

### P2: longitudinal clinical state

- **Focus:** what the patient state means. Make the case clinically right,
  then derive the same state from FHIR.
- **Start with:**
  1. Review `fixtures/cases/hf-001/case.json` line by line (values, timing,
     question wording, missing-information lists). Fix it, run `npm run fixtures`.
  2. Replace the placeholder rules in
     `services/api/p4d/clinical_state/reference_engine.py` (severity,
     trajectory, supersession, question resolution).
  3. An engine that reproduces the five stage states from
     `fixtures/fhir/hf-001.bundle.json` through `FixtureEHRAdapter`.
- **Work in:** `services/api/p4d/clinical_state/`, `fixtures/cases/`,
  `apps/web/src/clinical/`, `apps/web/src/timeline/`
- **Test without anyone else:** `npm run test:api`
  (`tests/test_state_engine.py`); `/harness/clinical`.
- **You unblock everyone:** P1, P3 and P4 all build on the case and the
  state semantics. Finish the review first.
- **Brief:** `docs/workstreams/2-clinical-state.md`

### P3: anatomical visualization

- **Focus:** a licensed anatomical model in place of the schematic, with
  severity, trajectory and uncertainty overlays, selection, focus, and
  imaging-derived meshes shown honestly.
- **Start with:**
  1. `/harness/avatar` with `npm run dev:mock`: every fixture, layer and
     command is there.
  2. Choose a model and record its licence. Thorax first.
  3. Replace `apps/web/src/avatar/schematicLayout.ts` and `AvatarScene.tsx`
     behind the unchanged `<PatientAvatar>` props.
- **Work in:** `apps/web/src/avatar/`
- **Test without anyone else:** the harness needs no backend, FHIR or model.
- **Watch for:** a structure with no findings must never look normal; the
  avatar may not import the store or the data layer (lint enforces it).
- **Decide early:** which anatomical model, under which licence.
- **Brief:** `docs/workstreams/3-avatar.md`

### P4: imaging intelligence

- **Focus:** structured findings from each study, one mesh genuinely derived
  from CT, and every finding linked to its source report sentence or image.
- **Start with:**
  1. Radiology review of the three bundles in `fixtures/imaging/` and the
     report texts in the case (with P2).
  2. Pick a chest CT with a licence that permits this use. WintEHR's own
     DICOM is random noise and cannot be segmented.
  3. One offline segmentation to mesh run; write the GLB and a truthful
     manifest (`placeholder: false`, tool, dataset, licence).
- **Work in:** `services/api/p4d/imaging/`, `fixtures/imaging/`,
  `apps/web/src/imaging/`
- **Test without anyone else:** `tests/test_contracts.py` validates every
  bundle and manifest; `/harness/imaging` and the "Imaging-derived" view in
  `/harness/avatar`.
- **Decide early:** dataset and licence, by the 30% checkpoint. No DICOM or
  volumes in git.
- **Brief:** `docs/workstreams/4-imaging.md`

### P5: architecture and WintEHR integration

- **Focus:** keep `main` green and demo-able, swap each real implementation
  in as it lands, and own the WintEHR deployment.
- **Start with:**
  1. Add the team as collaborators, protect `main`, fill in `.github/CODEOWNERS`.
  2. Per-viewer demo state. Today the introduced-evidence list is one
     in-memory session on the API, shared by everyone looking at the patient.
  3. Workspace layout at the presentation resolution, inside the WintEHR tab.
  4. A CI job that composes the module into a WintEHR checkout, so a change
     here cannot silently break the tab.
- **Work in:** `services/api/p4d/app.py`, `ehr/`, `apps/web/src/workspace/`,
  `state/`, `data/`, `integrations/`, `tools/`
- **Test:** `npm run check` here; the module's own tests run inside WintEHR
  after composing (`docs/architecture/03-wintehr-integration-plan.md`).
- **Brief:** `docs/workstreams/5-integration.md`

## How the pieces depend on each other

```
P2 case + state ──▶ P1 agent
       │        ──▶ P3 avatar
P4 imaging ──▶ P2 state        P4 meshes ──▶ P3 avatar
P1 commands ──▶ P3 avatar
everyone ──▶ P5 integrates
```

Every arrow has a committed fixture standing in for it, so nobody waits.
When your real output is ready, it replaces the fixture behind the same
contract. Handoffs and checkpoints: `docs/architecture/04-integration-roadmap.md`.

## Rules everyone shares

- One branch: `main`. Short-lived branches, small pull requests, `npm run
  check` green before merging. Details: `CONTRIBUTING.md`.
- Stay in your directories. If you need something from another workstream,
  it belongs in the contracts; ask P5 and P2 before changing the schema.
- Clinical safety rules in `AGENTS.md` are not negotiable.
- Synthetic data only.

## You do not need WintEHR

Four of the five workstreams never have to run WintEHR. Everything is
developed and tested against fixtures in this repository; see
`docs/TESTING.md`. Only P5 deploys to WintEHR, and the integration plan
documents how.
