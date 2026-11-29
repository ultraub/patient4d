#!/usr/bin/env python3
"""Regenerate every derived fixture from the case file and the imaging bundles.

    services/api/.venv/bin/python tools/build_fixtures.py          # write
    services/api/.venv/bin/python tools/build_fixtures.py --check  # fail if anything would change (CI)

Hand-authored sources (edit these):
    fixtures/cases/<case>/case.json            clinical course        (workstream 2)
    fixtures/imaging/<study>.evidence.json     imaging engine output  (workstream 4)
Generated (never edit; rerun this script):
    fixtures/patient-states/   fixtures/agent-responses/   fixtures/fhir/
    fixtures/errors/           fixtures/visual-commands/   fixtures/assets/
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "tools"))

import make_placeholder_glb  # noqa: E402

from p4d import contracts  # noqa: E402
from p4d.agent import MockAgent, validate_agent_response  # noqa: E402
from p4d.anatomy import get_registry  # noqa: E402
from p4d.clinical_state import ReferenceCaseEngine  # noqa: E402
from p4d.imaging import FixtureImagingEngine  # noqa: E402

FIX = ROOT / "fixtures"
PATIENT = "p4d-hf-001"
STAGES = [
    ("stage-1-presentation", "1. Clinical presentation", None),
    ("stage-2-chest-radiograph", "2. After chest radiograph", "img-cxr-1"),
    ("stage-3-echocardiography", "3. After echocardiography", "img-echo-1"),
    ("stage-4-after-diuresis", "4. After diuresis", "ev-diuresis-response"),
    ("stage-5-chest-ct", "5. After chest CT", "img-ct-1"),
]
QUESTIONS = {
    "summary": "Summarize the patient's current condition.",
    "latest_study": "What does the latest imaging study contribute?",
    "hypoxemia": "Why is this patient still hypoxic despite diuresis?",
}
SYNTHETIC_TAG = {"system": "https://patient4d.dev/tags", "code": "synthetic", "display": "Synthetic demonstration data"}

OUT: dict[Path, str | bytes] = {}


def emit(path: Path, payload) -> None:
    OUT[path] = payload if isinstance(payload, (str, bytes)) else json.dumps(payload, indent=2) + "\n"


def placeholder_svg(title: str, subtitle: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480" role="img" aria-label="Placeholder for {title}">
  <rect width="640" height="480" fill="#0b0f14"/>
  <rect x="24" y="24" width="592" height="432" fill="none" stroke="#3b4756" stroke-dasharray="8 6"/>
  <text x="320" y="210" fill="#c9d3df" font-family="sans-serif" font-size="26" text-anchor="middle">{title}</text>
  <text x="320" y="250" fill="#8494a7" font-family="sans-serif" font-size="16" text-anchor="middle">{subtitle}</text>
  <text x="320" y="300" fill="#e0a13a" font-family="sans-serif" font-size="15" text-anchor="middle">PLACEHOLDER GRAPHIC - no medical image is shown</text>
</svg>
"""


def engine_for(fixtures_dir: Path) -> ReferenceCaseEngine:
    return ReferenceCaseEngine(fixtures_dir, FixtureImagingEngine(fixtures_dir), get_registry())


async def build_states() -> list[dict]:
    engine = engine_for(FIX)
    index, released, states = [], [], []
    for stage, (slug, label, introduces) in enumerate(STAGES, start=1):
        if introduces:
            released.append(introduces)
        state = await engine.build(PATIENT, list(released))
        states.append(state)
        emit(FIX / "patient-states" / f"{slug}.json", state)
        index.append({"stage": stage, "id": slug, "label": label, "file": f"{slug}.json", "introduces": introduces, "released": list(released), "version": state["version"], "asOf": state["asOf"]})
    emit(FIX / "patient-states" / "index.json", {"patientId": PATIENT, "synthetic": True, "stages": index})
    return states


async def build_agent_responses(states: list[dict]) -> None:
    agent, index = MockAgent(), []
    for stage, state in enumerate(states, start=1):
        for intent, question in QUESTIONS.items():
            if intent == "latest_study" and not state["imagingStudies"]:
                continue
            if intent == "hypoxemia" and stage < 4:
                continue
            request = {"patientId": PATIENT, "patientStateVersion": state["version"], "question": question}
            response = validate_agent_response(await agent.respond(request, state), state)
            response.update(id=f"ar-fixture-s{stage}-{intent}", generatedAt=state["asOf"])
            name = f"stage-{stage}.{intent}.json"
            emit(FIX / "agent-responses" / name, response)
            index.append({"stage": stage, "intent": intent, "question": question, "file": name})
    emit(FIX / "agent-responses" / "index.json", {"note": "Scripted mock-agent output (mode=mock). Not LLM output.", "responses": index})


