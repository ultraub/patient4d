"""Every fixture conforms to the shared contracts and is internally consistent."""

from __future__ import annotations

import pytest

from p4d import contracts
from p4d.anatomy import get_registry

from .conftest import FIXTURES, load

STATE_FILES = sorted(p.name for p in (FIXTURES / "patient-states").glob("stage-*.json"))
ERROR_STATES = ["patient-state-imaging-failed.json", "patient-state-missing-data.json", "patient-state-missing-meshes.json"]


def test_registry_conforms_and_parents_exist():
    registry = load("../packages/contracts/anatomy/registry.json")
    contracts.validate("AnatomyRegistry", registry)
    ids = {s["id"] for s in registry["structures"]}
    assert len(ids) == len(registry["structures"])
    assert all(s.get("parentId", "body") in ids for s in registry["structures"])


@pytest.mark.parametrize("name", STATE_FILES)
def test_patient_state_fixture(name):
    check_state(load(f"patient-states/{name}"))


@pytest.mark.parametrize("name", ERROR_STATES)
def test_error_scenario_states_still_conform(name):
    check_state(load(f"errors/{name}"))


def check_state(state):
    contracts.validate("PatientState", state)
    registry = get_registry()
    evidence = {e["id"] for e in state["evidence"]}
    findings = {f["id"] for f in state["findings"]}
    questions = {q["id"] for q in state["clinicalQuestions"]}
    for finding in state["findings"]:
        assert all(registry.has(a) for a in finding["anatomyIds"]), finding["id"]
        assert set(finding["evidenceIds"]) <= evidence, finding["id"]
        assert finding["evidenceIds"], f"{finding['id']} has no provenance"
        assert finding["availableAt"] <= state["asOf"]
    for anatomy_id, organ in state["organs"].items():
        assert registry.has(anatomy_id) and organ["anatomyId"] == anatomy_id
        assert set(organ["findingIds"]) <= findings
        assert set(organ["unresolvedQuestionIds"]) <= questions
        if not organ["findingIds"]:
            # Unknown is not normal.
            assert organ["severity"] == "unknown" and organ["assessment"] == "not_assessed"
    for question in state["clinicalQuestions"]:
        assert set(question["evidenceIds"]) <= evidence
    for observation in state["observations"]:
        assert set(observation["evidenceIds"]) <= evidence


@pytest.mark.parametrize("path", sorted(p.name for p in (FIXTURES / "imaging").glob("*.json")))
def test_imaging_bundles(path):
    bundle = contracts.validate("ImagingEvidenceBundle", load(f"imaging/{path}"))
    registry = get_registry()
    manifests = {m["assetId"] for m in bundle["meshAssets"]}
    for item in bundle["evidence"]:
        assert all(registry.has(a) for a in item["anatomyIds"])
        assert set(item.get("meshAssetIds", [])) <= manifests
    for manifest in bundle["meshAssets"]:
        assert registry.has(manifest["anatomyId"])
        assert (FIXTURES / "assets" / manifest["url"]).is_file()
        # Placeholder shapes must say so and must never claim registration to the avatar.
        if manifest["provenance"]["method"] == "placeholder":
            assert manifest["placeholder"] is True and manifest["registeredToAvatar"] is False


def test_agent_response_fixtures():
    for entry in load("agent-responses/index.json")["responses"]:
        response = contracts.validate("AgentResponse", load(f"agent-responses/{entry['file']}"))
        assert response["mode"] == "mock"
        assert all(a["requiresClinicianReview"] is True for a in response["suggestedActions"])


def test_visual_command_fixtures():
    for command in load("visual-commands/valid.json"):
        assert contracts.errors("VisualCommand", command) == []
    registry = get_registry()
    for case in load("errors/invalid-visual-commands.json"):
        command = case["command"]
        schema_ok = contracts.errors("VisualCommand", command) == []
        anatomy_ok = all(registry.has(a) for a in command.get("anatomyIds", []))
        refs_ok = command.get("studyId") != "img-mri-9" and "made-up-evidence" not in command.get("evidenceIds", [])
        assert not (schema_ok and anatomy_ok and refs_ok), case["reason"]


def test_fhir_bundle_is_synthetic_and_idempotent():
    bundle = load("fhir/hf-001.bundle.json")
    assert bundle["type"] == "transaction"
    for entry in bundle["entry"]:
        resource = entry["resource"]
        assert entry["request"] == {"method": "PUT", "url": f"{resource['resourceType']}/{resource['id']}"}
        assert any(t["code"] == "synthetic" for t in resource["meta"]["tag"])
