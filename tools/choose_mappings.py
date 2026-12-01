#!/usr/bin/env python3
"""Run step 4 (model picks among candidates) on an earlier run of tools/extract_reports.py.

    services/api/.venv/bin/python tools/choose_mappings.py data/mapping-runs/<run>

Reads candidates.json from the run, searches the OMOP vocabulary again (read-only) for any
alternative phrasings the model suggests, and writes proposals.json and a new review.csv
into the same folder. Nothing becomes a code until a reviewer accepts it in review.csv.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from p4d.mapping_candidates import CandidateFinder, write_review_file  # noqa: E402
from p4d.mapping_choice import MappingChooser  # noqa: E402
from p4d.radelement import RadElementCatalog  # noqa: E402
from p4d.vocabulary_db import OmopVocabulary, load_dotenv  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=Path, help="folder of an earlier extract_reports.py run")
    parser.add_argument("--model", default=None)
    parser.add_argument("--no-radelement", action="store_true", help="do not offer RadElement CDEs")
    args = parser.parse_args()
    candidates = json.loads((args.run / "candidates.json").read_text())
    load_dotenv(ROOT / ".env", ("P4D_OMOP_", "ANTHROPIC_API_KEY"))
    radelement = None if args.no_radelement else RadElementCatalog.load(ROOT / "data" / "radelement")
    with OmopVocabulary.open() as vocabulary:
        finder = CandidateFinder(vocabulary, radelement=radelement)
        for entry in candidates:  # runs made before RadElement support get their CDE hints now
            if radelement and not entry.get("conceptMapCodes") and "radElement" not in entry:
                found = finder.radelement_search(entry["kind"], entry["term"])
                if found:
                    entry["radElement"] = found
        (args.run / "candidates.json").write_text(json.dumps(candidates, indent=2, ensure_ascii=False) + "\n")
        print(f"Vocabulary schema '{vocabulary.schema}' (read-only); choosing for {sum(1 for c in candidates if not c.get('conceptMapCodes'))} term(s)")
        chooser = MappingChooser(finder, **({"model": args.model} if args.model else {}))
        proposals = asyncio.run(chooser.propose_all(candidates))
    (args.run / "proposals.json").write_text(json.dumps(proposals, indent=2, ensure_ascii=False) + "\n")
    write_review_file(candidates, args.run / "review.csv", proposals)
    counts = {s: sum(1 for p in proposals if p["status"] == s) for s in ("already_mapped", "proposed", "needs_review", "no_match")}
    print("Proposals: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + f"; review file: {args.run / 'review.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
