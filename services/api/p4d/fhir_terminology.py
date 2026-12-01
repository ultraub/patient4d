"""The concept map as FHIR terminology resources, for HAPI.

packages/contracts/terminology/concept-map.csv stays the reviewed master in
git. This module renders it as

- a CodeSystem of Patient4D's local concepts (finding concepts and anatomy
  ids), so FHIR resources can carry a local code before a standard one is
  reviewed, and
- a ConceptMap from that CodeSystem to the standard systems (SNOMED CT
  first), one group per target system, with the reviewed relationship as the
  FHIR equivalence.

Publishing them to WintEHR's HAPI server gives every consumer (the chart, the
copilot's FHIR reads, the OMOP sync) one place to resolve a local concept, and
HAPI's ConceptMap/$translate answers mapping questions without this code.
Rows not yet reviewed (`unmapped`) produce no map entry; rows reviewed with no
fitting code (`no_match`) are recorded as `unmatched`.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

from p4d.terminology import CODE_COLUMNS, WITHOUT_CODES, ConceptMap

P4D_BASE = "http://patient4d.example.org/fhir"
CODESYSTEM_URL = f"{P4D_BASE}/CodeSystem/concepts"
CONCEPTMAP_URL = f"{P4D_BASE}/ConceptMap/concepts-to-standard"
CODESYSTEM_ID = "p4d-concepts"
CONCEPTMAP_ID = "p4d-concepts-to-standard"

# concept-map.csv mapping_type -> FHIR R4 ConceptMap.group.element.target.equivalence
EQUIVALENCE = {"exact": "equivalent", "broader": "wider", "narrower": "narrower", "related": "relatedto", "no_match": "unmatched"}

HTEST = {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HTEST", "display": "test health data"}


def _version(concept_map: ConceptMap) -> str:
    digest = hashlib.sha256(repr(sorted(tuple(sorted(r.items())) for r in concept_map.rows)).encode()).hexdigest()[:12]
    return f"{datetime.now(UTC):%Y-%m-%d}+{digest}"


def code_system(concept_map: ConceptMap) -> dict[str, Any]:
    concepts = [
        {
            "code": r["concept"],
            "display": r.get("display") or r["concept"],
            "property": [{"code": "kind", "valueCode": r["kind"]}],
        }
        for r in concept_map.rows
        if r.get("concept") and r.get("kind")
    ]
    return {
        "resourceType": "CodeSystem",
        "id": CODESYSTEM_ID,
        "meta": {"security": [HTEST]},
        "url": CODESYSTEM_URL,
        "version": _version(concept_map),
        "name": "Patient4DConcepts",
        "title": "Patient4D local concepts",
        "status": "draft",
        "experimental": True,
        "publisher": "Patient4D (synthetic demonstration)",
        "description": (
            "Local keys for findings and anatomy used by Patient4D before, or alongside, standard codes. "
            "Generated from packages/contracts/terminology/concept-map.csv; the CSV is the reviewed source."
        ),
        "caseSensitive": True,
        "content": "complete",
        "count": len(concepts),
        "property": [{"code": "kind", "type": "code", "description": "finding or anatomy"}],
        "concept": concepts,
    }


def concept_map(concept_map: ConceptMap) -> dict[str, Any]:
    groups: dict[str, dict[str, Any]] = {}
    for r in concept_map.rows:
        mapping_type = r.get("mapping_type", "")
        if not r.get("concept") or mapping_type == "unmapped" or mapping_type not in EQUIVALENCE:
            continue
        element = {"code": r["concept"], "display": r.get("display") or r["concept"]}
        if mapping_type in WITHOUT_CODES:
            group = groups.setdefault("http://snomed.info/sct", {"source": CODESYSTEM_URL, "target": "http://snomed.info/sct", "element": []})
            target: dict[str, Any] = {"equivalence": "unmatched"}
            if r.get("notes", "").strip():
                target["comment"] = r["notes"].strip()
            group["element"].append({**element, "target": [target]})
            continue
        for system, code_column, display_column, _ in CODE_COLUMNS:
            code = r.get(code_column, "").strip()
            if not code:
                continue
            uri = concept_map.systems[system]["uri"]
            group = groups.setdefault(uri, {"source": CODESYSTEM_URL, "target": uri, "element": []})
            target = {"code": code, "display": r.get(display_column, "").strip(), "equivalence": EQUIVALENCE[mapping_type]}
            comment = ", ".join(x for x in (f"reviewed by {r.get('reviewed_by', '').strip()} {r.get('reviewed_on', '').strip()}".strip(),
                                            r.get("source_versions", "").strip()) if x)
            if comment:
                target["comment"] = comment
            group["element"].append({**element, "target": [target]})
    return {
        "resourceType": "ConceptMap",
        "id": CONCEPTMAP_ID,
        "meta": {"security": [HTEST]},
        "url": CONCEPTMAP_URL,
        "version": _version(concept_map),
        "name": "Patient4DConceptsToStandard",
        "title": "Patient4D concepts to standard terminologies",
        "status": "draft",
        "experimental": True,
        "publisher": "Patient4D (synthetic demonstration)",
        "description": "Reviewed mappings from Patient4D local concepts to SNOMED CT (primary), RadLex, RadElement and LOINC.",
        "sourceUri": CODESYSTEM_URL,
        "group": [groups[k] for k in sorted(groups)],
    }


def transaction(cm: ConceptMap) -> dict[str, Any]:
    """One transaction that PUTs both resources with fixed ids (safe to re-run)."""
    return {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {"resource": code_system(cm), "request": {"method": "PUT", "url": f"CodeSystem/{CODESYSTEM_ID}"}},
            {"resource": concept_map(cm), "request": {"method": "PUT", "url": f"ConceptMap/{CONCEPTMAP_ID}"}},
        ],
    }
