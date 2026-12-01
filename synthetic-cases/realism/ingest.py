#!/usr/bin/env python3
"""
Ingest standalone AI-generated images as a *visual realism layer* on top of a built case - no case rebuild needed.

  python3 realism/ingest.py HF001            # reads realism/assets/HF001/registry.json
  python3 validate.py HF001

Two layers per imaging study:
  computational  phantom DICOM, SEG, meshes. Source of every measurement, MPR, volume and 3D render. Never modified here.
  realism        AI-generated pixels for chart review/demo. Own Series + SOP Instance UIDs in the SAME study, wrapped as
                 Secondary Capture (ConversionType SYN), no PixelSpacing -> uncalibrated, measurement tools disabled.

Registry entry (realism/assets/<CASE>/registry.json -> "assets": [...]):
  asset_id            unique id, e.g. "CXR001_PA_AI"
  study_id            existing study in out/<CASE>/dicom/manifest.json
  series_key          new series key (folder name), must not clash with a phantom series, e.g. "PA_AI"
  phantom_series_key  the computational series it illustrates (e.g. "PA"); informational, links the layers
  kind                "still"  -> one SC instance per file (CXR views, CT key slices, single echo frames)
                      "cine"   -> one multi-frame SC instance from ordered frames (echo loops); needs frame_time_ms
  files               paths relative to the registry folder, in order
  color               "grayscale" forces MONOCHROME2 (CXR, CT); default "auto" keeps RGB if any pixel is coloured (Doppler)
  version             bump when a file is replaced: new SOP UIDs, same Series UID
  default_display     true -> viewer opens this series first for the study
  description, generator {name, version, date}, prompt_ref, clinical_review {status, reviewer, notes}

Outputs: out/<CASE>/dicom/<STUDY>/<series_key>/*.dcm, out/<CASE>/dicom/manifest_realism.json,
         patched out/<CASE>/fhir_bundle.json (ImagingStudy series + Device + Provenance), out/<CASE>/viewer_hints.json.
build.py calls apply_overlay() too, so a full rebuild keeps the realism layer.
"""
import json, re, sys, uuid, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "imaging"))

NS = uuid.UUID("6f1c5b3e-2d0a-4c55-9a77-5e1f00d4a001")   # == build.py NS (bundle fullUrls)
DCM = "http://dicom.nema.org/resources/ontology/DCM"
P4D_EXT = "http://patient4d.example.org/fhir/StructureDefinition"
LAYER_TAG = {"system": "http://patient4d.example.org/layer", "code": "realism", "display": "AI-generated visual realism layer"}
SC = "1.2.840.10008.5.1.4.1.1.7"            # Secondary Capture Image Storage
SC_MF_GRAY = "1.2.840.10008.5.1.4.1.1.7.2"  # Multi-frame Grayscale Byte SC
SC_MF_RGB = "1.2.840.10008.5.1.4.1.1.7.4"   # Multi-frame True Color SC
DISPLAY_EXTS = {f"{P4D_EXT}/{k}" for k in ("display-layer", "display-default", "measurement-calibrated", "realism-asset-id",
                                             "phantom-series-uid", "clinical-review-status")}
STUDY_TAGS = ("PatientName", "PatientID", "PatientBirthDate", "PatientSex", "PatientIdentityRemoved", "StudyInstanceUID",
              "StudyDate", "StudyTime", "StudyID", "AccessionNumber", "StudyDescription", "ReferringPhysicianName", "InstitutionName")


# ---------------------------------------------------------------- DICOM
def _load_frames(paths, force_gray=False):
    import numpy as np
    from PIL import Image
    ims = [Image.open(p) for p in paths]
    size = ims[0].size
    arrs = [np.asarray(im.convert("RGB").resize(size) if im.size != size else im.convert("RGB")) for im in ims]
    if force_gray:
        return [np.asarray(Image.fromarray(a).convert("L")) for a in arrs], True
    gray = all((a[..., 0] == a[..., 1]).all() and (a[..., 1] == a[..., 2]).all() for a in arrs)
    return [a[..., 0].copy() if gray else a for a in arrs], gray


