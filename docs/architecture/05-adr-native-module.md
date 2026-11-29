# ADR 002: Patient4D is a native WintEHR module, composed from this repository

Status: accepted 2026-11-29. Supersedes the launch mechanism of ADR 001
(`02-adr-extension-architecture.md`); its analysis of the options and of
WintEHR still stands.

## Decision

Patient4D stays in its own repository and is included in a WintEHR
deployment as a real module: the workspace renders inside WintEHR's own
React tree as a chart tab, not in an iframe. A deployment opts in by listing
the module in its untracked `wintehr.modules.json`; nothing about Patient4D
is committed to WintEHR.

The same source is still a standalone app (`npm run dev`), which is how the
five workstreams develop.

## What changed since ADR 001

ADR 001 rejected a native module for two reasons: WintEHR's composition
copied source but not dependencies, and every developer would be tied to
WintEHR's build. The first is now fixed in WintEHR; the second does not
apply because the standalone app remains the development environment.

WintEHR branch `feat/module-dependencies` (platform changes only):

| Capability | Before | Now |
|---|---|---|
| A module's npm packages | someone edits WintEHR's `package.json` | the module declares them in its own `package.json`; npm resolves platform and modules in one workspace tree |
| Host-owned libraries (React, MUI, Emotion, router) | unstated | must be `peerDependencies`; composition refuses otherwise, and CI fails on a second copy |
| Composing a module | modifies tracked files | writes only untracked files; `git status` stays clean |
| Module in a subdirectory of an app repository | not supported | `git+<url>@<ref>#subdirectory=<path>` |
| Module accent colour | edit WintEHR's theme | declared in the manifest |
| SDK boundary | JavaScript only, depth-limited pattern | every module, TypeScript included, any depth |
| House lint and design ratchet | applied to vendored code | not applied to composed modules |
| Lockfile | one tracked file | platform lock stays as committed; a composition keeps its own |

## How it fits together

```
patient4d repository                                  WintEHR deployment (opt-in)
  apps/web/src/{workspace,avatar,...}  ◀─ links ─┐
  packages/contracts                   ◀─ link ──┤
  integrations/wintehr-module/                   │    wintehr.modules.json   (untracked)
    module.json                                  │      └ scripts/sync-modules.py
    frontend/  index.js  Patient4DTab.jsx        │           copies, following the links
               package.json  app/ ───────────────┘    frontend/src/modules/patient4d/   (untracked)
               contracts ─────────────────────────    backend/api/patient4d/            (untracked)
    backend/   router.py  settings.py
```

- **Frontend half.** `Patient4DTab.jsx` renders `<WorkspacePage>` with the
  chart's patient and encounter. `package.json` declares what the module
  adds: three.js, React Three Fiber, drei, zustand and the contracts package.
- **Backend half.** A thin router at `/api/patient4d/*` forwards to the
  Patient4D API process, whose address is the module setting
  `module.patient4d.api_url` (Command Center, or `PATIENT4D_API_URL`). The
  browser only talks to the WintEHR origin, so no proxy route or CORS setup
  is needed in WintEHR.
- **Host-agnostic workspace.** `WorkspacePage` takes patient, encounter and
  height as props and gets its data through a registered `DataSource`; it
  imports no router and no concrete data implementation.

## Tradeoffs accepted

- **The Patient4D API is still a separate process.** The module's backend
  half is a proxy, so a deployment runs one more service. Moving the Python
  logic in-process would mean packaging `p4d` with its fixtures and schema,
  and using WintEHR's FHIR client; not needed for the hackathon.
- **The proxy is open**, like WintEHR's `/fhir` in training mode. Its
  upstream is a single admin-set address, never taken from a request.
- **Source links.** `integrations/wintehr-module/frontend/app/*` and
  `contracts` are symlinks into this repository, so there is one copy of the
  code. This needs a filesystem with symlinks (macOS, Linux, Docker; on
  Windows, git must be configured for them).
- **The module ships TypeScript into a JavaScript host.** WintEHR's Vite
  build compiles it but does not type-check it; this repository's CI does.
- **Bundle size.** The tab is its own lazily loaded chunk, about 1.2 MB
  (340 kB gzipped), mostly three.js. It is fetched only when the tab opens.

## Verified, and not

Verified on 2026-11-29 against WintEHR `feat/module-dependencies`, with
Patient4D composed from this repository:

- WintEHR's production Vite build, with the tab as its own chunk.
- WintEHR's full frontend suite (804 tests), including a test that renders
  the real workspace through the module tab.
- WintEHR's composition, registration and router tests, and this module's
  backend tests, in WintEHR's pytest.
- The workspace rendering in a browser from WintEHR's own dev server (one
  React, WintEHR's MUI), including the 3D avatar.
- One finding fixed on the way: re-composing deleted a package npm had
  installed inside the module, which broke the build. Composition now keeps
  it and the dependency check detects that state.

Verified later the same day on a running WintEHR development server
(production profile): the Docker images build with the module composed, the
tab renders in a logged-in chart, and the backend proxy reaches the
Patient4D API on every worker. The full table is in
`03-wintehr-integration-plan.md`.
