# WintEHR integration plan

Owner: workstream 5. Decision record: `02-adr-extension-architecture.md`.

## What exists today

| Piece | Location | State |
|---|---|---|
| Launcher module (manifest, tab, launch URL, tests) | this repo, `integrations/wintehr-module/` | written; 5 tests pass inside WintEHR's Vitest |
| WintEHR proof-of-concept branch | WintEHR, `feat/patient4d-launch-poc` (one local commit on `origin/master` `38c23427`, not pushed) | full WintEHR frontend suite (804 tests), lint and design ratchet pass |
| FHIR read path | `services/api/p4d/ehr/wintehr.py` | tested against a fake HAPI built from the seed bundle |
| Generic state from FHIR | `services/api/p4d/clinical_state/fhir_engine.py` | tested the same way; derives no findings |
| Demo patient | `fixtures/fhir/hf-001.bundle.json`, `tools/seed_wintehr.py` | dry-run verified; not yet applied to a real HAPI |
| Sub-path serving | `P4D_BASE=/patient4d/` | verified in a browser through the WintEHR dev proxy |

Not yet verified on a running WintEHR stack (do this first at the 70%
checkpoint): the tab inside a logged-in chart, the seed bundle against real
HAPI, and `FhirStateEngine` on real Synthea patients.

## Run the integrated setup

```bash
# 1. WintEHR (its repository), on the proof-of-concept branch
git checkout feat/patient4d-launch-poc
./deploy.sh                       # frontend :3000, backend :8000, HAPI :8888

# 2. Load the synthetic demo patient into HAPI (this repository)
services/api/.venv/bin/python tools/seed_wintehr.py            # dry run
services/api/.venv/bin/python tools/seed_wintehr.py --apply

# 3. Patient4D in WintEHR mode, served under /patient4d/
P4D_EHR_MODE=wintehr P4D_FHIR_BASE_URL=http://localhost:8888/fhir \
P4D_WINTEHR_UI_URL=http://localhost:3000 npm run dev:api
P4D_BASE=/patient4d/ npm run dev:web

# 4. Open http://localhost:3000/patients/p4d-hf-001/clinical, tab "Patient4D"
```

WintEHR's dev frontend runs in Docker, where `localhost` is the container.
The branch defaults `PATIENT4D_URL` to `http://host.docker.internal:5180` for
that case; set `PATIENT4D_URL` in WintEHR's `.env` if Patient4D runs elsewhere.
Without the proxy route, set `REACT_APP_PATIENT4D_URL=http://localhost:5180/`
when building WintEHR's frontend and the tab uses that absolute URL instead.

## How the launcher gets into WintEHR

```bash
# in WintEHR
cat wintehr.modules.json
# { "modules": [ { "key": "patient4d", "source": "../patient4d/integrations/wintehr-module" } ] }
python3 scripts/sync-modules.py
```

`sync-modules.py` copies `integrations/wintehr-module/frontend/` to
`frontend/src/modules/patient4d/` and regenerates
`frontend/src/modules/registry.generated.js`. After this repository is
published, change the source to `git+<url>@<tag>`. Re-run the sync whenever
the launcher changes; edit it here, never in the vendored copy.

To switch the tab off in a deployment: `REACT_APP_DISABLED_MODULES=patient4d`.

## Interfaces at the boundary

| Need | Mechanism | Code |
|---|---|---|
| Current patient | `patientId` prop of the module tab -> `?patient=` | `integrations/wintehr-module/frontend/Patient4DTab.jsx` |
| Current encounter | `useFHIRResource().currentEncounter` -> `?encounter=` | same |
| Context resolution | `GET /api/context?patient=&encounter=` -> `PatientContext` | `services/api/p4d/app.py` |
| FHIR retrieval | `EHRAdapter`: patient, encounters, observations, conditions, documents, imaging studies, diagnostic reports | `services/api/p4d/ehr/` |
| Clinical timeline | derived from FHIR by the state engine; `GET /api/patients/{id}/timeline` | `clinical_state/` |
| Imaging study discovery | `EHRAdapter.get_imaging_studies` (FHIR `ImagingStudy`) | `ehr/wintehr.py` |
| Imaging metadata and pixels | WintEHR `/api/dicom/studies/{uid}/...` (QIDO metadata, PNG frames) | not wired; see below |
| Clinical documents | `EHRAdapter.get_clinical_documents` (`DocumentReference`), `get_diagnostic_reports` | `ehr/wintehr.py` |
| Back to the source record | `EHRAdapter.chart_url` -> `PatientContext.returnUrl` | `ehr/wintehr.py` |
| Patient search | not needed: the launch always carries a patient | |
| Auth | none in training mode; `P4D_FHIR_BEARER_TOKEN` otherwise | `settings.py` |

The same `EHRAdapter` protocol is implemented by `FixtureEHRAdapter`, and a
test asserts both return the same resources for the demo patient.

## Remaining integration work

In order:

1. **Live verification** of the three unverified items above. Fix what real
   HAPI rejects in the seed bundle.
2. **Demo patient derivation from live FHIR.** Today the curated case wins
   for `p4d-hf-001` in every mode (deliberately, as the rehearsed fallback).
   Workstream 2 replaces it with an engine that derives the same state from
   the FHIR resources the seed created, behind the same `ClinicalStateEngine`.
3. **Source images.** Choose one:
   a. keep pre-rendered images served by Patient4D (`viewer.kind = "static"`), or
   b. load the licensed CT into WintEHR's dcm4chee
      (`backend/scripts/active/stow_dicom_to_dcm4chee.py`) and have the image
      viewer request PNG frames from WintEHR's `/api/dicom` proxy
      (`viewer.kind = "wintehr_dicom"`). The proxy is on the same origin under
      the reverse proxy, so no CORS work is needed.
4. **Production-style route**, only if the demo runs on a deployed WintEHR:
   add to `deploy/nginx-prod.conf.template` (and `frontend/nginx-default.conf`)

   ```nginx
   location /patient4d/ {
       set $patient4d http://patient4d-web:80;   # variable so the resolver applies
       proxy_pass $patient4d;
       proxy_set_header Host $host;
       proxy_set_header X-Forwarded-Proto $scheme;
   }
   ```

   and serve the built web app (`P4D_BASE=/patient4d/ npm run build`) plus the
   API behind it. A two-service compose file for Patient4D is a half-day task;
   it is not written yet.
5. **Stretch: SMART launch** (ADR, migration steps 2 to 4).

## Known blockers and assumptions

- Assumes WintEHR runs in training mode (open `/fhir`). True by default.
- Assumes HAPI accepts client-assigned ids on `PUT` (HAPI's default for
  non-numeric ids). The seed relies on it.
- WintEHR's own Imaging tab cannot save a DiagnosticReport; the seed writes
  reports directly.
- WintEHR's generated DICOM is noise phantoms (with valid geometry tags), not
  anatomy; real CT is external.
- The seed writes to HAPI directly, which WintEHR does not broadcast to open
  charts. Point `--fhir-base` at the WintEHR backend's `/fhir` proxy
  (`http://localhost:8000/fhir`) if an already-open chart should update live.
- Port 3000 must be free for WintEHR's dev frontend.
