"""Step 4: the model can only pick listed candidates; rules and the critic decide what needs review."""

from __future__ import annotations

import csv
import json
from types import SimpleNamespace

from p4d.mapping_candidates import CandidateFinder, write_review_file
from p4d.mapping_choice import MappingChooser, chooser_schema, rule_checks
from p4d.terminology import ConceptMap

from .test_terminology import SYSTEMS


def concept(cid, name, *, vocabulary="SNOMED", domain="Condition", standard=True, matched=None):
    return {
        "vocabularyId": vocabulary, "conceptId": cid, "conceptCode": str(cid), "conceptName": name,
        "domainId": domain, "standard": standard, "exactName": False, "matchedName": matched or name,
    }  # fmt: skip


def entry(term, candidates, kind="finding", **extra):
    return {"term": term, "kind": kind, "occurrences": 1, "quotes": [f"Report says {term}."], "candidates": candidates, **extra}


def pick(choice, relationship="exact", confidence="high", alternatives=()):
    return {
        "choice": choice, "relationship": relationship, "confidence": confidence, "reason": "test",
        "alternative_search_terms": list(alternatives), "radelement_choice": "none", "radelement_reason": "",
    }  # fmt: skip


class ScriptedMessages:
    def __init__(self, answers):
        self.answers, self.calls = list(answers), []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        answer = self.answers.pop(0)
        stop = answer.pop("_stop", "end_turn") if isinstance(answer, dict) else "end_turn"
        return SimpleNamespace(model="claude-opus-5-5", stop_reason=stop, content=[SimpleNamespace(type="text", text=json.dumps(answer))])


class FakeFinder(CandidateFinder):
    def __init__(self, results=None):
        super().__init__(None, ConceptMap([], SYSTEMS))
        self.results, self.searched = results or {}, []

    def search(self, kind, term):
        self.searched.append((kind, term))
        return self.results.get(term.lower(), [])


def chooser(answers, finder=None):
    messages = ScriptedMessages(answers)
    return MappingChooser(finder or FakeFinder(), client=SimpleNamespace(beta=SimpleNamespace(messages=messages))), messages


AGREE = {"verdict": "agree", "reason": "same meaning"}


async def test_already_mapped_terms_make_no_model_call():
    c, messages = chooser([])
    result = await c.propose(entry("pleural effusion", [], concept="pleural_effusion", conceptMapCodes=[{"system": "s", "code": "1"}]))
    assert result["status"] == "already_mapped" and messages.calls == []


async def test_good_pick_with_agreeing_critic_is_proposed():
    c, messages = chooser([pick("1"), AGREE])
    result = await c.propose(entry("pneumothorax", [concept(36118008, "Pneumothorax"), concept(1, "Pyopneumothorax")]))
    assert result["status"] == "proposed" and result["checks"] == []
    assert result["proposal"]["concept"]["conceptCode"] == "36118008" and result["critic"]["verdict"] == "agree"
    first = messages.calls[0]
    assert first["output_config"]["format"]["schema"]["properties"]["choice"]["enum"] == ["1", "2", "none"]
    assert "1. SNOMED 36118008 | Pneumothorax" in first["messages"][0]["content"]


async def test_synonym_only_match_is_flagged_even_if_the_critic_agrees():
    wrong = concept(228388006, "Intravenous drug user", domain="Observation", matched="Septal lines user")
    c, _ = chooser([pick("1"), AGREE])
    result = await c.propose(entry("septal lines", [wrong]))
    assert result["status"] == "needs_review"
    assert any("synonym" in p for p in result["checks"])


async def test_none_with_alternatives_searches_again_and_chooses_once_more():
    finder = FakeFinder({"kerley b lines": [concept(4242, "Kerley B lines")]})
    c, messages = chooser([pick("none", "none", alternatives=["Kerley B lines"]), pick("2"), AGREE], finder)
    result = await c.propose(entry("septal lines", [concept(1, "Intravenous drug user", matched="IVDU")]))
    assert result["searchedTerms"] == ["septal lines", "Kerley B lines"]
    assert result["status"] == "proposed" and result["proposal"]["concept"]["conceptName"] == "Kerley B lines"
    assert len(messages.calls) == 3


async def test_none_without_alternatives_is_no_match_and_skips_the_critic():
    c, messages = chooser([pick("none", "none")])
    result = await c.propose(entry("right ventricular size and function", []))
    assert result["status"] == "no_match" and "proposal" not in result and len(messages.calls) == 1
    assert messages.calls[0]["output_config"]["format"]["schema"]["properties"]["choice"]["enum"] == ["none"]


async def test_narrower_low_confidence_or_doubtful_critic_need_review():
    for answers, check in [
        ([pick("1", "narrower"), AGREE], "cannot be the main code"),
        ([pick("1", confidence="low"), AGREE], None),
        ([pick("1"), {"verdict": "disagree", "reason": "different site"}], None),
    ]:
        c, _ = chooser(answers)
        result = await c.propose(entry("pleural effusion", [concept(60046008, "Pleural effusion")]))
        assert result["status"] == "needs_review"
        if check:
            assert any(check in p for p in result["checks"])


async def test_a_declined_choice_needs_review():
    c, _ = chooser([{"_stop": "refusal"}])
    result = await c.propose(entry("pneumothorax", [concept(36118008, "Pneumothorax")]))
    assert result["status"] == "needs_review" and "declined" in result["checks"][0]


def test_rule_checks_vocabulary_domain_and_standard():
    problems = rule_checks("measurement", "LVEF", concept(1, "LVEF", domain="Condition", standard=False), "exact")
    assert any("should be coded in LOINC" in p for p in problems)
    assert any("Domain 'Condition'" in p for p in problems)
    assert any("Not a standard concept" in p for p in problems)
    lvef = concept(10230, "Left ventricular Ejection fraction", vocabulary="LOINC", domain="Measurement", matched="EF; LV; LVEF; Volume fraction")
    assert rule_checks("measurement", "LVEF", lvef, "exact") == []
    assert rule_checks("anatomy", "Left lung", concept(44029006, "Left lung structure", domain="Spec Anatomic Site"), "exact") == []


def test_chooser_schema_only_allows_listed_numbers():
    assert chooser_schema(0)["properties"]["choice"]["enum"] == ["none"]
    assert chooser_schema(3)["properties"]["choice"]["enum"] == ["1", "2", "3", "none"]


async def test_review_file_shows_the_proposal_but_leaves_the_decision_empty(tmp_path):
    candidates = [entry("pneumothorax", [concept(36118008, "Pneumothorax")])]
    c, _ = chooser([pick("1"), AGREE])
    proposals = [await c.propose(candidates[0])]
    path = tmp_path / "review.csv"
    write_review_file(candidates, path, proposals)
    [row] = list(csv.DictReader(path.open()))
    assert row["status"] == "proposed" and row["proposed"].startswith("SNOMED 36118008 | Pneumothorax")
    assert row["critic"].startswith("agree") and row["chosen_code"] == "" and row["mapping_type"] == ""


def test_prompts_say_negation_is_recorded_separately():
    from p4d.mapping_choice import CHOOSER_SYSTEM, CRITIC_SYSTEM

    assert "recorded separately" in CHOOSER_SYSTEM and "Do not disagree because the report negates" in CRITIC_SYSTEM
