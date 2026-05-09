"""Smoke tests for the Streamable HTTP transport."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("starlette")
pytest.importorskip("uvicorn")

from starlette.testclient import TestClient  # noqa: E402

from jdocmunch_mcp.http_app import build_app  # noqa: E402


@pytest.fixture
def client():
    app = build_app()
    with TestClient(app) as c:
        yield c


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert "version" in body


def _initialize(client):
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "0"},
        },
    }
    r = client.post(
        "/mcp",
        headers={
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        },
        content=json.dumps(payload),
    )
    assert r.status_code == 200, r.text
    sid = r.headers.get("mcp-session-id")
    assert sid, f"no session id; headers={dict(r.headers)}"
    return sid


def test_initialize_returns_session_id(client):
    sid = _initialize(client)
    assert isinstance(sid, str) and len(sid) > 0


def test_tools_list_after_initialize(client):
    sid = _initialize(client)
    # send initialized notification
    client.post(
        "/mcp",
        headers={
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "Mcp-Session-Id": sid,
        },
        content=json.dumps(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        ),
    )
    r = client.post(
        "/mcp",
        headers={
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "Mcp-Session-Id": sid,
        },
        content=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
    )
    assert r.status_code == 200, r.text
    body = r.text
    # Response is either JSON or SSE-framed JSON; both contain the tool name.
    assert "search_sections" in body
