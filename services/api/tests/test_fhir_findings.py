"""Imaging finding Observations (authored and extracted) become findings, evidence and organ state."""

from __future__ import annotations

from p4d.anatomy import get_registry
from p4d.clinical_state import FhirStateEngine
from p4d.clinical_state.fhir_findings import FindingReader
from p4d.clinical_state.rules import organ_states, supersede
from p4d.terminology import get_concept_map

EXT = "http://patient4d.example.org/fhir/StructureDefinition"
LOCAL = "http://patient4d.example.org/fhir/CodeSystem/concepts"
SNOMED = "http://snomed.info/sct"
IMAGING = [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "imaging"}]}]


def authored(id="cxr-cardiomegaly", **over):
    obs = {
        "resourceType": "Observation", "id": id, "status": "final", "category": IMAGING,
        "code": {"coding": [{"system": SNOMED, "code": "8186001", "display": "Cardiomegaly"}], "text": "cardiomegaly"},
        "subject": {"reference": "Patient/p1"}, "effectiveDateTime": "2026-11-02T16:45:00Z", "issued": "2026-11-02T17:30:00Z",
        "valueCodeableConcept": {"coding": [{"system": SNOMED, "code": "52101004", "display": "Present"}]},
        "bodySite": {"coding": [{"system": SNOMED, "code": "80891009", "display": "Heart"}]},
        "derivedFrom": [{"reference": "ImagingStudy/study-cxr"}],
        "extension": [{"url": f"{EXT}/anatomy-id", "valueString": "heart"}, {"url": f"{EXT}/severity", "valueString": "mild"},
                      {"url": f"{EXT}/source", "valueString": "radiology_report"}],
        "component": [{"code": {"coding": [{"system": SNOMED, "code": "246112005"}]}, "valueCodeableConcept": {"text": "mild"}}],
    }
    return {**obs, **over}


def extracted(id="rpt-f3-extracted", **over):
    obs = {
        "resourceType": "Observation", "id": id, "status": "preliminary", "category": IMAGING,
        "meta": {"tag": [{"system": "http://patient4d.example.org/fhir/tag", "code": "extracted"}]},
        "code": {"coding": [{"system": LOCAL, "code": "pleural_effusion", "display": "pleural effusion"}], "text": "pleural effusion"},
        "subject": {"reference": "Patient/p1"}, "effectiveDateTime": "2026-11-16T10:00:00Z", "issued": "2026-12-01T20:00:00Z",
        "valueCodeableConcept": {"coding": [{"system": SNOMED, "code": "52101004", "display": "Present"}]},
        "bodySite": {"coding": [{"system": SNOMED, "code": "44067009", "display": "Left pleural space"}]},
        "derivedFrom": [{"reference": "ImagingStudy/study-ct"}],
        "note": [{"text": "Moderate bilateral pleural effusions."}],
        "extension": [{"url": f"{EXT}/anatomy-id", "valueString": "pleural_space_left"}, {"url": f"{EXT}/anatomy-id", "valueString": "pleural_space_right"},
                      {"url": f"{EXT}/severity", "valueString": "moderate"}, {"url": f"{EXT}/report-section", "valueString": "findings"},
                      {"url": f"{EXT}/source", "valueString": "report_extraction"}, {"url": f"{EXT}/report-span", "valueString": "120-157"},
                      {"url": f"{EXT}/report", "valueReference": {"reference": "DiagnosticReport/rpt"}}],
    }
    return {**obs, **over}


def reader():
    return FindingReader(get_registry(), get_concept_map())


def test_authored_observation_becomes_an_imaging_derived_finding():
    finding, evidence = reader().finding(authored())
    assert finding["id"] == "fnd-cxr-cardiomegaly" and finding["concept"] == "cardiomegaly" and finding["label"] == "cardiomegaly"
    assert finding["anatomyIds"] == ["heart"] and finding["assertion"] == "present" and finding["severity"] == "mild"
    assert finding["evidenceStatus"] == "imaging_derived" and finding["studyId"] == "fhir-study-cxr"
    assert finding["codes"] == [{"system": SNOMED, "code": "8186001", "display": "Cardiomegaly"}]
    assert (finding["observedAt"], finding["availableAt"]) == ("2026-11-02T16:45:00Z", "2026-11-02T17:30:00Z")
    assert [e["id"] for e in evidence] == ["fhir-Observation-cxr-cardiomegaly"]
    assert evidence[0]["label"] == "cardiomegaly: present" and evidence[0]["fhir"] == {"resourceType": "Observation", "id": "cxr-cardiomegaly"}


def test_extracted_observation_is_inferred_with_a_document_span():
    finding, evidence = reader().finding(extracted())
    assert finding["concept"] == "pleural_effusion" and finding["evidenceStatus"] == "inferred"
    assert finding["anatomyIds"] == ["pleural_space_left", "pleural_space_right"] and finding["severity"] == "moderate"
    assert "codes" not in finding  # a local code is not a standard code
    assert finding["evidenceIds"] == ["fhir-Observation-rpt-f3-extracted", "span-rpt-f3-extracted"]
    span = evidence[1]
    assert span["kind"] == "document_span" and span["fhir"] == {"resourceType": "DiagnosticReport", "id": "rpt"}
    assert span["span"] == {"text": "Moderate bilateral pleural effusions.", "start": 120, "end": 157}


