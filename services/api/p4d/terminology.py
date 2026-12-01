"""Standard codes for Patient4D concepts (packages/contracts/terminology/).

concept-map.csv is the single mapping from a local concept key (a finding
concept such as ``pleural_effusion`` or an anatomy id such as ``heart``) to
standard codes:

- SNOMED CT: the primary code (OMOP standard vocabulary);
- RadLex and RadElement: kept alongside for radiology detail;
- LOINC: for concepts that are measurements or procedures.

Codes are only ever entered after a person has checked them in the official
browser (SNOMED, RadLex, RadElement.org, LOINC, OHDSI Athena). A row with no
codes is ``unmapped`` (not reviewed yet) or ``no_match`` (reviewed, nothing
fits); neither ever produces a code. Nothing here invents or guesses codes.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from p4d.settings import get_settings

MAP_FILE = "terminology/concept-map.csv"
SYSTEMS_FILE = "terminology/code-systems.json"

COLUMNS = [
    "concept", "kind", "display",
    "snomed_code", "snomed_display",
    "radlex_rid", "radlex_display",
    "radelement_id", "radelement_display",
    "loinc_code", "loinc_display",
    "mapping_type", "reviewed_by", "reviewed_on", "source_versions", "notes",
]  # fmt: skip
KINDS = {"finding", "anatomy"}
# How the primary (SNOMED) code relates to the local concept.
#   exact / broader / narrower / related: reviewed, with codes
#   no_match: reviewed, nothing fits;  unmapped: not reviewed yet
MAPPING_TYPES = {"exact", "broader", "narrower", "related", "no_match", "unmapped"}
WITHOUT_CODES = {"no_match", "unmapped"}

# (system key in code-systems.json, code column, display column, accepted code format)
CODE_COLUMNS = [
    ("snomed", "snomed_code", "snomed_display", re.compile(r"^\d{6,18}$")),
    ("radlex", "radlex_rid", "radlex_display", re.compile(r"^RID\d+$")),
    ("radelement", "radelement_id", "radelement_display", re.compile(r"^RDES?\d+(\.\d+)?$")),
    ("loinc", "loinc_code", "loinc_display", re.compile(r"^\d{1,7}-\d$")),
]


@dataclass(frozen=True)
class ConceptMapping:
    concept: str
    kind: str
    display: str
    row: dict[str, str]

    def code(self, column: str) -> str:
        return self.row.get(column, "").strip()

    @property
    def has_codes(self) -> bool:
        return any(self.code(column) for _, column, _, _ in CODE_COLUMNS)


class ConceptMap:
    def __init__(self, rows: list[dict[str, str]], systems: dict[str, dict[str, Any]]):
        self.rows = rows
        self.systems = systems
        self._by_key = {
            (r.get("kind", ""), r.get("concept", "")): ConceptMapping(r["concept"], r["kind"], r.get("display", ""), r)
            for r in rows
            if r.get("concept") and r.get("kind")
        }

    @classmethod
    def load(cls, contracts_dir: Path) -> ConceptMap:
        with (contracts_dir / MAP_FILE).open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames != COLUMNS:
                raise ValueError(f"{MAP_FILE}: columns must be exactly {', '.join(COLUMNS)}")
            rows = [dict(r) for r in reader]
        systems = json.loads((contracts_dir / SYSTEMS_FILE).read_text())["systems"]
        return cls(rows, systems)

    def get(self, kind: str, concept: str) -> ConceptMapping | None:
        return self._by_key.get((kind, concept))

    def codings(self, kind: str, concept: str) -> list[dict[str, str]]:
        """FHIR-style Codings for a concept, SNOMED first. Empty when the concept has no reviewed codes."""
        mapping = self.get(kind, concept)
        if mapping is None:
            return []
        codings = []
        for system, code_column, display_column, _ in CODE_COLUMNS:
            code = mapping.code(code_column)
            if code:
                codings.append({"system": self.systems[system]["uri"], "code": code, "display": mapping.code(display_column)})
        return codings

    def errors(self, anatomy_ids: list[str] | None = None) -> list[str]:
        """Every problem with the map; empty when it is valid."""
        problems: list[str] = []
        seen: set[tuple[str, str]] = set()
        for line, row in enumerate(self.rows, start=2):  # line 1 is the header
            where = f"{MAP_FILE}:{line} ({row.get('concept', '')})"
            kind, concept = row.get("kind", ""), row.get("concept", "")
            if not concept or kind not in KINDS:
                problems.append(f"{where}: needs a concept and a kind ({' / '.join(sorted(KINDS))})")
                continue
            if (kind, concept) in seen:
                problems.append(f"{where}: duplicate {kind} '{concept}'")
            seen.add((kind, concept))
            if not row.get("display", "").strip():
                problems.append(f"{where}: display is empty")
            mapping_type = row.get("mapping_type", "")
            if mapping_type not in MAPPING_TYPES:
                problems.append(f"{where}: mapping_type '{mapping_type}' is not one of {', '.join(sorted(MAPPING_TYPES))}")
            has_codes = False
            for system, code_column, display_column, pattern in CODE_COLUMNS:
                code = row.get(code_column, "").strip()
                if not code:
                    if row.get(display_column, "").strip():
                        problems.append(f"{where}: {display_column} is set but {code_column} is empty")
                    continue
                has_codes = True
                if not pattern.match(code):
                    problems.append(f"{where}: {code_column} '{code}' is not a valid {self.systems[system]['name']} code")
                if not row.get(display_column, "").strip():
                    problems.append(f"{where}: {code_column} needs its {display_column}")
            if has_codes:
                if mapping_type in WITHOUT_CODES:
                    problems.append(f"{where}: has codes, so mapping_type cannot be '{mapping_type}'")
                if not row.get("snomed_code", "").strip() and kind == "finding":
                    problems.append(f"{where}: a coded finding needs a SNOMED CT code (the primary code)")
                for column in ("reviewed_by", "reviewed_on", "source_versions"):
                    if not row.get(column, "").strip():
                        problems.append(f"{where}: codes need {column} (who checked them, when, and against which releases)")
                if row.get("reviewed_on", "").strip():
                    try:
                        date.fromisoformat(row["reviewed_on"].strip())
                    except ValueError:
                        problems.append(f"{where}: reviewed_on must be a date (YYYY-MM-DD)")
            elif mapping_type not in WITHOUT_CODES and mapping_type in MAPPING_TYPES:
                problems.append(f"{where}: mapping_type '{mapping_type}' needs at least one code")
        if anatomy_ids is not None:
            mapped = {concept for kind, concept in seen if kind == "anatomy"}
            problems += [f"{MAP_FILE}: anatomy id '{a}' has no row" for a in anatomy_ids if a not in mapped]
            problems += [f"{MAP_FILE}: anatomy '{a}' is not in the anatomy registry" for a in sorted(mapped - set(anatomy_ids))]
        return problems


@lru_cache
def get_concept_map() -> ConceptMap:
    return ConceptMap.load(get_settings().contracts_dir)
