# Patient4D

An anatomical, longitudinal view of a patient that changes as imaging arrives,
with a clinical reasoning copilot that can explain findings, highlight anatomy
and say what is still unknown. Built for an RSNA hackathon on top of
[WintEHR](https://github.com/ultraub/WintEHR) as the EHR.


> **Synthetic data only.** The demo patient, reports and timeline are
> invented. The 3D shapes are schematic diagrams and placeholder meshes, and
> the copilot in this scaffold is a scripted mock, not an AI model. Never load
> real patient data: WintEHR is an educational system with demo-grade auth.

## Run it (no WintEHR needed)

Requires Node 20+ and Python 3.11+.

```bash
npm run setup        # npm install + Python venv (use PYTHON=python3.12 npm run setup if `python3` is older)
npm run dev          # API on :8010, web on http://localhost:5180
```

In a second terminal, run `npm run demo` and press space to add the chest
radiograph, the echo, the day-3 reassessment and the CT one at a time
(`r` resets, `q` quits), and watch the clinical
questions, the avatar and the copilot's answers change. Then ask
*"Why is this patient still hypoxic despite diuresis?"*.

| Command | What it does |
|---|---|
| `npm run dev:mock` | Web only, driven by committed fixtures. No backend at all, so `npm run demo` cannot advance it (it stays at the presentation). |
| `npm run check` | Everything CI runs: contracts, fixtures, types, lint, tests, build. |
| `npm run fixtures` | Regenerate derived fixtures after editing a case or imaging bundle. |
| `npm run contracts:generate` | Regenerate TypeScript types after editing the schema. |

Standalone harnesses, one per workstream (work with `dev` or `dev:mock`):
`/harness/avatar`, `/harness/clinical`, `/harness/imaging`, `/harness/copilot`.

## Run it inside WintEHR

Patient4D is also a WintEHR module. A WintEHR deployment opts in by listing
`integrations/wintehr-module` in its own `wintehr.modules.json`; the workspace
then appears as a native "Patient4D" tab in the patient chart, and nothing
from this repository is committed to WintEHR. Steps:
[docs/architecture/03-wintehr-integration-plan.md](docs/architecture/03-wintehr-integration-plan.md).

## Layout

```
packages/contracts/     JSON Schema (source of truth), generated TS types, validators, anatomy registry
fixtures/               synthetic case, imaging bundles, staged patient states, agent answers, error cases
services/api/p4d/       one FastAPI process: ehr/ clinical_state/ imaging/ agent/ + app.py
apps/web/src/           workspace/ avatar/ clinical/ imaging/ copilot/ timeline/ state/ data/ harness/
integrations/           Patient4D as a WintEHR module (composed by WintEHR's sync-modules.py)
tools/                  fixture generator, placeholder mesh writer, WintEHR seeder
docs/                   architecture decisions, five workstream briefs, demo script
```

## Where to start

| You want | Read |
|---|---|
| Who does what, and what to do first | [docs/TEAM-PLAN.md](docs/TEAM-PLAN.md) |
| How to test your part with no WintEHR | [docs/TESTING.md](docs/TESTING.md) |
| Rules and conventions for people and coding agents | [AGENTS.md](AGENTS.md) |
| Your full brief | [docs/workstreams/](docs/workstreams/) |
| Running inside WintEHR | [docs/architecture/03-wintehr-integration-plan.md](docs/architecture/03-wintehr-integration-plan.md) |
