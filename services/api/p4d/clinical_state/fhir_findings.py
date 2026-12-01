"""Imaging finding Observations -> ClinicalFindings and their evidence.

Two kinds of Observation arrive in the same shape: the findings an authored
case carries (`status: final`) and the ones report extraction writes
(`status: preliminary`, tag `extracted`; p4d/extraction/fhir.py). Both have
category `imaging`, a code (reviewed SNOMED, or the Patient4D CodeSystem),
`bodySite` and `anatomy-id` extensions, a Present/Absent/Suspected value or
a quantity, a severity component and `derivedFrom` the study.

Reading them back:
- the concept is the Patient4D code, or the reviewed concept behind a SNOMED
  code, or the code's text as a key;
- anatomy is the `anatomy-id` extensions, else the body site through the
  registry's reviewed codes;
- `evidenceStatus` is `inferred` for anything preliminary or extracted, so
  the chart and the copilot say so; `imaging_derived` otherwise;
- an extracted finding also gets a document-span evidence entry: the quoted
  sentence, with the report it came from.

Findings from a report's clinical-indication paragraph (section `other`)
are left out by default; they describe the request, not the images.
"""

from __future__ import annotations

import re
from typing import Any

from p4d.anatomy import AnatomyRegistry
from p4d.fhir_terminology import CODESYSTEM_URL, P4D_BASE
from p4d.terminology import ConceptMap

P4D_EXT = f"{P4D_BASE}/StructureDefinition"
P4D_TAG = f"{P4D_BASE}/tag"
SNOMED = "http://snomed.info/sct"
SEVERITY_CODE = "246112005"
ASSERTION_BY_CODE = {"52101004": "present", "2667000": "absent", "415684004": "suspected"}
DEFAULT_SECTIONS = frozenset({"findings", "impression"})
SEVERITIES = {"normal", "mild", "moderate", "severe", "unknown"}
TRAJECTORIES = {"improving", "stable", "worsening", "unknown"}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _ext(obs: dict[str, Any], name: str) -> list[dict[str, Any]]:
    return [e for e in obs.get("extension") or [] if e.get("url") == f"{P4D_EXT}/{name}"]


def _ext_value(obs: dict[str, Any], name: str) -> str | None:
    values = [e.get("valueString") for e in _ext(obs, name) if e.get("valueString")]
    return values[0] if values else None


def is_imaging_finding(obs: dict[str, Any]) -> bool:
    return any(c.get("code") == "imaging" for cat in obs.get("category") or [] for c in cat.get("coding") or [])


def _is_extracted(obs: dict[str, Any]) -> bool:
    tags = (obs.get("meta") or {}).get("tag") or []
    return obs.get("status") == "preliminary" or any(t.get("system") == P4D_TAG and t.get("code") == "extracted" for t in tags)


def _ref_id(reference: dict[str, Any] | None) -> str | None:
    ref = (reference or {}).get("reference") or ""
    return ref.rpartition("/")[2] or None


