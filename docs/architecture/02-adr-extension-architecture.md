# ADR 001: How Patient4D extends WintEHR

Status: accepted 2026-11-29; **launch mechanism superseded the same day by
ADR 002** (`05-adr-native-module.md`): Patient4D is now a native WintEHR
module rather than an iframe launcher. The option analysis below still
stands, as does keeping Patient4D in its own repository. Evidence for every WintEHR
claim is in `01-wintehr-assessment.md`.

## Decision

**Patient4D is a standalone application in its own repository, launched from
the WintEHR patient chart by a small launcher module that WintEHR composes
through its existing external-module mechanism.**

- Patient4D owns its frontend (React, TypeScript, React Three Fiber) and one
  backend process (FastAPI). All Patient4D logic and dependencies stay here.
- WintEHR gains one chart tab, "Patient4D", from a roughly 100-line module
  whose source lives in this repository (`integrations/wintehr-module/`). The
  tab embeds Patient4D in an iframe at the relative path `/patient4d/` with
  `?patient=<id>&encounter=<id>`.
- Patient4D's backend reads FHIR directly from WintEHR's HAPI server.
- Patient context is passed as ids in the URL. No clinical data crosses the
  browser boundary between the two apps.

In the terms of the brief this is **Option B (standalone embedded app),
delivered through the registration mechanism of Option A**, with **Option C
(SMART on FHIR) as the planned upgrade of the launch and auth step**.

## Why

1. **Five people can work without building WintEHR.** `npm run dev` gives the
   whole product in fixture mode. Only the integration owner needs a running
   WintEHR, and only from the 70% checkpoint.
2. **WintEHR's external modules copy source, not dependencies.**
   `scripts/sync-modules.py` vendors a module's files into WintEHR's tree; it
   does not install npm packages. A native 3D module would mean adding
   three.js and React Three Fiber to WintEHR's `package.json`, writing
   JavaScript instead of TypeScript to match its build, and passing its lint
   and design ratchet. A launcher needs none of that.
3. **The seam already exists and is tested.** Module tabs are first-class in
   WintEHR: placement, routing, the per-deployment off switch and the Command
   Center listing all work for a vendored module with no new framework.
4. **Auth is not a blocker today.** WintEHR's `/fhir` is open in training
   mode, so a backend-to-backend FHIR read needs no token.
