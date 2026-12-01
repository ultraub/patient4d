#!/usr/bin/env python3
"""Validate a built case: FHIR (R4B models), reference integrity, Patient4D contracts."""
import json, re, sys
from pathlib import Path
from fhir.resources.R4B import get_fhir_model_class

ROOT = Path(__file__).parent
case = sys.argv[1] if len(sys.argv) > 1 else "HF001"
out = ROOT / "out" / case
reg = json.loads((ROOT / "shared/anatomy_registry.json").read_text())
errs = []

bundle = json.loads((out / "fhir_bundle.json").read_text())
ids = set()
for e in bundle["entry"]:
    r = e["resource"]
    key = f"{r['resourceType']}/{r['id']}"
    if key in ids: errs.append(f"duplicate {key}")
    ids.add(key)
    if not re.fullmatch(r"[A-Za-z0-9\-.]{1,64}", r["id"]): errs.append(f"bad id {r['id']}")
    try:
        get_fhir_model_class(r["resourceType"]).parse_obj(r)
    except Exception as ex:
        errs.append(f"{key}: {str(ex)[:300]}")

def refs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "reference" and isinstance(v, str): yield v
            else: yield from refs(v)
    elif isinstance(o, list):
        for x in o: yield from refs(x)
for r in refs(bundle):
    if r not in ids: errs.append(f"dangling reference {r}")

# imaging: every ImagingStudy series/instance exists on disk; realism (AI-generated) series stay uncalibrated
man = json.loads((out / "dicom/manifest.json").read_text())
ovp = out / "dicom/manifest_realism.json"
overlay = json.loads(ovp.read_text()) if ovp.exists() else {}
files = {}
for sid, st in man.items():
    for k, se in st["series"].items():
        for i in se["instances"]: files[i["uid"]] = out / "dicom" / sid / k / f"{i['number']:04d}.dcm"
for sid, st in overlay.items():
    for k, se in st["series"].items():
        if k in man[sid]["series"]: errs.append(f"realism series {sid}/{k} clashes with computational series")
        for i in se["instances"]: files[i["uid"]] = out / "dicom" / i["file"]
for e in bundle["entry"]:
    r = e["resource"]
    if r["resourceType"] != "ImagingStudy": continue
    for s in r["series"]:
        ext = {x["url"].rsplit("/", 1)[1]: x for x in s.get("extension", [])}
        realism = ext.get("display-layer", {}).get("valueCode") == "realism"
        if realism and ext.get("measurement-calibrated", {}).get("valueBoolean") is not False:
            errs.append(f"{r['id']}: realism series {s['uid']} not flagged measurement-calibrated=false")
        for i in s["instance"]:
            f = files.get(i["uid"])
            if not f or not f.exists(): errs.append(f"{r['id']}: instance {i['uid']} has no DICOM file"); continue
            if realism:
                import pydicom
                ds = pydicom.dcmread(f, stop_before_pixels=True)
                if "PixelSpacing" in ds or "ImagerPixelSpacing" in ds or ds.get("ConversionType") != "SYN" or ds.SeriesInstanceUID != s["uid"]:
                    errs.append(f"{f.relative_to(out)}: realism instance must be SC/SYN, uncalibrated, series UID matching FHIR")

evidence = json.loads((out / "evidence_index.json").read_text())
for f in sorted(out.glob("patient_state_T*.json")):
    st = json.loads(f.read_text())
    known = {x["id"] for x in st["vitals"] + st["laboratories"] + st["findings"]}
    for a, o in st["organs"].items():
        if a not in reg: errs.append(f"{f.name}: organ {a} not in registry")
        for fi in o["findingIds"]:
            if fi not in known: errs.append(f"{f.name}: organ {a} cites unknown finding {fi}")
    for x in st["findings"]:
        for a in x["anatomyIds"]:
            if a not in reg: errs.append(f"{f.name}: finding {x['id']} anatomy {a} not in registry")
    for q in st["clinicalQuestions"]:
        for ei in q["evidenceIds"]:
            if ei not in evidence: errs.append(f"{f.name}: question {q['id']} cites unknown {ei}")
        if q["status"] != "unresolved" and not q["evidenceIds"]:
            errs.append(f"{f.name}: question {q['id']} is {q['status']} without evidence")
        for a in q["anatomyIds"]:
            if a not in reg: errs.append(f"{f.name}: question anatomy {a} not in registry")

for gf in sorted(out.glob("agent_golden_T*.json")):
    g = json.loads(gf.read_text())["response"]
    for ei in g["evidence_ids"]:
        if ei not in evidence: errs.append(f"{gf.name}: unknown evidence {ei}")
    for vc in g["visual_commands"]:
        for a in vc.get("anatomyIds", []):
            if a not in reg: errs.append(f"{gf.name}: anatomy {a} not in registry")

print(f"{len(bundle['entry'])} resources checked; {len(errs)} problems")
for e in errs: print(" -", e)
sys.exit(1 if errs else 0)