def test_body_site_resolves_anatomy_when_there_is_no_extension_and_absent_and_measured_values_read_back():
    obs = authored(id="x", extension=[], component=[], valueCodeableConcept={"coding": [{"system": SNOMED, "code": "2667000", "display": "Absent"}]})
    finding, _ = reader().finding(obs)
    assert finding["anatomyIds"] == ["heart"] and finding["assertion"] == "absent" and "severity" not in finding
    lvef = authored(id="lvef", code={"text": "lv ejection fraction"}, valueQuantity={"value": 28, "unit": "%"}, extension=[], component=[])
    finding, evidence = reader().finding(lvef)
    assert finding["concept"] == "lv_ejection_fraction" and finding["assertion"] == "present"
    assert finding["measurement"] == {"value": 28, "unit": "%", "label": "lv ejection fraction"} and evidence[0]["label"] == "lv ejection fraction: 28 %"
    measured_absent = authored(id="m", valueQuantity={"value": 60, "unit": "%"}, valueCodeableConcept=None, component=[],
                               extension=[{"url": f"{EXT}/assertion", "valueString": "absent"}])
    measured_absent.pop("valueCodeableConcept")
    assert reader().finding(measured_absent)[0]["assertion"] == "absent"  # the stated assertion beats "a value exists"


def test_clinical_indication_items_are_skipped_by_default_and_the_cutoff_hides_the_future():
    r = reader()
    history = extracted(id="h", extension=[{"url": f"{EXT}/report-section", "valueString": "other"}])
    assert r.finding(history) is None
    assert r.finding(extracted(), cutoff="2026-11-20T00:00:00Z") is None  # available 2026-12-01
    assert r.finding(authored(), cutoff="2026-11-20T00:00:00Z") is not None
    assert r.finding({**authored(), "category": []}) is None  # not an imaging finding


def test_supersession_is_per_concept_and_anatomy():
    left_old = {"id": "a", "concept": "pleural_effusion", "anatomyIds": ["pleural_space_left"], "availableAt": "2026-11-01T00:00:00Z"}
    left_new = {"id": "b", "concept": "pleural_effusion", "anatomyIds": ["pleural_space_left"], "availableAt": "2026-11-16T00:00:00Z"}
    right = {"id": "c", "concept": "pleural_effusion", "anatomyIds": ["pleural_space_right"], "availableAt": "2026-11-16T00:00:00Z"}
    current = {f["id"]: f for f in supersede([left_old, left_new, right])}
    assert set(current) == {"b", "c"} and current["b"]["supersedes"] == ["a"] and "supersedes" not in current["c"]


def test_organ_state_from_findings():
    findings = [
        {"id": "1", "concept": "x", "anatomyIds": ["heart.left_ventricle"], "assertion": "present", "severity": "severe"},
        {"id": "2", "concept": "y", "anatomyIds": ["heart.mitral_valve"], "assertion": "present", "severity": "moderate"},
        {"id": "3", "concept": "z", "anatomyIds": ["lung_left"], "assertion": "absent"},
    ]
    organs = organ_states(findings, [], get_registry())
    assert organs["heart"]["severity"] == "severe" and organs["heart"]["findingIds"] == ["1", "2"] and organs["heart"]["assessment"] == "assessed"
    assert organs["lung_left"]["severity"] == "normal"
    assert organs["lung_right"] == {"anatomyId": "lung_right", "severity": "unknown", "trajectory": "unknown", "assessment": "not_assessed", "findingIds": [], "unresolvedQuestionIds": []}


class FakeAdapter:
    source = "wintehr"

    def __init__(self, observations):
        self._obs = observations

    async def get_patient(self, patient_id):
        return {"resourceType": "Patient", "id": patient_id, "gender": "male", "birthDate": "1962-03-14", "name": [{"given": ["M"], "family": "D"}]}

    async def get_observations(self, patient_id):
        return self._obs

    async def get_conditions(self, patient_id):
        return []

    async def get_imaging_studies(self, patient_id):
        return [{"resourceType": "ImagingStudy", "id": "study-cxr", "started": "2026-11-02T16:00:00Z", "series": [{"modality": {"code": "DX"}}]},
                {"resourceType": "ImagingStudy", "id": "study-ct", "started": "2026-11-16T09:00:00Z", "series": [{"modality": {"code": "CT"}}]}]

    async def get_encounters(self, patient_id):
        return []

    async def get_clinical_documents(self, patient_id):
        return []

    async def get_diagnostic_reports(self, patient_id):
        return []

    def chart_url(self, patient_id):
        return None


async def test_fhir_engine_builds_a_valid_state_with_findings_organs_and_study_links():
    vitals = {"resourceType": "Observation", "id": "hr", "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4"}]},
              "valueQuantity": {"value": 88, "unit": "/min"}, "effectiveDateTime": "2026-11-02T16:00:00Z"}
    engine = FhirStateEngine(FakeAdapter([authored(), extracted(), vitals]), get_registry())
    state = await engine.build("p1", [])
    assert [f["id"] for f in state["findings"]] == ["fnd-cxr-cardiomegaly", "fnd-rpt-f3-extracted"]
    assert state["organs"]["heart"]["severity"] == "mild" and state["organs"]["pleural_space_left"]["severity"] == "moderate"
    assert state["organs"]["pleural_space_left"]["assessment"] == "assessed" and state["organs"]["brain"]["assessment"] == "not_assessed"
    assert {e["id"] for e in state["evidence"]} >= {"fhir-Observation-cxr-cardiomegaly", "span-rpt-f3-extracted", "fhir-Observation-hr"}
    ct = next(s for s in state["imagingStudies"] if s["id"] == "fhir-study-ct")
    assert ct["evidenceIds"] == ["fhir-Observation-rpt-f3-extracted"]
    assert len(state["observations"]) == 1  # the vital sign, not the findings
    earlier = await engine.build("p1", [], at="2026-11-10T00:00:00Z")
    assert [f["id"] for f in earlier["findings"]] == ["fnd-cxr-cardiomegaly"] and earlier["organs"]["pleural_space_left"]["severity"] == "unknown"
