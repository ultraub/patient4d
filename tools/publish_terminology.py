#!/usr/bin/env python3
"""Publish the concept map to a FHIR server as a CodeSystem and a ConceptMap.

  python3 tools/publish_terminology.py --fhir-base http://localhost:8888/fhir            # dry run: prints a summary
  python3 tools/publish_terminology.py --fhir-base <url> --apply [--allow-remote]         # PUT both resources
  python3 tools/publish_terminology.py --out resources.json                               # write the bundle instead

The CSV in packages/contracts/terminology/ stays the reviewed source; this only
renders and uploads it. Re-running updates the same two resources. After
--apply the script asks the server to translate one mapped concept to check
that ConceptMap/$translate works there.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "api"))
from p4d.fhir_terminology import CODESYSTEM_URL, CONCEPTMAP_URL, transaction  # noqa: E402
from p4d.terminology import get_concept_map  # noqa: E402

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "hapi-fhir", "host.docker.internal"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fhir-base")
    ap.add_argument("--out", help="write the transaction bundle to this file instead of sending it")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--allow-remote", action="store_true", help="permit a non-local server you are authorised to write to")
    a = ap.parse_args()

    cm = get_concept_map()
    problems = cm.errors()
    if problems:
        print("\n".join(problems))
        return 1
    bundle = transaction(cm)
    cs, mp = (e["resource"] for e in bundle["entry"])
    mapped = sum(len(g["element"]) for g in mp["group"])
    print(f"CodeSystem {cs['url']}: {cs['count']} concepts; ConceptMap {mp['url']}: {mapped} mappings in {len(mp['group'])} target systems")
    if a.out:
        Path(a.out).write_text(json.dumps(bundle, indent=2))
        print(f"wrote {a.out}")
        return 0
    if not a.fhir_base:
        ap.error("--fhir-base or --out is required")
    fhir = a.fhir_base.rstrip("/")
    host = urlparse(fhir).hostname or ""
    if host not in LOCAL_HOSTS and not a.allow_remote:
        sys.exit(f"Refusing to write to non-local server '{host}'. Pass --allow-remote if you are authorised to.")
    if not a.apply:
        print(f"Dry run: would PUT CodeSystem and ConceptMap to {fhir}. Re-run with --apply.")
        return 0
    r = httpx.post(fhir, json=bundle, headers={"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}, timeout=120)
    if r.status_code >= 300:
        print(f"transaction rejected: HTTP {r.status_code}\n{r.text[:2000]}")
        return 1
    print("transaction:", r.status_code, sorted({e.get("response", {}).get("status", "?") for e in r.json().get("entry", [])}))
    sample = next((e for g in mp["group"] for e in g["element"] if e["target"][0].get("code")), None)
    if sample:
        t = httpx.get(f"{fhir}/ConceptMap/$translate", params={"url": CONCEPTMAP_URL, "system": CODESYSTEM_URL, "code": sample["code"]}, timeout=60)
        params = {p["name"]: p for p in t.json().get("parameter", [])} if t.is_success else {}
        print(f"$translate {sample['code']}: HTTP {t.status_code}, result={params.get('result', {}).get('valueBoolean')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
