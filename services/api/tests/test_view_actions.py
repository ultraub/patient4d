"""View actions: tools, the floor derived from citations, tidying, and the no-future-timepoint guard."""

from __future__ import annotations

from p4d import contracts
from p4d.agent import LLMAgent, validate_agent_response
from p4d.agent.tools import ToolContext
from p4d.agent.view_actions import derive_view_actions

from .conftest import load
from .test_llm_agent import FakeClient, reply, request, tool_use

STAGE4 = "patient-states/stage-4-after-diuresis.json"
STAGE5 = "patient-states/stage-5-chest-ct.json"


def _validate(commands, state):
    response = {"id": "ar-1", "patientId": state["patientId"], "patientStateVersion": state["version"],
                "generatedAt": "2026-12-01T00:00:00Z", "mode": "llm", "assessment": "a", "claims": [],
                "evidenceIds": [], "resolvedQuestions": [], "remainingQuestions": [], "suggestedActions": [],
                "visualCommands": commands}
    return validate_agent_response(response, state)


def test_new_tools_emit_existing_commands():
    tools = ToolContext(load(STAGE4))
    tools.call("show_uncertainty_for", {"anatomy_ids": ["heart.left_ventricle"]})
    tools.call("set_timepoint", {"timepoint": "2026-11-20T09:40:00Z"})
    assert [c["action"] for c in tools.visual_commands] == ["set_layer", "focus_anatomy", "set_timepoint"]
    assert tools.visual_commands[0]["layer"] == "uncertainty"
    assert all(contracts.errors("VisualCommand", c) == [] for c in tools.visual_commands)


def test_a_cited_study_is_opened_when_the_model_did_not():
    state = load(STAGE4)
    cxr = next(e["id"] for e in state["evidence"] if e.get("studyId") == "img-cxr-1")
    echo = next(e["id"] for e in state["evidence"] if e.get("studyId") == "img-echo-1")
    out = derive_view_actions([{"id": "vc-1", "action": "highlight_anatomy", "anatomyIds": ["lung_left"]}], [cxr], state)
    assert out == [{"id": "vc-1", "action": "highlight_anatomy", "anatomyIds": ["lung_left"]},
                   {"id": "vc-2", "action": "open_study", "studyId": "img-cxr-1"}]
    both = derive_view_actions([], [cxr, echo], state)
    assert next(c for c in both if c["action"] == "open_study")["studyId"] == "img-echo-1"  # the most recent cited


def test_cited_findings_are_highlighted_when_nothing_is():
    state = load(STAGE4)
    finding = next(f for f in state["findings"] if f["anatomyIds"] and f["evidenceIds"])
    out = derive_view_actions([], [finding["evidenceIds"][0]], state)
    highlight = next(c for c in out if c["action"] == "highlight_anatomy")
    assert set(finding["anatomyIds"]) <= set(highlight["anatomyIds"])


def test_one_study_one_overlay_one_timepoint_keeping_the_first():
    state = load(STAGE5)
    commands = [
        {"id": "a", "action": "open_study", "studyId": "img-ct-1"},
        {"id": "b", "action": "set_layer", "layer": "uncertainty"},
        {"id": "c", "action": "open_study", "studyId": "img-cxr-1"},
        {"id": "d", "action": "set_layer", "layer": "severity"},
        {"id": "e", "action": "compare_timepoints", "timepoint": state["asOf"], "comparisonTimepoint": "2026-11-20T08:30:00Z"},
        {"id": "f", "action": "set_timepoint", "timepoint": "2026-11-20T08:30:00Z"},
    ]
    out = derive_view_actions(commands, [], state)
    assert [(c["action"], c.get("studyId") or c.get("layer") or "") for c in out] == [
        ("open_study", "img-ct-1"), ("set_layer", "uncertainty"), ("compare_timepoints", "")]
    assert [c["id"] for c in out] == ["vc-1", "vc-2", "vc-3"]


def test_guard_drops_timepoints_after_the_current_one():
    state = load(STAGE4)  # asOf 2026-11-23T08:00:00Z, before the CT
    ok = {"id": "vc-1", "action": "compare_timepoints", "timepoint": state["asOf"], "comparisonTimepoint": "2026-11-20T08:30:00Z"}
    future = {"id": "vc-2", "action": "set_timepoint", "timepoint": "2026-11-24T10:00:00Z"}
    future_compare = {"id": "vc-3", "action": "compare_timepoints", "timepoint": "2026-11-25T00:00:00Z", "comparisonTimepoint": "2026-11-20T08:30:00Z"}
    unreadable = {"id": "vc-4", "action": "set_timepoint", "timepoint": "day 3"}
    out = _validate([ok, future, future_compare, unreadable], state)
    assert out["visualCommands"] == [ok]
    assert sum(1 for w in out["warnings"] if w.startswith("Dropped visual command")) == 3


def test_future_study_is_never_opened():
    state = load(STAGE4)
    out = _validate([{"id": "vc-1", "action": "open_study", "studyId": "img-ct-1"}], state)
    assert out["visualCommands"] == [] and any("img-ct-1" in w for w in out["warnings"])


async def test_llm_answer_gets_the_floor_applied():
    state = load(STAGE4)
    cxr = next(e["id"] for e in state["evidence"] if e.get("studyId") == "img-cxr-1")
    client = FakeClient(
        reply(tool_use("show_uncertainty_for", {"anatomy_ids": ["lung_left", "lung_right"]})),
        reply(tool_use("submit_answer", {"assessment": "x", "followUpQuestions": [], "claims": [
            {"text": "Effusions on the radiograph.", "certainty": "established", "evidenceIds": [cxr]}]})),
    )
    response = validate_agent_response(await LLMAgent(client=client).respond(request(state), state), state)
    assert [c["action"] for c in response["visualCommands"]] == ["set_layer", "focus_anatomy", "open_study"]
    assert response["visualCommands"][2]["studyId"] == "img-cxr-1"


def test_mistyped_ids_are_tool_errors_with_a_hint():
    import pytest

    tools = ToolContext(load(STAGE5))
    with pytest.raises(ValueError, match=r"did you mean 'src-img-ct-1-e3'"):
        tools.call("propose_investigation", {"action": "CTPA", "rationale": "r", "clinical_question_ids": ["q-hypoxemia"],
                                             "evidence_ids": ["img-ct-1-e3"]})
    with pytest.raises(ValueError, match="unknown study"):
        tools.call("open_imaging_study", {"study_id": "ct-1"})
    with pytest.raises(ValueError, match="unknown anatomy"):
        tools.call("highlight_anatomy", {"anatomy_ids": ["left_lung"]})
    assert tools.suggested_actions == [] and tools.visual_commands == []


def test_open_evidence_is_never_first_because_it_opens_a_modal():
    """The first action runs automatically; a modal evidence dialog there blocked every other button."""
    state = load(STAGE4)
    commands = [
        {"id": "a", "action": "open_evidence", "evidenceIds": ["note-ed-1"]},
        {"id": "b", "action": "set_layer", "layer": "uncertainty"},
        {"id": "c", "action": "focus_anatomy", "anatomyIds": ["heart.left_ventricle"]},
    ]
    out = derive_view_actions(commands, [], state)
    assert [c["action"] for c in out] == ["set_layer", "focus_anatomy", "open_evidence"]
    assert [c["id"] for c in out] == ["vc-1", "vc-2", "vc-3"]
