"""RadElement (RSNA/ACR common data elements) as a source of meaning and allowed values for findings.

RadElement elements define a reporting item and its value set (e.g. "Pleural
effusion size: none / small / medium / large"). Very few carry SNOMED or RadLex
codes, so here they are hints, never codes: step 2 lists matching elements,
step 4 may pick one, and a reviewer decides what goes into concept-map.csv
(column radelement_id).

The catalog comes from RadElement's public API and is cached under data/
(gitignored). RadElement's terms of use have not been confirmed, so no
RadElement content is committed to this repository; only element ids are
stored, after review.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

API = "https://api3.rsna.org/radelement/v1"
CACHE_DAYS = 30
STOP_WORDS = {"the", "and", "with", "of", "in", "on", "to", "for", "or", "no", "not", "finding"}
SYSTEMS = {"SNOMEDCT": "http://snomed.info/sct", "LOINC": "http://loinc.org", "RADLEX": "http://radlex.org"}


def words(text: str) -> set[str]:
    """Lower-case content words of 3+ characters."""
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3 and w not in STOP_WORDS}


def _same(a: str, b: str) -> bool:
    """Same word, or one extends the other by a short ending (septa/septal, effusion/effusions)."""
    if a == b:
        return True
    short, long = sorted((a, b), key=len)
    return len(short) >= 5 and long.startswith(short) and len(long) - len(short) <= 3


def overlap(wanted: set[str], found: set[str]) -> int:
    return sum(1 for w in wanted if any(_same(w, f) for f in found))


def _element_id(ref: Any) -> str | None:
    value = ref.get("id", ref.get("elementID")) if isinstance(ref, dict) else ref
    if value is None:
        return None
    value = str(value)
    return value if value.startswith("RDE") else f"RDE{value}"


class RadElementCatalog:
    def __init__(self, elements: list[dict[str, Any]], sets: list[dict[str, Any]] | None = None):
        self.elements = [e for e in elements if not e.get("deleted_at")]
        self._sets: dict[str, list[str]] = {}
        for s in sets or []:
            if s.get("deleted_at"):
                continue
            for ref in s.get("elements") or []:
                element_id = _element_id(ref)
                if element_id:
                    self._sets.setdefault(element_id, []).append(f"{s['id']} {s['name']}")
        self._index = [
            (e, words(f"{e['name']} {e.get('synonyms') or ''}"), [(v, words(v["name"])) for v in e.get("value_set") or []])
            for e in self.elements
        ]

    @classmethod
    def load(cls, cache_dir: Path, refresh: bool = False, client: httpx.Client | None = None) -> RadElementCatalog:
        """Elements and sets from the cache, fetched from the public API when missing, stale or `refresh`."""
        cache_dir.mkdir(parents=True, exist_ok=True)
        data = {}
        for name in ("elements", "sets"):
            path = cache_dir / f"{name}.json"
            stale = not path.exists() or time.time() - path.stat().st_mtime > CACHE_DAYS * 86400
            if refresh or stale:
                response = (client or httpx).get(f"{API}/{name}", timeout=120)
                response.raise_for_status()
                path.write_text(response.text)
            payload = json.loads(path.read_text())
            data[name] = payload.get("data", payload) if isinstance(payload, dict) else payload
        return cls(data["elements"], data["sets"])

    def _candidate(self, element: dict[str, Any], matched_on: str, score: float) -> dict[str, Any]:
        candidate: dict[str, Any] = {
            "elementId": element["id"],
            "name": element["name"].strip(),
            "status": element.get("status") or "",
            "valueType": element.get("valueType") or "",
            "values": [{"code": v["value"], "name": v["name"]} for v in element.get("value_set") or []],
            "sets": self._sets.get(element["id"], []),
            "indexCodes": [
                {"system": SYSTEMS.get(c["system"], c["system"]), "code": c["code"], "display": c.get("display") or ""}
                for c in element.get("index_codes") or []
            ],
            "matchedOn": matched_on,
            "score": round(score, 3),
        }
        if element.get("unit"):
            candidate["unit"] = element["unit"]
        return candidate

    def search(self, term: str, limit: int = 3) -> list[dict[str, Any]]:
        """Elements whose name (or one of whose values) contains the term's words.

        Ranked by how much of the term matches, then fewest extra words, then
        published before proposed, then how often RadElement users downloaded it.
        """
        wanted = words(term)
        if not wanted:
            return []
        needed = 1.0 if len(wanted) == 1 else 0.66
        hits = []
        for element, name_words, values in self._index:
            name_hit = overlap(wanted, name_words)
            value_hits = [(overlap(wanted, vw), vw) for _, vw in values]
            value_hit, value_words = max(value_hits, key=lambda h: h[0], default=(0, set()))
            if name_hit >= value_hit:
                hit, matched_on, found = name_hit, "name", name_words
            else:
                hit, matched_on, found = value_hit, "value", value_words
            coverage = hit / len(wanted)
            if coverage < needed:
                continue
            precision = hit / max(len(found), 1)
            score = coverage * (0.9 if matched_on == "value" else 1.0)
            published = (element.get("status") or "").lower() == "published"
            hits.append(((score, round(precision, 3), published, element.get("downloads") or 0), element, matched_on, score))
        hits.sort(key=lambda h: h[0], reverse=True)
        return [self._candidate(e, matched_on, score) for _, e, matched_on, score in hits[:limit]]