def _dataset(template, sop_class, sop_uid, series_uid, se, number, instance_no, generator):
    import pydicom
    from pydicom.dataset import Dataset, FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian, PYDICOM_IMPLEMENTATION_UID
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID, meta.MediaStorageSOPInstanceUID = sop_class, sop_uid
    meta.TransferSyntaxUID, meta.ImplementationClassUID = ExplicitVRLittleEndian, PYDICOM_IMPLEMENTATION_UID
    ds = Dataset(); ds.file_meta = meta
    for k in STUDY_TAGS:
        if k in template:
            setattr(ds, k, template.data_element(k).value)
    ds.SOPClassUID, ds.SOPInstanceUID, ds.SeriesInstanceUID = sop_class, sop_uid, series_uid
    ds.SeriesDate = ds.ContentDate = ds.StudyDate; ds.SeriesTime = ds.ContentTime = ds.StudyTime
    ds.Modality = se["modality"]; ds.SeriesNumber = number; ds.InstanceNumber = instance_no
    ds.SeriesDescription = f"{se['description']} - AI-GENERATED SYNTHETIC (uncalibrated)"[:64]
    ds.ConversionType = "SYN"                       # DICOM defined term: synthetic image
    ds.ImageType = ["DERIVED", "SECONDARY"]
    ds.Manufacturer = "Patient4D Synthetic"
    ds.ManufacturerModelName = generator.get("name", "unspecified generator")[:64]
    ds.SoftwareVersions = str(generator.get("version", "unspecified"))[:64]
    ds.DerivationDescription = (f"AI-generated illustrative image (asset {se['asset_id']} v{se['version']}); not acquired, not calibrated, "
                                f"no spatial correspondence to the computational phantom. Measurements: use report / phantom series.")[:1024]
    ds.ImageComments = "SYNTHETIC IMAGE - AI-generated for demonstration, not a real patient; uncalibrated, do not measure"
    ds.BurnedInAnnotation = "NO"
    ds.PatientOrientation = ""                       # unknown; generator gives no orientation guarantee
    return ds


def _set_pixels(ds, frames, gray):
    import numpy as np
    a = np.stack(frames) if len(frames) > 1 else frames[0]
    ds.SamplesPerPixel = 1 if gray else 3
    ds.PhotometricInterpretation = "MONOCHROME2" if gray else "RGB"
    if not gray:
        ds.PlanarConfiguration = 0
    ds.Rows, ds.Columns = frames[0].shape[:2]
    ds.BitsAllocated = ds.BitsStored = 8; ds.HighBit = 7; ds.PixelRepresentation = 0
    if gray:
        ds.WindowCenter, ds.WindowWidth = 128, 256
    ds.PixelData = a.astype(np.uint8).tobytes()


def write_series(case, out, se, reg_dir):
    import pydicom
    from common import dicom_uid
    man = json.loads((out / "dicom" / "manifest.json").read_text())
    st = man.get(se["study_id"]) or sys.exit(f"{se['asset_id']}: study {se['study_id']} not in manifest.json")
    if se["series_key"] in st["series"]:
        sys.exit(f"{se['asset_id']}: series_key {se['series_key']} clashes with a computational series")
    tdir = out / "dicom" / se["study_id"] / next(iter(st["series"]))
    template = pydicom.dcmread(sorted(tdir.glob("*.dcm"))[0], stop_before_pixels=True)
    assert template.StudyInstanceUID == st["study_uid"], "template study UID mismatch"

    files = [reg_dir / f for f in se["files"]]
    for f in files:
        if not f.exists(): sys.exit(f"{se['asset_id']}: missing file {f}")
    series_uid = dicom_uid(case, se["study_id"], se["series_key"])
    d = out / "dicom" / se["study_id"] / se["series_key"]; d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.dcm"): old.unlink()        # replaced version -> stale instances must not linger
    instances = []
    groups = [files] if se["kind"] == "cine" else [[f] for f in files]
    for n, grp in enumerate(groups, 1):
        frames, gray = _load_frames(grp, force_gray=se.get("color") == "grayscale")
        cine = se["kind"] == "cine"
        sop_class = (SC_MF_GRAY if gray else SC_MF_RGB) if cine else SC
        sop_uid = dicom_uid(case, se["study_id"], se["series_key"], f"v{se['version']}", str(n))
        ds = _dataset(template, sop_class, sop_uid, series_uid, se, se["_number"], n, se.get("generator", {}))
        if cine:
            ds.NumberOfFrames = len(frames)
            ds.FrameIncrementPointer = pydicom.tag.Tag("FrameTime")
            ds.FrameTime = float(se["frame_time_ms"]); ds.CineRate = round(1000 / float(se["frame_time_ms"]))
            ds.RecommendedDisplayFrameRate = ds.CineRate
        _set_pixels(ds, frames, gray)
        ds.save_as(d / f"{n:04d}.dcm", enforce_file_format=True)
        instances.append({"uid": sop_uid, "number": n, "frames": len(frames), "file": f"{se['study_id']}/{se['series_key']}/{n:04d}.dcm"})
    return {"series_uid": series_uid, "modality": se["modality"], "sop_class": SC if se["kind"] != "cine" else sop_class,
            "description": ds.SeriesDescription, "number": se["_number"], "instances": instances, "layer": "realism",
            "calibrated": False, "default_display": bool(se.get("default_display")), "asset_id": se["asset_id"],
            "version": se["version"], "kind": se["kind"], "phantom_series_key": se.get("phantom_series_key"),
            "phantom_series_uid": st["series"].get(se.get("phantom_series_key"), {}).get("series_uid"),
            "generator": se.get("generator", {}), "prompt_ref": se.get("prompt_ref"), "clinical_review": se.get("clinical_review", {})}


