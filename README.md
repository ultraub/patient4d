# Imaging Uncertainty Agent

**A side-panel AI agent for WintEHR that tells a clinician what is *not known* about a patient, and which order (usually imaging) would settle it, with every claim traced to FHIR resources.**

Built for the RSNA 2026 Hackathon as one part of a team patient visualization on top of [WintEHR](https://github.com/ultraub/WintEHR) (EHR data + imaging, missing scans, uncertainty, severity, and trajectory).

> ⚠️ Synthetic (Synthea) data only. Decision support for demonstration. Not a medical device. Do not use with real patient data.

---

## The problem

A radiologist or referring clinician opening a chart sees what *is* there: problems, labs, a list of studies. What's missing is the hard part, and it's what drives the next imaging decision:

- Surveillance imaging that is **overdue** for an active cancer
- Studies that were **acquired but never reported**, so the trend can't be read from the record
- Results that are **stale** or **contradict each other**
- **Problem and medication lists that disagree** with the notes or the labs, which changes which imaging interval applies

The record hides these gaps. This agent pulls them out, ranks them, explains why each one matters, and proposes the order that would close it. Clinicians can then ask follow-up questions in plain language, and every answer cites the exact FHIR resources it relied on.

## What it does

| Capability | How |
|---|---|
| **1. Pulls patient data from FHIR** | Async reads from the hosted WintEHR HAPI server: `Patient`, `Condition`, `Observation`, `ImagingStudy`, `DiagnosticReport`, `ServiceRequest`, `MedicationRequest`. Uses CDS Hooks prefetch when WintEHR sends it, a 5-minute cache, and an offline fixture as a fallback. |
| **2. Finds uncertainties** | A deterministic rules engine ([`agent/rules.py`](agent/rules.py)) emits findings with severity, an explanation, the clinical basis, and **evidence resource IDs**. |
| **3. Suggests actions that reduce uncertainty** | Imaging and lab gaps carry a **draft FHIR `ServiceRequest`** with a short rationale, linked to the condition (`reasonReference`) and the evidence (`supportingInfo`). |
| **4. Answers free-text questions with citations** | A Claude agent with read-only FHIR tools. Answers cite `[ResourceType/id]`, and the server **checks every citation** against the resources the agent was actually shown. |
| **Fits into WintEHR** | A **CDS Hooks 2.0** service (`patient-view` + `order-select`) that WintEHR registers by URL, with no changes to WintEHR's code. |
| **Feeds the team visualization** | `GET /api/patients/{id}/findings` returns findings, an uncertainty score, and structured facts (dates, intervals, value series) as JSON. |

## Demo patient: Ramiro Aragón (synthetic)

`Patient/a9344147-cb77-a8ab-0d8b-9660f8326705`: 62-year-old man with **stage 1 non-small-cell lung cancer** (2023), **chronic heart failure** (2025), and 42 imaging studies. Here's what the agent finds, as of 2026-11-30:

| Severity | Finding | Draft order |
|---|---|---|
| High | **LVEF unknown.** Last echo 2025-08-20 (15 months ago), and NT-proBNP has risen to 1,682 pg/mL since | Transthoracic echo |
| High | **41 of 42 imaging studies have no radiology report**, so lung-cancer trajectory can't be read from the record | (request formal read) |
| Moderate | **Restaging chest CT overdue.** Last CT 2026-04-25, past the 6-month surveillance interval | CT chest (same protocol as priors) |
| Moderate | NT-proBNP is stale (9 months) | NT-proBNP |
| Moderate | **NT-proBNP values conflict:** 464 → 1,513 pg/mL in 24 hours | |
| Moderate | **Chemo (cisplatin/paclitaxel) appears in the April note but has no MedicationRequest**, so whether therapy is ongoing is unclear | |
| Moderate | Active NSAID (naproxen, since 2011) alongside heart failure | |
| Low | Anemia is on the problem list, but recent hemoglobin is normal (14.4 / 16.1 / 14.8) | |

Ask *"Is his lung cancer stable?"* and the agent says plainly that **the record can't show it**. It explains why (unread CTs, an overdue restaging scan, unclear chemo status), drafts the CT order, and cites 5 verified resources.

---

## Architecture

```mermaid
flowchart LR
  subgraph WintEHR
    UI[Clinician workspace<br/>React]
    BE[WintEHR backend<br/>CDS orchestrator]
    FHIR[(HAPI FHIR R4)]
  end
  subgraph Agent["Imaging Uncertainty Agent (FastAPI)"]
    CDS[CDS Hooks 2.0<br/>patient-view / order-select]
    API[/findings JSON/]
    CHAT[/chat - SSE/]
    PANEL[Side panel<br/>/panel]
    RULES[Rules engine<br/>deterministic]
    LLM[Claude agent<br/>tool loop + citation check]
    FC[FHIR client<br/>prefetch · cache · fixture]
  end
  VIZ[Team visualization]

  UI -- hook call --> BE -- POST hook + prefetch --> CDS
  CDS --> RULES
  API --> RULES
  CHAT --> LLM --> RULES
  LLM -- search / read tools --> FC
  RULES --> FC -- read-only --> FHIR
  PANEL --> API & CHAT
  VIZ -- iframe / JSON --> PANEL & API
  CDS -- cards + draft ServiceRequests --> BE --> UI
```

**Key design decisions**

1. **Rules find the gaps, the LLM explains them.** Findings come from plain Python, so they are reproducible, unit-tested, and each one carries its evidence. Claude reasons and converses *over* those findings and the raw FHIR data, and never makes up a finding. CDS cards use only the rules engine (no LLM call), so the hook responds in milliseconds, well inside WintEHR's per-service timeout.
2. **Grounding is enforced, not just requested.** The server tracks every resource the agent was shown, from the patient summary and from each tool result. Each `[ResourceType/id]` in the answer is checked against that set. Verified citations become numbered source chips. Anything else is flagged **Unverified** in the UI. `propose_order` also drops references the agent never saw.
3. **Read-only by default.** The agent never writes to the FHIR server, which matters because the hosted WintEHR server is shared. Orders are `status: draft` ServiceRequests inside CDS `create` suggestions, and only a clinician accepting the card in WintEHR creates anything.
4. **Standards first.** CDS Hooks 2.0 (discovery, prefetch, cards, suggestions, `overrideReasons`, feedback), FHIR R4 resources, SNOMED CT and LOINC codes. The CT order reuses the **same SNOMED procedure code as the patient's prior studies** so the new study can be compared directly.
5. **The demo survives bad Wi-Fi.** The demo patient is saved in `fixtures/`. Set `OFFLINE_FIXTURES=1` to run with no FHIR network access, and if a live fetch fails the agent falls back to the fixture automatically.
6. **A hand-written tool loop on the Claude Messages API** (not a hosted agent). The FHIR tools run in-process next to the cached record, and the citation checker sees every tool result. Model: `claude-opus-5-5` with adaptive thinking at `low` effort for side-panel latency, plus server-side refusal fallback.

---

## Quick start

Requirements: Python 3.11+ and an Anthropic API key (needed for chat only; findings and CDS work without one).

```bash
git clone <this repo> && cd rsna-agent
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # then set ANTHROPIC_API_KEY=... (.env is gitignored)
.venv/bin/uvicorn agent.main:app --port 8100 --reload
```

Open **http://localhost:8100/** to go straight to the side panel for the demo patient. Use `/panel?patient=<id>` for any other patient.

Offline (no FHIR network):

```bash
OFFLINE_FIXTURES=1 .venv/bin/uvicorn agent.main:app --port 8100
```

Snapshot another patient for offline use:

```bash
.venv/bin/python scripts/snapshot_patient.py <patient-id>
```

### Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | (required for chat) | Claude API key. Loaded with python-dotenv. Never committed. |
| `FHIR_BASE_URL` | `https://wintehr.eastus2.cloudapp.azure.com/fhir` | FHIR server. CDS requests can override it with `fhirServer`. |
| `CLAUDE_MODEL` | `claude-opus-5-5` | Chat model |
| `CLAUDE_EFFORT` | `low` | `low` / `medium` / `high`: trades answer depth against latency |
| `OFFLINE_FIXTURES` | `0` | `1` = read only from `fixtures/` |
| `PUBLIC_BASE_URL` | `http://localhost:8100` | Used in card links back to the panel |
| `AS_OF_DATE` | today | Pin "now" (YYYY-MM-DD) for reproducible demos |
| `CACHE_TTL_SECONDS` / `MAX_OBSERVATIONS` | `300` / `1500` | Record cache and Observation cap |

---

## API

| Method | Path | Description |
|---|---|---|
| GET | `/cds-services` | CDS Hooks discovery (2 services, with prefetch templates) |
| POST | `/cds-services/imaging-uncertainty-patient-view` | `patient-view` hook → one card per finding, plus draft-order suggestions |
| POST | `/cds-services/imaging-uncertainty-order-select` | `order-select` hook → checks the clinician's draft imaging orders |
| POST | `/cds-services/{id}/feedback` | CDS feedback (accepted / overridden), logged |
| GET | `/api/patients/{id}/findings` | Findings + uncertainty score + structured facts (JSON, for the visualization) |
| POST | `/api/chat` | `{patientId, question, history}` → Server-Sent Events: `status`, `tool`, `answer` (text, verified `citations`, `invalid_citations`, draft `orders`), `error` |
| GET | `/panel?patient={id}` | Side panel UI that can be embedded in an iframe |
| GET | `/docs` | OpenAPI / Swagger |

### order-select logic

For each selected draft imaging `ServiceRequest` (matched by code, or by text such as "CT chest"):

1. **Duplicate check:** the same exam was done recently (CT chest ≤ 30 days, echo ≤ 90, CXR ≤ 7, mammogram ≤ 180) → warning that cites the prior study.
2. **Contrast safety:** a contrast CT with no creatinine/eGFR in the last 90 days → warning plus a draft BMP.
3. **Uncertainty reduction:** if the order closes an open finding → an info card saying so.
4. **Missed gaps:** high-severity imaging gaps not covered by the current order set → "Also consider" with a draft order.

---

## The rules (and their basis)

The intervals are simplified heuristics for a demo, loosely based on the guidance listed. They are **not** validated clinical rules.

| Rule | Fires when | Suggested action | Basis |
|---|---|---|---|
| Oncology surveillance CT | Active lung cancer and no chest CT within the interval (3 months on systemic therapy, 6 months in surveillance) | CT chest, same protocol as priors | NCCN NSCLC surveillance; RECIST restaging cadence |
| Unread imaging | ImagingStudies with no linked or same-day radiology DiagnosticReport | Formal read compared with the earliest prior | ACR: every exam needs a final report |
| Heart failure echo | Active HF and (no echo, or echo older than 12 months, older than 6 months on cardiotoxic therapy, or NT-proBNP > 900 since the last echo) | Transthoracic echo | 2022 AHA/ACC/HFSA HF; 2022 ESC cardio-oncology |
| Stale monitoring lab | HF → NT-proBNP, diabetes → A1c, anemia → hemoglobin, CKD → creatinine, none in the last 6 months | Matching lab | Common monitoring intervals |
| Conflicting results | Same analyte (NT-proBNP, BNP, creatinine, hemoglobin, potassium) varies ≥ 2× within 7 days | Repeat under consistent conditions | |
| Problem list vs. labs | Active anemia but the last ≥ 2 hemoglobin values are normal | Review the problem list | |
| Medication discrepancy | Meds in the latest note's medication list with no active MedicationRequest; active NSAID with HF | Reconcile | AHA/ACC/HFSA 2022 (NSAIDs: Class III, Harm) |

Every finding links to the resources that support it, and the tests check that each of those resources exists in the record.

**Uncertainty score:** `100 × (1 − e^(−Σw/15))` with weights high 3, moderate 2, low 1. It rises with each finding but never maxes out. It's a single number the team visualization can show next to severity and trajectory.

---

## Using it with WintEHR

1. Make the service reachable from WintEHR. Locally, run it next to WintEHR's Docker stack. For the hosted instance, expose it with a tunnel, for example `cloudflared tunnel --url http://localhost:8100`, and set `PUBLIC_BASE_URL` to the tunnel URL.
2. Register both hooks. This uses WintEHR's batch endpoint `POST /api/external-services/register/cds-hooks/batch`. It's a dry run unless you add `--send`:
   ```bash
   .venv/bin/python scripts/register_wintehr.py --wintehr http://localhost:8000 --public-url https://<tunnel> --send
   ```
   You can also register the discovery URL `https://<tunnel>/cds-services` through WintEHR's CDS / External Services UI.
3. Open a patient in WintEHR. The `patient-view` cards appear in the chart. Accept a suggestion to create the draft order. Each card links to the full side panel.

**Embedding in the team visualization:**
`<iframe src="http://localhost:8100/panel?patient=<id>" style="width:420px;height:100%;border:0"></iframe>`. You can also call `/api/patients/{id}/findings` and draw the findings and scores yourself. CORS is open.

---

## Testing

```bash
.venv/bin/pytest -q
```

There are 13 offline tests. They use the saved fixture with a pinned date and make no network or LLM calls. They cover:
- the expected findings for the demo patient
- every evidence ID resolving to a real resource
- findings clearing when the data changes (a recent CT, a new echo)
- the CDS discovery, card, and suggestion structure
- the prefetch path
- order-select duplicate, contrast, and missed-gap logic
- the **citation checker** rejecting resources that are unseen or made up
- `propose_order` dropping references the agent never saw

---

## Project layout

```
agent/
  main.py        FastAPI app and routes
  config.py      env config (python-dotenv)
  fhir.py        FHIR client: paged async search, prefetch, cache, fixtures
  rules.py       uncertainty rules → Finding (evidence, severity, draft order)
  orders.py      orderable catalog (SNOMED/LOINC) + draft ServiceRequest builder
  cds.py         CDS Hooks 2.0: discovery, patient-view, order-select, feedback
  chat.py        Claude tool loop, FHIR tools, citation verification
  static/panel.html   side panel (vanilla JS, no build step)
fixtures/        saved FHIR bundle for the demo patient
scripts/         snapshot_patient.py, register_wintehr.py
tests/           offline pytest suite
```

(`WintEHR/` is a local reference checkout of the upstream repo and is gitignored.)

---

## Safety, limitations, and next steps

- **Synthetic data, advisory only.** No PHI handling. The agent frames suggestions as considerations for the clinician and doesn't diagnose.
- **The heuristics are simplified.** Real deployment would need clinically validated, versioned rules (for example CQL in WintEHR's CDS Studio), local protocol intervals, and governance.
- **The rules engine can't see report text inside images.** "Unread" means *no report in the FHIR record*. It doesn't mean the study was never read.
- **LLM answers can still be wrong** even with verified citations. The citation check proves *which* resources were used, not that the reasoning is correct. The UI shows sources so the clinician can check.
- **Prompt-injection posture:** clinical note text is treated as data (system prompt), the tools are read-only, and nothing is written without a clinician's action.
- **Next steps:**
  - pull DICOM study metadata or images from WintEHR's DICOMweb for "study exists but pixels missing" checks
  - tumor-size trajectory once structured measurements exist
  - SMART on FHIR launch for the panel
  - stream the answer tokens

## Acknowledgments

[WintEHR](https://github.com/ultraub/WintEHR) · [HL7 FHIR](http://hl7.org/fhir/) · [CDS Hooks](https://cds-hooks.org/) · [Synthea](https://synthea.mitre.org/) · [Anthropic Claude](https://www.anthropic.com/)
