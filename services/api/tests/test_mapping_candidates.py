"""Candidate search: reviewed codes short-circuit, search is scoped per kind, review file is written."""

from __future__ import annotations

import csv

from p4d.extraction import GoldReportExtractor, reports_from_case
from p4d.mapping_candidates import CandidateFinder, write_review_file
from p4d.terminology import ConceptMap

from .conftest import FIXTURES
from .test_terminology import SYSTEMS, reviewed, row


class FakeVocabulary:
    def __init__(self, known: dict[str, list[str]]):
        self.known, self.calls = known, []

    def search(self, text, vocabulary_ids, *, standard_only=False, domain_ids=None, limit=20):
        self.calls.append((text, tuple(vocabulary_ids), standard_only, tuple(domain_ids or ())))
        return [
            {
                "concept_id": 100 + i, "concept_name": name, "domain_id": (domain_ids or ["Condition"])[0],
                "vocabulary_id": vocabulary_ids[0], "concept_class_id": "Clinical Finding",
                "standard_concept": "S" if standard_only else None, "concept_code": f"T{i}",
                "matched_name": name, "exact": name.lower() == text.lower(),
            }
            for i, name in enumerate(self.known.get(text.lower(), []))
        ][:limit]  # fmt: skip


async def ct_extractions():
    report = next(r for r in reports_from_case(FIXTURES / "cases" / "hf-001" / "case.json") if r["studyId"] == "img-ct-1")
    return [await GoldReportExtractor(FIXTURES).extract(report)]


async def test_reviewed_codes_skip_the_search_and_other_terms_are_searched():
    concept_map = ConceptMap([reviewed("pleural_effusion"), row("compressive_atelectasis"), row("pulmonary_interstitial_opacities")], SYSTEMS)
    vocab = FakeVocabulary({"compressive atelectasis": ["Compression atelectasis"], "left lung": ["Left lung"]})
    candidates = CandidateFinder(vocab, concept_map).for_extractions(await ct_extractions())
    by_term = {(c["kind"], c["term"]): c for c in candidates}
    effusion = by_term[("finding", "pleural effusion")]
    assert effusion["conceptMapCodes"][0]["code"] == "999999999999" and effusion["candidates"] == []
    assert all(call[0] != "pleural effusion" for call in vocab.calls)
    atelectasis = by_term[("finding", "compressive atelectasis")]
    assert [c["conceptName"] for c in atelectasis["candidates"]] == ["Compression atelectasis"]
    assert atelectasis["occurrences"] == 1 and atelectasis["quotes"][0].startswith("Compressive atelectasis")
    left_lung = by_term[("anatomy", "Left lung")]
    assert left_lung["concept"] == "lung_left" and left_lung["candidates"][0]["exactName"] is True
    assert ("left lung", ("SNOMED",), True, ("Spec Anatomic Site",)) in [(c[0].lower(), *c[1:]) for c in vocab.calls]


async def test_measurements_search_loinc_and_no_hits_relax_one_word():
    extraction = (await ct_extractions())[0]
    finding = {**extraction["findings"][0], "measurement": {"value": 28, "unit": "%", "label": "LVEF"}}
    vocab = FakeVocabulary({"lvef": ["Left ventricular Ejection fraction"], "atelectasis": ["Atelectasis"]})
    finder = CandidateFinder(vocab, ConceptMap([], SYSTEMS))
    candidates = finder.for_extractions([{**extraction, "findings": [finding, extraction["findings"][1]]}])
    measurement = next(c for c in candidates if c["kind"] == "measurement")
    assert measurement["candidates"][0]["vocabularyId"] == "LOINC"
    atelectasis = next(c for c in candidates if c["term"] == "compressive atelectasis")
    assert [c["conceptName"] for c in atelectasis["candidates"]] == ["Atelectasis"]
    assert atelectasis["candidates"][0]["exactName"] is False


async def test_without_a_vocabulary_terms_are_listed_with_no_candidates(tmp_path):
    candidates = CandidateFinder(None, ConceptMap([], SYSTEMS)).for_extractions(await ct_extractions())
    assert candidates and all(c["candidates"] == [] for c in candidates)
    path = tmp_path / "review.csv"
    write_review_file(candidates, path)
    rows = list(csv.DictReader(path.open()))
    assert len(rows) == len(candidates) and rows[0]["chosen_code"] == "" and "example_quote" in rows[0]
