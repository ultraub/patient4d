"""Report extraction: quotes must be real, only synthetic reports reach the model, answer key round-trips."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from p4d import contracts
from p4d.extraction import (
    GoldReportExtractor,
    build_extraction,
    locate_quote,
    reports_from_case,
    score_extractions,
)
from p4d.extraction.claude import ClaudeReportExtractor, ExtractionRefused

from .conftest import FIXTURES

REPORTS = reports_from_case(FIXTURES / "cases" / "hf-001" / "case.json")
CT = next(r for r in REPORTS if r["studyId"] == "img-ct-1")


def model_item(**overrides):
    item = {
        "quote": "Compressive atelectasis of both lower lobes adjacent to the effusions.",
        "term": "compressive atelectasis",
        "local_concept": "compressive_atelectasis",
        "anatomy_text": "both lower lobes",
        "anatomy_ids": ["lung_left.lower_lobe", "lung_right.lower_lobe"],
        "laterality": "bilateral",
        "assertion": "present",
        "severity": "unknown",
        "change": "not_stated",
        "measurement": None,
        "section": "findings",
    }
    return {**item, **overrides}


class FakeMessages:
    def __init__(self, payload, stop_reason="end_turn"):
        self.payload, self.stop_reason, self.calls = payload, stop_reason, []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        text = self.payload if isinstance(self.payload, str) else json.dumps(self.payload)
        return SimpleNamespace(
            model="claude-opus-5-5", stop_reason=self.stop_reason, content=[SimpleNamespace(type="text", text=text)]
        )


def fake_client(payload, stop_reason="end_turn"):
    messages = FakeMessages(payload, stop_reason)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


def test_case_reports_are_valid_and_synthetic():
    assert [r["studyId"] for r in REPORTS] == ["img-cxr-1", "img-echo-1", "img-ct-1"]
    assert all(r["synthetic"] for r in REPORTS)


def test_locate_quote_exact_then_loose():
    text = "Small bilateral pleural effusions.  No pneumothorax."
    assert locate_quote("No pneumothorax.", text) == (36, 52)
    assert locate_quote("small  BILATERAL pleural\neffusions", text) == (0, 33)
    assert locate_quote("Large effusion", text) is None


def test_findings_with_invented_quotes_or_anatomy_are_dropped():
    extraction = build_extraction(
        CT,
        [
            {"quote": "Massive pneumothorax.", "term": "pneumothorax", "assertion": "present"},
            {"quote": "No consolidation.", "term": "consolidation", "assertion": "absent", "anatomyIds": ["lung_left", "spleen"]},
        ],
        {"name": "test", "promptVersion": "t"},
    )
    assert [f["term"] for f in extraction["findings"]] == ["consolidation"]
    assert extraction["findings"][0]["anatomyIds"] == ["lung_left"]
    assert any("quote is not in the report" in w for w in extraction["warnings"])
    assert any("spleen" in w for w in extraction["warnings"])
    finding = extraction["findings"][0]
    assert CT["text"][finding["span"]["start"] : finding["span"]["end"]] == "No consolidation."


async def test_claude_extractor_converts_and_verifies():
    client, messages = fake_client({"findings": [model_item(), model_item(quote="Not in this report.", term="x")]})
    extraction = await ClaudeReportExtractor(client=client).extract(CT)
    contracts.validate("ReportExtraction", extraction)
    [finding] = extraction["findings"]
    assert finding["concept"] == "compressive_atelectasis" and finding["laterality"] == "bilateral"
    assert "trajectory" not in finding and "measurement" not in finding
    assert extraction["extractor"]["servedBy"] == "claude-opus-5-5"
    call = messages.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["output_config"]["format"]["type"] == "json_schema"
    assert call["fallbacks"] == "default" and CT["text"] in call["messages"][0]["content"]


async def test_claude_extractor_keeps_change_measurement_and_new_concepts():
    item = model_item(
        quote="Interstitial thickening has improved compared with the admission radiograph.",
        term="interstitial thickening",
        local_concept="new",
        change="improving",
        measurement={"value": 3.0, "unit": "mm", "label": "septal thickness"},
    )
    client, _ = fake_client({"findings": [item]})
    [finding] = (await ClaudeReportExtractor(client=client).extract(CT))["findings"]
    assert "concept" not in finding and finding["trajectory"] == "improving"
    assert finding["measurement"] == {"value": 3.0, "unit": "mm", "label": "septal thickness"}


async def test_non_synthetic_reports_never_reach_the_model():
    client, messages = fake_client({"findings": []})
    with pytest.raises(ExtractionRefused, match="not marked synthetic"):
        await ClaudeReportExtractor(client=client).extract({**CT, "synthetic": False})
    assert messages.calls == []


@pytest.mark.parametrize(("payload", "stop", "warning"), [("{}", "refusal", "declined"), ("{", "max_tokens", "cut off"), ("{", "end_turn", "not valid JSON")])
async def test_unusable_answers_extract_nothing_and_say_why(payload, stop, warning):
    client, _ = fake_client(payload, stop)
    extraction = await ClaudeReportExtractor(client=client).extract(CT)
    assert extraction["findings"] == [] and warning in extraction["warnings"][0]


def test_output_schema_offers_only_known_ids():
    extractor = ClaudeReportExtractor(client=SimpleNamespace())
    props = extractor._schema["properties"]["findings"]["items"]["properties"]
    assert "pleural_space_left" in props["anatomy_ids"]["items"]["enum"]
    assert props["local_concept"]["enum"][-1] == "new" and "pleural_effusion" in props["local_concept"]["enum"]


async def test_answer_key_scores_perfectly_against_itself():
    gold = GoldReportExtractor(FIXTURES)
    extractions = [await gold.extract(r) for r in REPORTS]
    assert all(e["warnings"] == [] for e in extractions)
    expected = sum(len(json.loads((FIXTURES / 'imaging' / f"{r['studyId']}.evidence.json").read_text())['evidence']) for r in REPORTS)
    assert sum(len(e["findings"]) for e in extractions) == expected
    score = score_extractions(extractions, extractions)
    assert (score["precision"], score["recall"], score["extra"], score["missed"]) == (1.0, 1.0, 0, 0)


async def test_scoring_counts_extra_and_missed():
    gold = [await GoldReportExtractor(FIXTURES).extract(CT)]
    predicted = [{**gold[0], "findings": gold[0]["findings"][:2] + [{**gold[0]["findings"][0], "concept": "pneumothorax", "assertion": "absent"}]}]
    score = score_extractions(predicted, gold)
    assert (score["matched"], score["extra"], score["missed"]) == (2, 1, 1)
