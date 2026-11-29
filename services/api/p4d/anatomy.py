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


@lru_cache
def get_registry() -> AnatomyRegistry:
    path = get_settings().contracts_dir / "anatomy" / "registry.json"
    return AnatomyRegistry(json.loads(path.read_text()))
