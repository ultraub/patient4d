"""Report extraction with Claude: one structured-output call per report.

Claude reads one report and returns its findings as JSON constrained to a
schema (structured outputs), so the answer always parses. Anatomy ids and
local concepts are offered as fixed lists, so the model cannot invent one.
It never assigns standard codes. Afterwards build_extraction() keeps only
findings whose quote is really in the report.

Data rule (AGENTS.md): only synthetic reports may go to an external model
API. A report not marked synthetic is refused before any request is made.
"""

from __future__ import annotations

import json
from typing import Any

from p4d.anatomy import get_registry
from p4d.extraction.base import build_extraction
from p4d.terminology import get_concept_map

MODEL = "claude-opus-5-5"
PROMPT_VERSION = "report-extraction-v1"
NEW_CONCEPT = "new"
TRAJECTORY = {"improving": "improving", "stable": "stable", "worsening": "worsening"}

SYSTEM = """You extract findings from one radiology report into structured data for a clinical research pipeline.

Extract every finding the report states: present findings, findings stated as absent ("no pneumothorax"), \
findings stated as possible or suspected, and structures the report says were not assessed or not well seen \
(assertion "unknown"). Do not extract technique, protocol or comparison text unless it states a finding.

For each finding:
- quote: copy the exact words from the report that state it, a sentence or the shortest clause that \
still carries its meaning. Copy, never paraphrase. Several findings may share one quote.
- term: the plain name of the finding, lower case, without laterality, size, severity or change words \
(e.g. "pleural effusion", "left ventricular dilatation", "pneumothorax").
- local_concept: the key from the known-concepts list when the finding means the same thing; otherwise "new". \
Match on meaning, not on wording, and do not force a near match.
- anatomy_text: the body site as written ("" when none is stated). anatomy_ids: the matching ids from the \
anatomy list; leave the list empty when none fits.
- laterality: left, right, bilateral, not_applicable (midline or unpaired structures) or unspecified.
- assertion: present, absent, suspected (possible, probable, likely, cannot exclude) or unknown (not assessed).
- severity: only from the report's own words: trace, small or mild -> mild; moderate -> moderate; \
large, marked or severe -> severe; small-to-moderate -> moderate; otherwise unknown. For absent findings use unknown.
- change: improving, stable or worsening only when the report compares with a prior study; otherwise not_stated.
- measurement: the number and unit exactly as written (e.g. LVEF 28 %, LVIDd 64 mm), with a short label; \
null when the finding has none.
- section: impression when the quote is in the impression, findings otherwise; other for anything else.

If the impression repeats a finding already extracted from the findings section, do not extract it again."""


def output_schema(anatomy_ids: list[str], concepts: list[str]) -> dict[str, Any]:
    text = {"type": "string"}
    finding = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "quote", "term", "local_concept", "anatomy_text", "anatomy_ids", "laterality",
            "assertion", "severity", "change", "measurement", "section",
        ],
        "properties": {
            "quote": text,
            "term": text,
            "local_concept": {"type": "string", "enum": [*concepts, NEW_CONCEPT]},
            "anatomy_text": text,
            "anatomy_ids": {"type": "array", "items": {"type": "string", "enum": anatomy_ids}},
            "laterality": {"type": "string", "enum": ["left", "right", "bilateral", "not_applicable", "unspecified"]},
            "assertion": {"type": "string", "enum": ["present", "absent", "suspected", "unknown"]},
            "severity": {"type": "string", "enum": ["mild", "moderate", "severe", "unknown"]},
            "change": {"type": "string", "enum": ["improving", "stable", "worsening", "not_stated"]},
            "measurement": {
                "anyOf": [
                    {"type": "null"},
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["value", "unit", "label"],
                        "properties": {"value": {"type": "number"}, "unit": text, "label": text},
                    },
                ]
            },
            "section": {"type": "string", "enum": ["findings", "impression", "other"]},
        },
    }  # fmt: skip
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["findings"],
        "properties": {"findings": {"type": "array", "items": finding}},
    }


class ExtractionRefused(RuntimeError):
    pass


class ClaudeReportExtractor:
    name = "claude"

    def __init__(self, client: Any | None = None, model: str = MODEL, effort: str = "high"):
        if client is None:
            import anthropic  # optional dependency: pip install -e '.[extraction]'

            client = anthropic.AsyncAnthropic()
        self._client = client
        self.model = model
        self.effort = effort
        registry, concept_map = get_registry(), get_concept_map()
        self._anatomy = registry.ids()
        self._concepts = [r["concept"] for r in concept_map.rows if r["kind"] == "finding"]
        known = "\n".join(f"- {c}: {concept_map.get('finding', c).display}" for c in self._concepts)
        anatomy = "\n".join(f"- {a}: {registry.label(a)}" for a in self._anatomy)
        # Stable text first, so the prefix can be cached across reports.
        self._system = [
            {
                "type": "text",
                "text": f"{SYSTEM}\n\nKnown concepts (local_concept keys):\n{known}\n\nAnatomy ids:\n{anatomy}",
                "cache_control": {"type": "ephemeral"},
            }
        ]
        self._schema = output_schema(self._anatomy, self._concepts)

    async def extract(self, report: dict[str, Any]) -> dict[str, Any]:
        if report.get("synthetic") is not True:
            raise ExtractionRefused(
                f"Report {report.get('id')} is not marked synthetic. Only synthetic reports may be sent to an "
                "external model API (AGENTS.md, Data governance): de-identify it under an approved process or use "
                "a model hosted in an approved environment."
            )
        response = await self._client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=self._system,
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": self._schema}},
            messages=[{"role": "user", "content": f"Report ({report['modality']}):\n\n{report['text']}"}],
        )
        info = {"name": self.name, "model": self.model, "servedBy": response.model, "promptVersion": PROMPT_VERSION}
        if response.stop_reason == "refusal":
            return build_extraction(report, [], info, ["The model declined this report; nothing was extracted"])
        if response.stop_reason == "max_tokens":
            return build_extraction(report, [], info, ["The answer was cut off (max_tokens); nothing was extracted"])
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            raw = json.loads(text)["findings"]
        except (ValueError, KeyError, TypeError):
            return build_extraction(report, [], info, ["The answer was not valid JSON; nothing was extracted"])
        return build_extraction(report, [self._convert(item) for item in raw], info)

    @staticmethod
    def _convert(item: dict[str, Any]) -> dict[str, Any]:
        finding: dict[str, Any] = {
            "quote": item["quote"],
            "term": item["term"],
            "anatomyText": item["anatomy_text"],
            "anatomyIds": item["anatomy_ids"],
            "laterality": item["laterality"],
            "assertion": item["assertion"],
            "severity": item["severity"],
            "section": item["section"],
        }
        if item["local_concept"] != NEW_CONCEPT:
            finding["concept"] = item["local_concept"]
        if item["change"] in TRAJECTORY:
            finding["trajectory"] = TRAJECTORY[item["change"]]
        if item["measurement"]:
            finding["measurement"] = item["measurement"]
        return finding
