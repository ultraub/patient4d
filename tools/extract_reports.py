#!/usr/bin/env python3
"""Radiology reports -> structured findings -> candidate standard concepts, for human review.

    services/api/.venv/bin/python tools/extract_reports.py                    # Claude + CDM vocabulary
    services/api/.venv/bin/python tools/extract_reports.py --extractor gold   # no model: the hand-written answer key
    services/api/.venv/bin/python tools/extract_reports.py --no-vocab         # skip the vocabulary search (and step 4)
    services/api/.venv/bin/python tools/extract_reports.py --no-choose        # steps 1-2 only, no model picks

Input: the synthetic reports in a curated case (default fixtures/cases/hf-001/case.json).
Output, in data/mapping-runs/<UTC time>/ (gitignored):
    reports.json       the reports that were read
    extractions.json   one ReportExtraction per report (findings with verified quotes)
    candidates.json    one MappingCandidates per distinct term (vocabulary candidates and RadElement CDEs)
    proposals.json     step 4: one MappingProposal per term (model pick, rule checks, critic)
    review.csv         one row per term: proposal, candidates, and columns for the reviewer's decision
    summary.json       counts, warnings and, when an answer key exists, precision/recall

Pipeline steps 1-4. Nothing here assigns a code: reviewers accept or correct proposals in
review.csv and accepted codes go into packages/contracts/terminology/concept-map.csv.
The CDM is only read (read-only session). Only synthetic reports are sent to the model API.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from p4d.extraction import GoldReportExtractor, reports_from_case, score_extractions  # noqa: E402
from p4d.mapping_candidates import CandidateFinder, write_review_file  # noqa: E402
from p4d.radelement import RadElementCatalog  # noqa: E402
from p4d.vocabulary_db import OmopVocabulary, load_dotenv  # noqa: E402


def write(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


async def extract_all(extractor, reports: list[dict]) -> list[dict]:
    return list(await asyncio.gather(*(extractor.extract(r) for r in reports)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", type=Path, default=ROOT / "fixtures" / "cases" / "hf-001" / "case.json")
    parser.add_argument("--extractor", choices=["claude", "gold"], default="claude")
    parser.add_argument("--model", default=None, help="Claude model id (default: the extractor's default)")
    parser.add_argument("--no-vocab", action="store_true", help="skip the OMOP vocabulary search")
    parser.add_argument("--no-choose", action="store_true", help="skip step 4 (model picks among candidates)")
    parser.add_argument("--no-radelement", action="store_true", help="do not list RadElement CDEs")
    parser.add_argument("--refresh-radelement", action="store_true", help="fetch the RadElement catalog again")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    out = args.out or ROOT / "data" / "mapping-runs" / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True, exist_ok=True)
    reports = reports_from_case(args.case)
    write(out / "reports.json", reports)
    print(f"{len(reports)} report(s) from {args.case.relative_to(ROOT) if args.case.is_relative_to(ROOT) else args.case}")

    # .env (gitignored) may hold ANTHROPIC_API_KEY and the P4D_OMOP_* settings; never the CDM password.
    load_dotenv(ROOT / ".env", ("P4D_OMOP_", "ANTHROPIC_API_KEY"))
    gold = GoldReportExtractor(ROOT / "fixtures")
    if args.extractor == "gold":
        extractor = gold
    else:
        from p4d.extraction.claude import ClaudeReportExtractor

        extractor = ClaudeReportExtractor(**({"model": args.model} if args.model else {}))
    extractions = asyncio.run(extract_all(extractor, reports))
    write(out / "extractions.json", extractions)
    summary: dict = {
        "extractor": extractions[0]["extractor"] if extractions else {"name": args.extractor},
        "reports": len(reports),
        "findings": sum(len(e["findings"]) for e in extractions),
        "warnings": {e["reportId"]: e["warnings"] for e in extractions if e["warnings"]},
    }
    for e in extractions:
        print(f"  {e['reportId']}: {len(e['findings'])} finding(s)" + (f", {len(e['warnings'])} warning(s)" if e["warnings"] else ""))
    if args.extractor != "gold":
        summary["againstAnswerKey"] = score_extractions(extractions, asyncio.run(extract_all(gold, reports)))
        s = summary["againstAnswerKey"]
        print(f"Against the answer key: precision {s['precision']}, recall {s['recall']} ({s['matched']} matched, {s['extra']} extra, {s['missed']} missed)")

    vocabulary = None
    if not args.no_vocab:
        vocabulary = OmopVocabulary.open()
        print(f"Searching vocabulary schema '{vocabulary.schema}' (read-only)")
    proposals: list[dict] = []
    try:
        radelement = None
        if not args.no_radelement:
            radelement = RadElementCatalog.load(ROOT / "data" / "radelement", refresh=args.refresh_radelement)
            print(f"RadElement catalog: {len(radelement.elements)} elements (cached in data/radelement)")
        finder = CandidateFinder(vocabulary, radelement=radelement)
        candidates = finder.for_extractions(extractions)
        write(out / "candidates.json", candidates)
        if vocabulary and not args.no_choose:
            from p4d.mapping_choice import MappingChooser

            print(f"Step 4: choosing among candidates for {sum(1 for c in candidates if not c.get('conceptMapCodes'))} term(s)")
            proposals = asyncio.run(MappingChooser(finder, **({"model": args.model} if args.model else {})).propose_all(candidates))
            write(out / "proposals.json", proposals)
    finally:
        if vocabulary:
            vocabulary.close()
    write_review_file(candidates, out / "review.csv", proposals)
    summary["terms"] = len(candidates)
    summary["termsAlreadyMapped"] = sum(1 for c in candidates if c.get("conceptMapCodes"))
    summary["termsWithoutCandidates"] = [c["term"] for c in candidates if not c.get("conceptMapCodes") and not c["candidates"]]
    if proposals:
        summary["proposals"] = {status: sum(1 for p in proposals if p["status"] == status) for status in ("already_mapped", "proposed", "needs_review", "no_match")}
        print("Proposals: " + ", ".join(f"{k} {v}" for k, v in summary["proposals"].items()))
    write(out / "summary.json", summary)
    print(f"{len(candidates)} distinct term(s); review file: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}/review.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
