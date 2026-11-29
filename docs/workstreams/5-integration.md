# Workstream 5: software architecture and WintEHR integration

## Mission

Keep five workstreams integrated: own the repository, the contracts tooling,
the workspace shell, the shared state, the API surface and the connection to
WintEHR. You do not implement clinical, imaging, 3D or reasoning logic.

## Scope

- Repository, tooling, CI, development environment.
- Shared contracts mechanics (schema tooling, generation, validation, change process).
- Workspace layout and shared frontend state.
- API routing and error handling.
- EHR adapters and the WintEHR module.
- Integration testing, deployment, demo reliability.

## You own

- `packages/contracts/` (tooling; schema content is co-owned with workstream 2)
- `services/api/p4d/app.py`, `ehr/`, `settings.py`, `store.py`, `errors.py`
- `apps/web/src/workspace/`, `state/`, `data/`, `harness/` shell
- `integrations/wintehr-module/`, `tools/`, `.github/`, root config and docs
- The deployment of Patient4D on any WintEHR server the team uses

## What already works (verified)

- `npm run setup && npm run dev`: full workspace in fixture mode.
- `npm run dev:mock`: the same UI with no backend.
- `npm run check`: contracts, fixtures, types, lint boundaries, 70 tests, build.
- The whole demo sequence in a browser, including view commands and evidence.
- Patient4D composed into WintEHR as a native module: WintEHR's production
  build, full test suites and module checks pass with it in the tree, and
  WintEHR's `git status` shows none of it.
- The workspace rendering in a browser from WintEHR's own dev server.

Verified on a running WintEHR server on 2026-11-29 (details in the
integration plan): WintEHR's Docker images build with the module composed,
the tab renders in a logged-in chart, requests reach the Patient4D API
through WintEHR on every backend worker, the seed bundle loads into real
HAPI, and `FhirStateEngine` returns a valid state for a Synthea patient.

Known gaps from that run, now your tasks: the demo state is one shared
in-memory session (everyone viewing the patient sees the same stage);
Synthea imaging studies have no description, so they show as "Imaging
study"; and this repository's CI does not yet compose the module into
WintEHR.

## Interfaces you hold steady

| Interface | File |
|---|---|
| API routes and `ApiError` | `services/api/p4d/app.py`, `errors.py` |
| `Services` composition root | `services/api/p4d/app.py` |
| `EHRAdapter` | `services/api/p4d/ehr/base.py` |
| `DataSource` (API and fixture implementations) | `apps/web/src/data/` |
| Workspace store and `ViewState` | `apps/web/src/state/` |
| Visual command interpreter | `apps/web/src/state/visualCommands.ts` |
| `WorkspacePage` props (`patient`, `encounter`, `height`, `embedded`) | `apps/web/src/workspace/WorkspacePage.tsx` |
| Module package declaration | `integrations/wintehr-module/frontend/package.json` |

## Tasks

1. Add the team as collaborators, protect `main` (require the `check` job),
   and replace the placeholders in `.github/CODEOWNERS`.
2. Per-viewer demo state: key the introduced-evidence list by a session id
   from the browser instead of by patient alone (`services/api/p4d/store.py`).
3. A CI job here that checks out WintEHR, composes the module
   (`scripts/sync-modules.py`, `npm run modules:install`), and runs
   `npm run lint:modules`, the module's tests and a build. The WintEHR
   platform support is merged on its `master`.
4. Swap in each workstream's real implementation as it lands, one at a time:
   imaging engine, state engine, avatar, agent. Each swap is one line.
5. Integration smoke test that runs the demo sequence against the real
   modules (extend `services/api/tests/test_api.py`).
6. Workspace polish: layout at the presentation resolution, loading and
   error states, keyboard access.
7. Encounter context: today it is carried and displayed; decide with
   workstream 2 whether the state is filtered by encounter.
8. Demo deployment: decide laptop dev servers versus a deployed WintEHR. If
   deployed: a compose file for the Patient4D API, and its address in the
   `module.patient4d.api_url` setting.
9. Rehearse the fallbacks in `docs/demo/demo-script.md` on the demo machine.
10. Stretch: SMART on FHIR launch (ADR migration steps).

## Acceptance criteria

- A new developer gets a running workspace from the README in under ten minutes.
- `npm run check` is green on `main` at all times.
- From the WintEHR chart of the demo patient, the Patient4D tab shows the
  workspace for that patient, natively in the chart.
- Switching patients in WintEHR shows the new patient with no leftover state.
- Each workstream's module was swapped in without edits to another
  workstream's directory.
- The demo script runs end to end three times in a row.

## Explicitly deferred

A general plugin framework for WintEHR; module federation; a database for
derived state; message brokers; multi-user sessions; production auth.

## Composing from the published repository

The repository is published (private); `main` is the only long-lived
branch. A WintEHR deployment can compose the module straight from it:

```json
{ "modules": [ { "key": "patient4d",
    "source": "git+https://github.com/<owner>/patient4d@<tag>#subdirectory=integrations/wintehr-module" } ] }
```

Use a local path while developing, so changes show up on the next sync.

## WintEHR rules that bind the module

- Platform imports only from `../sdk` (lint-enforced in WintEHR).
- No hardcoded hosts: the tab calls the relative `/api/patient4d`.
- Packages go in the module's `package.json`; host-owned libraries are peers.
  `npm run lint:modules` in WintEHR checks the result.
- Configuration is a module setting, not a new WintEHR environment variable.
- Edit the module here; re-run WintEHR's `scripts/sync-modules.py` to compose it.
