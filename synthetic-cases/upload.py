#!/usr/bin/env python3
"""
Load a built case into WintEHR (or any FHIR R4 + DICOMweb server).

  python3 upload.py HF001 --fhir-base http://<host>/fhir/R4 --dicomweb-base http://<host>/dicom-web [--dry-run]

1. POSTs out/<CASE>/fhir_bundle.json as a FHIR transaction (PUTs with stable ids -> safe to re-run).
2. STOW-RS uploads every DICOM file (one multipart request per series).
Confirm WintEHR's actual FHIR and DICOM ingest paths with P5; some deployments ingest DICOM from a watched folder
instead of STOW-RS - in that case copy out/<CASE>/dicom/** there and skip --dicomweb-base.
"""
import argparse, json, sys, uuid
from pathlib import Path
import requests

ROOT = Path(__file__).parent


def stow(base, files, dry):
    boundary = uuid.uuid4().hex
    body = b"".join(b"--" + boundary.encode() + b"\r\nContent-Type: application/dicom\r\n\r\n" + f.read_bytes() + b"\r\n" for f in files)
    body += b"--" + boundary.encode() + b"--\r\n"
    if dry:
        return f"(dry-run) {len(files)} files, {len(body)/1e6:.1f} MB"
    r = requests.post(f"{base.rstrip('/')}/studies", data=body, timeout=600,
                      headers={"Content-Type": f'multipart/related; type="application/dicom"; boundary={boundary}', "Accept": "application/dicom+json"})
    return f"HTTP {r.status_code}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case"); ap.add_argument("--fhir-base"); ap.add_argument("--dicomweb-base"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    out = ROOT / "out" / a.case
    if a.fhir_base:
        bundle = json.loads((out / "fhir_bundle.json").read_text())
        if a.dry_run:
            print(f"(dry-run) FHIR transaction with {len(bundle['entry'])} entries -> {a.fhir_base}")
        else:
            r = requests.post(a.fhir_base.rstrip("/"), json=bundle, headers={"Content-Type": "application/fhir+json"}, timeout=300)
            print("FHIR transaction:", r.status_code)
            if r.status_code >= 300:
                print(r.text[:2000]); sys.exit(1)
    if a.dicomweb_base:
        for d in sorted({p.parent for p in (out / "dicom").rglob("*.dcm")}):
            print(d.relative_to(out), stow(a.dicomweb_base, sorted(d.glob("*.dcm")), a.dry_run))


if __name__ == "__main__":
    main()
