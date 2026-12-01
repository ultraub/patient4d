#!/usr/bin/env python3
"""
Load built cases into WintEHR (or any FHIR R4 server + optional DICOMweb STOW-RS archive).

  python3 upload.py HF001 HF002 --fhir-base http://localhost:8888/fhir                      # dry run: lists what would be sent
  python3 upload.py HF001 HF002 --fhir-base http://localhost:8888/fhir --apply              # send FHIR
  python3 upload.py HF001 --fhir-base <url> --dicomweb-base <stow base> --apply             # FHIR + DICOM (STOW-RS)
  python3 upload.py HF001 --fhir-base <url> --apply --remove                                # delete the same resources again

FHIR: one transaction per case, PUT with fixed ids, so re-running updates instead of duplicating. Every resource carries
meta.security HTEST + meta.tag <CASE>. Patient ids are p4d-clin-hf00N, distinct from the team scaffold patient p4d-hf-001.
DICOM: WintEHR keeps its dcm4chee archive on loopback ports, so STOW only works from the server itself (or a tunnel);
the public /api/dicom proxy is read-only. Without --dicomweb-base only the FHIR side is loaded.

Synthetic data only. Only local servers are accepted unless --allow-remote is given for a development server you are
authorised to write to.
"""
import argparse, json, sys, uuid
from pathlib import Path
from urllib.parse import urlparse
import requests

ROOT = Path(__file__).parent
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "hapi-fhir", "host.docker.internal"}


def bundle_for(case, remove, dicom_endpoint):
    b = json.loads((ROOT / "out" / case / "fhir_bundle.json").read_text())
    if dicom_endpoint:
        for e in b["entry"]:
            if e["resource"]["resourceType"] == "Endpoint":
                e["resource"]["address"] = dicom_endpoint
    if remove:  # referencing resources first, the Patient last
        b = {"resourceType": "Bundle", "type": "transaction",
             "entry": [{"request": {"method": "DELETE", "url": e["request"]["url"]}} for e in reversed(b["entry"])]}
    return b


def stow(base, files):
    boundary = uuid.uuid4().hex
    body = b"".join(b"--" + boundary.encode() + b"\r\nContent-Type: application/dicom\r\n\r\n" + f.read_bytes() + b"\r\n" for f in files)
    body += b"--" + boundary.encode() + b"--\r\n"
    r = requests.post(f"{base.rstrip('/')}/studies", data=body, timeout=600,
                      headers={"Content-Type": f'multipart/related; type="application/dicom"; boundary={boundary}', "Accept": "application/dicom+json"})
    return r.status_code


def verify(fhir, case, pid):
    s = requests.Session()
    out = {}
    out["Patient"] = s.get(f"{fhir}/Patient/{pid}", timeout=30).status_code
    for rt in ("Encounter", "Observation", "DiagnosticReport", "DocumentReference", "ImagingStudy", "MedicationRequest"):
        r = s.get(f"{fhir}/{rt}", params={"patient": pid, "_summary": "count"}, timeout=60)
        out[rt] = r.json().get("total") if r.ok else f"HTTP {r.status_code}"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="+", help="e.g. HF001 HF002")
    ap.add_argument("--fhir-base", required=True)
    ap.add_argument("--dicomweb-base", help="DICOMweb base for STOW-RS (e.g. dcm4chee .../rs); omitted = FHIR only")
    ap.add_argument("--dicom-endpoint", help="address written into the bundle's Endpoint resource (e.g. <wintehr>/api/dicom)")
    ap.add_argument("--apply", action="store_true", help="actually write (default is a dry run)")
    ap.add_argument("--remove", action="store_true", help="delete the case resources instead of writing them")
    ap.add_argument("--allow-remote", action="store_true", help="permit a non-local server you are authorised to write to")
    a = ap.parse_args()

    fhir = a.fhir_base.rstrip("/")
    for url in filter(None, (fhir, a.dicomweb_base)):
        host = urlparse(url).hostname or ""
        if host not in LOCAL_HOSTS and not a.allow_remote:
            sys.exit(f"Refusing to write to non-local server '{host}'. Pass --allow-remote if you are authorised to.")

    ok = True
    for case in a.cases:
        out = ROOT / "out" / case
        b = bundle_for(case, a.remove, a.dicom_endpoint)
        pid = next(e["request"]["url"].split("/")[1] for e in (json.loads((out / "fhir_bundle.json").read_text())["entry"])
                   if e["request"]["url"].startswith("Patient/"))
        series = sorted({p.parent for p in (out / "dicom").rglob("*.dcm")}) if a.dicomweb_base and not a.remove else []
        verb = "DELETE" if a.remove else "PUT"
        print(f"{case} ({pid}): {verb} {len(b['entry'])} FHIR resources -> {fhir}")
        for d in series:
            print(f"  STOW {d.relative_to(out)}: {len(list(d.glob('*.dcm')))} instances -> {a.dicomweb_base}")
        if not a.apply:
            continue
        r = requests.post(fhir, json=b, headers={"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"}, timeout=600)
        if r.status_code >= 300:
            print(f"  FHIR transaction rejected: HTTP {r.status_code}\n{r.text[:3000]}"); ok = False; continue
        statuses = sorted({e.get("response", {}).get("status", "?") for e in r.json().get("entry", [])})
        print(f"  FHIR transaction: HTTP {r.status_code}; entry statuses {', '.join(statuses)}")
        for d in series:
            code = stow(a.dicomweb_base, sorted(d.glob("*.dcm")))
            print(f"  STOW {d.relative_to(out)}: HTTP {code}"); ok &= code < 300
        if not a.remove:
            print(f"  verify: {verify(fhir, case, pid)}")
            host = urlparse(fhir); print(f"  chart: {host.scheme}://{host.netloc}/patients/{pid}/clinical")
    if not a.apply:
        print("\nDry run. Nothing was sent. Re-run with --apply.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
