"""Patient4D proxy router: forwards to one configured upstream, fails as a readable error."""

from unittest.mock import AsyncMock, patch

import httpx
import pytest
from starlette.requests import Request

from api.patient4d import router as module


def make_request(method="GET", path="/api/patient4d/context", query=b"patient=p1", body=b""):
    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    scope = {
        "type": "http", "method": method, "path": path, "query_string": query,
        "headers": [(b"accept", b"application/json"), (b"cookie", b"secret=1"), (b"authorization", b"Bearer t")],
    }
    return Request(scope, receive)


def test_upstream_url_is_built_only_from_the_setting_and_the_path():
    assert module.upstream_url("http://p4d:8010/", "patients/p1/state") == "http://p4d:8010/api/patients/p1/state"


@pytest.mark.asyncio
async def test_forwards_method_path_and_query_but_not_credentials():
    seen = {}

    def upstream(request: httpx.Request) -> httpx.Response:
        seen.update(url=str(request.url), method=request.method, headers=dict(request.headers))
        return httpx.Response(200, json={"patientId": "p1", "source": "wintehr"}, headers={"set-cookie": "x=1"})

    with patch.object(module, "get_setting", AsyncMock(return_value="http://p4d:8010")):
        response = await module.forward(make_request(), "context", transport=httpx.MockTransport(upstream))

    assert seen["url"] == "http://p4d:8010/api/context?patient=p1" and seen["method"] == "GET"
    assert "cookie" not in seen["headers"] and "authorization" not in seen["headers"]
    assert response.status_code == 200 and b'"patientId"' in response.body
    assert "set-cookie" not in response.headers


@pytest.mark.asyncio
async def test_upstream_errors_pass_through_with_their_status():
    def upstream(request: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"error": {"code": "stale_state", "message": "changed"}})

    with patch.object(module, "get_setting", AsyncMock(return_value="http://p4d:8010")):
        response = await module.forward(make_request("POST", body=b"{}"), "agent/chat", transport=httpx.MockTransport(upstream))
    assert response.status_code == 409 and b"stale_state" in response.body


@pytest.mark.asyncio
async def test_unreachable_service_is_a_502_the_workspace_can_show():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with patch.object(module, "get_setting", AsyncMock(return_value="http://p4d:8010")):
        response = await module.forward(make_request(), "context", transport=httpx.MockTransport(refuse))
    assert response.status_code == 502 and b"ehr_unavailable" in response.body
