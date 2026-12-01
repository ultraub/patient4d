# Radiology report extraction and concept mapping

Turns radiology report text into structured findings with standard codes, for
OMOP (`NOTE_NLP`, then MI-CDM `Image_feature`) and for the patient state.

```
report text ─▶ 1 extract ─▶ 2 concept map? ─▶ 3 vocabulary candidates ─▶ 4 choose + check ─▶ 5 human review ─▶ concept-map.csv
               (Claude)      (reviewed codes)    (OMOP CDM, read-only)      (Claude + rules     (review.csv)
                                                                             + critic)
```

| Step | Status | Code |
|---|---|---|
| 1 Extract findings (term, local concept, anatomy, laterality, assertion, severity, change, measurement, verbatim quote) | built | `services/api/p4d/extraction/` |
| 2 Reuse reviewed codes from the concept map | built | `p4d/terminology.py` |
| 3 Search SNOMED (findings, anatomy) and LOINC (measurements) in the CDM; list matching RadElement CDEs for findings and measurements | built (word match) | `p4d/mapping_candidates.py`, `p4d/vocabulary_db.py`, `p4d/radelement.py` |
| 4 Model picks among the candidates (or suggests other phrasings, searched once more), then rule checks and a separate critic call | built | `p4d/mapping_choice.py` |
| 5 Reviewer decides in `review.csv`; accepted codes go to `concept-map.csv` | manual | |

## Run it

```bash
cd services/api && .venv/bin/pip install -e '.[dev,omop,extraction]'   # once
npm run omop:check                                    # read-only connection, vocabulary releases
npm run reports:extract                               # Claude + vocabulary search on the demo case's synthetic reports
npm run reports:extract -- --extractor gold           # no model: the hand-written answer key (fixtures/imaging)
npm run reports:extract -- --no-vocab                 # skip the vocabulary search (and step 4)
npm run reports:extract -- --no-choose                # steps 1-3 only
npm run reports:extract -- --no-radelement            # without RadElement CDEs
services/api/.venv/bin/python tools/choose_mappings.py data/mapping-runs/<run>   # step 4 on an earlier run
```

Output goes to `data/mapping-runs/<UTC time>/` (gitignored): `extractions.json`,
`candidates.json`, `proposals.json` (step 4), `review.csv`, `summary.json` (with precision/recall against
the answer key when the model extractor ran).

## RadElement CDEs

RadElement (RSNA/ACR common data elements) defines reporting items and their
allowed values (e.g. *Pleural effusions*: absent / present / indeterminate /
unknown). Very few elements carry SNOMED or RadLex codes, so CDEs are used as
**hints for meaning and allowed values, never as codes**:

- step 2 lists up to 3 matching elements per finding or measurement (not
  anatomy), ranked by match, fewest extra words, published status and
  RadElement download count;
- step 4 may pick one (`radelement_choice`) and searches RadElement again with
  its alternative phrasings (this is how "septal lines" reaches *Smooth
  interlobular septal thickening*);
- `review.csv` shows `radelement_proposed`, `radelement_values` and
  `radelement_candidates`; a reviewer records the accepted id in the concept
  map's `radelement_id` column.

The catalog comes from the public API (`api3.rsna.org/radelement/v1/elements`
and `/sets`, no key) and is cached in `data/radelement/` (gitignored, refreshed
after 30 days or with `--refresh-radelement`). RadElement's terms of use have
not been confirmed, so **no RadElement content is committed**; only reviewed
element ids are. Many findings appear in several sets, some built for a
specific procedure or disease (e.g. *Pneumothorax* in *Wedge Resection*):
choosing one preferred element per concept is a reviewer decision.

## Configuration

- **Model:** Claude Opus 5.5 with structured outputs; credentials from
  `ANTHROPIC_API_KEY` or an `ant auth login` profile. Server-side refusal
  fallback (`fallbacks: "default"`) is on; the model that answered is
  recorded as `extractor.servedBy`.
- **CDM:** `P4D_OMOP_*` in `.env`, password only in `~/.pgpass`. Sessions are
  read-only and checked; nothing is ever written to the CDM.

## Rules

- **Only synthetic reports go to an external model API.** The Claude extractor
  refuses any report not marked `synthetic: true` before making a request. Real
  reports need de-identification under an approved process, or a model in an
  approved environment.
- **The model never assigns codes.** It names the finding, may link it to a
  known local concept (from a fixed list), and quotes the report.
- **Every finding points at real text.** A finding whose quote is not in the
  report is dropped and reported; offsets are computed by Patient4D.
