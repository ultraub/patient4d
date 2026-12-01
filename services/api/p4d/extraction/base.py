"""What every report extractor returns, and the checks applied to it whoever produced it."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any, Protocol

from p4d import contracts
from p4d.anatomy import get_registry


class ReportExtractor(Protocol):
    name: str

    async def extract(self, report: dict[str, Any]) -> dict[str, Any]:
        """Return a ReportExtraction for one RadiologyReport."""
        ...


def locate_quote(quote: str, text: str) -> tuple[int, int] | None:
    """Offsets of `quote` in `text`: exact first, then ignoring case and whitespace differences."""
    quote = quote.strip()
    if not quote:
        return None
    start = text.find(quote)
    if start >= 0:
        return start, start + len(quote)
    words = quote.split()
    match = re.search(r"\s+".join(re.escape(w) for w in words), text, flags=re.IGNORECASE)
    return (match.start(), match.end()) if match else None


def build_extraction(
    report: dict[str, Any],
    raw_findings: list[dict[str, Any]],
    extractor: dict[str, str],
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    """Turn candidate findings into a validated ReportExtraction.

    A finding is kept only when its quote is found in the report (so every
    finding points at real text) and its anatomy ids exist in the registry.
    Everything dropped is reported in `warnings`.
    """
    registry = get_registry()
    warnings = list(warnings or [])
    findings: list[dict[str, Any]] = []
    for raw in raw_findings:
        where = f"'{raw.get('term', '?')}'"
        span = locate_quote(raw.get("quote", ""), report["text"])
        if span is None:
            warnings.append(f"Dropped {where}: its quote is not in the report text")
            continue
        unknown = [a for a in raw.get("anatomyIds", []) if not registry.has(a)]
        if unknown:
            warnings.append(f"{where}: dropped unknown anatomy ids {', '.join(unknown)}")
        finding: dict[str, Any] = {
            "id": f"{report['id']}-f{len(findings) + 1}",
            "reportId": report["id"],
            "quote": report["text"][span[0] : span[1]],
            "span": {"start": span[0], "end": span[1]},
            "term": raw["term"].strip(),
            "anatomyIds": list(dict.fromkeys(a for a in raw.get("anatomyIds", []) if registry.has(a))),
            "laterality": raw.get("laterality", "unspecified"),
            "assertion": raw["assertion"],
            "section": raw.get("section", "findings"),
        }
        for key in ("concept", "anatomyText", "severity", "trajectory", "measurement"):
            if raw.get(key) not in (None, ""):
                finding[key] = raw[key]
        findings.append(finding)
    extraction: dict[str, Any] = {
        "reportId": report["id"],
        "patientId": report["patientId"],
        "synthetic": report["synthetic"],
        "extractor": extractor,
        "extractedAt": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "findings": findings,
        "warnings": warnings,
    }
    if report.get("studyId"):
        extraction["studyId"] = report["studyId"]
    return contracts.validate("ReportExtraction", extraction)
