"""RadLex as a custom OMOP vocabulary, generated from the concept map.

RadLex is not a standard OMOP vocabulary, so it is loaded the way OMOP
supports for site-defined vocabularies:

- concept_ids above 2,000,000,000; each RadLex term gets
  ``2,000,000,000 + <RID number>`` so the id is stable across regenerations
  (the vocabulary's own metadata concept is 2,000,000,000);
- every RadLex concept is non-standard (``standard_concept`` NULL);
- ``Maps to`` (and the reverse ``Mapped from``) links it to the standard SNOMED
  CT concept, looked up by SNOMED code in the CDM's own CONCEPT table, so the
  script never needs Athena concept_ids;
- only ``exact`` and ``broader`` mappings become ``Maps to`` (mapping to a
  broader SNOMED concept loses detail but stays true; ``narrower`` and
  ``related`` would not), and the RadLex concept takes the domain of its SNOMED
  target, or a default when there is none.

The SQL deletes any earlier RadLex load first, so running it again is safe.
It is plain SQL for PostgreSQL and SQL Server (and SQLite, used in tests).
"""

from __future__ import annotations

from p4d.terminology import ConceptMap

CUSTOM_ID_BASE = 2_000_000_000
VOCABULARY_ID = "RadLex"
MAPS_TO_TYPES = {"exact", "broader"}
CONCEPT_CLASS = {"finding": "Clinical Finding", "anatomy": "Body Structure"}
DEFAULT_DOMAIN = {"finding": "Observation", "anatomy": "Spec Anatomic Site"}
END_DATE = "2099-12-31"
CONCEPT_COLUMNS = (
    "concept_id, concept_name, domain_id, vocabulary_id, concept_class_id, standard_concept, "
    "concept_code, valid_start_date, valid_end_date, invalid_reason"
)
RELATIONSHIP_COLUMNS = "concept_id_1, concept_id_2, relationship_id, valid_start_date, valid_end_date, invalid_reason"


def _q(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _date(value: str) -> str:
    return f"CAST({_q(value)} AS DATE)"


def radlex_concept_id(rid: str) -> int:
    return CUSTOM_ID_BASE + int(rid.removeprefix("RID"))


def radlex_vocabulary_sql(concept_map: ConceptMap, radlex_version: str, schema: str | None = None) -> str:
    problems = concept_map.errors()
    if problems:
        raise ValueError("The concept map is invalid:\n" + "\n".join(problems))
    t = f"{schema}." if schema else ""

    # One OMOP concept per RID, even when several local concepts share it.
    terms: dict[str, dict[str, str]] = {}
    for row in concept_map.rows:
        rid = row["radlex_rid"].strip()
        if not rid:
            continue
        previous = terms.get(rid)
        if previous and (previous["snomed_code"], previous["mapping_type"]) != (row["snomed_code"], row["mapping_type"]):
            raise ValueError(
                f"{rid} is mapped differently for '{previous['concept']}' and '{row['concept']}'; "
                "one RadLex term needs one SNOMED mapping"
            )
        terms.setdefault(rid, row)

    out = [
        "-- RadLex custom vocabulary for OMOP, generated from packages/contracts/terminology/concept-map.csv",
        f"-- RadLex release: {radlex_version}. {len(terms)} RadLex concept(s).",
        "-- Requires the standard SNOMED vocabulary from Athena to be loaded already.",
        "",
        "-- Remove an earlier load",
        f"DELETE FROM {t}concept_relationship WHERE concept_id_1 IN (SELECT concept_id FROM {t}concept WHERE vocabulary_id = {_q(VOCABULARY_ID)})",
        f"  OR concept_id_2 IN (SELECT concept_id FROM {t}concept WHERE vocabulary_id = {_q(VOCABULARY_ID)});",
        f"DELETE FROM {t}vocabulary WHERE vocabulary_id = {_q(VOCABULARY_ID)};",
        f"DELETE FROM {t}concept WHERE vocabulary_id = {_q(VOCABULARY_ID)} OR concept_id = {CUSTOM_ID_BASE};",
        "",
        "-- The vocabulary and its metadata concept",
        f"INSERT INTO {t}concept ({CONCEPT_COLUMNS}) VALUES ({CUSTOM_ID_BASE}, 'RadLex', 'Metadata', 'Vocabulary', "
        f"'Vocabulary', NULL, 'OMOP generated', {_date('1970-01-01')}, {_date(END_DATE)}, NULL);",
        f"INSERT INTO {t}vocabulary (vocabulary_id, vocabulary_name, vocabulary_reference, vocabulary_version, vocabulary_concept_id)"
        f" VALUES ({_q(VOCABULARY_ID)}, 'RSNA RadLex', 'https://radlex.org', {_q(radlex_version)}, {CUSTOM_ID_BASE});",
    ]

    for rid, row in sorted(terms.items(), key=lambda item: radlex_concept_id(item[0])):
        concept_id = radlex_concept_id(rid)
        snomed = row["snomed_code"].strip()
        start = _date(row["reviewed_on"].strip())
        snomed_where = (
            f"FROM {t}concept s WHERE s.vocabulary_id = 'SNOMED' AND s.concept_code = {_q(snomed)} AND s.standard_concept = 'S'"
        )
        domain = _q(DEFAULT_DOMAIN[row["kind"]])
        if snomed:
            domain = f"COALESCE((SELECT s.domain_id {snomed_where}), {domain})"
        out += [
            "",
            f"-- {rid} {row['radlex_display']} (local concept: {row['kind']} {row['concept']}; mapping: {row['mapping_type']})",
            f"INSERT INTO {t}concept ({CONCEPT_COLUMNS}) SELECT {concept_id}, {_q(row['radlex_display'].strip()[:255])}, {domain}, "
            f"{_q(VOCABULARY_ID)}, {_q(CONCEPT_CLASS[row['kind']])}, NULL, {_q(rid)}, {start}, {_date(END_DATE)}, NULL;",
        ]
        if snomed and row["mapping_type"] in MAPS_TO_TYPES:
            out += [
                f"INSERT INTO {t}concept_relationship ({RELATIONSHIP_COLUMNS}) SELECT {concept_id}, s.concept_id, 'Maps to', "
                f"{start}, {_date(END_DATE)}, NULL {snomed_where};",
                f"INSERT INTO {t}concept_relationship ({RELATIONSHIP_COLUMNS}) SELECT s.concept_id, {concept_id}, 'Mapped from', "
                f"{start}, {_date(END_DATE)}, NULL {snomed_where};",
            ]

    out += [
        "",
        "-- Check after loading: RadLex concepts with no 'Maps to' (expected only for narrower/related/no SNOMED code,",
        "-- otherwise the SNOMED code is missing from this CDM or is not a standard concept):",
        f"-- SELECT c.concept_code, c.concept_name FROM {t}concept c WHERE c.vocabulary_id = 'RadLex' AND c.concept_id <> {CUSTOM_ID_BASE}",
        f"--   AND NOT EXISTS (SELECT 1 FROM {t}concept_relationship r WHERE r.concept_id_1 = c.concept_id AND r.relationship_id = 'Maps to');",
        "",
    ]
    return "\n".join(out)
