"""Anatomy registry access. The registry JSON is shared with the frontend."""

from __future__ import annotations

import json
from functools import lru_cache

from p4d.settings import get_settings


class AnatomyRegistry:
    def __init__(self, data: dict):
        self.version = data["version"]
        self.structures = {s["id"]: s for s in data["structures"]}
        self._children: dict[str, list[str]] = {}
        self._code_index: dict[tuple[str, str], str] | None = None
        for s in data["structures"]:
            if s.get("parentId"):
                self._children.setdefault(s["parentId"], []).append(s["id"])

    def ids(self) -> list[str]:
        return list(self.structures)

    def has(self, anatomy_id: str) -> bool:
        return anatomy_id in self.structures

    def label(self, anatomy_id: str) -> str:
        return self.structures[anatomy_id]["label"]

    def descendants(self, anatomy_id: str) -> list[str]:
        out: list[str] = []
        for child in self._children.get(anatomy_id, []):
            out.append(child)
            out.extend(self.descendants(child))
        return out

    def self_and_descendants(self, anatomy_id: str) -> set[str]:
        return {anatomy_id, *self.descendants(anatomy_id)}

    # --- standard codes (from the reviewed concept map, kind "anatomy") ---

    def codings(self, anatomy_id: str) -> list[dict[str, str]]:
        """Reviewed standard codes for a structure, SNOMED first; empty when none."""
        from p4d.terminology import get_concept_map

        return get_concept_map().codings("anatomy", anatomy_id)

    def by_code(self, system: str, code: str) -> str | None:
        """The structure a reviewed code points at, or None. Exact code only;
        placing a code by hierarchy (a finding site below a structure) is the
        placement step's job, not the registry's."""
        if self._code_index is None:
            index: dict[tuple[str, str], str] = {}
            for anatomy_id in self.structures:
                for coding in self.codings(anatomy_id):
                    index.setdefault((coding["system"], coding["code"]), anatomy_id)
            self._code_index = index
        return self._code_index.get((system, code))


@lru_cache
def get_registry() -> AnatomyRegistry:
    path = get_settings().contracts_dir / "anatomy" / "registry.json"
    return AnatomyRegistry(json.loads(path.read_text()))
