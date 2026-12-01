from p4d.anatomy import get_registry
from p4d.fhir_terminology import CODESYSTEM_URL, CONCEPTMAP_URL, code_system, concept_map, transaction
from p4d.terminology import ConceptMap, get_concept_map

SNOMED = "http://snomed.info/sct"


def rows(*extra):
    base = [
        {"concept": "heart", "kind": "anatomy", "display": "Heart", "snomed_code": "80891009", "snomed_display": "Heart structure",
         "mapping_type": "exact", "reviewed_by": "r", "reviewed_on": "2026-12-01", "source_versions": "SNOMED 2024-09"},
        {"concept": "dyspnea", "kind": "finding", "display": "Dyspnea", "mapping_type": "unmapped"},
        {"concept": "odd_thing", "kind": "finding", "display": "Odd thing", "mapping_type": "no_match", "notes": "nothing fits"},
        {"concept": "effusion", "kind": "finding", "display": "Pleural effusion", "snomed_code": "60046008", "snomed_display": "Pleural effusion",
         "radlex_rid": "RID4872", "radlex_display": "pleural effusion", "mapping_type": "broader", "reviewed_by": "r",
         "reviewed_on": "2026-12-01", "source_versions": "x"},
    ]
    return ConceptMap([dict.fromkeys(get_concept_map().rows[0].keys(), "") | r for r in [*base, *extra]], get_concept_map().systems)


def test_code_system_lists_every_concept_with_its_kind():
    cs = code_system(rows())
    assert cs["url"] == CODESYSTEM_URL and cs["content"] == "complete" and cs["count"] == 4
    by = {c["code"]: c for c in cs["concept"]}
    assert by["heart"]["property"] == [{"code": "kind", "valueCode": "anatomy"}]
    assert by["dyspnea"]["display"] == "Dyspnea"


def test_concept_map_groups_by_target_system_with_fhir_equivalence():
    mp = concept_map(rows())
    assert mp["url"] == CONCEPTMAP_URL and mp["sourceUri"] == CODESYSTEM_URL
    groups = {g["target"]: g for g in mp["group"]}
    assert set(groups) == {SNOMED, "http://radlex.org"}
    snomed = {e["code"]: e["target"][0] for e in groups[SNOMED]["element"]}
    assert snomed["heart"]["code"] == "80891009" and snomed["heart"]["equivalence"] == "equivalent"
    assert snomed["effusion"]["equivalence"] == "wider"
    assert snomed["odd_thing"] == {"equivalence": "unmatched", "comment": "nothing fits"}
    assert "dyspnea" not in snomed  # not reviewed yet: no entry at all
    assert groups["http://radlex.org"]["element"][0]["target"][0]["code"] == "RID4872"


def test_transaction_puts_both_with_fixed_ids():
    b = transaction(rows())
    assert [e["request"] for e in b["entry"]] == [
        {"method": "PUT", "url": "CodeSystem/p4d-concepts"}, {"method": "PUT", "url": "ConceptMap/p4d-concepts-to-standard"}]


def test_committed_anatomy_rows_resolve_both_ways():
    registry = get_registry()
    assert registry.codings("heart")[0] == {"system": SNOMED, "code": "80891009", "display": "Heart structure"}
    assert registry.by_code(SNOMED, "80891009") == "heart"
    assert registry.by_code(SNOMED, "41224006") == "lung_left.lower_lobe"
    assert registry.by_code(SNOMED, "0") is None
    assert all(registry.codings(a) for a in registry.ids()), "every avatar structure has a reviewed SNOMED code"
