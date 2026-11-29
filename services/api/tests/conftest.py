from __future__ import annotations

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
