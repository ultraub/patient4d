# WintEHR architecture assessment for Patient4D

Reviewed against WintEHR `origin/master` at `38c23427` (2026-11-28). The first
pass used a local checkout 25 commits older; the imaging, realtime and auth
rows below were re-checked against `38c23427`. Paths are relative to the
WintEHR repository. Each capability is marked:

- **Live**: implemented and wired in a default deployment.
- **Off by default**: implemented, needs configuration or a profile.
- **Unwired**: code exists but nothing calls or renders it.
- **Docs only**: described in documentation, not present in code.

## 1. Summary for the team

| Question | Answer |
|---|---|
| What is it? | React 18 + MUI 5 frontend (JavaScript, Vite 7), FastAPI backend (Python 3.12), HAPI FHIR JPA 8.8 as the only FHIR store, PostgreSQL 15, Redis. One `docker-compose.yml`. |
| How do we get clinical data? | Plain FHIR R4 from HAPI. No credentials needed in the default "training" mode. |
| How do we get patient context? | The chart route is `/patients/:id/clinical`; module tabs receive `patientId`. Encounter comes from a React context. |
| Is there an extension mechanism? | Yes, and it is real: a module platform with out-of-repo composition (`scripts/sync-modules.py`). |
| Can we reuse the imaging stack? | Partly. There is a DICOM archive, a read-only proxy and a 2D viewer. There is no 3D, no segmentation, and the shipped synthetic DICOM is noise phantoms, not anatomy. |
| Can we reuse the AI stack? | No. It is single-shot text generation for a UI composer, with no tool calling and no chat. |
| Is SMART on FHIR there? | The authorization server is live. Nothing in the chart launches an app, and token enforcement on `/fhir` is off by default. |
| Is it safe for real data? | No, by design. Synthetic data only. |

## 2. Frontend

| Area | Finding | Status | Where |
|---|---|---|---|
| Framework | React 18.2, MUI 5.18, React Router 7, Vite 7, Vitest. Mostly `.js` files containing JSX; TypeScript only in places. `npm ci --legacy-peer-deps` in CI. | Live | `frontend/package.json`, `frontend/vite.config.js`, `.github/workflows/ci.yml` |
| Routing | One router file; patient chart at `/patients/:id/clinical`. Module pages are added to the router from manifests. | Live | `frontend/src/router/router.js` |
| Patient workspace | A tab strip driven by a registry; each tab is lazy-loaded and receives `patientId`. | Live | `frontend/src/components/clinical/ClinicalWorkspaceEnhanced.js`, `frontend/src/components/clinical/workspace/clinicalTabRegistry.js` |
| Patient and encounter context | `FHIRResourceContext` holds `currentPatient` and `currentEncounter`; `ClinicalContext` auto-selects the latest encounter. | Live | `frontend/src/contexts/FHIRResourceContext.js` |
| State management | React Context API. No Redux, no query library. | Live | `frontend/src/contexts/` |
| Module registration | Manifest per module contributing tabs, pages, sections and slots; static registry plus a generated registry for external modules; per-deployment disable list. | Live | `frontend/src/modules/index.js`, `frontend/src/modules/registry.generated.js`, `docs/MODULES.md` |
| Module SDK | The only import surface for module code: FHIR client, patient contexts, auth, API transport, theming, shared UI. Lint-enforced. | Live | `frontend/src/modules/sdk.js`, `frontend/eslint.config.*` |
| Design system | MUI theme, one accent hue per clinical domain, shared primitives (`DialogFrame`, `PageHeader`, `StatTile`, `StatusChip`). A CI ratchet blocks new hardcoded colours and hand-built dialogs. | Live | `frontend/src/themes/categoricalAccents.js`, `npm run lint:design` |
| Auth in the browser | Bearer token in `localStorage` (`auth_token`), attached by an axios interceptor. The FHIR client sends no auth header. | Live | `frontend/src/contexts/AuthContext.js`, `frontend/src/services/api.js` |
| Event bus | `ClinicalWorkflowContext` publish/subscribe, bridged to a backend WebSocket. The module SDK exports live-update helpers (`RESOURCE_EVENTS`, `isRelevantEvent`, `applyResourceEvent`). | Live | `frontend/src/contexts/ClinicalWorkflowContext.js`, `frontend/src/modules/sdk.js` |
| Imaging UI | Imaging tab plus a custom 2D canvas viewer (window/level, zoom, pan, stack, cine) that loads server-rendered PNGs. | Live | `frontend/src/components/clinical/workspace/tabs/ImagingTab.js`, `frontend/src/components/clinical/imaging/DICOMViewer.js` |
| Cornerstone | Listed in `package.json`, imported nowhere. | Unwired | `frontend/package.json` |
| 3D libraries | None (no three.js, React Three Fiber, vtk.js). | Absent | |
| AI UI | UI Composer page and a natural-language box in the FHIR Explorer. No copilot or chat component. | Live, not reusable | `frontend/src/modules/ui-composer/` |
| SMART launcher UI | `SMARTAppLauncher.js` and `smartService.launchApp` exist; no page renders the launcher. | Unwired | `frontend/src/services/smartService.js` |

