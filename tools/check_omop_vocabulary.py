#!/usr/bin/env python3
"""Check the read-only connection to the OMOP CDM used for vocabulary lookups.

    services/api/.venv/bin/python tools/check_omop_vocabulary.py [--search "pleural effusion"]

Needs P4D_OMOP_HOST / P4D_OMOP_DB / P4D_OMOP_USER in the environment or in
the repository's .env file, and the password in ~/.pgpass. Prints what the
mapping pipeline relies on: read-only session, vocabulary schema and releases,
concept counts, whether the MI-CDM tables exist, and a sample search.
Never writes to the database.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from p4d.vocabulary_db import OmopDbSettings, OmopVocabulary, VocabularyDbError, load_dotenv  # noqa: E402

VOCABULARIES = ["SNOMED", "LOINC", "RadLex", "DICOM", "UCUM"]
MI_CDM_TABLES = ["image_occurrence", "image_feature"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--search", default="pleural effusion", help="sample text to look up in SNOMED")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    try:
        settings = OmopDbSettings.from_env()
        print(f"Connecting to {settings.describe()} (read-only)")
        with OmopVocabulary.open(settings) as vocab:
            print(f"Session read-only: {vocab.scalar('SHOW transaction_read_only')}")
            print(f"Server: {vocab.scalar('SHOW server_version')}")
            print(f"Vocabulary schema: {vocab.schema}")
            print("\nVocabulary releases:")
            for row in vocab.vocabulary_versions(VOCABULARIES):
                print(f"  {row['vocabulary_id']:<8} {row['vocabulary_version']}")
            print("\nValid concepts per vocabulary (standard / all):")
            for row in vocab.rows(
                "SELECT vocabulary_id, count(*) FILTER (WHERE standard_concept = 'S') AS standard, count(*) AS total "
                "FROM {s}.concept WHERE vocabulary_id = ANY(%(v)s) AND invalid_reason IS NULL GROUP BY vocabulary_id "
                "ORDER BY vocabulary_id",
                {"v": VOCABULARIES},
            ):
                print(f"  {row['vocabulary_id']:<8} {row['standard']:>9,} / {row['total']:,}")
            tables = vocab.rows(
                "SELECT table_schema, table_name FROM information_schema.tables WHERE lower(table_name) = ANY(%(t)s) "
                "ORDER BY 1, 2",
                {"t": MI_CDM_TABLES},
            )
            print("\nMI-CDM tables:", ", ".join(f"{t['table_schema']}.{t['table_name']}" for t in tables) or "not found")
            print(f'\nSample SNOMED search: "{args.search}"')
            for row in vocab.search(args.search, ["SNOMED"], limit=8):
                print(
                    f"  {row['concept_id']:>10}  {row['concept_code']:<18} {row['standard_concept'] or '-'}  "
                    f"{row['domain_id']:<12} {row['concept_name']}"
                )
    except VocabularyDbError as exc:
        print(f"Not ready: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # connection errors: report the type and message, never the settings' secrets
        print(f"Could not query the CDM: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