class FindingReader:
    def __init__(self, registry: AnatomyRegistry, concept_map: ConceptMap, sections: frozenset[str] = DEFAULT_SECTIONS):
        self._registry = registry
        self._sections = sections
        # reviewed SNOMED code -> finding concept, so a coded Observation maps back to its key
        self._concept_by_snomed = {
            r["snomed_code"].strip(): r["concept"]
            for r in concept_map.rows
            if r.get("kind") == "finding" and r.get("snomed_code", "").strip()
        }

    def concept_of(self, obs: dict[str, Any]) -> tuple[str, str]:
        """(concept key, label) for an Observation's code."""
        code = obs.get("code") or {}
        codings = code.get("coding") or []
        label = code.get("text") or next((c.get("display") for c in codings if c.get("display")), None) or "finding"
        for c in codings:
            if c.get("system") == CODESYSTEM_URL and c.get("code"):
                return c["code"], label
        for c in codings:
            if c.get("system") == SNOMED and c.get("code") in self._concept_by_snomed:
                return self._concept_by_snomed[c["code"]], label
        return _slug(code.get("text") or next((c.get("display") for c in codings if c.get("display")), "finding")), label

    def anatomy_of(self, obs: dict[str, Any]) -> list[str]:
        ids = [e["valueString"] for e in _ext(obs, "anatomy-id") if self._registry.has(e.get("valueString", ""))]
        if ids:
            return list(dict.fromkeys(ids))
        for c in (obs.get("bodySite") or {}).get("coding") or []:
            anatomy_id = self._registry.by_code(c.get("system", ""), c.get("code", ""))
            if anatomy_id:
                return [anatomy_id]
        return []

    def finding(self, obs: dict[str, Any], cutoff: str | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
        """The ClinicalFinding and evidence entries for one Observation, or None to skip it."""
        if not is_imaging_finding(obs):
            return None
        section = _ext_value(obs, "report-section")
        if section and section not in self._sections:
            return None
        observed = obs.get("effectiveDateTime") or obs.get("issued")
        available = obs.get("issued") or observed
        if not observed:
            return None
        if cutoff and available > cutoff:
            return None

        concept, label = self.concept_of(obs)
        extracted = _is_extracted(obs)
        source = _ext_value(obs, "source") or ""
        finding: dict[str, Any] = {
            "id": f"fnd-{obs['id']}",
            "concept": concept,
            "label": label,
            "anatomyIds": self.anatomy_of(obs),
            "assertion": self._assertion(obs),
            "evidenceStatus": "inferred" if extracted or source.startswith("ai_") else "imaging_derived",
            "observedAt": observed,
            "availableAt": available,
            "evidenceIds": [f"fhir-Observation-{obs['id']}"],
        }
        codes = [c for c in (obs.get("code") or {}).get("coding") or [] if c.get("system") != CODESYSTEM_URL and c.get("code")]
        if codes:
            finding["codes"] = [{k: v for k, v in c.items() if k in ("system", "code", "display")} for c in codes]
        severity = _ext_value(obs, "severity") or self._component_text(obs, SEVERITY_CODE)
        if severity in SEVERITIES:
            finding["severity"] = severity
        trajectory = _ext_value(obs, "trajectory") or self._component_text(obs, "trajectory")
        if trajectory in TRAJECTORIES:
            finding["trajectory"] = trajectory
        quantity = obs.get("valueQuantity")
        if quantity and "value" in quantity:
            finding["measurement"] = {"value": quantity["value"], "unit": quantity.get("unit") or quantity.get("code") or "", "label": label}
        study_id = next(
            (_ref_id(r) for r in obs.get("derivedFrom") or [] if (r.get("reference") or "").startswith("ImagingStudy/")), None
        )
        if study_id:
            finding["studyId"] = f"fhir-{study_id}"

        evidence = [{
            "id": f"fhir-Observation-{obs['id']}",
            "kind": "fhir_resource",
            "label": self._evidence_label(obs, label),
            "fhir": {"resourceType": "Observation", "id": obs["id"]},
            "observedAt": observed,
            "availableAt": available,
            **({"studyId": finding["studyId"]} if study_id else {}),
        }]
        quote = next((n.get("text") for n in obs.get("note") or [] if n.get("text")), None)
        report_id = next((_ref_id(e.get("valueReference")) for e in _ext(obs, "report") if e.get("valueReference")), None)
        if quote and report_id:
            span: dict[str, Any] = {"text": quote}
            offsets = _ext_value(obs, "report-span") or ""
            if re.fullmatch(r"\d+-\d+", offsets):
                start, end = (int(x) for x in offsets.split("-"))
                span.update(start=start, end=end)
            evidence.append({
                "id": f"span-{obs['id']}",
                "kind": "document_span",
                "label": quote,
                "fhir": {"resourceType": "DiagnosticReport", "id": report_id},
                "span": span,
                "observedAt": observed,
                "availableAt": available,
            })
            finding["evidenceIds"].append(f"span-{obs['id']}")
        return finding, evidence

    @staticmethod
    def _assertion(obs: dict[str, Any]) -> str:
        stated = _ext_value(obs, "assertion")
        if stated in ASSERTION_BY_CODE.values() or stated == "unknown":
            return stated
        for c in (obs.get("valueCodeableConcept") or {}).get("coding") or []:
            if c.get("system") == SNOMED and c.get("code") in ASSERTION_BY_CODE:
                return ASSERTION_BY_CODE[c["code"]]
        if obs.get("valueQuantity"):
            return "present"
        return "unknown"

    @staticmethod
    def _component_text(obs: dict[str, Any], key: str) -> str | None:
        for comp in obs.get("component") or []:
            code = comp.get("code") or {}
            if code.get("text") == key or any(c.get("code") == key for c in code.get("coding") or []):
                return (comp.get("valueCodeableConcept") or {}).get("text") or comp.get("valueString")
        return None

    @staticmethod
    def _evidence_label(obs: dict[str, Any], label: str) -> str:
        quantity = obs.get("valueQuantity")
        if quantity and "value" in quantity:
            return f"{label}: {quantity['value']} {quantity.get('unit', '')}".strip()
        value = next((c.get("display") for c in (obs.get("valueCodeableConcept") or {}).get("coding") or [] if c.get("display")), None)
        return f"{label}: {value.lower()}" if value else label
