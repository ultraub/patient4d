"""Reports in from FHIR, findings out to FHIR."""

from __future__ import annotations

import base64

import pytest

from p4d.extraction import build_extraction, findings_to_fhir, reports_from_fhir, transaction

HTEST = {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HTEST"}
TEXT = "FINDINGS: Moderate bilateral pleural effusions. No pneumothorax. Heart size is normal.\nIMPRESSION: Effusions."


def report(**overrides):
    base = {
        "resourceType": "DiagnosticReport", "id": "rpt-1", "status": "final",
        "meta": {"security": [HTEST], "tag": [{"system": "http://patient4d.example.org/case", "code": "HF001"}]},
        "code": {"coding": [{"system": "http://loinc.org", "code": "36643-5"}], "text": "XR Chest 2 Views"},
        "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/e1"},
        "effectiveDateTime": "2026-11-02T16:45:00Z", "issued": "2026-11-02T17:30:00Z",
        "imagingStudy": [{"reference": "ImagingStudy/study-1"}],
        "presentedForm": [{"contentType": "text/plain", "data": base64.b64encode(TEXT.encode()).decode()},
                          {"contentType": "application/pdf", "data": "AAAA"}],
        "conclusion": "Effusions.",
    }
    return {**base, **overrides}


STUDIES = [{"resourceType": "ImagingStudy", "id": "study-1", "series": [{"modality": {"code": "DX"}}]}]


def test_reports_from_fhir_takes_the_plain_text_and_the_study_modality():
    out = reports_from_fhir([report()], STUDIES)
    assert len(out) == 1
    r = out[0]
    assert (r["id"], r["patientId"], r["studyId"], r["modality"]) == ("rpt-1", "p1", "study-1", "DX")
    assert r["text"] == TEXT and r["synthetic"] is True and r["performedAt"] == "2026-11-02T16:45:00Z"


def test_reports_without_a_study_or_text_are_left_out_and_real_data_is_not_synthetic():
    lab = report(id="lab", imagingStudy=None, presentedForm=None, conclusion=None)
    for key in ("imagingStudy", "presentedForm", "conclusion"):
        lab.pop(key)
    real = report(id="real", meta={})
    out = reports_from_fhir([lab, real], STUDIES)
    assert [r["id"] for r in out] == ["real"] and out[0]["synthetic"] is False


def extraction(findings):
    r = reports_from_fhir([report()], STUDIES)[0]
    return build_extraction(r, findings, {"name": "claude", "model": "claude-opus-5-5", "servedBy": "claude-opus-5-5", "promptVersion": "v1"})