5. **Same origin removes the cross-origin problems.** Serving Patient4D under
   `/patient4d/` on the WintEHR origin means no CORS for the iframe, no
   third-party storage restrictions, and WintEHR's `X-Frame-Options:
   SAMEORIGIN` in production is satisfied.

## Options compared

Scores are relative for this project: ++ strong, + good, 0 neutral, - weak, -- poor.

| Criterion | A native module (vendored) | **B standalone + launcher (chosen)** | C SMART on FHIR app | D microfrontend / module federation | E direct in WintEHR |
|---|---|---|---|---|---|
| Hackathon speed | - | ++ | - | -- | 0 |
| Five independent developers | - | ++ | ++ | 0 | -- |
| Minimal change to WintEHR core | 0 | ++ | - | -- | -- |
| Patient / encounter context | ++ | + | ++ | + | ++ |
| FHIR interoperability | + | + | ++ | + | + |
| Imaging access | + | + | + | + | + |
| Auth | ++ | + (open FHIR today) | ++ (once wired) | 0 | ++ |
| User experience | ++ | + (tab + iframe) | 0 (redirect flow) | ++ | ++ |
| Ease of testing | - | ++ | + | - | - |
| Independent deployment | -- | ++ | ++ | + | -- |
| Long-term extensibility | 0 | + | ++ | + | - |
| Portability to other EHRs | -- | + (adapter swap) | ++ | -- | -- |
| Dependency management | -- | ++ | ++ | - | -- |
| Operational complexity | + | + (one more app) | 0 | -- | ++ |
| Clinical data security | 0 | 0 | ++ | 0 | 0 |

Why each alternative was not chosen:

- **A, native module.** Works mechanically (WintEHR round-tripped its
  flowsheets module this way) but pulls the 3D stack into WintEHR's bundle
  and makes every developer depend on WintEHR's build, lint rules and
  JavaScript conventions.
- **C, SMART app, now.** The authorization server is live, but the chart has
  no launch control, the consent step returns JSON, and enforcement is off.
  Wiring that is real WintEHR work with no visible demo benefit. It is the
  right second step, not the first.
- **D, module federation.** WintEHR has no federation runtime, shares no
  singleton dependencies and builds with Vite. This adds the most moving
  parts for the least gain.
- **E, direct integration.** Fastest for one developer, slowest for five:
  one build, one lint ratchet, one test suite, constant merge contention.

## What changes in WintEHR

All on branch `feat/patient4d-launch-poc`; nothing else in WintEHR is touched.

| Change | File | Kind |
|---|---|---|
| Accent hue `patient4d` | `frontend/src/themes/categoricalAccents.js` | 1 line, required by the module tests |
| Dev proxy route `/patient4d` -> `PATIENT4D_URL` | `frontend/vite.config.js` | 1 route |
| Forward `PATIENT4D_URL` to the dev frontend container | `docker-compose.yml` | 1 line |
| Module composition | `wintehr.modules.json`, vendored `frontend/src/modules/patient4d/`, generated registries | produced by `scripts/sync-modules.py` |
| Documentation | `docs/MODULES.md`, `docs/CONFIGURATION.md`, `.env.example` | text |

Not done, needed only for a production-style deployment: a `/patient4d/`
location in `deploy/nginx-prod.conf.template` and `frontend/nginx-default.conf`.

No backend code changes. No new WintEHR extension framework: the module
platform is sufficient.

## How the two systems talk

```
WintEHR chart (browser)                    Patient4D
  Patient4D tab  ── iframe ──────────────▶ web app   /patient4d/?patient=..&encounter=..
                                              │  /patient4d/api/*
                                              ▼
                                           API (FastAPI)
                                              │  EHRAdapter (httpx)
WintEHR HAPI FHIR  ◀──── FHIR R4 read ────────┘
```

- **Patient context:** ids in the launch URL, resolved by `GET /api/context`,
  which checks the patient exists and returns a link back to the chart.
- **Patient switch:** WintEHR re-renders the iframe with a new URL; Patient4D
  restarts its workspace state for the new patient.
- **Auth:** none between the apps today. `WintEHRAdapter` already accepts a
  bearer token for the day WintEHR enforces one.
- **Back-navigation:** "Back to WintEHR chart" and "Open chart in WintEHR" on
  evidence, both using `P4D_WINTEHR_UI_URL`.
- **No writes:** Patient4D never writes clinical data to WintEHR. The only
  write path is the seed tool for the synthetic demo patient.

## Tradeoffs accepted

- **An iframe, not a native tab.** Theme, focus and keyboard handling are
  separate, and deep links into Patient4D are not reflected in the WintEHR
  URL. Acceptable for a demo; "open in a new window" is one click.
- **Launch by URL is not a security boundary.** Anyone who can reach
  Patient4D can ask for any patient id. That matches WintEHR's own posture
  (open FHIR, demo auth) and is why both are synthetic-data-only.
- **A second deployable.** Two dev servers and one API process to start.
- **Derived state is recomputed, not stored.** Fine at demo scale; a cache
  comes later if needed.

## Longer-term architecture and migration

Target: Patient4D is a SMART on FHIR app, and WintEHR has a generic "apps"
surface in the chart instead of one module per app.

| Step | Change | Where |
|---|---|---|
| 1 (now) | URL launch + open FHIR | this repository |
| 2 | Register Patient4D as a SMART client (Command Center, Apps, as the `admin` user); add `launch` handling: `?iss=&launch=` -> authorize -> token with `patient` and `encounter` | `apps/web` launch route, `WintEHRAdapter` token |
| 3 | WintEHR: render the existing `SMARTAppLauncher` in the chart (a `patient-header` slot or a generic launcher tab) and give the consent step a page | WintEHR |
| 4 | WintEHR: turn on SMART enforcement for `/fhir` | WintEHR config |
| 5 | Other EHRs: a second `EHRAdapter`; the launcher module is WintEHR-specific and is simply not used | this repository |

Nothing in steps 2 to 5 changes the contracts, the state engine, the avatar
or the agent: they sit behind `EHRAdapter` and `PatientContext`.

If more external apps appear, the reusable piece worth extracting in WintEHR
is small: a chart tab that lists registered SMART apps and launches them. It
should be built when a second app needs it, in line with WintEHR's rule of
extracting seams from real consumers.
