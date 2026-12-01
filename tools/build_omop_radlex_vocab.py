#!/usr/bin/env python3
"""Write the SQL that loads RadLex into an OMOP CDM as a custom vocabulary.

    services/api/.venv/bin/python tools/build_omop_radlex_vocab.py --radlex-version 4.2 --schema cdm --out radlex.sql

Source: packages/contracts/terminology/concept-map.csv (rows with a radlex_rid).
What the SQL does and why: services/api/p4d/omop_vocabulary.py. The output is
generated, so it is not committed; run it against a CDM that already has the
Athena SNOMED vocabulary.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from p4d.omop_vocabulary import radlex_vocabulary_sql  # noqa: E402
from p4d.terminology import get_concept_map  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--radlex-version", required=True, help="RadLex release the RIDs were checked against")
    parser.add_argument("--schema", help="CDM schema name, e.g. cdm (default: none)")
    parser.add_argument("--out", type=Path, help="output file (default: stdout)")
    args = parser.parse_args()
    try:
        sql = radlex_vocabulary_sql(get_concept_map(), args.radlex_version, args.schema)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    if args.out:
        args.out.write_text(sql)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(sql)
    return 0


if __name__ == "__main__":
    sys.exit(main())
