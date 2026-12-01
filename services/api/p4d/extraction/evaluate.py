"""Compare extracted findings with an answer key, by concept (or term) and assertion."""

from __future__ import annotations

from typing import Any


def _key(finding: dict[str, Any]) -> tuple[str, str]:
    return (finding.get("concept") or finding["term"].lower(), finding["assertion"])


def score_extractions(predicted: list[dict[str, Any]], gold: list[dict[str, Any]]) -> dict[str, Any]:
    """Precision / recall over (concept, assertion) pairs, per report and overall."""
    gold_by_report = {g["reportId"]: g for g in gold}
    reports, tp, fp, fn = [], 0, 0, 0
    for extraction in predicted:
        expected = gold_by_report.get(extraction["reportId"])
        if expected is None:
            continue
        got = {_key(f) for f in extraction["findings"]}
        want = {_key(f) for f in expected["findings"]}
        matched, extra, missed = got & want, sorted(got - want), sorted(want - got)
        tp, fp, fn = tp + len(matched), fp + len(extra), fn + len(missed)
        reports.append({"reportId": extraction["reportId"], "matched": len(matched), "extra": extra, "missed": missed})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "matched": tp, "extra": fp, "missed": fn, "reports": reports}
