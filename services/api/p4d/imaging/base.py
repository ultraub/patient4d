"""Imaging engine contract.

Input: a study id. Output: an ImagingEvidenceBundle (structured findings from
the semantic pipeline plus MeshAssetManifest entries from the geometric
pipeline). The clinical state engine consumes only this bundle, so the two
workstreams never import each other.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol


class ImagingEngine(Protocol):
    def evidence_for(self, patient_id: str, study_id: str) -> dict[str, Any]:
        """Return an ImagingEvidenceBundle. Raise P4DError('study_not_found' | 'imaging_failed')."""
        ...

    def manifest(self, asset_id: str) -> dict[str, Any]:
        """Return a MeshAssetManifest. Raise P4DError('asset_not_found')."""
        ...

    def asset_path(self, asset_id: str) -> Path:
        """Local path of the mesh file. Raise P4DError('asset_not_found') when the file is missing."""
        ...
