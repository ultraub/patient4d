"""The RadLex custom-vocabulary SQL, run against a minimal OMOP vocabulary schema in SQLite."""

from __future__ import annotations

import sqlite3

import pytest

from p4d.omop_vocabulary import CUSTOM_ID_BASE, radlex_vocabulary_sql
from p4d.terminology import ConceptMap, get_concept_map

from .test_terminology import FAKE_SNOMED, SYSTEMS, reviewed, row

# Test-only SNOMED concept standing in for an Athena load; not a real concept.
SNOMED_CONCEPT_ID = 4_000_001


def cdm() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.executescript(
        """
        CREATE TABLE concept (concept_id INTEGER PRIMARY KEY, concept_name TEXT, domain_id TEXT, vocabulary_id TEXT,
          concept_class_id TEXT, standard_concept TEXT, concept_code TEXT, valid_start_date DATE, valid_end_date DATE,
          invalid_reason TEXT);
        CREATE TABLE vocabulary (vocabulary_id TEXT PRIMARY KEY, vocabulary_name TEXT, vocabulary_reference TEXT,
          vocabulary_version TEXT, vocabulary_concept_id INTEGER);
        CREATE TABLE concept_relationship (concept_id_1 INTEGER, concept_id_2 INTEGER, relationship_id TEXT,
          valid_start_date DATE, valid_end_date DATE, invalid_reason TEXT);
        """
    )
    db.execute(
        "INSERT INTO concept VALUES (?, 'Test SNOMED concept', 'Condition', 'SNOMED', 'Clinical Finding', 'S', ?, '1970-01-01', '2099-12-31', NULL)",
        (SNOMED_CONCEPT_ID, FAKE_SNOMED),
    )
    return db


def concept_map() -> ConceptMap:
    return ConceptMap(
        [
            # exact mapping: a RadLex concept that Maps to SNOMED and takes its domain
            reviewed("pleural_effusion", radlex_rid="RID101", radlex_display="Test effusion term"),
            # narrower mapping: concept is loaded, but no Maps to
            reviewed("heart", kind="anatomy", radlex_rid="RID202", radlex_display="Test heart term", mapping_type="narrower"),
            # SNOMED code not present in this CDM: default domain, no relationships
            reviewed("cardiomegaly", snomed_code="888888888888", radlex_rid="RID303", radlex_display="Test 'quoted' term"),
            # no RadLex code: nothing generated
            row("dyspnea"),
        ],
        SYSTEMS,
    )


def rows(db: sqlite3.Connection, sql: str) -> list[tuple]:
    return db.execute(sql).fetchall()


def test_load_creates_non_standard_concepts_mapped_to_snomed():
    db = cdm()
    db.executescript(radlex_vocabulary_sql(concept_map(), "test-release"))
    assert rows(db, "SELECT vocabulary_version, vocabulary_concept_id FROM vocabulary WHERE vocabulary_id = 'RadLex'") == [
        ("test-release", CUSTOM_ID_BASE)
    ]
    loaded = rows(
        db,
        "SELECT concept_id, concept_code, domain_id, concept_class_id, standard_concept, concept_name FROM concept "
        "WHERE vocabulary_id = 'RadLex' ORDER BY concept_id",
    )
    assert loaded == [
        (CUSTOM_ID_BASE + 101, "RID101", "Condition", "Clinical Finding", None, "Test effusion term"),
        (CUSTOM_ID_BASE + 202, "RID202", "Condition", "Body Structure", None, "Test heart term"),
        (CUSTOM_ID_BASE + 303, "RID303", "Observation", "Clinical Finding", None, "Test 'quoted' term"),
    ]
    assert sorted(rows(db, "SELECT concept_id_1, concept_id_2, relationship_id FROM concept_relationship")) == [
        (SNOMED_CONCEPT_ID, CUSTOM_ID_BASE + 101, "Mapped from"),
        (CUSTOM_ID_BASE + 101, SNOMED_CONCEPT_ID, "Maps to"),
    ]


def test_running_it_again_replaces_the_previous_load():
    db = cdm()
    sql = radlex_vocabulary_sql(concept_map(), "test-release")
    db.executescript(sql)
    db.executescript(sql)
    assert rows(db, "SELECT COUNT(*) FROM concept WHERE vocabulary_id = 'RadLex'") == [(3,)]
    assert rows(db, "SELECT COUNT(*) FROM concept_relationship") == [(2,)]
    assert rows(db, "SELECT COUNT(*) FROM concept WHERE vocabulary_id = 'SNOMED'") == [(1,)]


def test_schema_prefix():
    assert "INSERT INTO cdm.concept " in radlex_vocabulary_sql(concept_map(), "r", schema="cdm")


def test_one_rid_with_two_different_mappings_is_refused():
    conflicting = ConceptMap(
        [
            reviewed("pleural_effusion", radlex_rid="RID101", radlex_display="t"),
            reviewed("compressive_atelectasis", radlex_rid="RID101", radlex_display="t", mapping_type="broader"),
        ],
        SYSTEMS,
    )
    with pytest.raises(ValueError, match="RID101 is mapped differently"):
        radlex_vocabulary_sql(conflicting, "r")


def test_invalid_map_is_refused():
    with pytest.raises(ValueError, match="concept map is invalid"):
        radlex_vocabulary_sql(ConceptMap([row("x", mapping_type="exact")], SYSTEMS), "r")


def test_committed_map_generates_sql():
    # With no reviewed RadLex codes yet, the load is just the vocabulary itself.
    db = cdm()
    db.executescript(radlex_vocabulary_sql(get_concept_map(), "test-release"))
    assert rows(db, "SELECT COUNT(*) FROM vocabulary WHERE vocabulary_id = 'RadLex'") == [(1,)]