## 3. Backend

| Area | Finding | Status | Where |
|---|---|---|---|
| Framework | FastAPI, async throughout, thin routers over services. Routers are registered from explicit lists with per-router failure isolation. | Live | `backend/main.py`, `backend/api/routers/__init__.py` |
| FHIR access | `HAPIFHIRClient` (async httpx; search, read, create, update, delete, operation). All FHIR lives in HAPI's `hfj_*` tables. | Live | `backend/services/hapi_fhir_client.py` |
| FHIR endpoint | Backend proxy at `/fhir` and `/fhir/R4/*` with no auth dependency. In Vite dev the browser's `/fhir` goes straight to HAPI. HAPI is also published on `:8888`. | Live | `backend/api/fhir/proxy.py`, `frontend/vite.config.js` |
| Patient identity | The FHIR `Patient.id` is the identity everywhere. | Live | |
| Auth | Training mode by default (`JWT_ENABLED=false`): session tokens, shared demo password. Optional per-user and admin passwords exist and are off by default; the Command Center (including app registration) is for the `admin` user only. JWT mode optional. Described by the project as role-shaping for teaching, not a security control. | Live | `backend/api/auth/` |
| Modules | `MODULE_ROUTERS` keyed by module; `WINTEHR_DISABLED_MODULES` switches a module off; external modules come from a generated registry. | Live | `backend/api/routers/__init__.py`, `backend/api/routers/modules_generated.py` |
| External services registry | CDS Hooks services, webhooks and CQL libraries registered by URL at runtime, with an admin UI. | Live | `backend/api/external_services/`, `frontend/src/modules/command-center/AppsPanel.jsx` |
| Realtime | WebSocket at `/api/ws`. Every FHIR write made through the backend (the `/fhir` proxy or `HAPIFHIRClient`) is broadcast to every open session, across workers via Redis pub/sub when `REDIS_URL` is set. A write sent straight to HAPI on `:8888` is not broadcast. | Live | `backend/api/websocket/relay.py`, `backend/api/fhir/proxy.py` |
| FHIR Subscriptions, SSE | Not present. | Docs only | `docs/SYSTEM_ARCHITECTURE.md` mentions subscriptions |
| Background jobs | asyncio tasks and a small jobs table for admin jobs. No Celery or queue. | Live | `backend/api/command_center/jobs_service.py` |
| LLM | `ai-tools` module: provider wrappers for Anthropic, OpenAI/Azure and Gemini behind `/api/ui-composer/*` and `/api/clinical-canvas/*`. Single-shot generation. No tool calling, no agent loop, no MCP. Compose forwards only `ANTHROPIC_API_KEY`. | Live with keys, not reusable for an agent | `backend/api/ui_composer/`, `backend/clinical_canvas/` |
| CORS | With `CORS_ORIGINS` unset (the default) any origin is echoed with credentials allowed. | Live | `backend/api/middleware/security_middleware.py` |
| Framing | Backend responses carry `X-Frame-Options: DENY`; nginx adds `SAMEORIGIN`. WintEHR pages cannot be framed by another origin. WintEHR framing another app is unaffected. | Live | same file, `deploy/nginx-prod.conf.template` |

