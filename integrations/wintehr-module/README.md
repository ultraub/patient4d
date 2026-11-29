# WintEHR launcher module for Patient4D

A WintEHR external module (WintEHR `docs/MODULES.md`, "External modules").
It adds a **Patient4D** tab to the patient chart that embeds the Patient4D
app with `?patient=<id>&encounter=<id>`.

Compose it into a WintEHR checkout:

```bash
# in the WintEHR repo
cat > wintehr.modules.json <<'JSON'
{ "modules": [ { "key": "patient4d", "source": "../patient4d/integrations/wintehr-module" } ] }
JSON
python3 scripts/sync-modules.py
```

WintEHR needs two small edits of its own (both on the proof-of-concept branch
`feat/patient4d-launch-poc`): the `patient4d` accent in
`frontend/src/themes/categoricalAccents.js`, and a `/patient4d` route to the
Patient4D app in `frontend/vite.config.js`. See
`docs/architecture/03-wintehr-integration-plan.md` in this repository.

Rules this module follows: platform imports only from `../sdk`; no hardcoded
hosts (relative `/patient4d/` by default); four UI states.
