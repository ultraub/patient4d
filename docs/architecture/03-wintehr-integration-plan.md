# WintEHR integration plan

Owner: workstream 5. Decisions: `02-adr-extension-architecture.md` and
`05-adr-native-module.md` (current).

## What exists today

| Piece | Location | State |
|---|---|---|
| WintEHR module (manifest, tab, declared packages, backend proxy, tests) | this repo, `integrations/wintehr-module/` | composes into WintEHR; its tests pass in WintEHR's Vitest and pytest |
| WintEHR platform support | merged to WintEHR `master` (pull request #403) | plain and composed checkouts both pass tests, lint and build; CI green |
| FHIR read path | `services/api/p4d/ehr/wintehr.py` | tested against a fake HAPI built from the seed bundle |
| Generic state from FHIR | `services/api/p4d/clinical_state/fhir_engine.py` | tested the same way; derives no findings |
| Demo patient | `fixtures/fhir/hf-001.bundle.json`, `tools/seed_wintehr.py` | loaded into a real HAPI server (22 resources) |

### Verified on a running WintEHR server (2026-11-29)

On a WintEHR development server running the production compose profile
(4 backend workers, nginx, HAPI with Synthea patients), with Patient4D
composed from this repository:

| Check | Result |
|---|---|
| WintEHR's frontend and backend Docker images build with the module composed | built; the tab is its own chunk |
| WintEHR's working tree after composing | no tracked file changed |
| `/api/health` after the update | healthy, no failed routers, one live-update relay per worker |
| The module setting `module.patient4d.api_url` set through the Command Center API | accepted; took effect without a restart |
| `/api/patient4d/health` through nginx and the backend | Patient4D answered on 6 of 6 requests across the workers |
| `tools/seed_wintehr.py --apply` against real HAPI | 22 resources created; the patient opens in the WintEHR chart with its problem, medication, lab and vitals |
| `FhirStateEngine` on a Synthea patient | valid state: 81 observations (blood pressure read from panel components), 58 problems, imaging studies; no findings invented |
| The Patient4D tab in a logged-in chart | renders natively with the 3D view; data arrives through WintEHR's backend |

Found in that run:

- The tab was too short for the 3D view at laptop size; fixed
  (`Patient4DTab.jsx`).
- **The demo state is shared.** The list of introduced evidence is one
  in-memory session in the Patient4D API, keyed by patient. Two people
  looking at the demo patient see and change the same stage.
- Synthea `ImagingStudy` resources carry no description, so they are listed
  as "Imaging study".

Still not verified: the full six-stage demo driven from inside the chart by
one person from start to finish, and a production-style deployment of the
Patient4D API (it ran as an ad hoc container).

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

## Deploying to a WintEHR server that is already running

Use this when WintEHR is deployed with Docker and holds data. It follows
WintEHR's own rule for running servers: rebuild the application images only,
never rerun `deploy.sh`. Hosts and credentials are not written here.

```bash
# On the server. WintEHR checkout at ~/WintEHR, on a commit that has the
# module platform (master after pull request #403).

# 1. Put this repository next to WintEHR. It is private: clone with a deploy
#    key, or copy an archive:   git archive main | ssh <host> 'tar -x -C ~/patient4d'
#    Extract over the existing directory on later updates; do not delete it
#    while the API container below is running (it is mounted from there).

# 2. Agent settings, in a root-only file outside the mounted repository.
#    P4D_AGENT_MODE=mock needs nothing else. For the LLM agent use llm and a key.
printf 'P4D_AGENT_MODE=mock\n' > ~/patient4d-agent.env && chmod 600 ~/patient4d-agent.env
#    For the LLM agent, edit the file to read:
#      P4D_AGENT_MODE=llm
#      ANTHROPIC_API_KEY=<key>
#      CLAUDE_MODEL=claude-sonnet-5-5      (optional, this is the default)
#      CLAUDE_EFFORT=low                   (optional, this is the default)

# 3. Run the Patient4D API on WintEHR's Docker network. Dependencies are read
#    from services/api/pyproject.toml at every start, so the list cannot drift.
#    (Only the dependencies are installed: the mount is read-only, and p4d is
#    imported from the working directory.)
docker run -d --name patient4d-api --restart unless-stopped \
  --network wintehr_emr-network \
  -v $HOME/patient4d:/app:ro -w /app/services/api \
  -e P4D_EHR_MODE=wintehr -e P4D_FHIR_BASE_URL=http://hapi-fhir:8080/fhir \
  -e P4D_WINTEHR_UI_URL=<the URL people open WintEHR at> \
  --env-file $HOME/patient4d-agent.env \
  python:3.12-slim sh -c "python -c \"import tomllib; print('\\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))\" > /tmp/requirements.txt \
    && pip install -q --no-cache-dir -r /tmp/requirements.txt \
    && exec uvicorn p4d.app:app --host 0.0.0.0 --port 8010"

# 4. Compose the module into WintEHR and rebuild the two app images
cd ~/WintEHR
printf '{ "modules": [ { "key": "patient4d", "source": "../patient4d/integrations/wintehr-module" } ] }\n' > wintehr.modules.json
python3 scripts/sync-modules.py
docker compose --profile prod build backend-prod frontend-prod
docker compose --profile prod up -d --no-deps backend-prod frontend-prod

# 5. Tell the module where the API is: Command Center, Settings,
#    "Patient4D API address" = http://patient4d-api:8010   (admin only)

# 6. Load the synthetic demo patient
docker exec patient4d-api python /app/tools/seed_wintehr.py \
  --fhir-base http://hapi-fhir:8080/fhir --apply
```

Check it: `curl <wintehr>/api/patient4d/health` returns Patient4D's health
JSON; then open `/patients/p4d-hf-001/clinical` and the Patient4D tab.

To update after a change here: extract the new archive over `~/patient4d`,
`docker restart patient4d-api` if Python changed (a restart re-reads
`pyproject.toml` and reinstalls), re-run `scripts/sync-modules.py`, and
rebuild `frontend-prod` (and `backend-prod` if the module's `backend/`
changed).

To change the agent settings (turn the LLM agent on or off, rotate the key):
edit `~/patient4d-agent.env`, then `docker rm -f patient4d-api` and run the
step 3 command again. `docker restart` keeps the old environment. Nothing in
WintEHR needs rebuilding. Check with `curl <wintehr>/api/patient4d/health`:
`agentMode` is `llm` or `mock`. If the LLM agent cannot reach the model, the
copilot answers with the labelled mock instead of failing.

To remove it: `python3 scripts/sync-modules.py --reset`, rebuild the two
images, `docker rm -f patient4d-api`, and
`tools/seed_wintehr.py --apply --remove` for the demo patient.

Notes for whoever operates it:

- The frontend image runs `npm install` with the module present, so the
  first build after composing takes longer.
- The demo patient is written straight to HAPI. It is tagged synthetic and
  uses fixed ids, so loading it twice updates rather than duplicates.
- The API holds demo state in memory; `docker restart patient4d-api` resets
  the demo to stage 1.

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

1. **Per-viewer demo state** (see "Found in that run").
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