def build_visual_commands() -> None:
    valid = [
        {"id": "vc-ex-1", "action": "highlight_anatomy", "anatomyIds": ["heart.left_ventricle", "heart.mitral_valve"]},
        {"id": "vc-ex-2", "action": "focus_anatomy", "anatomyIds": ["lung_right.lower_lobe"]},
        {"id": "vc-ex-3", "action": "show_relationships", "anatomyIds": ["pleural_space_right", "lung_right.lower_lobe"]},
        {"id": "vc-ex-4", "action": "open_study", "studyId": "img-ct-1"},
        {"id": "vc-ex-5", "action": "open_evidence", "evidenceIds": ["src-img-ct-1-e2"]},
        {"id": "vc-ex-6", "action": "set_layer", "layer": "uncertainty"},
        {"id": "vc-ex-7", "action": "set_timepoint", "timepoint": "2026-11-21T12:00:00Z"},
        {"id": "vc-ex-8", "action": "compare_timepoints", "timepoint": "2026-11-23T15:30:00Z", "comparisonTimepoint": "2026-11-20T10:00:00Z"},
        {"id": "vc-ex-9", "action": "reset_view"},
    ]
    for command in valid:
        contracts.validate("VisualCommand", command)
    emit(FIX / "visual-commands" / "valid.json", valid)
    invalid = [
        {"reason": "unknown action", "command": {"id": "vc-bad-1", "action": "run_script", "anatomyIds": ["heart"]}},
        {"reason": "anatomy id not in the registry", "command": {"id": "vc-bad-2", "action": "highlight_anatomy", "anatomyIds": ["heart.left_ventrical"]}},
        {"reason": "missing required anatomyIds", "command": {"id": "vc-bad-3", "action": "focus_anatomy"}},
        {"reason": "study not in the patient state", "command": {"id": "vc-bad-4", "action": "open_study", "studyId": "img-mri-9"}},
        {"reason": "evidence not in the patient state", "command": {"id": "vc-bad-5", "action": "open_evidence", "evidenceIds": ["made-up-evidence"]}},
        {"reason": "extra property (code injection attempt)", "command": {"id": "vc-bad-6", "action": "reset_view", "script": "alert(1)"}},
        {"reason": "invalid layer", "command": {"id": "vc-bad-7", "action": "set_layer", "layer": "xray_vision"}},
    ]
    emit(FIX / "errors" / "invalid-visual-commands.json", invalid)


async def build_error_scenarios(states: list[dict]) -> None:
    final = states[-1]
    emit(
        FIX / "errors" / "agent-response-invalid-references.json",
        {
            "_comment": "An agent response that cites evidence, anatomy and a study that do not exist. Server and client validation must drop the bad references and keep the rest.",
            "id": "ar-fixture-invalid",
            "patientId": PATIENT,
            "patientStateVersion": final["version"],
            "generatedAt": final["asOf"],
            "mode": "mock",
            "assessment": "Deliberately malformed fixture.",
            "claims": [{"text": "Claim citing invented evidence.", "certainty": "established", "evidenceIds": ["made-up-evidence"]}],
            "evidenceIds": ["made-up-evidence", "src-img-ct-1-e2"],
            "resolvedQuestions": [],
            "remainingQuestions": [],
            "suggestedActions": [],
            "visualCommands": [
                {"id": "vc-1", "action": "highlight_anatomy", "anatomyIds": ["spleen"]},
                {"id": "vc-2", "action": "open_study", "studyId": "img-mri-9"},
                {"id": "vc-3", "action": "highlight_anatomy", "anatomyIds": ["lung_right.lower_lobe"]},
            ],
        },
    )
    emit(
        FIX / "errors" / "api-errors.json",
        {
            "stale_state": {"error": {"code": "stale_state", "message": "The patient state changed since this question was asked. Reload the state and ask again.", "details": {"currentVersion": 5, "requestVersion": 4}}},
            "patient_not_found": {"error": {"code": "patient_not_found", "message": "No fixture patient 'nobody'"}},
            "agent_unavailable": {"error": {"code": "agent_unavailable", "message": "No LLM agent is configured"}},
            "ehr_unavailable": {"error": {"code": "ehr_unavailable", "message": "WintEHR FHIR server unreachable"}},
        },
    )
    released = [s[2] for s in STAGES if s[2]]
    with tempfile.TemporaryDirectory() as tmp:
        broken = Path(tmp) / "fixtures"
        shutil.copytree(FIX / "cases", broken / "cases")
        shutil.copytree(FIX / "imaging", broken / "imaging")
        (broken / "assets" / "meshes").mkdir(parents=True)  # no mesh files at all
        state = await engine_for(broken).build(PATIENT, released)
        emit(FIX / "errors" / "patient-state-missing-meshes.json", state)
        (broken / "imaging" / "img-ct-1.evidence.json").write_text("{ this is not json")
        state = await engine_for(broken).build(PATIENT, released)
        emit(FIX / "errors" / "patient-state-imaging-failed.json", state)
    partial = json.loads(json.dumps(states[0]))
    partial["observations"] = [o for o in partial["observations"] if o["concept"] != "nt_probnp"]
    partial["findings"] = [f for f in partial["findings"] if f["concept"] != "elevated_nt_probnp"]
    for organ in partial["organs"].values():
        organ["findingIds"] = [i for i in organ["findingIds"] if i != "f-bnp"]
    for problem in partial["problems"]:
        problem["findingIds"] = [i for i in problem["findingIds"] if i != "f-bnp"]
    emit(FIX / "errors" / "patient-state-missing-data.json", contracts.validate("PatientState", partial))