# ---------------------------------------------------------------- FHIR overlay (also called from build.py)
def _ext(url, **v):
    return {"url": f"{P4D_EXT}/{url}", **v}


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def apply_overlay(bundle, case, out):
    """Return bundle with realism series merged into each ImagingStudy (idempotent; computational series untouched)."""
    ov_path = out / "dicom" / "manifest_realism.json"
    overlay = json.loads(ov_path.read_text()) if ov_path.exists() else {}
    man = json.loads((out / "dicom" / "manifest.json").read_text())
    entries = [e for e in bundle["entry"] if LAYER_TAG["code"] not in {t.get("code") for t in e["resource"].get("meta", {}).get("tag", [])}]
    pat = next(e["resource"] for e in entries if e["resource"]["resourceType"] == "Patient")
    pid = pat["id"]
    fid = lambda local: f"{pid}-{local}".lower().replace("_", "-").replace(" ", "-")[:64]

    def add(res):
        res["meta"] = {"security": pat["meta"]["security"], "tag": pat["meta"]["tag"] + [LAYER_TAG]}
        url = f"{res['resourceType']}/{res['id']}"
        entries.append({"fullUrl": f"urn:uuid:{uuid.uuid5(NS, case + url)}", "resource": res, "request": {"method": "PUT", "url": url}})
        return url

    devices = {}
    for sid, st in overlay.items():
        for se in st["series"].values():
            g = se["generator"]; key = _slug(g.get("name", "unspecified"))
            if key not in devices:
                devices[key] = add({"resourceType": "Device", "id": fid(f"gen-{key}")[:64], "status": "active",
                                    "deviceName": [{"name": g.get("name", "unspecified generative model"), "type": "model-name"}],
                                    "type": {"text": "Generative image model (synthetic demonstration images)"},
                                    "version": [{"value": str(g.get("version", "unspecified"))}],
                                    "note": [{"text": "Produces illustrative, uncalibrated synthetic images. Not a medical device; not for diagnosis or measurement."}]})
            se["_device"] = devices[key]

    for e in entries:
        isr = e["resource"]
        if isr["resourceType"] != "ImagingStudy": continue
        uid = next((i["value"][8:] for i in isr["identifier"] if i.get("system") == "urn:dicom:uid"), None)
        sid = next((k for k, v in man.items() if v["study_uid"] == uid), None)
        if sid is None: continue
        rs = overlay.get(sid, {}).get("series", {})
        base = [s for s in isr["series"] if s["uid"] not in {x["series_uid"] for x in rs.values()}
                and not any(x.get("url") == f"{P4D_EXT}/display-layer" and x.get("valueCode") == "realism" for x in s.get("extension", []))]
        superseded = {x["phantom_series_uid"] for x in rs.values() if x["default_display"]}   # per view, not per study
        for s in base:
            s["extension"] = [x for x in s.get("extension", []) if x["url"] not in DISPLAY_EXTS] + [
                _ext("display-layer", valueCode="computational"), _ext("display-default", valueBoolean=s["uid"] not in superseded),
                _ext("measurement-calibrated", valueBoolean=True)]
            if not s["extension"]: del s["extension"]
        tmpl = base[0]
        new = []
        for key, se in sorted(rs.items(), key=lambda kv: (not kv[1]["default_display"], kv[1]["number"])):
            x = {"uid": se["series_uid"], "number": se["number"],
                 "modality": {"system": DCM, "code": se["modality"], "display": tmpl["modality"].get("display") if tmpl["modality"]["code"] == se["modality"] else se["modality"]},
                 "description": se["description"], "numberOfInstances": len(se["instances"]),
                 "bodySite": tmpl.get("bodySite"), "endpoint": tmpl.get("endpoint"),
                 "instance": [{"uid": i["uid"], "number": i["number"], "sopClass": {"system": "urn:ietf:rfc:3986", "code": "urn:oid:" + se["sop_class"]},
                               "title": f"{se['description']} (AI-generated synthetic)"[:120]} for i in se["instances"]],
                 "extension": [_ext("display-layer", valueCode="realism"), _ext("display-default", valueBoolean=se["default_display"]),
                               _ext("measurement-calibrated", valueBoolean=False), _ext("realism-asset-id", valueString=se["asset_id"]),
                               _ext("clinical-review-status", valueCode=se["clinical_review"].get("status", "pending"))]
                              + ([_ext("phantom-series-uid", valueString=se["phantom_series_uid"])] if se.get("phantom_series_uid") else [])}
            new.append({k: v for k, v in x.items() if v is not None})
        isr["series"] = new + base
        isr["numberOfSeries"] = len(isr["series"]); isr["numberOfInstances"] = sum(s["numberOfInstances"] for s in isr["series"])
        isr["modality"] = [{"system": DCM, "code": c} for c in dict.fromkeys(s["modality"]["code"] for s in isr["series"])]
        if rs:
            lines = "; ".join(f"series {v['series_uid']} '{v['description']}' (asset {v['asset_id']} v{v['version']}, review {v['clinical_review'].get('status', 'pending')})"
                              for v in rs.values())
            when = max(v["generator"].get("date", "1970-01-01") for v in rs.values())
            add({"resourceType": "Provenance", "id": fid(f"prov-realism-{sid}"), "target": [{"reference": f"ImagingStudy/{isr['id']}"}],
                 "recorded": f"{when}T00:00:00Z" if len(when) == 10 else when,
                 "activity": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "CREATE", "display": "create"}]},
                 "agent": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "author"}]},
                            "who": {"reference": d}} for d in dict.fromkeys(v["_device"] for v in rs.values())],
                 "reason": [{"text": "AI-generated synthetic demonstration images added to this study: " + lines +
                             ". Uncalibrated; not spatially registered to the computational series; clinical report and computational series remain the source of truth."}]})
    bundle["entry"] = entries
    return bundle


