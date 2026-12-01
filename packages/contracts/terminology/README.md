# Terminology

Standard codes for Patient4D concepts. One file maps every local concept key
to standard codes; the backend and the OMOP export both read it.

| Code system | Used for | In OMOP |
|---|---|---|
| **SNOMED CT** | Primary code for every finding and anatomical structure | Standard vocabulary: goes in `*_concept_id` |
| **RadLex** | Radiology detail, kept alongside SNOMED | Custom non-standard vocabulary (`tools/build_omop_radlex_vocab.py`), `Maps to` SNOMED; goes in `*_source_concept_id` / `*_source_value` |
| **RadElement** | Structured report elements and their values | Kept in the map; not loaded into OMOP |
| **LOINC** | Anything with a number (measurements) and imaging procedures | Standard vocabulary |

Vital signs and lab values already carry their LOINC code in
`fixtures/cases/<case>/case.json`; this map covers **findings** and **anatomy**.

## Files

- `concept-map.csv`: one row per local concept (`kind` = `finding` or
  `anatomy`). Edit it in a spreadsheet; keep the columns as they are.
- `code-systems.json`: the system URI used in FHIR-style `Coding`s and the
  OMOP vocabulary for each system. The RadLex and RadElement URIs are marked
  `uriVerified: false`: confirm them against HL7 Terminology before exchanging
  data with another system.

## Columns

| Column | Meaning |
|---|---|
| `concept`, `kind`, `display` | The local key (finding concept or anatomy registry id) and a generic name |
| `snomed_code`, `snomed_display` | SNOMED CT concept id and its preferred term |
| `radlex_rid`, `radlex_display` | RadLex id (`RID…`) and its preferred name |
| `radelement_id`, `radelement_display` | RadElement element or set id (`RDE…` / `RDES…`) and its name |
| `loinc_code`, `loinc_display` | LOINC code (`NNNNN-N`) and its name, for measurement or procedure concepts |
| `mapping_type` | How the SNOMED code relates to the local concept: `exact`, `broader` (SNOMED is more general), `narrower`, `related`, `no_match` (reviewed, nothing fits) or `unmapped` (not reviewed yet) |
| `reviewed_by`, `reviewed_on`, `source_versions` | Who checked the codes, when (YYYY-MM-DD), and against which releases (e.g. `SNOMED CT US 2026-09; RadLex 4.2`) |
| `notes` | Anything a later reviewer should know |

## Rules (checked by `npm run check`)

- **Never guess a code.** Look every code up in the official browser
  (SNOMED CT browser or OHDSI Athena, RadLex browser, RadElement.org, LOINC
  search) and fill in its display name exactly as published.
- A coded finding must have a SNOMED CT code; RadLex, RadElement and LOINC are
  optional alongside it.
- Any row with codes needs `reviewed_by`, `reviewed_on` and `source_versions`,
  and a `mapping_type` other than `unmapped` / `no_match`.
- Every finding concept used by the case and the imaging bundles, and every
  anatomy registry id, has a row.
- Codes reach the patient state only from this file: the state engine adds
  them to each finding as `codes` (SNOMED first). Unmapped concepts get none.

After editing, run `npm run fixtures` (states that use a newly coded concept
change) and `npm run check`.

## Loading RadLex into OMOP

```bash
services/api/.venv/bin/python tools/build_omop_radlex_vocab.py --radlex-version 4.2 --schema cdm --out radlex.sql
```

The SQL needs the Athena SNOMED vocabulary already in the CDM. It gives each
RadLex term the stable id `2,000,000,000 + RID number`, makes it non-standard,
and adds `Maps to` / `Mapped from` to the SNOMED concept for `exact` and
`broader` mappings only. Running it again replaces the earlier load. Details:
`services/api/p4d/omop_vocabulary.py`.
