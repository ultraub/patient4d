"""Patient4D API. Thin routes; the logic lives in the workstream packages.

Run:  uvicorn p4d.app:app --reload --port 8010
Every response body is a shared contract (packages/contracts); every error
body is an ApiError.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
import os
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from fastapi import Body, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from p4d import contracts
from p4d.agent import Agent, MockAgent, validate_agent_response
from p4d.agent.suggestions import validate_suggestions
from p4d.anatomy import get_registry
from p4d.clinical_state import ClinicalStateEngine, FhirStateEngine, ReferenceCaseEngine
from p4d.ehr import EHRAdapter, FixtureEHRAdapter, WintEHRAdapter, WintEHRImageArchive
from p4d.ehr.wintehr_images import annotate_image_set
from p4d.errors import P4DError
from p4d.imaging import FixtureImagingEngine, ImagingEngine
from p4d.settings import Settings, get_settings
from p4d.store import SessionStore


class Services:
    """Composition root. Swap an implementation here (or pass one to create_app) and nothing else changes."""

    def __init__(
        self,
        settings: Settings,
        ehr: EHRAdapter | None = None,
        imaging: ImagingEngine | None = None,
        agent: Agent | None = None,
        image_archive: WintEHRImageArchive | None = None,
    ):
        self.settings = settings
        self.registry = get_registry()
        self.store = SessionStore()
        self.imaging: ImagingEngine = imaging or FixtureImagingEngine(settings.fixtures_dir)
        if ehr is not None:
            self.ehr = ehr
        elif settings.ehr_mode == "wintehr":
            self.ehr = WintEHRAdapter(settings.fhir_base_url, settings.wintehr_ui_url, settings.fhir_bearer_token)
        else:
            self.ehr = FixtureEHRAdapter(settings.fixtures_dir)
        # Source images of studies that live in WintEHR's archive. Fixture studies carry static images instead.
        self.image_archive = image_archive
        if image_archive is None and settings.ehr_mode == "wintehr":
            self.image_archive = WintEHRImageArchive(settings.wintehr_api_url, settings.fhir_bearer_token)
        self.curated = ReferenceCaseEngine(settings.fixtures_dir, self.imaging, self.registry)
        self.generic = FhirStateEngine(self.ehr, self.registry)
        # Workstream 1: P4D_AGENT_MODE=llm selects the Claude agent (p4d/agent/llm_agent.py).
        self.agent: Agent | None = agent or _configured_agent(settings.agent_mode, self.ehr)
        self.fallback_agent = MockAgent()

    def engine_for(self, patient_id: str) -> ClinicalStateEngine:
        # A curated case wins in every mode, so the rehearsed demo does not depend on live derivation.
        return self.curated if self.curated.has_case(patient_id) else self.generic

    async def state(self, patient_id: str, at: str | None = None) -> dict[str, Any]:
        state = await self.engine_for(patient_id).build(patient_id, self.store.released(patient_id), _timepoint(at))
        # The session store owns the version: it only ever increases, so a version
        # number never names two different states (see SessionStore).
        state["version"] = self.store.version(patient_id)
        return state


log = logging.getLogger(__name__)

def _configured_agent(mode: str, ehr: EHRAdapter) -> Agent | None:
    """mock -> MockAgent; llm -> LLMAgent, imported only here so mock mode needs no LLM SDK."""
    if mode == "mock":
        return MockAgent()
    if mode == "llm":
        try:
            from p4d.agent.llm_agent import LLMAgent
        except ImportError as exc:
            raise RuntimeError(
                f"P4D_AGENT_MODE=llm needs the LLM agent's dependencies ({exc.name} is missing). "
                "Install services/api from pyproject.toml."
            ) from exc
        return LLMAgent(ehr=ehr)
    return None


def _timepoint(value: str | None, field: str = "at") -> str | None:
    """Reject a timepoint the engines cannot compare (unparseable, or without a UTC offset) and normalise the rest."""
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        parsed = None
    if parsed is None or parsed.tzinfo is None:
        raise P4DError(
            "invalid_request",
            f"'{field}' must be an ISO 8601 timestamp with a UTC offset, e.g. 2026-11-23T09:00:00Z",
            {"violations": [f"{field}: {value!r}"]},
        )
    # One canonical form (UTC, "Z"), so whatever ISO variant was sent comes back as a valid contract Timestamp.
    return parsed.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _body(name: str, payload: Any) -> dict[str, Any]:
    problems = contracts.errors(name, payload)
    if problems:
        raise P4DError("invalid_request", f"Request does not match {name}", {"violations": problems[:10]})
    return payload


def create_app(
    settings: Settings | None = None,
    *,
    ehr: EHRAdapter | None = None,
    imaging: ImagingEngine | None = None,
    agent: Agent | None = None,
    image_archive: WintEHRImageArchive | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    services = Services(settings, ehr, imaging, agent, image_archive)
    app = FastAPI(title="Patient4D API", version=contracts.schema_version())
    app.state.services = services
    app.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"], allow_headers=["*"]
    )

    @app.exception_handler(P4DError)
    async def _p4d_error(_: Request, exc: P4DError) -> JSONResponse:
        return JSONResponse(exc.body(), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        error = P4DError("invalid_request", "Invalid request", {"violations": [str(e["msg"]) for e in exc.errors()]})
        return JSONResponse(error.body(), status_code=error.status)

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        error = P4DError("internal", f"Unexpected error: {type(exc).__name__}")
        return JSONResponse(error.body(), status_code=error.status)

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "schemaVersion": contracts.schema_version(),
            "ehrMode": settings.ehr_mode,
            "agentMode": services.agent.mode if services.agent else "unconfigured",
        }

    @app.get("/api/context")
    async def context(patient: str | None = Query(None), encounter: str | None = Query(None)) -> dict[str, Any]:
        """Resolve the launch context. With no patient parameter, the default demo patient."""
        patient_id = patient or settings.default_patient_id
        if not services.curated.has_case(patient_id):
            await services.ehr.get_patient(patient_id)  # raises patient_not_found / ehr_unavailable
        result: dict[str, Any] = {
            "patientId": patient_id,
            "source": "wintehr" if settings.ehr_mode == "wintehr" else "fixture",
        }
        if encounter:
            result["encounterId"] = encounter
        chart = services.ehr.chart_url(patient_id)
        if chart:
            result["returnUrl"] = chart
        return contracts.validate("PatientContext", result)

    @app.get("/api/patients/{patient_id}/state")
    async def patient_state(patient_id: str, at: str | None = Query(None)) -> dict[str, Any]:
        return await services.state(patient_id, at)

    @app.get("/api/patients/{patient_id}/timeline")
    async def timeline(patient_id: str, at: str | None = Query(None)) -> list[dict[str, Any]]:
        return (await services.state(patient_id, at))["timeline"]

    @app.get("/api/patients/{patient_id}/imaging")
    async def imaging_studies(patient_id: str, at: str | None = Query(None)) -> list[dict[str, Any]]:
        return (await services.state(patient_id, at))["imagingStudies"]

    @app.get("/api/imaging/{study_id}/evidence")
    async def imaging_evidence(study_id: str, patientId: str = Query(...)) -> dict[str, Any]:
        if study_id not in services.store.released(patientId):
            raise P4DError("study_not_found", f"Study '{study_id}' has not been introduced for this patient")
        return services.imaging.evidence_for(patientId, study_id)

    async def _release(patient_id: str, step_id: str) -> dict[str, Any]:
        engine = services.engine_for(patient_id)
        step = next((s for s in engine.steps(patient_id) if s.id == step_id), None)
        if step is None:
            raise P4DError("study_not_found", f"'{step_id}' is not available for patient '{patient_id}'")
        result: dict[str, Any] = {"studyId": step_id}
        if step.kind == "study":
            try:
                services.imaging.evidence_for(patient_id, step_id)
            except P4DError as exc:
                if exc.code != "imaging_failed":
                    raise
                # Processing failed: the state is left untouched and the caller is told why.
                return contracts.validate(
                    "IngestResult",
                    {**result, "status": "failed", "patientStateVersion": services.store.version(patient_id), "message": exc.message},
                )
        fresh = services.store.release(patient_id, step_id)
        result.update(status="ingested" if fresh else "duplicate", patientStateVersion=services.store.version(patient_id))
        if fresh and step.kind == "study":
            study = next(s for s in (await services.state(patient_id))["imagingStudies"] if s["id"] == step_id)
            if study.get("statusMessage"):
                result["warnings"] = [study["statusMessage"]]
        return contracts.validate("IngestResult", result)

    def _archive() -> WintEHRImageArchive:
        if services.image_archive is None:
            raise P4DError("ehr_unavailable", "No image archive is connected (Patient4D is not in WintEHR mode).")
        return services.image_archive

    @app.get("/api/dicom/studies/{study_uid}")
    async def dicom_image_set(study_uid: str) -> dict[str, Any]:
        image_set = await _archive().image_set(study_uid)
        # The ImagingStudy knows what the archive does not: descriptions, and for
        # synthetic studies which series are AI stills for display and which are
        # the calibrated phantom. Images still show if that lookup fails.
        try:
            study = await services.ehr.get_imaging_study_by_uid(image_set["studyInstanceUid"])
        except P4DError as exc:
            log.warning("ImagingStudy lookup for %s failed: %s", study_uid, exc.message)
            study = None
        return contracts.validate("DicomImageSet", annotate_image_set(image_set, study))

    @app.get("/api/dicom/studies/{study_uid}/series/{series_uid}/instances/{sop_uid}/image")
    async def dicom_image(
        study_uid: str,
        series_uid: str,
        sop_uid: str,
        frame: int = Query(1, ge=1, le=10000),
        windowCenter: int | None = Query(None, ge=-5000, le=50000),
        windowWidth: int | None = Query(None, ge=1, le=100000),
    ) -> Response:
        content, media_type = await _archive().image(study_uid, series_uid, sop_uid, frame, windowCenter, windowWidth)
        # Instances are immutable once in the archive, so the browser may keep a frame.
        return Response(content, media_type=media_type, headers={"Cache-Control": "private, max-age=3600"})

    @app.post("/api/imaging/ingest")
    async def ingest(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """Introduce a new imaging study. Idempotent: a repeat returns status=duplicate and the same version."""
        request = _body("IngestRequest", payload)
        return await _release(request["patientId"], request["studyId"])

    @app.get("/api/assets/{asset_id}")
    async def asset_manifest(asset_id: str) -> dict[str, Any]:
        return services.imaging.manifest(asset_id)

    @app.get("/api/assets/{asset_id}/file")
    async def asset_file(asset_id: str) -> FileResponse:
        return FileResponse(services.imaging.asset_path(asset_id), media_type="model/gltf-binary")

    async def _chat_request(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        request = _body("AgentRequest", payload)
        patient_id = request["patientId"]
        current = services.store.version(patient_id)
        if request["patientStateVersion"] != current:
            raise P4DError(
                "stale_state",
                "The patient state changed since this question was asked. Reload the state and ask again.",
                {"currentVersion": current, "requestVersion": request["patientStateVersion"]},
            )
        # The agent only ever sees the state cut to the selected timepoint.
        state = await services.state(patient_id, _timepoint(request.get("selectedTimepoint"), "selectedTimepoint"))
        return request, state

    async def _answer(request: dict[str, Any], state: dict[str, Any], on_event: Any = None) -> dict[str, Any]:
        warnings: list[str] = []
        try:
            if services.agent is None:
                raise P4DError("agent_unavailable", "No LLM agent is configured (P4D_AGENT_MODE=llm has no implementation yet)")
            if on_event is not None and "on_event" in inspect.signature(services.agent.respond).parameters:
                response = await services.agent.respond(request, state, on_event=on_event)
            else:
                response = await services.agent.respond(request, state)
        except P4DError as exc:
            if exc.code != "agent_unavailable" or os.getenv("P4D_AGENT_FALLBACK_TO_MOCK", "true").lower() != "true":
                raise
            response = await services.fallback_agent.respond(request, state)
            warnings.append(f"Reasoning service unavailable ({exc.message}). This is a scripted fallback answer.")
        response = validate_agent_response(response, state)
        if warnings:
            response["warnings"] = [*warnings, *response.get("warnings", [])]
        return response

    @app.post("/api/agent/chat")
    async def agent_chat(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        request, state = await _chat_request(payload)
        return await _answer(request, state)

    @app.post("/api/agent/chat/stream")
    async def agent_chat_stream(payload: dict[str, Any] = Body(...)) -> StreamingResponse:
        """Workstream 1: the same answer as /api/agent/chat, streamed as server-sent events (AgentStreamEvent):
        the model's thinking and each step as they happen, then the validated AgentResponse. Request errors
        (invalid body, stale version) are returned as ordinary JSON errors before the stream starts."""
        request, state = await _chat_request(payload)
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

        async def run() -> None:
            try:
                response = await _answer(request, state, on_event=queue.put)
                await queue.put({"type": "answer", "response": response})
            except P4DError as exc:
                await queue.put({"type": "error", "code": exc.code, "message": exc.message})
            except Exception as exc:  # never leave the client waiting on a broken stream
                await queue.put({"type": "error", "code": "internal", "message": f"The copilot failed: {exc}"})
            finally:
                await queue.put(None)

        async def events():
            task = asyncio.create_task(run())
            try:
                while (event := await queue.get()) is not None:
                    yield f"data: {json.dumps(event, default=str)}\n\n"
            finally:
                task.cancel()

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/api/agent/suggestions")
    async def agent_suggestions(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        # Workstream 1: questions the clinician might consider at this timepoint (p4d/agent/suggestions.py).
        request = _body("SuggestionRequest", payload)
        patient_id = request["patientId"]
        current = services.store.version(patient_id)
        if request["patientStateVersion"] != current:
            raise P4DError("stale_state", "The patient state changed. Reload the state and ask again.",
                           {"currentVersion": current, "requestVersion": request["patientStateVersion"]})
        state = await services.state(patient_id, _timepoint(request.get("selectedTimepoint"), "selectedTimepoint"))
        warnings: list[str] = []
        role = {"role": request["role"]} if request.get("role") else {}
        try:
            if services.agent is None or not hasattr(services.agent, "suggest"):
                raise P4DError("agent_unavailable", "No agent with suggestions is configured")
            result = await services.agent.suggest(state, **role)
        except P4DError as exc:
            if exc.code != "agent_unavailable" or os.getenv("P4D_AGENT_FALLBACK_TO_MOCK", "true").lower() != "true":
                raise
            result = await services.fallback_agent.suggest(state, **role)
            warnings.append(f"Reasoning service unavailable ({exc.message}). These are scripted suggestions.")
        result = validate_suggestions(result, state)
        if warnings:
            result["warnings"] = [*warnings, *result.get("warnings", [])]
        return result

    @app.get("/api/agent/tools")
    async def agent_tools() -> list[dict[str, Any]]:
        from p4d.agent.tools import tool_definitions

        return tool_definitions()

    # ---- demonstration controls (not part of the clinical API) ------------
    @app.get("/api/demo/steps")
    async def demo_steps(patientId: str = Query(...)) -> list[dict[str, Any]]:
        released = set(services.store.released(patientId))
        return [
            {**asdict(step), "released": step.id in released}
            for step in services.engine_for(patientId).steps(patientId)
        ]

    @app.post("/api/demo/release")
    async def demo_release(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """Introduce a non-imaging step (e.g. the day-3 reassessment). Same semantics as ingest."""
        request = _body("IngestRequest", {"patientId": payload.get("patientId"), "studyId": payload.get("stepId")})
        return await _release(request["patientId"], request["studyId"])

    @app.post("/api/demo/reset")
    async def demo_reset(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        patient_id = str(payload.get("patientId", ""))
        services.store.reset(patient_id)
        return {"patientId": patient_id, "patientStateVersion": services.store.version(patient_id)}

    @app.get("/api/contracts/schema")
    async def contract_schema() -> dict[str, Any]:
        return contracts.schema()

    files = settings.fixtures_dir / "assets"
    if files.is_dir():
        app.mount("/api/files", StaticFiles(directory=files), name="files")
    return app


app = create_app()
