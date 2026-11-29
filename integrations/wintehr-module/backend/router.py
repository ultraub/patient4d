"""Patient4D HTTP surface inside WintEHR: a thin proxy to the Patient4D API.

Patient4D's logic (clinical state, imaging, agent) runs in its own process
and repository. This router only gives it an address on the WintEHR origin,
/api/patient4d/*, so the chart tab needs no cross-origin access and no
dev-server or nginx route of its own.

Exposure decision: open, like WintEHR's own /fhir in training mode. The
upstream is one fixed address from the `module.patient4d.api_url` setting
(admin-only), never taken from the request. Synthetic data only.

Disable per deployment with WINTEHR_DISABLED_MODULES=patient4d.
"""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Request, Response

from api.command_center.settings_service import get_setting

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/patient4d", tags=["Patient4D"])

SETTING_KEY = "module.patient4d.api_url"
FORWARDED_REQUEST_HEADERS = ("accept", "content-type")
FORWARDED_RESPONSE_HEADERS = ("content-type", "cache-control", "etag", "last-modified")
TIMEOUT_SECONDS = 60.0  # an agent answer can take a while


def upstream_url(base: str, path: str) -> str:
    """{base}/api/{path}. `path` is whatever followed /api/patient4d/."""
    return f"{base.rstrip('/')}/api/{path.lstrip('/')}"


async def forward(request: Request, path: str, transport: httpx.AsyncBaseTransport | None = None) -> Response:
    base = await get_setting(SETTING_KEY)
    headers = {k: v for k, v in request.headers.items() if k.lower() in FORWARDED_REQUEST_HEADERS}
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            upstream = await client.request(
                request.method,
                upstream_url(str(base), path),
                params=request.query_params,
                content=await request.body(),
                headers=headers,
            )
    except httpx.HTTPError as exc:
        logger.warning("Patient4D API unreachable at %s: %s", base, type(exc).__name__)
        # Same body shape as Patient4D's own errors, so the workspace shows it as one.
        return Response(
            content=(
                '{"error":{"code":"ehr_unavailable","message":'
                '"The Patient4D service is not running or not reachable from WintEHR. '
                'Check the Patient4D API address in the Command Center settings."}}'
            ),
            status_code=502,
            media_type="application/json",
        )
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers={k: v for k, v in upstream.headers.items() if k.lower() in FORWARDED_RESPONSE_HEADERS},
    )


@router.get("/{path:path}")
async def patient4d_get(path: str, request: Request) -> Response:
    return await forward(request, path)


@router.post("/{path:path}")
async def patient4d_post(path: str, request: Request) -> Response:
    return await forward(request, path)
