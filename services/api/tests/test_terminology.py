"""The concept map: complete for every concept the case uses, valid, and the only source of finding codes."""

from __future__ import annotations

import json

import pytest

from p4d import contracts
from p4d.anatomy import get_registry
from p4d.clinical_state import ReferenceCaseEngine
from p4d.imaging import FixtureImagingEngine
from p4d.settings import get_settings
from p4d.terminology import COLUMNS, ConceptMap, get_concept_map

from .conftest import FIXTURES, PATIENT, STEPS, load

SYSTEMS = json.loads((get_settings().contracts_dir / "terminology" / "code-systems.json").read_text())["systems"]
# Test-only placeholder codes: well-formed, deliberately not real concepts.
FAKE_SNOMED, FAKE_RID = "999999999999", "RID999999"


def row(concept: str, kind: str = "finding", **fields: str) -> dict[str, str]:
    base = {c: "" for c in COLUMNS}
    return {**base, "concept": concept, "kind": kind, "display": concept.replace("_", " "), "mapping_type": "unmapped", **fields}


def reviewed(concept: str, **fields: str) -> dict[str, str]:
    defaults = {
        "snomed_code": FAKE_SNOMED,
        "snomed_display": "Test concept",
        "mapping_type": "exact",
        "reviewed_by": "Test reviewer",
        "reviewed_on": "2026-11-30",
        "source_versions": "test",
    }
    return row(concept, **{**defaults, **fields})


def case_concepts() -> set[str]:
    case = load("cases/hf-001/case.json")
    concepts = {f["concept"] for e in case["events"] for f in e.get("findings", [])}
    concepts |= {r["finding"]["concept"] for r in case.get("inferences", [])}
    for path in (FIXTURES / "imaging").glob("*.evidence.json"):
        concepts |= {e["concept"] for e in json.loads(path.read_text())["evidence"]}
    return concepts


def test_committed_map_is_valid_and_covers_the_registry():
    assert get_concept_map().errors(get_registry().ids()) == []


def test_every_concept_the_case_uses_has_a_row():
    concept_map = get_concept_map()
    missing = sorted(c for c in case_concepts() if concept_map.get("finding", c) is None)
    assert missing == [], f"add these to packages/contracts/terminology/concept-map.csv: {missing}"


def test_unmapped_rows_produce_no_codes():
    concept_map = ConceptMap([row("pleural_effusion")], SYSTEMS)
    assert concept_map.codings("finding", "pleural_effusion") == []
    assert concept_map.codings("finding", "not_in_the_map") == []


def test_codings_are_snomed_first_with_system_uris():
    concept_map = ConceptMap([reviewed("pleural_effusion", radlex_rid=FAKE_RID, radlex_display="Test term")], SYSTEMS)
    assert concept_map.errors() == []
    assert concept_map.codings("finding", "pleural_effusion") == [
        {"system": "http://snomed.info/sct", "code": FAKE_SNOMED, "display": "Test concept"},
        {"system": SYSTEMS["radlex"]["uri"], "code": FAKE_RID, "display": "Test term"},
    ]


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (row("x", kind="drug"), "needs a concept and a kind"),
        (row("x", mapping_type="maybe"), "mapping_type 'maybe'"),
        (row("x", mapping_type="exact"), "needs at least one code"),
        (reviewed("x", mapping_type="unmapped"), "cannot be 'unmapped'"),
        (reviewed("x", reviewed_by=""), "codes need reviewed_by"),
        (reviewed("x", reviewed_on="30/11/2026"), "reviewed_on must be a date"),
        (reviewed("x", snomed_code="pleural-effusion"), "not a valid SNOMED CT code"),
        (reviewed("x", radlex_rid="34539"), "not a valid RadLex code"),
        (reviewed("x", loinc_code="10230-1", loinc_display=""), "needs its loinc_display"),
        (reviewed("x", snomed_code="", snomed_display="", radlex_rid=FAKE_RID, radlex_display="t"), "needs a SNOMED CT code"),
        (row("x", snomed_display="orphan display"), "snomed_display is set but snomed_code is empty"),
    ],
)
def test_invalid_rows_are_reported(bad, message):
    problems = ConceptMap([bad], SYSTEMS).errors()
    assert any(message in p for p in problems), problems


def test_duplicates_and_registry_drift_are_reported():
    problems = ConceptMap([row("heart", "anatomy"), row("heart", "anatomy"), row("spleen", "anatomy")], SYSTEMS).errors(["heart", "lung_left"])
    assert any("duplicate anatomy 'heart'" in p for p in problems)
    assert any("anatomy id 'lung_left' has no row" in p for p in problems)
    assert any("'spleen' is not in the anatomy registry" in p for p in problems)


async def test_engine_attaches_reviewed_codes_to_findings():
    rows = [row(c) for c in case_concepts()]
    rows = [reviewed("pleural_effusion") if r["concept"] == "pleural_effusion" else r for r in rows]
    engine = ReferenceCaseEngine(FIXTURES, FixtureImagingEngine(FIXTURES), get_registry(), ConceptMap(rows, SYSTEMS))
    state = await engine.build(PATIENT, STEPS)
    contracts.validate("PatientState", state)
    effusion = next(f for f in state["findings"] if f["concept"] == "pleural_effusion")
    assert effusion["codes"][0] == {"system": "http://snomed.info/sct", "code": FAKE_SNOMED, "display": "Test concept"}
    assert all("codes" not in f for f in state["findings"] if f["concept"] != "pleural_effusion")
