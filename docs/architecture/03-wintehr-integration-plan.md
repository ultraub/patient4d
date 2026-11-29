# WintEHR integration plan

Owner: workstream 5. Decisions: `02-adr-extension-architecture.md` and
`05-adr-native-module.md` (current).

## What exists today

| Piece | Location | State |
|---|---|---|
| WintEHR module (manifest, tab, declared packages, backend proxy, tests) | this repo, `integrations/wintehr-module/` | composes into WintEHR; its tests pass in WintEHR's Vitest and pytest |
| WintEHR platform support | WintEHR branch `feat/module-dependencies` (local commit, not pushed) | plain and composed checkouts both pass tests, lint and build |
| FHIR read path | `services/api/p4d/ehr/wintehr.py` | tested against a fake HAPI built from the seed bundle |
| Generic state from FHIR | `services/api/p4d/clinical_state/fhir_engine.py` | tested the same way; derives no findings |
| Demo patient | `fixtures/fhir/hf-001.bundle.json`, `tools/seed_wintehr.py` | dry-run verified; not yet applied to a real HAPI |

Not yet verified on a running WintEHR stack: the tab inside a logged-in
chart, the backend proxy end to end, the seed bundle against real HAPI,
`FhirStateEngine` on real Synthea patients, and the Docker image builds.

## Include Patient4D in a WintEHR deployment

```bash
# 1. WintEHR, on a branch that has the module platform changes
git checkout feat/module-dependencies

# 2. Opt in (this file is untracked in WintEHR)
cat > wintehr.modules.json <<'JSON'
{ "modules": [ { "key": "patient4d", "source": "../patient4d/integrations/wintehr-module" } ] }
JSON
python3 scripts/sync-modules.py
(cd frontend && npm run modules:install && npm run lint:modules)

# 3. Start WintEHR as usual
./deploy.sh

# 4. Start the Patient4D API in WintEHR mode (this repository)
P4D_EHR_MODE=wintehr P4D_FHIR_BASE_URL=http://localhost:8888/fhir npm run dev:api

# 5. Load the synthetic demo patient
services/api/.venv/bin/python tools/seed_wintehr.py --apply

# 6. Open http://localhost:3000/patients/p4d-hf-001/clinical, tab "Patient4D"
```

From a published repository the source is
`git+https://github.com/<owner>/patient4d@<ref>#subdirectory=integrations/wintehr-module`.

WintEHR's backend runs in Docker, where `localhost` is the container. Set the
Patient4D API address to `http://host.docker.internal:8010` in the Command
Center (Settings, "Patient4D API address"), or start WintEHR with
`PATIENT4D_API_URL` in the backend's environment.

To take it out again: `python3 scripts/sync-modules.py --reset`. To switch
it off without removing it: `WINTEHR_DISABLED_MODULES=patient4d` and
`REACT_APP_DISABLED_MODULES=patient4d`.

## After changing the module or the workspace

Re-run `python3 scripts/sync-modules.py` in WintEHR (the dev server picks up
the copied files). Run `npm run modules:install` again only when
`integrations/wintehr-module/frontend/package.json` changes. Never edit the
copy under WintEHR's `frontend/src/modules/patient4d/`.

Adding an npm package the workspace needs: add it to `apps/web/package.json`
**and** to `integrations/wintehr-module/frontend/package.json`. React, MUI
and Emotion go under `peerDependencies` there, never `dependencies`.

## Interfaces at the boundary

| Need | Mechanism | Code |
|---|---|---|
| Current patient | `patientId` prop of the module tab | `integrations/wintehr-module/frontend/Patient4DTab.jsx` |
| Current encounter | `useFHIRResource().currentEncounter` | same |
| Data for the workspace | `ApiDataSource('/api/patient4d')` -> module router -> Patient4D API | `integrations/wintehr-module/backend/router.py` |
| Patient4D API address | module setting `module.patient4d.api_url` | `integrations/wintehr-module/backend/settings.py` |
| FHIR retrieval | `EHRAdapter` in the Patient4D API | `services/api/p4d/ehr/` |
| Imaging metadata and pixels | WintEHR `/api/dicom/studies/{uid}/...` | not wired; see below |
| Back to the source record | the workspace is inside the chart; evidence links use `P4D_WINTEHR_UI_URL` | `ehr/wintehr.py` |
| Auth | none in training mode; `P4D_FHIR_BEARER_TOKEN` otherwise | `settings.py` |

## Remaining integration work

1. **Live verification** of the items listed above, on a running stack.
2. **Demo patient derivation from live FHIR** (workstream 2, handoff H3).
   Today the curated case wins for `p4d-hf-001` in every mode, as the
   rehearsed fallback.
3. **Source images.** Either keep pre-rendered images served by Patient4D,
   or load the licensed CT into WintEHR's archive
   (`backend/scripts/active/stow_dicom_to_dcm4chee.py`) and have the image
   viewer request frames from WintEHR's `/api/dicom`, which is on the same
   origin as the tab.
4. **Live updates.** WintEHR broadcasts every FHIR write made through its
   backend; the module SDK exports the helpers. Listening for
   `ImagingStudy` and `DiagnosticReport` writes and reloading the state would
   replace the demo button with "a study arrives in the EHR".
5. **A compose file for the Patient4D API**, if the demo runs on a deployed
   WintEHR rather than a laptop.
6. **Stretch:** move the Python logic in-process, or a SMART on FHIR launch
   for use with other EHRs.

## Known blockers and assumptions

- Assumes WintEHR runs in training mode (open `/fhir`). True by default.
- Assumes HAPI accepts client-assigned ids on `PUT`. The seed relies on it.
- WintEHR's own Imaging tab cannot save a DiagnosticReport; the seed writes
  reports directly.
- WintEHR's generated DICOM is noise phantoms (with valid geometry tags), not
  anatomy; real CT is external.
- The seed writes to HAPI directly, which WintEHR does not broadcast to open
  charts. Point `--fhir-base` at WintEHR's `/fhir` proxy
  (`http://localhost:8000/fhir`) if an already-open chart should update live.
- The module directory uses symlinks; clone with symlink support.
