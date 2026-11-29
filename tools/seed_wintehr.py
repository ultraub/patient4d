#!/usr/bin/env python3
"""Load the synthetic demo patient into a WintEHR / HAPI FHIR server.

    services/api/.venv/bin/python tools/seed_wintehr.py                 # dry run: prints what would be sent
    services/api/.venv/bin/python tools/seed_wintehr.py --apply         # send it
    services/api/.venv/bin/python tools/seed_wintehr.py --apply --remove   # delete the same resources again

The bundle (fixtures/fhir/hf-001.bundle.json) uses fixed ids with PUT, so
running it twice updates the same resources instead of duplicating them.
Every resource is tagged synthetic. Synthetic data only: never point this at
a server holding real patient data.

By default only local servers are accepted; pass --allow-remote for a shared
development box you are authorised to write to.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "fixtures" / "fhir" / "hf-001.bundle.json"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "hapi-fhir", "host.docker.internal"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fhir-base", default=os.getenv("P4D_FHIR_BASE_URL", "http://localhost:8888/fhir"))
    parser.add_argument("--apply", action="store_true", help="actually write to the server")
    parser.add_argument("--remove", action="store_true", help="delete the demo resources instead of writing them")
    parser.add_argument("--allow-remote", action="store_true", help="permit a non-local FHIR server")
    args = parser.parse_args()

    host = urlparse(args.fhir_base).hostname or ""
    if host not in LOCAL_HOSTS and not args.allow_remote:
        print(f"Refusing to write to non-local server '{host}'. Pass --allow-remote if you are authorised to.")
        return 2

    bundle = json.loads(BUNDLE.read_text())
    entries = bundle["entry"]
    if args.remove:
        # Reverse order so referencing resources go before the Patient they point at.
        bundle = {
            "resourceType": "Bundle",
            "type": "transaction",
            "entry": [{"request": {"method": "DELETE", "url": e["request"]["url"]}} for e in reversed(entries)],
        }
    action = "DELETE" if args.remove else "PUT"
    print(f"{action} {len(entries)} synthetic resources at {args.fhir_base}:")
    for entry in entries:
        print(f"  {entry['request']['url']}")
    if not args.apply:
        print("\nDry run. Nothing was sent. Re-run with --apply.")
        return 0

    try:
        response = httpx.post(
            args.fhir_base.rstrip("/"),
            json=bundle,
            headers={"Content-Type": "application/fhir+json"},
            timeout=60,
        )
    except httpx.HTTPError as exc:
        print(f"Could not reach the FHIR server: {exc}")
        return 1
    if response.status_code >= 400:
        print(f"Server rejected the bundle ({response.status_code}):\n{response.text[:2000]}")
        return 1
    statuses = [e.get("response", {}).get("status", "?") for e in response.json().get("entry", [])]
    print(f"\nDone. Server responses: {', '.join(sorted(set(statuses)))}")
    if not args.remove:
        print("Open the patient in WintEHR: /patients/p4d-hf-001/clinical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