def viewer_hints(bundle, out):
    hints = {"_note": "Per-study display guidance for the WintEHR/Patient4D viewer. 'realism' series: default for chart review, "
                      "measurement tools OFF (no calibration). 'computational' series: phantom; use for measurements, MPR, SEG overlay, 3D."}
    for e in bundle["entry"]:
        r = e["resource"]
        if r["resourceType"] != "ImagingStudy": continue
        ser = []
        for s in r["series"]:
            x = {u["url"].rsplit("/", 1)[1]: next(v for k, v in u.items() if k.startswith("value")) for u in s.get("extension", []) if u["url"] in DISPLAY_EXTS}
            ser.append({"seriesUid": s["uid"], "number": s["number"], "modality": s["modality"]["code"], "description": s.get("description"),
                        "layer": x.get("display-layer", "computational"), "default": x.get("display-default", True),
                        "measurementTools": "enabled" if x.get("measurement-calibrated", True) else "disabled",
                        "pairedComputationalSeriesUid": x.get("phantom-series-uid"), "clinicalReview": x.get("clinical-review-status")})
        uid = next(i["value"][8:] for i in r["identifier"] if i.get("system") == "urn:dicom:uid")
        hints[r["id"]] = {"studyInstanceUid": uid, "description": r.get("description"),
                          "defaultSeriesUids": [s["seriesUid"] for s in ser if s["default"]], "series": ser}
    (out / "viewer_hints.json").write_text(json.dumps(hints, indent=2))


# ---------------------------------------------------------------- main
def main(case):
    out = ROOT / "out" / case
    reg_dir = ROOT / "realism" / "assets" / case
    reg = json.loads((reg_dir / "registry.json").read_text())
    ids = [a["asset_id"] for a in reg["assets"]]
    if len(ids) != len(set(ids)): sys.exit("duplicate asset_id in registry")
    man = json.loads((out / "dicom" / "manifest.json").read_text())
    overlay, counters = {}, {}
    for se in reg["assets"]:
        counters[se["study_id"]] = counters.get(se["study_id"], 100) + 1
        se["_number"] = counters[se["study_id"]]
        st = overlay.setdefault(se["study_id"], {"study_uid": man[se["study_id"]]["study_uid"], "series": {}})
        st["series"][se["series_key"]] = write_series(case, out, se, reg_dir)
        print(f"{se['asset_id']}: {len(se['files'])} file(s) -> {se['study_id']}/{se['series_key']} ({se['kind']}, v{se['version']})")
    # drop folders of series that left the registry
    for sid, st in man.items():
        for d in (out / "dicom" / sid).iterdir():
            if d.is_dir() and d.name not in st["series"] and d.name not in overlay.get(sid, {}).get("series", {}):
                for f in d.glob("*.dcm"): f.unlink()
                d.rmdir(); print(f"removed stale realism series folder {sid}/{d.name}")
    (out / "dicom" / "manifest_realism.json").write_text(json.dumps(overlay, indent=1))
    bpath = out / "fhir_bundle.json"
    bundle = apply_overlay(json.loads(bpath.read_text()), case, out)
    bpath.write_text(json.dumps(bundle, indent=2, ensure_ascii=False))
    viewer_hints(bundle, out)
    print(f"patched {bpath.name}: {len(bundle['entry'])} resources; wrote viewer_hints.json. Next: python3 validate.py {case}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "HF001")
