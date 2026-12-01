"""Environment-driven settings. Every external URL comes from an env var (see .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

# An untracked .env at the repo root (see .env.example) is read before any setting, so
# P4D_AGENT_MODE=llm there takes effect. Variables already set in the environment win.
# Optional: an install without python-dotenv still starts (from the environment alone).
try:
    from dotenv import load_dotenv
except ImportError:
    pass
else:
    load_dotenv(REPO_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    repo_root: Path = REPO_ROOT
    fixtures_dir: Path = field(default_factory=lambda: Path(os.getenv("P4D_FIXTURES_DIR", REPO_ROOT / "fixtures")))
    contracts_dir: Path = REPO_ROOT / "packages" / "contracts"
    # fixture = no EHR needed; wintehr = read FHIR from a running WintEHR / HAPI.
    ehr_mode: str = field(default_factory=lambda: os.getenv("P4D_EHR_MODE", "fixture"))
    fhir_base_url: str = field(default_factory=lambda: os.getenv("P4D_FHIR_BASE_URL", "http://localhost:8888/fhir"))
    fhir_bearer_token: str = field(default_factory=lambda: os.getenv("P4D_FHIR_BEARER_TOKEN", ""))
    # WintEHR's backend API, for its read-only image archive proxy (/api/dicom).
    wintehr_api_url: str = field(default_factory=lambda: os.getenv("P4D_WINTEHR_API_URL", "http://localhost:8000"))
    # Browser-facing WintEHR URL, used only to build "back to chart" links.
    wintehr_ui_url: str = field(default_factory=lambda: os.getenv("P4D_WINTEHR_UI_URL", "http://localhost:3000"))
    agent_mode: str = field(default_factory=lambda: os.getenv("P4D_AGENT_MODE", "mock"))
    default_patient_id: str = field(default_factory=lambda: os.getenv("P4D_DEFAULT_PATIENT", "p4d-hf-001"))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip()
            for o in os.getenv("P4D_CORS_ORIGINS", "http://localhost:5180,http://localhost:3000").split(",")
            if o.strip()
        )
    )


def get_settings() -> Settings:
    return Settings()
