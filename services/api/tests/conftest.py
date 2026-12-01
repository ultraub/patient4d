# ruff: noqa: E402  (the agent mode is pinned before p4d is imported)
from __future__ import annotations

import os

# Tests use the scripted agent whatever a developer's local .env says; tests that need the
# LLM agent construct it explicitly. Set before p4d.settings loads .env (it never overrides).
os.environ["P4D_AGENT_MODE"] = "mock"

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from p4d.app import create_app

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "fixtures"
PATIENT = "p4d-hf-001"
STEPS = ["img-cxr-1", "img-echo-1", "ev-diuresis-response", "img-ct-1"]


def load(relative: str):
    return json.loads((FIXTURES / relative).read_text())


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())