- **Anatomy and concepts come from fixed lists** (anatomy registry, concept map).
- **Step 4 picks only from listed candidates** (the answer schema enumerates
  them) and records negation separately from the code, as OMOP `NOTE_NLP` does.
  Status: `proposed` (rules passed, critic agreed, confidence not low),
  `needs_review`, `no_match` or `already_mapped`. Every status still goes to a
  person; `review.csv` shows the proposal but leaves the decision columns empty.
- **Candidates are not codes.** Only a reviewer's accepted choice, recorded in
  `concept-map.csv` with reviewer, date and releases, becomes a code.

## Known limits

- Candidate search is word matching over names and synonyms. Step 4 recovers
  many misses by suggesting standard phrasings, but a concept with no matching
  words at all can still be missed (embedding search is the planned fix).
- "Not assessed" statements about a structure (e.g. "pulmonary arteries not
  assessed") come out as findings and end as `no_match`; they should become
  anatomy marked not assessed.
- The answer key covers the findings the demo needs, not every negative
  statement in the reports, so "extra" findings are not all errors.
- RadLex is not in the CDM yet; RadLex candidates need the RSNA release file.

## Reports from FHIR, findings back to FHIR

The same pipeline runs against a patient's record on WintEHR instead of the
case files:

```bash
services/api/.venv/bin/python tools/extract_reports.py --fhir-base <fhir base> --patient p4d-clin-hf001 --write [--allow-remote]
```

Step 1 reads the patient's imaging `DiagnosticReport`s (the signed text in
`presentedForm`, the study from `imagingStudy`; only reports tagged `HTEST`
count as synthetic, and the Claude extractor refuses the rest). With
`--write`, each finding goes back as an `Observation` shaped like the
authored cases' finding Observations (`p4d/extraction/fhir.py`): category
imaging; the reviewed SNOMED code when the concept is mapped, else a code in
the Patient4D CodeSystem; body site from the registry; Present / Absent /
Suspected as the value, a measurement as `valueQuantity`; severity as a
component; the quote in `note` and its offsets in an extension;
`derivedFrom` the study and the report in a `report` extension (R4's
`derivedFrom` cannot name a DiagnosticReport). They are `status: preliminary`
and tagged `extracted`, with a `Device` for the extractor and a `Provenance`
(activity DERIVE, source = the report, "not reviewed") per report. Ids are
fixed, so re-running updates in place; the report itself is never edited.
Readers use `Observation?derived-from=ImagingStudy/<id>&_tag=extracted`.

Writing goes through `p4d/ehr/fhir_writer.py`, kept apart from the read
adapters so the copilot can never write.

## Findings back into the patient state

The FHIR state engine (`p4d/clinical_state/fhir_engine.py`) reads imaging
finding Observations, authored or extracted, through
`p4d/clinical_state/fhir_findings.py`: concept from the Patient4D code or the
reviewed SNOMED code, anatomy from the `anatomy-id` extensions or the body
site via the registry, assertion, severity, trajectory, measurement, and the
study. Extracted findings come back as `evidenceStatus: inferred` with a
document-span evidence entry (the quoted sentence and its report), so the
chart and the copilot can show the source and say the finding is
preliminary. Findings from a report's clinical-indication section
(`report-section: other`) are left out. Organ severity and supersession use
the rules shared with the curated-case engine (`p4d/clinical_state/rules.py`).

## Published to FHIR

`concept-map.csv` is also served by WintEHR's HAPI server, so the chart, the
copilot's FHIR reads and the OMOP sync resolve local concepts in one place:

```bash
services/api/.venv/bin/python tools/publish_terminology.py --fhir-base <fhir base> --apply [--allow-remote]
```

renders the CSV as a `CodeSystem` (`.../CodeSystem/concepts`: every finding
concept and anatomy id, with its kind) and a `ConceptMap`
(`.../ConceptMap/concepts-to-standard`: reviewed rows only, one group per
target system, the reviewed relationship as the FHIR equivalence; `no_match`
rows become `unmatched`, `unmapped` rows are absent). Re-running updates the
same two resources. HAPI then answers
`ConceptMap/$translate?url=<map>&system=<code system>&code=heart` with the
SNOMED code. The renderer is `p4d/fhir_terminology.py`; the CSV stays the
reviewed source and the resources are never edited on the server.

The 22 avatar structures carry SNOMED CT body-structure codes (anatomy rows,
`exact`), looked up by concept name in the OMOP SNOMED release and awaiting
clinical sign-off. `AnatomyRegistry.codings()` and `.by_code()` expose them,
which is the first step of placing coded clinical data on the avatar.
