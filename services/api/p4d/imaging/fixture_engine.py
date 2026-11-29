"""Fixture imaging engine: serves precomputed bundles from fixtures/imaging.

This is the scaffold stand-in for workstream 4. A real engine keeps the same
three methods and replaces the file reads with report extraction and
segmentation output. Precomputing and caching to the same JSON layout is the
recommended hackathon path (no live segmentation on stage).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from p4d import contracts
from p4d.errors import P4DError


class FixtureImagingEngine:
    def __init__(self, fixtures_dir: Path):
        self._dir = fixtures_dir / "imaging"
        self._files = fixtures_dir / "assets"

    def evidence_for(self, patient_id: str, study_id: str) -> dict[str, Any]:
        path = self._dir / f"{study_id}.evidence.json"
        if not path.exists():
            raise P4DError("study_not_found", f"No imaging evidence for study '{study_id}'")
        try:
            bundle = json.loads(path.read_text())
            contracts.validate("ImagingEvidenceBundle", bundle)
        except ValueError as exc:  # JSONDecodeError is a ValueError
            raise P4DError("imaging_failed", f"Imaging output for '{study_id}' is invalid: {exc}") from exc
        if bundle["patientId"] != patient_id:
            raise P4DError("study_not_found", f"Study '{study_id}' does not belong to patient '{patient_id}'")
        return bundle

    def _all_manifests(self) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for path in sorted(self._dir.glob("*.evidence.json")):
            try:
                for manifest in json.loads(path.read_text()).get("meshAssets", []):
                    found[manifest["assetId"]] = manifest
            except ValueError:
                continue
        return found

    def manifest(self, asset_id: str) -> dict[str, Any]:
        manifests = self._all_manifests()
        if asset_id not in manifests:
            raise P4DError("asset_not_found", f"No mesh asset '{asset_id}'")
        return manifests[asset_id]

    def asset_path(self, asset_id: str) -> Path:
        path = (self._files / self.manifest(asset_id)["url"]).resolve()
        if self._files.resolve() not in path.parents or not path.is_file():
            raise P4DError("asset_not_found", f"Mesh file for '{asset_id}' is missing")
        return path
