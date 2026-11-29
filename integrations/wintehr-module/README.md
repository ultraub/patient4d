# Patient4D as a WintEHR module

This directory is a WintEHR external module (WintEHR `docs/MODULES.md`,
"External modules"). A WintEHR deployment that wants Patient4D lists this
directory in its untracked `wintehr.modules.json`; nothing here is committed
to WintEHR.

```
module.json              key, backend routers, files to leave out when composing
frontend/
  index.js               manifest: one chart tab, own accent, declared packages
  Patient4DTab.jsx       renders the Patient4D workspace for the chart patient
  package.json           every npm package this module adds to a WintEHR build
  app/      -> links to  apps/web/src/{workspace,avatar,clinical,copilot,imaging,timeline,state,data}
  contracts -> link to   packages/contracts
  __tests__/             runs in WintEHR's Vitest after composition
backend/
  router.py              /api/patient4d/* -> the Patient4D API process
  settings.py            module.patient4d.api_url (Command Center setting)
  tests/                 runs in WintEHR's pytest after composition
```

How to compose and run it: `docs/architecture/03-wintehr-integration-plan.md`.

Rules this module follows:

- Platform imports only from `../sdk`.
- Packages it adds are under `dependencies` in `frontend/package.json`;
  React, MUI and Emotion are `peerDependencies` (WintEHR refuses otherwise).
- `app/` and `contracts` are links, so the workspace has one source. Do not
  replace them with copies.
- No hardcoded hosts: the tab calls the relative `/api/patient4d`.
