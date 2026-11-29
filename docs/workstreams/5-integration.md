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
- EHR adapters and the WintEHR launcher module.
- Integration testing, deployment, demo reliability.

## You own

- `packages/contracts/` (tooling; schema content is co-owned with workstream 2)
- `services/api/p4d/app.py`, `ehr/`, `settings.py`, `store.py`, `errors.py`
- `apps/web/src/workspace/`, `state/`, `data/`, `harness/` shell
- `integrations/wintehr-module/`, `tools/`, `.github/`, root config and docs
- The WintEHR branch `feat/patient4d-launch-poc`

## What already works (verified)

- `npm run setup && npm run dev`: full workspace in fixture mode.
- `npm run dev:mock`: the same UI with no backend.
- `npm run check`: contracts, fixtures, types, lint boundaries, 70 tests, build.
- The whole demo sequence in a browser, including view commands and evidence.
- Patient4D served under `/patient4d/` through the WintEHR dev proxy.
- The launcher module inside WintEHR's own test suite and lint.

Not yet verified, because no WintEHR stack was running: the tab inside a
logged-in chart, the seed bundle against real HAPI, `FhirStateEngine` on
real Synthea data. **These are your first tasks.**

## Interfaces you hold steady

| Interface | File |
|---|---|
| API routes and `ApiError` | `services/api/p4d/app.py`, `errors.py` |
| `Services` composition root | `services/api/p4d/app.py` |
| `EHRAdapter` | `services/api/p4d/ehr/base.py` |
| `DataSource` (API and fixture implementations) | `apps/web/src/data/` |
| Workspace store and `ViewState` | `apps/web/src/state/` |
| Visual command interpreter | `apps/web/src/state/visualCommands.ts` |
| Launch contract `?patient=&encounter=` | `integrations/wintehr-module/frontend/launchUrl.js` |

## Tasks

1. Publish the repository (see "Publishing" below), set branch protection,
   replace the placeholders in `.github/CODEOWNERS`, create `integration`
   and the five feature branches.
2. Bring up WintEHR and complete the live verification in
   `docs/architecture/03-wintehr-integration-plan.md`. Fix the seed bundle
   for anything real HAPI rejects.
3. Push the WintEHR branch and open a pull request there once the tab is
   verified in a chart (WintEHR's `verifying-live-endpoints` procedure applies).
4. Swap in each workstream's real implementation as it lands, one at a time:
   imaging engine, state engine, avatar, agent. Each swap is one line.
5. Integration smoke test that runs the demo sequence against the real
   modules (extend `services/api/tests/test_api.py`).
6. Workspace polish: layout at the presentation resolution, loading and
   error states, keyboard access.
7. Encounter context: today it is carried and displayed; decide with
   workstream 2 whether the state is filtered by encounter.
8. Demo deployment: decide laptop dev servers versus a deployed WintEHR. If
   deployed: a two-service compose file for Patient4D and the nginx
   `/patient4d/` location (snippet in the integration plan).
9. Rehearse the fallbacks in `docs/demo/demo-script.md` on the demo machine.
10. Stretch: SMART on FHIR launch (ADR migration steps).

## Acceptance criteria

- A new developer gets a running workspace from the README in under ten minutes.
- `npm run check` is green on `integration` at every checkpoint.
- From the WintEHR chart of the demo patient, the Patient4D tab opens the
  workspace for that patient, and "Back to WintEHR chart" returns.
- Switching patients in WintEHR shows the new patient with no leftover state.
- Each workstream's module was swapped in without edits to another
  workstream's directory.
- The demo script runs end to end three times in a row.

## Explicitly deferred

A general plugin framework for WintEHR; module federation; a database for
derived state; message brokers; multi-user sessions; production auth.

## Publishing the repository

The scaffold is a local git repository with no remote and no commits pushed.
Creating a remote needs the team's decision on owner, name and visibility:

```bash
cd patient4d
git add -A && git commit -m "Patient4D scaffold"
gh repo create <owner>/patient4d --private --source . --push
git checkout -b integration && git push -u origin integration
```

Then change the source in WintEHR's `wintehr.modules.json` from the local
path to `git+https://github.com/<owner>/patient4d@<tag>`. Note that
`sync-modules.py` expects `module.json` at the root of the cloned source, so
either publish `integrations/wintehr-module/` as its own small repository or
keep composing from a local checkout during the hackathon.

## WintEHR rules that bind the launcher module

- Platform imports only from `../sdk` (lint-enforced in WintEHR).
- No hardcoded hosts: the embedded URL is relative by default.
- A new environment variable must be forwarded in WintEHR's compose file and
  documented in its `docs/CONFIGURATION.md` (done on the branch).
- Edit the launcher here; re-run WintEHR's `scripts/sync-modules.py` to vendor it.
