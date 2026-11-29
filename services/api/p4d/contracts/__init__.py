"""Shared contracts: the JSON Schema is the source of truth (packages/contracts/schemas).

`validate(name, payload)` checks a payload against one definition. Python has
no second copy of the types: payloads are plain dicts validated against the
schema at every boundary. TypeScript types are generated from the same file.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from p4d.settings import get_settings

SCHEMA_FILE = "schemas/patient4d.schema.json"


@lru_cache
def schema() -> dict[str, Any]:
    return json.loads((get_settings().contracts_dir / SCHEMA_FILE).read_text())


def schema_version() -> str:
    return schema()["x-schemaVersion"]


@lru_cache
def _validator(name: str) -> Draft202012Validator:
    root = schema()
    if name not in root["$defs"]:
        raise KeyError(f"unknown contract '{name}'")
    return Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": root["$defs"]}, format_checker=FormatChecker())


def errors(name: str, payload: Any) -> list[str]:
    """Human-readable violations, empty when the payload conforms."""
    return [
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in sorted(_validator(name).iter_errors(payload), key=lambda e: list(e.absolute_path))
    ]


def validate(name: str, payload: Any) -> Any:
    found = errors(name, payload)
    if found:
        raise ValueError(f"{name} contract violation: " + "; ".join(found[:5]))
    return payload
