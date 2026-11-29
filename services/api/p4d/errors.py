"""One error type for the whole API. The body always matches the ApiError contract."""

from __future__ import annotations

from typing import Any

STATUS = {
    "patient_not_found": 404,
    "study_not_found": 404,
    "asset_not_found": 404,
    "invalid_request": 422,
    "stale_state": 409,
    "agent_unavailable": 503,
    "ehr_unavailable": 502,
    "imaging_failed": 502,
    "internal": 500,
}


class P4DError(Exception):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    @property
    def status(self) -> int:
        return STATUS.get(self.code, 500)

    def body(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.details:
            error["details"] = self.details
        return {"error": error}
