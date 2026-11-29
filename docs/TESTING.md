# Testing without WintEHR

Nothing in day-to-day development needs a WintEHR deployment, a FHIR server,
an imaging archive or an AI model. This page is the map.

## Three ways to run

| Command | Runs | Needs | Use it for |
|---|---|---|---|
| `npm run dev:mock` | web app only, driven by committed fixtures | Node | UI work with no backend at all (avatar, panels) |
| `npm run dev` | API on :8010 + web on :5180, fixture mode, mock agent | Node, Python 3.11+ | the real request path: ingest, state versions, agent, error handling |
| `npm run check` | everything CI runs | both | before every pull request |

`npm run dev` and `npm run dev:mock` show the same demo. The difference is
whether the patient state comes from the API's engines or from the staged
snapshots in `fixtures/patient-states/`.

## Harness pages (work in both modes)

| Page | For | You can |
|---|---|---|
| `/harness/avatar` | P3 | switch state fixtures and error scenarios, switch layers, send every valid and invalid view command, load the test meshes |
| `/harness/clinical` | P2 | see the clinical panel and the raw organ and question state for any fixture |
| `/harness/imaging` | P4 | see the imaging panel for any fixture, including failed processing and missing meshes |
| `/harness/copilot` | P1 | render any agent response fixture and simulate a stale answer |

## Automated tests

| Command | Covers |
|---|---|
| `npm run test:api` | fixtures against the schema, state engine semantics (time, provenance, uncertainty), the API flow (ingest, duplicate, stale, fallback, validation), the FHIR adapter against a fake server built from the seed bundle |
| `npm run test:web` | contracts in TypeScript, the view-command interpreter, the fixture data source running the whole demo sequence, avatar colour rules |
| `npm run contracts:check` | generated TypeScript types match the schema |
| `npm run fixtures:check` | generated fixtures match the case and imaging sources |
| `npm run lint` | includes the module boundaries (a workstream cannot import another's directory) |

Run one Python test file: `cd services/api && .venv/bin/python -m pytest tests/test_state_engine.py -q`.
Run one web test file: `npm run test -w @patient4d/web -- src/state/visualCommands.test.ts`.

## Testing your part in isolation

**P1, agent.** Load a state fixture and call your agent directly:

```python
import json, asyncio
from p4d.agent import validate_agent_response
state = json.load(open("fixtures/patient-states/stage-5-chest-ct.json"))
request = {"patientId": state["patientId"], "patientStateVersion": state["version"],
           "question": "Why is this patient still hypoxic despite diuresis?"}
response = validate_agent_response(asyncio.run(MyAgent().respond(request, state)), state)
```

`validate_agent_response` is what the API runs on every answer: it drops
evidence, anatomy and study ids that are not in the state.

**P2, clinical state.** Build a state for any set of introduced evidence and
any timepoint:

```python
from p4d.clinical_state import ReferenceCaseEngine   # or your engine
state = await engine.build("p4d-hf-001", ["img-cxr-1", "img-echo-1"], at="2026-11-21T12:00:00Z")
```

FHIR input without a server: `FixtureEHRAdapter(fixtures_dir)` serves
`fixtures/fhir/hf-001.bundle.json` through the same interface as WintEHR.

**P3, avatar.** `/harness/avatar` under `npm run dev:mock`. The component
takes a `PatientState` and callbacks; there is nothing else to mock.

**P4, imaging.** Validate a bundle and its manifests:

```python
from p4d import contracts; import json
contracts.validate("ImagingEvidenceBundle", json.load(open("fixtures/imaging/img-ct-1.evidence.json")))
```

Put a GLB in `fixtures/assets/meshes/`, reference it from the bundle, run
`npm run fixtures`, and open "Imaging-derived" in `/harness/avatar`.

**P5, integration.** `npm run check`, then the WintEHR-side checks in
`docs/architecture/03-wintehr-integration-plan.md`.

## What only shows up inside WintEHR

These are P5's to verify, and the only things the standalone app cannot tell you:

- the module composes, installs and builds in a WintEHR checkout;
- the tab renders in WintEHR's layout and theme at the screen size used;
- requests reach the Patient4D API through WintEHR's `/api/patient4d` route;
- real FHIR data from HAPI (Synthea writes one concept in several shapes).

A change confined to one workstream's directory and passing `npm run check`
does not need a WintEHR run before merging. A change to
`integrations/wintehr-module/`, to `WorkspacePage`'s props, or to the npm
packages the workspace uses does.

## Adding a dependency

A new npm package used by the workspace goes in `apps/web/package.json`
**and** `integrations/wintehr-module/frontend/package.json`, or the WintEHR
build fails. React, MUI and Emotion are `peerDependencies` there.