## 4. SMART on FHIR

| Piece | Status | Where |
|---|---|---|
| Discovery document, authorize, token, consent, revoke | Live | `backend/api/smart/router.py` |
| EHR launch with patient and encounter context (`/api/smart/launch`) | Live, no auth guard | `backend/api/smart/authorization_server.py` |
| PKCE (S256), public and confidential clients | Live | same |
| App registration (two hardcoded demo apps, plus a database table and an admin UI) | Live | `backend/api/smart/app_store.py`, `postgres-init/08_smart_auth.sql` |
| Consent screen | The authorize step redirects to a JSON endpoint; approval takes a `user_id` form field defaulting to `demo` | Live, demo-grade | `backend/api/smart/router.py` |
| Token enforcement on `/fhir` | `SMART_ENABLED` follows `JWT_ENABLED`, so off | Off by default | `backend/api/smart/middleware.py` |
| Token introspection | Not present | Absent | |
| "Launch app" control in the chart | Component exists, nothing renders it | Unwired | `frontend/src/services/smartService.js` |

Consequence: a SMART launch can be made to work, but it would need chart
wiring and a usable consent step in WintEHR, and it buys nothing during the
hackathon because `/fhir` is open anyway. It is the right long-term path.

## 5. Medical imaging

| Piece | Finding | Status | Where |
|---|---|---|---|
| Archive | dcm4chee-arc 5.34 with its LDAP and database, in the `dicom` compose profile, which `deploy.sh` enables unless `--skip-dicom`. Loopback-only ports. No Orthanc. | Live | `docker-compose.yml`, `deploy.sh` |
| DICOMweb proxy | `/api/dicom`: study search (QIDO), instance metadata, server-rendered PNG frames with window/level, series and study download. Read-only. Module key `imaging`. | Live | `backend/api/dicom/router.py`, `backend/api/dicom/service.py` |
| Upload / STOW endpoint | None. Loading is done by scripts. | Absent | |
| Ingestion scripts | Generate synthetic DICOM from ImagingStudy resources, STOW to dcm4chee, create Endpoint resources. Run by `deploy.sh` and an admin job. | Live | `backend/scripts/active/generate_dicom_from_hapi.py`, `stow_dicom_to_dcm4chee.py`, `run_imaging_pipeline.py` |
| Synthetic pixel data | Every instance is written as CT Image Storage with random noise and ellipses. Since commit `de7f5357` each series has a Frame of Reference, orientation, pixel spacing, slice thickness and positions, so derived objects can be placed on it; the pixels are still not anatomy. | Live, unusable for segmentation | `generate_dicom_from_hapi.py` |
| Study UID convention | FHIR stores `urn:oid:<uid>` in `ImagingStudy.identifier`; DICOM uses the bare UID; the backend strips the prefix. | Live | `backend/api/dicom/service.py` (`validate_uid`) |
| ImagingStudy creation | Only from the Synthea load. Imaging orders create a `ServiceRequest`, not a study. | Live | `backend/api/clinical/orders/service.py` |
| DiagnosticReport authoring | The dialog builds a report with `basedOn: ImagingStudy/...` (not valid R4), and the Imaging tab does not pass a save handler, so saving fails. | Broken | `frontend/src/components/clinical/imaging/`, `ImagingTab.js` |
| Segmentation, meshes, 3D | None. Imaging libraries are pydicom, pillow, numpy. | Absent | `backend/requirements.txt` |
| Derived asset storage | None. | Absent | |
| Cornerstone viewer, `POST /api/imaging/generate-dicom`, a `dicom.*` schema | Described, not in code. | Docs only | `docs/SYSTEM_ARCHITECTURE.md`, `backend/CLAUDE.md` |

