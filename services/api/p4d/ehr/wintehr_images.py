"""Read-only access to the WintEHR image archive, through WintEHR's own /api/dicom proxy.

WintEHR facts this relies on (verified against the WintEHR repo, 2026-12):
- GET {api}/api/dicom/studies/{study}/metadata?images_only=true lists the study's
  image instances (SR, SEG and other non-image objects left out) with series UID,
  instance number, modality and number of frames.
- GET {api}/api/dicom/studies/{study}/series/{series}/instances/{sop}/image returns
  one frame as a browser image: a PNG windowed with window_center/window_width for
  grayscale single-frame instances, otherwise the archive's rendered JPEG of `frame`.
- Its errors are FastAPI {"detail": ...}: 404 when the study is not in the archive,
  503 when no DICOM server is configured.

Patient4D never writes to the archive. UIDs are checked before they go into a URL.
"""

from __future__ import annotations

import re
from typing import Any

import httpx

from p4d.errors import P4DError

# A DICOM UID: digits and dots, at most 64 characters (PS3.5 section 9).
_UID = re.compile(r"^[0-9]+(\.[0-9]+)*$")


def check_uid(value: str, what: str) -> str:
    uid = value.removeprefix("urn:oid:")
    if len(uid) > 64 or not _UID.match(uid):
        raise P4DError("invalid_request", f"Not a DICOM {what} UID: {value!r}")
    return uid


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class WintEHRImageArchive:
    """The image half of the WintEHR adapter. `api_base_url` is WintEHR's backend, not its FHIR server."""

    def __init__(self, api_base_url: str, bearer_token: str = "", transport: httpx.AsyncBaseTransport | None = None):
        self._base = f"{api_base_url.rstrip('/')}/api/dicom"
        self._headers = {"Authorization": f"Bearer {bearer_token}"} if bearer_token else {}
        self._transport = transport  # tests inject httpx.MockTransport

    async def _get(self, path: str, params: dict[str, Any] | None = None, timeout: float = 30.0) -> httpx.Response:
        url = f"{self._base}/{path}"
        try:
            async with httpx.AsyncClient(headers=self._headers, timeout=timeout, transport=self._transport) as client:
                response = await client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise P4DError("ehr_unavailable", f"WintEHR image archive unreachable: {type(exc).__name__}") from exc
        if response.status_code == 404:
            raise P4DError("study_not_found", "The study is not in the WintEHR image archive.")
        if response.status_code >= 400:
            detail = ""
            try:
                detail = str(response.json().get("detail") or "")
            except ValueError:
                pass
            raise P4DError(
                "ehr_unavailable",
                f"WintEHR image archive error {response.status_code}" + (f": {detail}" if detail else ""),
            )
        return response

    async def image_set(self, study_uid: str) -> dict[str, Any]:
        """The study's image instances grouped by series (DicomImageSet). Series keep archive order."""
        study = check_uid(study_uid, "study")
        body = (await self._get(f"studies/{study}/metadata", {"images_only": "true"})).json()
        series: dict[str, dict[str, Any]] = {}
        for item in body.get("instances", []):
            series_uid, sop_uid = item.get("seriesInstanceUID", ""), item.get("sopInstanceUID", "")
            if not (series_uid and sop_uid):
                continue
            entry = series.setdefault(
                series_uid, {"seriesInstanceUid": series_uid, "modality": item.get("modality") or "OT", "instances": []}
            )
            entry["instances"].append(
                {
                    "sopInstanceUid": sop_uid,
                    "instanceNumber": _int(item.get("instanceNumber"), 0),
                    "numberOfFrames": max(1, _int(item.get("numberOfFrames"), 1)),
                }
            )
        for entry in series.values():
            entry["instances"].sort(key=lambda i: i["instanceNumber"])
        return {"studyInstanceUid": study, "series": list(series.values())}

    async def image(
        self,
        study_uid: str,
        series_uid: str,
        sop_uid: str,
        frame: int = 1,
        window_center: int | None = None,
        window_width: int | None = None,
    ) -> tuple[bytes, str]:
        """One frame as (image bytes, content type)."""
        path = (
            f"studies/{check_uid(study_uid, 'study')}/series/{check_uid(series_uid, 'series')}"
            f"/instances/{check_uid(sop_uid, 'instance')}/image"
        )
        params: dict[str, Any] = {"frame": frame}
        if window_center is not None and window_width is not None:
            params |= {"window_center": window_center, "window_width": window_width}
        # The archive renders colour and multi-frame objects itself, which can take a while.
        response = await self._get(path, params, timeout=120.0)
        return response.content, response.headers.get("content-type", "image/png")