def uid(seed: str) -> str:
    return "2.25." + str(int(hashlib.sha256(seed.encode()).hexdigest()[:30], 16))


def build_fhir_bundle() -> None:
    case = json.loads((FIX / "cases" / "hf-001" / "case.json").read_text())
    pid, enc = case["patientId"], case["encounterId"]
    subject = {"reference": f"Patient/{pid}"}
    encounter = {"reference": f"Encounter/{enc}"}
    meta = {"tag": [SYNTHETIC_TAG]}
    resources: list[dict] = []
    family, given = "Ellery", "Morgan"
    resources.append({"resourceType": "Patient", "id": pid, "meta": meta, "identifier": [{"system": "https://patient4d.dev/mrn", "value": case["demographics"]["mrn"]}], "name": [{"use": "official", "family": family, "given": [given]}], "gender": case["demographics"]["sex"], "birthDate": case["demographics"]["birthDate"]})
    resources.append({"resourceType": "Encounter", "id": enc, "meta": meta, "status": "in-progress", "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP", "display": "inpatient encounter"}, "subject": subject, "period": {"start": case["events"][0]["occurredAt"]}, "reasonCode": [{"text": "Dyspnea and leg swelling"}]})
    vitals = {"heart_rate", "respiratory_rate", "oxygen_saturation", "systolic_bp", "diastolic_bp", "body_weight"}
    for event in case["events"]:
        bp = {}
        for obs in event.get("observations", []):
            if obs["concept"] in ("systolic_bp", "diastolic_bp"):
                bp[obs["concept"]] = obs
                continue
            category = "vital-signs" if obs["concept"] in vitals else ("laboratory" if obs["concept"] == "nt_probnp" else "survey")
            resource = {"resourceType": "Observation", "id": f"{pid}-{obs['id']}", "meta": meta, "status": "final", "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": category}]}], "code": {"text": obs["label"]}, "subject": subject, "encounter": encounter, "effectiveDateTime": event["occurredAt"], "issued": event["availableAt"], "valueQuantity": {"value": obs["value"], "unit": obs["unit"]}}
            if "code" in obs:
                resource["code"]["coding"] = [obs["code"]]
            resources.append(resource)
        if bp:
            # Same shape Synthea and WintEHR use: one 85354-9 panel with two components.
            resources.append({"resourceType": "Observation", "id": f"{pid}-obs-bp-{event['id']}", "meta": meta, "status": "final", "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}], "code": {"coding": [{"system": "http://loinc.org", "code": "85354-9"}], "text": "Blood pressure panel"}, "subject": subject, "encounter": encounter, "effectiveDateTime": event["occurredAt"], "issued": event["availableAt"], "component": [{"code": {"coding": [o["code"]], "text": o["label"]}, "valueQuantity": {"value": o["value"], "unit": o["unit"]}} for o in bp.values()]})
        for problem in event.get("problems", []):
            resources.append({"resourceType": "Condition", "id": f"{pid}-{problem['id']}", "meta": meta, "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]}, "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "provisional"}]}, "code": {"coding": [problem["code"]], "text": problem["label"]}, "subject": subject, "encounter": encounter, "recordedDate": event["availableAt"]})
        for ref in event.get("evidence", []):
            if ref.get("fhir", {}).get("resourceType") == "DocumentReference":
                text = "SYNTHETIC NOTE. " + ref["span"]["text"]
                resources.append({"resourceType": "DocumentReference", "id": ref["fhir"]["id"], "meta": meta, "status": "current", "type": {"text": ref["label"]}, "subject": subject, "date": event["availableAt"], "context": {"encounter": [encounter]}, "content": [{"attachment": {"contentType": "text/plain", "data": base64.b64encode(text.encode()).decode()}}]})
        for item in event.get("interventions", []):
            if item["fhir"]["resourceType"] == "MedicationRequest":
                resources.append({"resourceType": "MedicationRequest", "id": item["fhir"]["id"], "meta": meta, "status": "active", "intent": "order", "medicationCodeableConcept": {"text": "Furosemide (intravenous)"}, "subject": subject, "encounter": encounter, "authoredOn": event["occurredAt"]})
            else:
                resources.append({"resourceType": "Observation", "id": item["fhir"]["id"], "meta": meta, "status": "final", "code": {"text": "Oxygen flow rate"}, "subject": subject, "encounter": encounter, "effectiveDateTime": event["occurredAt"], "issued": event["availableAt"], "valueQuantity": {"value": 2, "unit": "L/min"}})
    for study in case["studies"]:
        resources.append({"resourceType": "ImagingStudy", "id": study["fhirImagingStudyId"], "meta": meta, "identifier": [{"use": "official", "system": "urn:dicom:uid", "value": f"urn:oid:{uid(study['id'])}"}], "status": "available", "subject": subject, "encounter": encounter, "started": study["performedAt"], "description": study["description"], "numberOfSeries": 1, "series": [{"uid": uid(study["id"] + "-s1"), "modality": {"system": "http://dicom.nema.org/resources/ontology/DCM", "code": study["modality"]}, "description": study["description"]}]})
        resources.append({"resourceType": "DiagnosticReport", "id": study["fhirDiagnosticReportId"], "meta": meta, "status": "final", "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "RAD"}]}], "code": {"text": study["description"]}, "subject": subject, "encounter": encounter, "effectiveDateTime": study["performedAt"], "issued": study["availableAt"], "imagingStudy": [{"reference": f"ImagingStudy/{study['fhirImagingStudyId']}"}], "conclusion": study["reportText"], "presentedForm": [{"contentType": "text/plain", "data": base64.b64encode(study["reportText"].encode()).decode()}]})
    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [{"fullUrl": f"{r['resourceType']}/{r['id']}", "resource": r, "request": {"method": "PUT", "url": f"{r['resourceType']}/{r['id']}"}} for r in resources]}
    emit(FIX / "fhir" / "hf-001.bundle.json", bundle)


def build_assets() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        make_placeholder_glb.main(Path(tmp))
        for path in sorted(Path(tmp).glob("*.glb")):
            emit(FIX / "assets" / "meshes" / path.name, path.read_bytes())
    emit(FIX / "assets" / "placeholder-images" / "img-cxr-1.svg", placeholder_svg("Chest radiograph", "img-cxr-1 (synthetic case)"))
    emit(FIX / "assets" / "placeholder-images" / "img-echo-1.svg", placeholder_svg("Echocardiogram", "img-echo-1 (synthetic case)"))
    emit(FIX / "assets" / "placeholder-images" / "img-ct-1.svg", placeholder_svg("CT chest", "img-ct-1 (synthetic case)"))


async def main(check: bool) -> int:
    build_assets()
    for path, payload in list(OUT.items()):  # meshes must exist before states are built
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload if isinstance(payload, bytes) else payload.encode())
    states = await build_states()
    await build_agent_responses(states)
    build_visual_commands()
    await build_error_scenarios(states)
    build_fhir_bundle()
    stale = []
    for path, payload in OUT.items():
        data = payload if isinstance(payload, bytes) else payload.encode()
        if check:
            if not path.exists() or path.read_bytes() != data:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if check and stale:
        print("Generated fixtures are out of date (run tools/build_fixtures.py):\n  " + "\n  ".join(stale))
        return 1
    print(f"{'checked' if check else 'wrote'} {len(OUT)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main("--check" in sys.argv)))
