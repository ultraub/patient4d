"""The hand-authored imaging fixtures as a report extractor: the answer key for evaluation and a no-API dry run."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from p4d import contracts
from p4d.extraction.base import build_extraction
from p4d.terminology import get_concept_map


def reports_from_case(case_path: Path) -> list[dict[str, Any]]:
    """RadiologyReports for every study in a curated case that has report text."""
    case = json.loads(case_path.read_text())
    reports = []
    for study in case.get("studies", []):
        if not study.get("reportText"):
            continue
        report = {
            "id": f"rpt-{study['id']}",
            "patientId": case["patientId"],
            "studyId": study["id"],
            "modality": study["modality"],
            "description": study["description"],
            "performedAt": study["performedAt"],
            "text": study["reportText"],
            "synthetic": bool(case.get("synthetic")),
        }
        reports.append(contracts.validate("RadiologyReport", report))
    return reports


def laterality_of(anatomy_ids: list[str]) -> str:
    left = any("left" in a for a in anatomy_ids)
    right = any("right" in a for a in anatomy_ids)
    if left and right:
        return "bilateral"
    return "left" if left else "right" if right else "not_applicable"


class GoldReportExtractor:
    name = "gold"

    def __init__(self, fixtures_dir: Path):
        self._dir = fixtures_dir / "imaging"

    async def extract(self, report: dict[str, Any]) -> dict[str, Any]:
        path = self._dir / f"{report.get('studyId')}.evidence.json"
        if not path.exists():
            return build_extraction(report, [], self.info(), [f"No answer key for study '{report.get('studyId')}'"])
        concept_map = get_concept_map()
        findings = []
        for item in json.loads(path.read_text())["evidence"]:
            mapping = concept_map.get("finding", item["concept"])
            finding = {
                "quote": item["sourceReference"].get("span", {}).get("text", ""),
                "term": (mapping.display if mapping else item["concept"].replace("_", " ")).lower(),
                "concept": item["concept"],
                "anatomyIds": item["anatomyIds"],
                "laterality": laterality_of(item["anatomyIds"]),
                "assertion": item["assertion"],
                "section": "findings",
            }
            for key in ("severity", "trajectory", "measurement"):
                if key in item:
                    finding[key] = item[key]
            findings.append(finding)
        return build_extraction(report, findings, self.info())

    def info(self) -> dict[str, str]:
        return {"name": self.name, "promptVersion": "fixtures"}
