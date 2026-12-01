"""RadElement CDEs: matching, ranking, caching, and their use in steps 2 and 4. Test data is invented (RDE9xxxx)."""

from __future__ import annotations

import json
import os
import time
from types import SimpleNamespace

import httpx

from p4d.mapping_candidates import CandidateFinder
from p4d.mapping_choice import MappingChooser, chooser_schema
from p4d.radelement import RadElementCatalog, overlap, words
from p4d.terminology import ConceptMap

from .test_mapping_choice import AGREE, ScriptedMessages, concept, entry, pick
from .test_terminology import SYSTEMS


def element(n, name, status="Published", values=(), downloads=0, **extra):
    return {
        "id": f"RDE9{n:04d}", "name": name, "status": status, "valueType": "valueSet" if values else "float",
        "unit": "" if values else "percent", "downloads": downloads, "deleted_at": None, "synonyms": "",
        "index_codes": [], "value_set": [{"value": f"RDE9{n:04d}.{i}", "name": v} for i, v in enumerate(values)], **extra,
    }  # fmt: skip


ELEMENTS = [
    element(1, "Pleural effusion", values=["absent", "present"], downloads=5),
    element(2, "Pleural effusions", values=["absent", "present"], downloads=50),
    element(3, "Pleural effusion size", values=["none", "small", "medium", "large"]),
    element(4, "Smooth interlobular septal thickening", values=["absent", "present"]),
    element(5, "Interatrial septal thickness"),
    element(6, "Chamber dilatation", status="Proposed", values=["absent", "left ventricular dilatation"]),
    element(7, "Old element", deleted_at="2024-01-01"),
    element(8, "Ejection fraction"),
]
SETS = [{"id": "RDES9001", "name": "Test chest set", "deleted_at": None, "elements": [{"id": 90002}, {"id": 90003}]}]


def catalog():
    return RadElementCatalog(ELEMENTS, SETS)


def test_words_match_short_endings_but_not_different_words():
    assert overlap(words("interlobular septa"), words("septal thickening, interlobular")) == 2
    assert overlap(words("interlobular"), words("interatrial")) == 0
    assert overlap(words("pleural effusion"), words("Pleural effusions")) == 2


def test_search_ranks_exact_published_popular_first_and_skips_deleted():
    found = catalog().search("pleural effusion", limit=5)
    assert [f["elementId"] for f in found] == ["RDE90002", "RDE90001", "RDE90003"]
    assert found[0]["sets"] == ["RDES9001 Test chest set"] and found[0]["values"][1] == {"code": "RDE90002.1", "name": "present"}
    assert catalog().search("old element") == []


def test_search_matches_values_and_reports_units():
    [dilatation] = catalog().search("left ventricular dilatation")
    assert dilatation["elementId"] == "RDE90006" and dilatation["matchedOn"] == "value" and dilatation["status"] == "Proposed"
    [ef] = catalog().search("ejection fraction")
    assert ef["values"] == [] and ef["unit"] == "percent"


def test_rewording_finds_the_septal_element_but_not_the_atrial_one():
    assert [f["elementId"] for f in catalog().search("thickening of interlobular septa")] == ["RDE90004"]
    assert catalog().search("septal lines") == []


def test_catalog_is_fetched_once_then_read_from_cache(tmp_path):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        body = ELEMENTS if request.url.path.endswith("/elements") else SETS
        return httpx.Response(200, text=json.dumps(body))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert len(RadElementCatalog.load(tmp_path, client=client).elements) == 7
    RadElementCatalog.load(tmp_path, client=client)
    assert calls == ["/radelement/v1/elements", "/radelement/v1/sets"]
    old = time.time() - 40 * 86400
    os.utime(tmp_path / "elements.json", (old, old))
    RadElementCatalog.load(tmp_path, client=client)
    assert calls[-1] == "/radelement/v1/elements" and len(calls) == 3


def test_step_two_lists_cdes_for_findings_but_not_anatomy():
    finder = CandidateFinder(None, ConceptMap([], SYSTEMS), radelement=catalog())
    assert finder.radelement_search("anatomy", "pleural effusion") == []
    extraction = {
        "reportId": "r1",
        "findings": [{"term": "pleural effusion", "quote": "Small effusions.", "anatomyIds": ["pleural_space_left"], "assertion": "present"}],
    }
    by_kind = {c["kind"]: c for c in finder.for_extractions([extraction])}
    assert by_kind["finding"]["radElement"][0]["elementId"] == "RDE90002"
    assert "radElement" not in by_kind["anatomy"]


async def test_step_four_can_pick_a_cde_found_by_a_rephrased_search():
    finder = CandidateFinder(None, ConceptMap([], SYSTEMS), radelement=catalog())
    finder.search = lambda kind, term: [concept(4242, "Thickening of interlobular septa")] if "interlobular" in term else []
    messages = ScriptedMessages([
        pick("none", "none", alternatives=["thickening of interlobular septa"]),
        {**pick("1"), "radelement_choice": "RDE90004", "radelement_reason": "same finding"},
        AGREE,
    ])  # fmt: skip
    chooser = MappingChooser(finder, client=SimpleNamespace(beta=SimpleNamespace(messages=messages)))
    result = await chooser.propose(entry("septal lines", []))
    assert result["radElement"] == {
        "elementId": "RDE90004", "name": "Smooth interlobular septal thickening", "status": "Published",
        "reason": "same finding", "values": ["absent", "present"],
    }  # fmt: skip
    second = messages.calls[1]
    assert "RDE90004 | Smooth interlobular septal thickening" in second["messages"][0]["content"]
    assert second["output_config"]["format"]["schema"]["properties"]["radelement_choice"]["enum"] == ["RDE90004", "none"]


def test_schema_without_cdes_only_allows_none():
    assert chooser_schema(1)["properties"]["radelement_choice"]["enum"] == ["none"]
