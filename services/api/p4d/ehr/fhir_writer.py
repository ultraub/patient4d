"""The one way Patient4D writes to a FHIR server.

Kept apart from the read adapters on purpose: the copilot holds an adapter and
must never be able to write. Tools and the extraction endpoint use this.
"""

from __future__ import annotations

from typing import Any

import httpx

from p4d.errors import P4DError


async def post_transaction(fhir_base_url: str, bundle: dict[str, Any], bearer_token: str = "",
                           transport: httpx.AsyncBaseTransport | None = None) -> list[str]:
    """POST a transaction Bundle; returns the per-entry response statuses."""
    headers = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    try:
        async with httpx.AsyncClient(headers=headers, timeout=120.0, transport=transport) as client:
            response = await client.post(fhir_base_url.rstrip("/"), json=bundle)
    except httpx.HTTPError as exc:
        raise P4DError("ehr_unavailable", f"FHIR server unreachable: {exc}") from exc
    if response.status_code >= 300:
        raise P4DError("ehr_error", f"FHIR transaction rejected: HTTP {response.status_code} {response.text[:500]}")
    return [e.get("response", {}).get("status", "?") for e in response.json().get("entry", [])]
