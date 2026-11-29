"""Semantics the rest of the system relies on: time, provenance, uncertainty."""

from __future__ import annotations

import pytest

from p4d.anatomy import get_registry
from p4d.clinical_state import ReferenceCaseEngine
from p4d.imaging import FixtureImagingEngine

from .conftest import FIXTURES, PATIENT, STEPS


@pytest.fixture
def engine():
    return ReferenceCaseEngine(FIXTURES, FixtureImagingEngine(FIXTURES), get_registry())


def question(state, qid):
    return next(q for q in state["clinicalQuestions"] if q["id"] == qid)


async def test_imaging_changes_what_is_known(engine):
    before = await engine.build(PATIENT, STEPS[:1])
    after = await engine.build(PATIENT, STEPS[:2])
    assert question(before, "q-lv-function")["status"] == "unresolved"
    assert question(after, "q-lv-function")["status"] == "characterized"
    assert before["organs"]["heart.left_ventricle"]["severity"] == "unknown"
    assert after["organs"]["heart.left_ventricle"]["severity"] == "severe"
    assert after["version"] == before["version"] + 1


async def test_characterizing_phenotype_does_not_resolve_etiology(engine):
    state = await engine.build(PATIENT, STEPS[:2])
    etiology = question(state, "q-etiology")
    assert etiology["status"] == "unresolved" and etiology["missingInformation"]


async def test_ct_refines_but_does_not_close_the_hypoxemia_question(engine):
    state = await engine.build(PATIENT, STEPS)
    hypoxemia = question(state, "q-hypoxemia")
    assert hypoxemia["status"] == "partially_resolved"
    assert any("not assessed" in item for item in hypoxemia["missingInformation"])
    assert state["organs"]["lung_right"]["geometry"]["type"] == "patient_specific"
    assert state["organs"]["lung_right"]["geometry"]["registeredToAvatar"] is False


async def test_historical_view_cannot_see_future_evidence(engine):
    # Everything released, but viewed just after the echo became available.
    state = await engine.build(PATIENT, STEPS, at="2026-11-21T12:00:00Z")
    assert state["isHistorical"] is True
    assert {s["id"] for s in state["imagingStudies"]} == {"img-cxr-1", "img-echo-1"}
    stamps = [x["availableAt"] for key in ("findings", "observations", "timeline", "imagingStudies") for x in state[key]]
    stamps += [e["availableAt"] for e in state["evidence"] if "availableAt" in e]
    assert max(stamps) <= "2026-11-21T12:00:00Z"
    assert "geometry" not in state["organs"]["lung_right"]
    assert not any(f["concept"] == "compressive_atelectasis" for f in state["findings"])


async def test_unreleased_evidence_is_absent_even_when_time_has_passed(engine):
    state = await engine.build(PATIENT, [], at="2026-12-01T00:00:00Z")
    assert state["imagingStudies"] == []
    assert not any(f["evidenceStatus"] == "imaging_derived" for f in state["findings"])


async def test_later_finding_supersedes_earlier_one(engine):
    state = await engine.build(PATIENT, STEPS[:3])
    edema = [f for f in state["findings"] if f["concept"] == "peripheral_edema"]
    assert len(edema) == 1 and edema[0]["supersedes"] == ["f-edema-1"]
    assert state["organs"]["lower_extremities"]["trajectory"] == "improving"


async def test_inferred_findings_are_labelled_and_carry_their_sources(engine):
    state = await engine.build(PATIENT, STEPS[:1])
    congestion = next(f for f in state["findings"] if f["concept"] == "pulmonary_congestion")
    assert congestion["evidenceStatus"] == "inferred"
    assert {"obs-bnp-1", "src-img-cxr-1-e2"} <= set(congestion["evidenceIds"])
