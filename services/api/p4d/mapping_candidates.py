"""Candidate standard concepts for extracted findings (pipeline step 2). Search only: no model, no codes.

For every distinct term the extraction produced:
- if the concept map already has reviewed codes for it, those are reported and nothing is searched;
- otherwise the OMOP vocabulary is searched (read-only): SNOMED CT for findings and
  anatomy, LOINC for measurements. Results are candidates for a person to review,
  written to a review file; nothing here ever becomes a code by itself.
- findings and measurements also list matching RadElement CDEs (p4d.radelement):
  hints for meaning and allowed values, not codes.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Protocol

from p4d import contracts
from p4d.anatomy import get_registry
from p4d.terminology import ConceptMap, get_concept_map

FINDING_DOMAINS = ["Condition", "Observation", "Measurement", "Procedure"]
ANATOMY_DOMAINS = ["Spec Anatomic Site"]
SEARCH_LIMIT = 8
REVIEW_CANDIDATES = 5
QUOTES_KEPT = 3


class RadElementSearch(Protocol):
    def search(self, term: str, limit: int = 3) -> list[dict[str, Any]]: ...


class VocabularySearch(Protocol):
    def search(
        self,
        text: str,
        vocabulary_ids: list[str],
        *,
        standard_only: bool = False,
        domain_ids: list[str] | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...


def _candidate(row: dict[str, Any]) -> dict[str, Any]:
    candidate = {
        "vocabularyId": row["vocabulary_id"],
        "conceptId": int(row["concept_id"]),
        "conceptCode": str(row["concept_code"]),
        "conceptName": row["concept_name"],
        "domainId": row["domain_id"],
        "standard": row["standard_concept"] == "S",
        "exactName": bool(row.get("exact")),
    }
    if row.get("concept_class_id"):
        candidate["conceptClassId"] = row["concept_class_id"]
    if row.get("matched_name"):
        candidate["matchedName"] = row["matched_name"]
    return candidate


class CandidateFinder:
    def __init__(
        self,
        vocabulary: VocabularySearch | None,
        concept_map: ConceptMap | None = None,
        radelement: RadElementSearch | None = None,
    ):
        self._vocab = vocabulary
        self._map = concept_map or get_concept_map()
        self._radelement = radelement
        self._cache: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def _search(self, kind: str, term: str) -> list[dict[str, Any]]:
        if self._vocab is None:
            return []
        key = (kind, term.lower())
        if key not in self._cache:
            if kind == "measurement":
                rows = self._vocab.search(term, ["LOINC"], standard_only=True, domain_ids=["Measurement"], limit=SEARCH_LIMIT)
            else:
                domains = ANATOMY_DOMAINS if kind == "anatomy" else FINDING_DOMAINS
                rows = self._vocab.search(term, ["SNOMED"], standard_only=True, domain_ids=domains, limit=SEARCH_LIMIT)
                if not rows:  # widen once: any domain, standard or not (the reviewer sees which)
                    rows = self._vocab.search(term, ["SNOMED"], limit=SEARCH_LIMIT)
            if not rows:
                rows = self._relaxed(kind, term)
            self._cache[key] = [_candidate(r) for r in rows]
        return self._cache[key]

    def search(self, kind: str, term: str) -> list[dict[str, Any]]:
        """Candidates for one phrasing (cached). Used again by step 4 for alternative phrasings."""
        return self._search(kind, term)

    def radelement_search(self, kind: str, term: str) -> list[dict[str, Any]]:
        """Matching RadElement CDEs for findings and measurements; anatomy is not what CDEs describe."""
        if self._radelement is None or kind == "anatomy":
            return []
        return self._radelement.search(term)

    def _relaxed(self, kind: str, term: str) -> list[dict[str, Any]]:
        """When every word must match and nothing does, try each variant with one word left out."""
        assert self._vocab is not None
        words = term.split()
        if len(words) < 2:
            return []
        vocabularies, domains = (["LOINC"], ["Measurement"]) if kind == "measurement" else (
            ["SNOMED"], ANATOMY_DOMAINS if kind == "anatomy" else FINDING_DOMAINS
        )
        found: dict[int, dict[str, Any]] = {}
        for skip in range(len(words)):
            variant = " ".join(w for i, w in enumerate(words) if i != skip)
            for row in self._vocab.search(variant, vocabularies, standard_only=True, domain_ids=domains, limit=SEARCH_LIMIT):
                found.setdefault(int(row["concept_id"]), {**row, "exact": False})
        return list(found.values())[:SEARCH_LIMIT]

    def for_extractions(self, extractions: list[dict[str, Any]]) -> list[dict[str, Any]]:
        registry = get_registry()
        groups: dict[tuple[str, str], dict[str, Any]] = {}

        def add(kind: str, term: str, quote: str, concept: str | None = None) -> None:
            entry = groups.setdefault(
                (kind, concept or term.lower()), {"term": term, "kind": kind, "occurrences": 0, "quotes": [], "candidates": []}
            )
            if concept:
                entry["concept"] = concept
            entry["occurrences"] += 1
            if quote not in entry["quotes"] and len(entry["quotes"]) < QUOTES_KEPT:
                entry["quotes"].append(quote)

        for extraction in extractions:
            for finding in extraction["findings"]:
                add("finding", finding["term"], finding["quote"], finding.get("concept"))
                for anatomy_id in finding["anatomyIds"]:
                    add("anatomy", registry.label(anatomy_id), finding["quote"], anatomy_id)
                if not finding["anatomyIds"] and finding.get("anatomyText"):
                    add("anatomy", finding["anatomyText"], finding["quote"])
                if "measurement" in finding:
                    label = finding["measurement"].get("label") or finding["term"]
                    add("measurement", label, finding["quote"])

        results = []
        for (kind, _), entry in sorted(groups.items(), key=lambda item: (item[0][0], item[1]["term"].lower())):
            map_kind = "anatomy" if kind == "anatomy" else "finding"
            codes = self._map.codings(map_kind, entry["concept"]) if entry.get("concept") else []
            if codes:
                entry["conceptMapCodes"] = codes
            else:
                entry["candidates"] = self._search(kind, entry["term"])
                radelement = self.radelement_search(kind, entry["term"])
                if radelement:
                    entry["radElement"] = radelement
            results.append(contracts.validate("MappingCandidates", entry))
        return results


REVIEW_COLUMNS = [
    "kind", "term", "concept", "occurrences", "example_quote", "already_mapped",
    "status", "proposed", "relationship", "confidence", "reason", "critic", "checks", "searched_terms",
    "radelement_proposed", "radelement_values", "radelement_candidates",
    *[f"candidate_{i}" for i in range(1, REVIEW_CANDIDATES + 1)],
    "chosen_vocabulary", "chosen_code", "mapping_type", "reviewed_by", "notes",
]  # fmt: skip


def _concept_label(c: dict[str, Any]) -> str:
    flags = ("" if c["standard"] else " [non-standard]") + (" [exact]" if c["exactName"] else "")
    return f"{c['vocabularyId']} {c['conceptCode']} | {c['conceptName']} | {c['domainId']}{flags}"


def write_review_file(candidates: list[dict[str, Any]], path: Path, proposals: list[dict[str, Any]] | None = None) -> None:
    """One row per term, step-4 proposal first when there is one. Reviewers fill the chosen_* columns;
    accepted codes then go into concept-map.csv. A proposal is never copied into chosen_* automatically."""
    by_term = {(p["kind"], p.get("concept") or p["term"].lower()): p for p in proposals or []}
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=REVIEW_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for entry in candidates:
            row = {c: "" for c in REVIEW_COLUMNS}
            row.update(
                kind=entry["kind"],
                term=entry["term"],
                concept=entry.get("concept", ""),
                occurrences=entry["occurrences"],
                example_quote=entry["quotes"][0] if entry["quotes"] else "",
                already_mapped="; ".join(f"{c['code']} {c['display']}" for c in entry.get("conceptMapCodes", [])),
            )
            proposal = by_term.get((entry["kind"], entry.get("concept") or entry["term"].lower()))
            if proposal:
                row.update(status=proposal["status"], checks="; ".join(proposal["checks"]), searched_terms="; ".join(proposal["searchedTerms"]))
                if "proposal" in proposal:
                    chosen = proposal["proposal"]
                    row.update(
                        proposed=_concept_label(chosen["concept"]),
                        relationship=chosen["relationship"],
                        confidence=chosen["confidence"],
                        reason=chosen["reason"],
                    )
                if "critic" in proposal:
                    row["critic"] = f"{proposal['critic']['verdict']}: {proposal['critic']['reason']}"
                if "radElement" in proposal:
                    picked = proposal["radElement"]
                    row["radelement_proposed"] = f"{picked['elementId']} | {picked['name']} | {picked['status']} | {picked['reason']}"
                    row["radelement_values"] = "; ".join(picked.get("values", []))
            row["radelement_candidates"] = " || ".join(
                f"{r['elementId']} {r['name']} [{r['status']}] ({', '.join(r['sets'][:1]) or 'no set'})" for r in entry.get("radElement", [])
            )
            for i, c in enumerate(entry["candidates"][:REVIEW_CANDIDATES], start=1):
                row[f"candidate_{i}"] = _concept_label(c)
            writer.writerow(row)