Consequences for Patient4D:

- Reports and ImagingStudy resources for the demo are written straight to
  HAPI (`tools/seed_wintehr.py`), not through the WintEHR report dialog.
- Real, licensed CT for the segmentation workflow comes from outside WintEHR.
  It can be loaded into dcm4chee with the existing STOW script if we want it
  visible in the WintEHR Imaging tab, but Patient4D does not depend on that.
- Patient4D stores its own meshes; WintEHR has nowhere to put them.
- The WintEHR 2D viewer is reachable by link (the Imaging tab); it is not a
  reusable package.

## 6. Development and deployment

| Area | Finding | Where |
|---|---|---|
| Compose | One file, profiles `dev`, `prod`, `dicom`. Services: hapi-fhir, postgres, redis, backend, frontend, nginx (prod), control-plane, dcm4chee trio. | `docker-compose.yml` |
| Local workflow | `./deploy.sh` builds, starts and loads Synthea patients (`PATIENT_COUNT`, default 20). Frontend on 3000, backend 8000, HAPI 8888. | `deploy.sh`, `CLAUDE.md` |
| Reverse proxy | Dev: Vite proxy (`/api`, `/fhir`, `/.well-known`, `/cds-services`). Prod: nginx template with variable upstreams. No route for a second application. | `frontend/vite.config.js`, `deploy/nginx-prod.conf.template` |
| Environment | Backend reads URLs from env vars; frontend `REACT_APP_*` are baked at build time and URLs default to relative. A new variable must be forwarded in compose. | `docs/CONFIGURATION.md`, `deploy/CLAUDE.md` |
| Tests and CI | pytest (backend), Vitest and ESLint (frontend), a design ratchet, a skills check. | `.github/workflows/ci.yml` |
| Synthetic data | Synthea to HAPI pipeline. No tool for authoring a specific case; any FHIR write to HAPI works. | `backend/scripts/synthea_to_hapi_pipeline.py` |
| External module composition | `wintehr.modules.json` + `scripts/sync-modules.py` vendors a module's `frontend/` and `backend/` directories into the tree and regenerates two registries. It copies source only; it does not install npm or pip dependencies. | `scripts/sync-modules.py`, `scripts/new-module.py --standalone` |

## 7. What Patient4D reuses, and what it does not

Reused as-is:

- HAPI FHIR as the clinical record (read through `WintEHRAdapter`).
- The module platform, for a launcher tab in the patient chart.
- The chart's patient id and `currentEncounter` as launch context.
- The Vite proxy pattern, for one extra route.
- MUI 5 and React 18, so the look is compatible.

Not reused, with the reason:

- WintEHR LLM services: no tool calling or conversation.
- WintEHR DICOM viewer: not packaged for reuse; linked to instead.
- WintEHR live updates: Patient4D's update path for the hackathon is a state
  reload plus polling. Subscribing to WintEHR's broadcast of new
  `ImagingStudy` / `DiagnosticReport` writes is the natural later upgrade
  ("a study arrives in the EHR and Patient4D updates"); it is not needed for
  a single-user demo.
- WintEHR auth tokens: not needed while `/fhir` is open; SMART is the future path.

## 8. Limitations and open items

- **Not verified against a running WintEHR.** Docker was not running during
  this review. Verified by test or in a browser: Patient4D standalone, the
  launcher module inside WintEHR's own test suite, and Patient4D served
  through the WintEHR dev proxy at `/patient4d/`. Still to verify on a live
  stack: the tab inside a logged-in chart, `tools/seed_wintehr.py` against
  real HAPI (it may reject a field), and `FhirStateEngine` on Synthea data.
- A stock WintEHR has no patient matching the demo scenario; the seed bundle
  creates one.
- If WintEHR is run with `JWT_ENABLED=true`, SMART enforcement turns on and
  Patient4D needs a token (`P4D_FHIR_BEARER_TOKEN` today; a SMART launch later).
- WintEHR's production nginx has no `/patient4d/` route yet; see the
  integration plan.
