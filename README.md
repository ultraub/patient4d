# Patient4D

**One contextual, longitudinal view of a patient, enriched with coded findings
extracted from reports, with an agent that helps a clinician navigate the
patient and the evidence behind it.**

Built for the RSNA 2026 Hackathon on top of
[WintEHR](https://github.com/ultraub/WintEHR), an open, standards-based
teaching EHR.

> **Synthetic data only.** Every patient, report and image here is invented.
> Decision support is for demonstration; this is not a medical device. Never
> load real patient data: WintEHR is an educational system with demo-grade auth.

## See it

Recorded in the Patient4D tab of a WintEHR chart, on the synthetic patient
Marcus Delane.

**One patient, three ways to read the anatomy.** Severity, trajectory and
uncertainty are layers over the same body. Selecting the heart lists what is
known about it, marked imaging-derived or inferred, and every item opens its
source in the record.

![Switching the avatar between severity, trajectory and uncertainty, then opening the source of a finding](docs/media/anatomy-layers.gif)

**Imaging in context.** Each study brings its structured findings and source
images beside the anatomy they concern: chest radiograph, echocardiogram, CT.

![Stepping through the chest radiograph, echocardiogram and CT](docs/media/imaging-studies.gif)

**The copilot.** It asks who is asking, then answers *"Why is this patient
still hypoxic despite diuresis?"* from the record: each statement is marked
established or plausible and links to its source, it says what the record
cannot show, and its suggestions are suggestions only.

![Asking the copilot why the patient is still hypoxic despite diuresis](docs/media/copilot.gif)

## Purpose

A patient's story is scattered across systems: structured data in the EHR,
images in the archive, and much of the clinical meaning locked in free-text
reports. Patient4D brings these together into a single view of the patient,
organised by anatomy and time, so that each piece of information is seen in
the context of the rest.

The project has three aims:

1. **Unify.** Break down the silos between the record, imaging and
   documentation, and present them as one coherent, longitudinal picture of
   the patient.
2. **Enrich.** Extract findings from reports and pair them with standard
   terminologies and discrete concepts, with human review and a traceable
   link to the source text. The same findings then serve care at the bedside
   and research at scale, through FHIR and the OMOP common data model.
3. **Assist.** Provide an agent that helps clinicians navigate the patient,
   surfaces the evidence behind each statement, and separates what is
   established from what is uncertain, as a deliberate step toward
   trustworthy agentic support in clinical care.

## How we did it

| Aim | What we built | Where |
|---|---|---|
| Unify | **One shared patient state**, derived from FHIR and recomputed, that every panel reads: clinical questions, timeline, imaging and the 3D view. No panel keeps its own copy of clinical facts. | `packages/contracts/`, `services/api/p4d/clinical_state/` |
| Unify | **An anatomical avatar** on a licensed reference body. Structures are coloured by severity, show trajectory (worsening, improving, stable), and carry a badge counting the open questions about them. Not assessed is drawn differently from normal. | `apps/web/src/avatar/` |
| Unify | **A native tab in the WintEHR chart.** WintEHR stays the record of truth; a deployment opts in and nothing of ours is committed to WintEHR. Source images come from WintEHR's image archive. | `integrations/wintehr-module/`, `services/api/p4d/ehr/` |
| Enrich | **A report-to-findings pipeline**: extract each finding with its anatomy, side, assertion, severity, change and exact sentence; search SNOMED CT and LOINC for candidates; choose among them with rule checks and a critic; send every result to a reviewer. | `services/api/p4d/extraction/`, `docs/workstreams/report-mapping.md` |
| Enrich | **A reviewed concept map**, published to WintEHR's FHIR server as a `CodeSystem` and `ConceptMap`, so the chart, the agent and research exports resolve concepts in one place. | `packages/contracts/terminology/` |
| Enrich | **Findings written back as FHIR `Observation`s**, marked preliminary and extracted, linked to their study and report, with `Provenance`. From FHIR they flow into an OMOP CDM database (with the imaging extension, MI-CDM) through WintEHR's OMOP sync. | `services/api/p4d/extraction/fhir.py`, `services/api/p4d/ehr/fhir_writer.py` |
| Assist | **A clinical reasoning copilot** (Claude with tool calling) that answers from the patient state, cites evidence, separates established from plausible, names what is unknown, and tailors its answers to the clinician's role. | `services/api/p4d/agent/`, `apps/web/src/copilot/` |
| Assist | **The agent changes the view through data, not code.** It emits `VisualCommand` objects that are validated on the server and again in the browser. It can read; it cannot write to the record. | `services/api/p4d/agent/validation.py` |

```mermaid
flowchart LR
  subgraph WintEHR["WintEHR (record of truth)"]
    FHIR[(HAPI FHIR R4)]
    PACS[(Image archive<br/>DICOMweb)]
    OMOP[(OMOP CDM v5.4<br/>+ MI-CDM)]
    FHIR -- hourly sync --> OMOP
  end
  subgraph P4D["Patient4D"]
    STATE[Patient state<br/>by anatomy and time]
    VIEW[Avatar · clinical · timeline · imaging]
    AGENT[Copilot<br/>cited answers + view commands]
    EXTRACT[Report findings pipeline<br/>extract · map · review]
  end
  FHIR -- read --> STATE
  PACS -- images --> VIEW
  STATE --> VIEW
  STATE --> AGENT --> VIEW
  FHIR -- reports --> EXTRACT
  OMOP -- vocabulary, read-only --> EXTRACT
  EXTRACT -- coded findings + provenance --> FHIR
```

### The rules that keep it trustworthy

- **The model never assigns a code.** It names findings and picks among
  candidates found in the vocabulary. Only a reviewer's accepted choice
  becomes a code, recorded with reviewer, date and vocabulary release.
- **Every finding points at real text.** A finding whose quoted sentence is
  not in the report is dropped.
- **Extracted is not established.** Extracted findings are marked preliminary
  in FHIR and shown as inferred in the view, with their source sentence.
- **Unknown is not normal.** Structures that have not been assessed are drawn
  as such, and open questions are counted on the anatomy they concern.
- **Only synthetic reports go to an external model.** The extractor refuses
  any report not marked synthetic before making a request.
- **Everything mocked or placeholder is labelled on screen.**

## The example patient: Marcus Delane (synthetic)

A 64-year-old man with hypertension, type 2 diabetes and a 20 pack-year
smoking history, seen by his primary care physician for three weeks of
breathlessness, orthopnea, leg swelling and weight gain. The case
(`p4d-clin-hf001`) was authored by the team's clinical lead and is loaded
into WintEHR as ordinary FHIR resources, reports and images.

| When | What arrives | What changes in Patient4D |
|---|---|---|
| 2 Nov, clinic visit | History, exam, labs (NT-proBNP 6,840 pg/mL). No imaging yet | Suspected new heart failure. The cardiac structures are drawn as not assessed; the open questions sit on the heart and lungs |
| 2 Nov, later | Chest radiograph: cardiomegaly, interstitial edema, small bilateral effusions | Pulmonary congestion is characterised; the pleural spaces appear; left ventricular function is still open |
| 5 to 6 Nov | Echocardiogram: dilated left ventricle, ejection fraction 28%, moderate functional mitral regurgitation | New heart failure with reduced ejection fraction is established; the cause is still undetermined. Guideline therapy starts |
| 16 Nov, follow-up | Weight down 3.8 kg and edema improving, yet oxygen saturation is worse. CT pulmonary angiogram the same day | The trajectories diverge: congestion improving, oxygenation worsening. The CT explains why |

The question the case is built around: *"Why is this patient still hypoxic
despite diuresis?"* The copilot answers from the evidence at the selected
point in time, cites it, and says what the record still cannot show.

A second clinician-authored case, Eleanor Bennett (`p4d-clin-hf002`,
heart failure with preserved ejection fraction confirmed by exercise right
heart catheterisation), is built the same way; its clinical review is
pending. Each case is generated from one source file into a FHIR bundle,
patient-state fixtures, OMOP rows, DICOM manifests and the reports and notes,
all sharing the same ids. See
[synthetic-cases/README.md](synthetic-cases/README.md).

## Run it (no WintEHR needed)

Requires Node 20+ and Python 3.11+.

```bash
npm run setup        # npm install + Python venv (use PYTHON=python3.12 npm run setup if `python3` is older)
npm run dev          # API on :8010, web on http://localhost:5180
```

In a second terminal, run `npm run demo` and press space to add the chest
radiograph, the echo, the reassessment and the CT one at a time
(`r` resets, `q` quits). Standalone, this drives the scaffold version of the
same story (patient `p4d-hf-001`, committed fixtures); Marcus Delane's full
record is the one loaded into WintEHR. The walkthrough is in
[docs/demo/demo-script.md](docs/demo/demo-script.md).

The copilot runs as a scripted, labelled mock by default. Set
`P4D_AGENT_MODE=llm` and `ANTHROPIC_API_KEY` in an untracked `.env` to use
the Claude agent; if the model is unavailable it falls back to the mock.

| Command | What it does |
|---|---|
| `npm run dev:mock` | Web only, driven by committed fixtures. No backend, so `npm run demo` cannot advance it. |
| `npm run check` | Everything CI runs: contracts, fixtures, types, lint, tests, build. |
| `npm run fixtures` | Regenerate derived fixtures after editing a case or imaging bundle. |
| `npm run contracts:generate` | Regenerate TypeScript types after editing the schema. |
| `npm run reports:extract` | Run the report findings pipeline on the case's synthetic reports. |
| `npm run omop:check` | Check the read-only connection to the OMOP vocabulary. |

Standalone pages, one per workstream (work with `dev` or `dev:mock`):
`/harness/avatar`, `/harness/clinical`, `/harness/imaging`, `/harness/copilot`.

## Run it inside WintEHR

Patient4D is also a WintEHR module. A WintEHR deployment opts in by listing
`integrations/wintehr-module` in its own `wintehr.modules.json`; the workspace
then appears as a native "Patient4D" tab in the patient chart. Steps and what
has been verified on a running server:
[docs/architecture/03-wintehr-integration-plan.md](docs/architecture/03-wintehr-integration-plan.md).

## Standards used

FHIR R4 (`Observation`, `DiagnosticReport`, `ImagingStudy`, `Provenance`,
`CodeSystem`, `ConceptMap`) · DICOM and DICOMweb · SNOMED CT · LOINC ·
RadElement common data elements (as hints for meaning and allowed values) ·
OMOP CDM v5.4 with the medical imaging extension (MI-CDM).

## Layout

```
packages/contracts/     JSON Schema (source of truth), generated TS types, validators, anatomy registry, concept map
fixtures/               scaffold case (the standalone demo), imaging bundles, staged patient states, agent answers, error cases
synthetic-cases/        clinician-authored cases and the generator for their FHIR, OMOP, DICOM and documents
services/api/p4d/       one FastAPI process: ehr/ clinical_state/ imaging/ agent/ extraction/ + app.py
apps/web/src/           workspace/ avatar/ clinical/ imaging/ copilot/ timeline/ state/ data/ harness/
integrations/           Patient4D as a WintEHR module (composed by WintEHR's sync-modules.py)
tools/                  fixture generator, report extraction, terminology publishing, WintEHR seeder
docs/                   architecture decisions, workstream briefs, demo script
```

## Where to start

| You want | Read |
|---|---|
| Who does what | [docs/TEAM-PLAN.md](docs/TEAM-PLAN.md) |
| How to test your part with no WintEHR | [docs/TESTING.md](docs/TESTING.md) |
| Rules and conventions for people and coding agents | [AGENTS.md](AGENTS.md) |
| How reports become coded findings | [docs/workstreams/report-mapping.md](docs/workstreams/report-mapping.md) |
| Running inside WintEHR | [docs/architecture/03-wintehr-integration-plan.md](docs/architecture/03-wintehr-integration-plan.md) |
| How to contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Limits and what comes next

- **Research tables are partly filled.** Coded findings reach OMOP's clinical
  tables and imaging studies reach MI-CDM's `image_occurrence`. The tables
  designed for report findings and image-derived features (`note_nlp`,
  `image_feature`) are not populated yet.
- **Findings come from report text, not from pixels.** Nothing here reads an
  image.
- **Review is manual.** Every proposed code waits for a person, by design;
  the concept map is small and still awaiting clinical sign-off in places.
- **Candidate search is word matching.** A concept that shares no words with
  the report phrasing can be missed; embedding search is the planned fix.
- **Model answers can be wrong even when cited.** Citations show which
  evidence was used, not that the reasoning is correct. The view shows the
  source so a clinician can check.
- **Demo-grade platform.** One shared demo session per patient, synthetic
  images, and WintEHR's training authentication.

## Acknowledgments

[WintEHR](https://github.com/ultraub/WintEHR) · [HL7 FHIR](http://hl7.org/fhir/) ·
[OHDSI OMOP CDM](https://ohdsi.github.io/CommonDataModel/) ·
[HuBMAP Human Reference Atlas](https://humanatlas.io/) (reference body models) ·
[RadElement](https://www.radelement.org/) · [Anthropic Claude](https://www.anthropic.com/)