def test_findings_become_preliminary_observations_with_device_and_provenance():
    ext = extraction([
        {"quote": "Moderate bilateral pleural effusions", "term": "pleural effusion", "concept": "pleural_effusion",
         "anatomyIds": ["pleural_space_left", "pleural_space_right"], "laterality": "bilateral", "assertion": "present",
         "severity": "moderate", "section": "findings"},
        {"quote": "No pneumothorax", "term": "pneumothorax", "anatomyIds": ["pleural_space_left"], "laterality": "unspecified",
         "assertion": "absent", "severity": "unknown", "section": "findings"},
        {"quote": "Heart size is normal", "term": "cardiothoracic ratio", "anatomyIds": ["heart"], "laterality": "not_applicable",
         "assertion": "present", "section": "findings", "measurement": {"value": 0.48, "unit": "1", "label": "CTR"}},
    ])
    resources = findings_to_fhir(ext, report())
    kinds = [r["resourceType"] for r in resources]
    assert kinds == ["Device", "Observation", "Observation", "Observation", "Provenance"]
    device, effusion, ptx, ctr, prov = resources
    assert device["id"] == "p4d-extractor-claude"

    assert effusion["id"] == "rpt-1-f1-extracted" and effusion["status"] == "preliminary"
    assert effusion["meta"]["security"] == [{**HTEST, "display": "test health data"}]
    assert {t["code"] for t in effusion["meta"]["tag"]} == {"HF001", "extracted"}
    assert effusion["code"]["text"] == "pleural effusion"
    # pleural_effusion is unmapped in the committed map: a local code, never an invented SNOMED one
    assert effusion["code"]["coding"][0]["system"].endswith("/CodeSystem/concepts") and effusion["code"]["coding"][0]["code"] == "pleural_effusion"
    assert effusion["bodySite"]["coding"][0] == {"system": "http://snomed.info/sct", "code": "44067009", "display": "Left pleural space"}
    assert effusion["valueCodeableConcept"]["coding"][0]["code"] == "52101004"
    assert effusion["derivedFrom"] == [{"reference": "ImagingStudy/study-1"}]  # R4 derivedFrom cannot name a DiagnosticReport
    assert {"url": "http://patient4d.example.org/fhir/StructureDefinition/report", "valueReference": {"reference": "DiagnosticReport/rpt-1"}} in effusion["extension"]
    assert effusion["encounter"] == {"reference": "Encounter/e1"} and effusion["effectiveDateTime"] == "2026-11-02T16:45:00Z"
    assert effusion["note"] == [{"text": "Moderate bilateral pleural effusions"}]
    ext_by = {e["url"].rsplit("/", 1)[1]: e["valueString"] for e in effusion["extension"] if "valueString" in e and not e["url"].endswith("anatomy-id")}
    assert ext_by["severity"] == "moderate" and ext_by["source"] == "report_extraction" and ext_by["evidence-id"] == "rpt-1-f1"
    assert ext_by["assertion"] == "present"
    assert ext_by["report-span"] == f"{TEXT.index('Moderate')}-{TEXT.index('Moderate') + len('Moderate bilateral pleural effusions')}"
    assert [e["valueString"] for e in effusion["extension"] if e["url"].endswith("anatomy-id")] == ["pleural_space_left", "pleural_space_right"]
    assert effusion["component"][0]["valueCodeableConcept"] == {"text": "moderate"}

    assert ptx["valueCodeableConcept"]["coding"][0]["code"] == "2667000" and "component" not in ptx
    assert ctr["valueQuantity"] == {"value": 0.48, "unit": "1"}  # not a known unit: text only, no guessed UCUM code
    assert "valueCodeableConcept" not in ctr

    assert prov["target"] == [{"reference": f"Observation/{o['id']}"} for o in (effusion, ptx, ctr)]
    assert prov["agent"][0]["who"] == {"reference": "Device/p4d-extractor-claude"}
    assert prov["entity"][0]["what"] == {"reference": "DiagnosticReport/rpt-1"}
    assert "not reviewed" in prov["reason"][0]["text"]


def test_unknown_assertion_has_no_value():
    ext = extraction([{"quote": "Heart size is normal", "term": "x", "anatomyIds": [], "laterality": "unspecified",
                       "assertion": "unknown", "section": "other"}])
    obs = findings_to_fhir(ext, report())[1]
    assert "valueCodeableConcept" not in obs and obs["dataAbsentReason"]
    assert "bodySite" not in obs


def test_transaction_puts_by_fixed_id_once():
    device = {"resourceType": "Device", "id": "d"}
    b = transaction([device, {"resourceType": "Observation", "id": "a"}, device, {"resourceType": "Provenance", "id": "b"}])
    assert [e["request"]["url"] for e in b["entry"]] == ["Device/d", "Observation/a", "Provenance/b"]
    assert all(e["request"]["method"] == "PUT" for e in b["entry"])


@pytest.mark.parametrize("unit,expect_ucum", [("mm[Hg]", True), ("cm", True), ("bpm", True), ("beats per minute", False), ("ratio", False)])
def test_known_units_get_a_ucum_code(unit, expect_ucum):
    ext = extraction([{"quote": "Heart size is normal", "term": "m", "anatomyIds": [], "laterality": "unspecified",
                       "assertion": "present", "section": "findings", "measurement": {"value": 1, "unit": unit}}])
    q = findings_to_fhir(ext, report())[1]["valueQuantity"]
    assert ("system" in q) is expect_ucum
