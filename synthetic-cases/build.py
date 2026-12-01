#!/usr/bin/env python3
"""
Patient4D synthetic case builder.

    python3 imaging/ct_gen.py && python3 imaging/cxr_gen.py && python3 imaging/echo_gen.py   # images + manifest
    python3 build.py hf001                                                                    # clinical + FHIR

Outputs in out/<CASE>/:
  case.json, fhir_bundle.json, patient_state_T*.json, agent_golden_T3.json, evidence_index.json, omop.json
ImagingStudy series/instances are read from out/<CASE>/dicom/manifest.json so FHIR UIDs == DICOM headers.
"""
import base64, importlib, json, sys, uuid
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "imaging"))
from common import dicom_uid  # noqa: E402  (single UID source)
sys.path.insert(0, str(ROOT))
from docs_pdf import render as render_pdf  # noqa: E402
from realism.ingest import apply_overlay  # noqa: E402  (AI-generated realism layer, if any)

NS = uuid.UUID("6f1c5b3e-2d0a-4c55-9a77-5e1f00d4a001")
DCM = "http://dicom.nema.org/resources/ontology/DCM"
V3_ACTREASON = "http://terminology.hl7.org/CodeSystem/v3-ActReason"
OBS_CAT = "http://terminology.hl7.org/CodeSystem/observation-category"
UCUM = "http://unitsofmeasure.org"
P4D_EXT = "http://patient4d.example.org/fhir/StructureDefinition"
ENC_CLASS_DISPLAY = {"AMB": "ambulatory", "VR": "virtual", "IMP": "inpatient encounter", "EMER": "emergency", "OBSENC": "observation encounter"}
MODALITY_NAME = {"DX": "Digital Radiography", "US": "Ultrasound", "CT": "Computed Tomography", "SEG": "Segmentation"}


def coding(cd):
    o = {"system": cd["system"], "display": cd["display"]}
    if cd["code"]:
        o["code"] = cd["code"]
    return o


def cc(codes, text=None):
    real = [coding(x) for x in codes if x["code"]]
    o = {"coding": real} if real else {}
    o["text"] = text or codes[0]["display"]
    return o


def b64(s):
    return base64.b64encode(s.encode()).decode()


def age_at(birth, when):
    by, bm, bd = map(int, birth.split("-")); y, m, d = map(int, when[:10].split("-"))
    return y - by - ((m, d) < (bm, bd))


def ckd_epi_2021(scr, age, female):
    k, a = (0.7, -0.241) if female else (0.9, -0.302)
    return round(142 * min(scr / k, 1) ** a * max(scr / k, 1) ** -1.200 * 0.9938 ** age * (1.012 if female else 1))


class Builder:
    def __init__(self, m):
        self.m, self.case = m, m.CASE_ID
        self.registry = json.loads((ROOT / "shared/anatomy_registry.json").read_text())
        man = ROOT / "out" / self.case / "dicom" / "manifest.json"
        self.manifest = json.loads(man.read_text()) if man.exists() else {}
        self.entries, self.evidence, self.docs = [], {}, []
        self.pid = m.FHIR_PATIENT_ID
        self.enc_by_id = {e["id"]: e for e in m.ENCOUNTERS}

    def fid(self, local):
        return f"{self.pid}-{local}".lower().replace("_", "-").replace(" ", "-")[:64]

    def meta(self):
        return {"security": [{"system": V3_ACTREASON, "code": "HTEST", "display": "test health data"}],
                "tag": [{"system": "http://patient4d.example.org/case", "code": self.case, "display": "Patient4D synthetic case"}]}

    def add(self, res):
        res["meta"] = self.meta()
        url = f"{res['resourceType']}/{res['id']}"
        self.entries.append({"fullUrl": f"urn:uuid:{uuid.uuid5(NS, self.case + url)}", "resource": res, "request": {"method": "PUT", "url": url}})
        return url

    def subj(self):
        return {"reference": f"Patient/{self.pid}"}

    def enc(self, eid):
        return {"reference": f"Encounter/{self.fid(eid)}"}

    def body_site(self, ids):
        for a in ids:
            r = self.registry[a]
            if r["snomed"]:
                return {"coding": [{"system": "http://snomed.info/sct", "code": r["snomed"], "display": r["label"]}], "text": r["label"]}
        return {"text": self.registry[ids[0]]["label"]}

    def ext(self, **kw):
        out = [{"url": f"{P4D_EXT}/anatomy-id", "valueString": a} for a in kw.get("anatomy") or []]
        for k in ("severity", "source", "mesh_asset_id", "series_uid", "instance_uid", "evidence_id"):
            if kw.get(k):
                out.append({"url": f"{P4D_EXT}/{k.replace('_', '-')}", "valueString": kw[k]})
        return out

    def ev(self, eid_, ref, **kw):
        self.evidence[eid_] = {"fhirRef": ref, **kw}

    # ================================================================ FHIR
    def build_fhir(self):
        m, P = self.m, self.m.PATIENT
        self.add({"resourceType": "Patient", "id": self.pid,
                  "identifier": [{"system": "http://patient4d.example.org/mrn", "value": P["mrn"]}],
                  "name": [{"use": "official", "family": P["family"], "given": [P["given"]]}],
                  "gender": P["gender"], "birthDate": P["birthDate"],
                  "address": [{"city": P["address"]["city"], "state": P["address"]["state"], "country": "US"}]})
        for pr in m.PRACTITIONERS:
            self.add({"resourceType": "Practitioner", "id": self.fid(pr["id"]), "active": True,
                      "identifier": [{"system": "http://patient4d.example.org/practitioner", "value": pr["id"]}],
                      "name": [{"family": pr["family"], "given": [pr["given"]], "suffix": [pr["suffix"]], "text": f"{pr['given']} {pr['family']}, {pr['suffix']}"}],
                      "qualification": [{"code": {"text": pr["role"]}}]})
        lead = getattr(m, "ENCOUNTER_LEAD", {"enc-pcp-annual": "pr-whitfield", "enc-pcp-sick": "pr-whitfield", "enc-phone": "pr-torres",
                                             "enc-echo": "pr-chen", "enc-hf-1": "pr-raman", "enc-hf-2": "pr-raman"})
        pr_name = {pr["id"]: f"{pr['given']} {pr['family']}, {pr['suffix']}" for pr in m.PRACTITIONERS}
        for e in m.ENCOUNTERS:
            self.add({"resourceType": "Encounter", "id": self.fid(e["id"]), "status": "finished",
                      "participant": [{"type": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ParticipationType", "code": "PPRF", "display": "primary performer"}],
                                                  "text": "primary performer"}],
                                       "period": {"start": e["start"], "end": e["end"]},
                                       "individual": {"reference": f"Practitioner/{self.fid(lead[e['id']])}", "display": pr_name[lead[e["id"]]]}}],
                      "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": e["class"], "display": ENC_CLASS_DISPLAY[e["class"]]},
                      "type": [{"text": e["type"]}], "serviceType": {"text": e["service"]},
                      "subject": self.subj(), "period": {"start": e["start"], "end": e["end"]}, "reasonCode": [{"text": e["reason"]}]})
            self.ev(e["id"], f"Encounter/{self.fid(e['id'])}", kind="encounter", label=e["type"], t=e["start"], provenance="documented")
        sm = P["smoking"]
        smoke = ({"coding": [{"system": "http://snomed.info/sct", "code": "266919005", "display": "Never smoked tobacco"}], "text": "Never smoker"}
                 if sm["status"] == "never" else
                 {"coding": [{"system": "http://snomed.info/sct", "code": "8517006", "display": "Ex-smoker"}],
                  "text": f"Former smoker, {sm['pack_years']} pack-years, quit {sm['quit_year']}"})
        self.add({"resourceType": "Observation", "id": self.fid("smoking"), "status": "final",
                  "category": [{"coding": [{"system": OBS_CAT, "code": "social-history"}]}],
                  "code": {"coding": [{"system": "http://loinc.org", "code": "72166-2", "display": "Tobacco smoking status"}]},
                  "subject": self.subj(), "encounter": self.enc(m.ENCOUNTERS[0]["id"]), "effectiveDateTime": m.ENCOUNTERS[0]["start"],
                  "valueCodeableConcept": smoke})
        for cd in m.CONDITIONS:
            r = {"resourceType": "Condition", "id": self.fid(cd["id"]),
                 "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": cd["status"]}]},
                 "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
                 "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": cd["category"]}]}],
                 "code": cc(cd["codes"]), "subject": self.subj(), "onsetDateTime": cd["onset"], "recordedDate": cd["onset"]}
            if cd.get("encounter"):
                r["encounter"] = self.enc(cd["encounter"])
            self.ev(cd["id"], self.add(r), kind="condition", label=cd["codes"][0]["display"], t=cd["onset"], provenance="documented")
        self._vitals(); self._labs(); self._exam(); self._meds(); self._imaging(); self._procedures(); self._notes(); self._orders()
        return {"resourceType": "Bundle", "id": self.fid("bundle"), "type": "transaction", "entry": self.entries}

    def _qty(self, v, unit, ucum):
        return {"value": v, "unit": unit, "system": UCUM, "code": ucum}

    def _vitals(self):
        D = self.m.VITAL_DEFS
        for label, eid, t, vals in self.m.VITALS:
            vals = dict(vals)
            if "weight" in vals and "height" in vals:
                vals["bmi"] = round(vals["weight"] / (vals["height"] / 100) ** 2, 1)
            for k, v in vals.items():
                if k in ("sbp", "dbp"):
                    continue
                loinc, disp, unit, ucum = D[k]
                lid = f"vital_{k}_{label}"
                r = {"resourceType": "Observation", "id": self.fid(lid), "status": "final",
                     "category": [{"coding": [{"system": OBS_CAT, "code": "vital-signs"}]}],
                     "code": {"coding": [{"system": "http://loinc.org", "code": loinc, "display": D[k][1] if k != "spo2_amb" else D["spo2"][1]}], "text": disp},
                     "subject": self.subj(), "encounter": self.enc(eid), "effectiveDateTime": t, "valueQuantity": self._qty(v, unit, ucum)}
                if k.startswith("spo2"):
                    r["code"]["coding"].insert(0, {"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation in Arterial blood"})
                    r["note"] = [{"text": "Room air" + (", after 2-minute walk" if k == "spo2_amb" else ", at rest")}]
                self.ev(lid, self.add(r), kind="vital", label=disp, t=t, value=v, unit=unit, provenance="measured", key=k, enc=eid)
            if "sbp" in vals:
                lid = f"vital_bp_{label}"
                r = {"resourceType": "Observation", "id": self.fid(lid), "status": "final",
                     "category": [{"coding": [{"system": OBS_CAT, "code": "vital-signs"}]}],
                     "code": {"coding": [{"system": "http://loinc.org", "code": "85354-9", "display": "Blood pressure panel with all children optional"}]},
                     "subject": self.subj(), "encounter": self.enc(eid), "effectiveDateTime": t,
                     "component": [{"code": {"coding": [{"system": "http://loinc.org", "code": D[k][0], "display": D[k][1]}]},
                                    "valueQuantity": self._qty(vals[k], "mmHg", "mm[Hg]")} for k in ("sbp", "dbp")]}
                self.ev(lid, self.add(r), kind="vital", label="Blood pressure", t=t, value=f"{vals['sbp']}/{vals['dbp']}", unit="mmHg",
                        provenance="measured", key="bp", enc=eid)

    def _labs(self):
        D, P = self.m.LAB_DEFS, self.m.PATIENT
        for label, eid, t, vals in self.m.LABS:
            vals = dict(vals)
            if "creat" in vals:
                vals["egfr"] = ckd_epi_2021(vals["creat"], age_at(P["birthDate"], t), P["gender"] == "female")
            panels = {}
            for k, v in vals.items():
                loinc, disp, unit, ucum, (lo, hi), panel = D[k]
                lid = f"lab_{k}_{label}"
                interp = "H" if v > hi else "L" if v < lo else "N"
                r = {"resourceType": "Observation", "id": self.fid(lid), "status": "final",
                     "category": [{"coding": [{"system": OBS_CAT, "code": "laboratory"}]}],
                     "code": {"coding": [{"system": "http://loinc.org", "code": loinc, "display": disp}], "text": disp.split(" [")[0]},
                     "subject": self.subj(), "encounter": self.enc(eid), "effectiveDateTime": t, "issued": t,
                     "valueQuantity": self._qty(v, unit, ucum),
                     "interpretation": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation", "code": interp}]}],
                     "referenceRange": [{"low": self._qty(lo, unit, ucum), "high": self._qty(hi, unit, ucum)}]}
                if k == "egfr":
                    r["method"] = {"text": "CKD-EPI 2021 (race-free), computed from creatinine"}
                ref = self.add(r)
                panels.setdefault(panel, []).append({"reference": ref})
                self.ev(lid, ref, kind="lab", label=disp.split(" [")[0], t=t, value=v, unit=unit, interpretation=interp, provenance="measured" if k != "egfr" else "inferred", key=k, enc=eid, panel=panel)
            for panel, refs in panels.items():
                self.add({"resourceType": "DiagnosticReport", "id": self.fid(f"labrpt_{label}_{panel}"), "status": "final",
                          "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "LAB"}]}],
                          "code": {"text": f"{panel} panel"}, "subject": self.subj(), "encounter": self.enc(eid),
                          "effectiveDateTime": t, "issued": t, "result": refs})
        e = self.m.ECG
        self.ev(e["id"], self.add({"resourceType": "Observation", "id": self.fid(e["id"]), "status": "final",
                                   "category": [{"coding": [{"system": OBS_CAT, "code": "procedure"}]}],
                                   "code": {"coding": [{"system": "http://loinc.org", "code": "11524-6", "display": "EKG study"}]},
                                   "subject": self.subj(), "encounter": self.enc(e["enc"]), "effectiveDateTime": e["t"], "valueString": e["text"]}),
                kind="ecg", label="12-lead ECG", t=e["t"], value=e["text"], provenance="documented")

    def _exam(self):
        for e in self.m.EXAM:
            r = {"resourceType": "Observation", "id": self.fid(e["id"]), "status": "final",
                 "category": [{"coding": [{"system": OBS_CAT, "code": "exam"}]}], "code": cc([e["code"]]),
                 "subject": self.subj(), "encounter": self.enc(e["enc"]), "effectiveDateTime": e["t"],
                 "valueString": e["value"], "bodySite": self.body_site(e["anatomy"]), "extension": self.ext(anatomy=e["anatomy"])}
            self.ev(e["id"], self.add(r), kind="exam", label=e["code"]["display"], t=e["t"], value=e["value"], anatomy=e["anatomy"], provenance="documented")

    def _meds(self):
        hf = f"Condition/{self.fid('cond_hf')}"
        final_t = self.m.TIMEPOINTS[-1]["asOf"]
        for rx in self.m.MEDS:
            stopped = rx.get("stop") and rx["stop"] <= final_t
            r = {"resourceType": "MedicationRequest", "id": self.fid(rx["id"]), "status": "stopped" if stopped else "active",
                 "intent": "order", "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/medicationrequest-category", "code": "outpatient"}]}],
                 "medicationCodeableConcept": cc([rx["rxnorm"]], rx["rxnorm"]["display"] + " - " + rx["dose"]),
                 "subject": self.subj(), "encounter": self.enc(rx["enc"]), "authoredOn": rx.get("authored", rx["start"]),
                 "dosageInstruction": [{"text": rx["dose"]}],
                 "dispenseRequest": {"validityPeriod": {"start": rx["start"], **({"end": rx["stop"]} if rx.get("stop") else {})}}}
            if rx["class"] in getattr(self.m, "HF_MED_CLASSES", ("ARNI", "beta-blocker", "SGLT2i", "MRA", "loop diuretic")):
                r["reasonReference"] = [{"reference": hf}]
            notes = [n for n in (rx.get("note"), rx.get("stop_reason")) if n]
            notes += [f"On hold {a[:10]} to {b[:10]}: {why}" for a, b, why in rx.get("hold", [])]
            if notes:
                r["note"] = [{"text": n} for n in notes]
            if stopped:
                r["statusReason"] = {"text": rx["stop_reason"]}
            self.ev(rx["id"], self.add(r), kind="medication", label=f"{rx['rxnorm']['display']} {rx['dose']}", t=rx.get("authored", rx["start"]),
                    provenance="documented", med=rx)
        for a in self.m.MED_ADMIN:
            v, u = a["dose"]
            self.ev(a["id"], self.add({"resourceType": "MedicationAdministration", "id": self.fid(a["id"]), "status": "completed",
                                       "medicationCodeableConcept": cc([a["rxnorm"]]), "subject": self.subj(), "context": self.enc(a["enc"]),
                                       "effectiveDateTime": a["t"], "reasonCode": [{"text": a["reason"]}],
                                       "dosage": {"route": {"text": a["route"]}, "dose": self._qty(v, u, u)}}),
                    kind="administration", label=f"{a['rxnorm']['display']} {v} {u} {a['route']}", t=a["t"], provenance="documented")

    def _imaging(self):
        self.endpoint = self.add({"resourceType": "Endpoint", "id": self.fid("dicomweb"), "status": "active",
                                  "connectionType": {"system": "http://terminology.hl7.org/CodeSystem/endpoint-connection-type", "code": "dicom-wado-rs"},
                                  "payloadType": [{"text": "DICOM"}], "payloadMimeType": ["application/dicom"],
                                  "address": "http://wintehrdev.eastus.cloudapp.azure.com/dicom-web",  # CONFIRM actual WintEHR DICOMweb base
                                  "name": "WintEHR DICOMweb (confirm path)"})
        dev = self.add({"resourceType": "Device", "id": self.fid("seg-algorithm"), "status": "active",
                        "deviceName": [{"name": "Thoracic CT segmentation (synthetic ground truth standing in for AI model)", "type": "model-name"}],
                        "version": [{"value": "1.0"}]})
        self.studies = {}
        for s in self.m.IMAGING:
            sid = s["study_id"]; man = self.manifest.get(sid)
            if not man:
                raise SystemExit(f"no DICOM manifest for {sid}: run imaging/*_gen.py first")
            sr = self.add({"resourceType": "ServiceRequest", "id": self.fid(f"order_{sid}"), "status": "completed", "intent": "order",
                           "category": [{"coding": [{"system": "http://snomed.info/sct", "code": "363679005", "display": "Imaging"}]}],
                           "code": cc([s["procedure_code"]]), "subject": self.subj(), "encounter": self.enc(s["encounter"]),
                           "authoredOn": s["ordered"], "reasonCode": [{"text": s["reason"]}],
                           "identifier": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN"}]}, "value": s["accession"]}]})
            series = []
            for se in s["series"]:
                ms = man["series"][se["key"]]
                series.append({"uid": ms["series_uid"], "number": ms["number"],
                               "modality": {"system": DCM, "code": ms["modality"], "display": MODALITY_NAME[ms["modality"]]},
                               "description": ms["description"], "numberOfInstances": len(ms["instances"]),
                               "bodySite": {"system": "http://snomed.info/sct", "code": s["body_site"]["code"], "display": s["body_site"]["display"]},
                               "endpoint": [{"reference": self.endpoint}],
                               "instance": [{"uid": i["uid"], "number": i["number"], "sopClass": {"system": "urn:ietf:rfc:3986", "code": "urn:oid:" + ms["sop_class"]}}
                                            for i in ms["instances"]]})
            isr = self.add({"resourceType": "ImagingStudy", "id": self.fid(sid), "status": "available",
                            "identifier": [{"system": "urn:dicom:uid", "value": "urn:oid:" + man["study_uid"]},
                                           {"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN"}]}, "value": s["accession"]}],
                            "modality": [{"system": DCM, "code": x} for x in dict.fromkeys(ms["modality"] for ms in man["series"].values())],
                            "subject": self.subj(), "encounter": self.enc(s["encounter"]), "started": s["started"],
                            "basedOn": [{"reference": sr}], "endpoint": [{"reference": self.endpoint}],
                            "numberOfSeries": len(series), "numberOfInstances": sum(x["numberOfInstances"] for x in series),
                            "procedureCode": [cc([s["procedure_code"]])], "reasonCode": [{"text": s["reason"]}],
                            "description": s["description"], "series": series})
            self.studies[sid] = {"ref": isr, "study_uid": man["study_uid"], "series_uids": {k: v["series_uid"] for k, v in man["series"].items()},
                                 "first_inst": {k: v["instances"][0]["uid"] for k, v in man["series"].items()}, "s": s}
            results = []
            for f in s["findings"]:
                obs = {"resourceType": "Observation", "id": self.fid(f["id"]), "status": "final",
                       "category": [{"coding": [{"system": OBS_CAT, "code": "imaging"}]}],
                       "code": cc(f["codes"], f["concept"].replace("_", " ")), "subject": self.subj(), "encounter": self.enc(s["encounter"]),
                       "effectiveDateTime": s["started"], "issued": s["reported"], "bodySite": self.body_site(f["anatomy"]),
                       "derivedFrom": [{"reference": isr}],
                       "extension": self.ext(anatomy=f["anatomy"], severity=f["severity"],
                                             source=f.get("quantity_source", "echo_report" if s["modality"] == "US" else "radiology_report"),
                                             mesh_asset_id=f.get("mesh_asset_id"), series_uid=self.studies[sid]["series_uids"][f["series"]],
                                             instance_uid=self.studies[sid]["first_inst"][f["series"]], evidence_id=f["id"])}
                if "quantity" in f:
                    v, unit, ucum = f["quantity"]; obs["valueQuantity"] = self._qty(v, unit, ucum)
                else:
                    obs["valueCodeableConcept"] = {"coding": [{"system": "http://snomed.info/sct", "code": "52101004", "display": "Present"}
                                                              if f["assertion"] == "present" else
                                                              {"system": "http://snomed.info/sct", "code": "2667000", "display": "Absent"}]}
                if f.get("method"):
                    obs["method"] = {"text": f["method"]}
                comps = [{"code": {"coding": [{"system": "http://snomed.info/sct", "code": "246112005", "display": "Severity"}]},
                          "valueCodeableConcept": {"text": f["severity"]}}]
                for k, v in (f.get("value") or {}).items():
                    comps.append({"code": {"text": k}, **({"valueQuantity": {"value": v}} if isinstance(v, (int, float)) else {"valueString": v if isinstance(v, str) else json.dumps(v)})})
                obs["component"] = comps
                if f.get("incidental"):
                    obs["note"] = [{"text": "Incidental finding"}]
                ref = self.add(obs); results.append({"reference": ref})
                self.ev(f["id"], ref, kind="imaging_finding", label=f["concept"], t=s["reported"], study_id=sid, modality=s["modality"],
                        anatomy=f["anatomy"], severity=f["severity"], assertion=f["assertion"], series=f["series"],
                        provenance="inferred" if f.get("quantity_source", "").startswith("ai_") else "measured", f=f)
            rep = s["report"]; R = self.m.REPORTS[sid]
            pdf = render_pdf(self.m.INSTITUTION, R["title"], self.m.HDR, R["meta"], R["text"])
            self.docs.append((f"{sid}_report", R["text"], pdf))
            dr = self.add({"resourceType": "DiagnosticReport", "id": self.fid(f"report_{sid}"), "status": "final",
                           "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "CUS" if s["modality"] == "US" else "RAD"}]}],
                           "code": cc([s["procedure_code"]]), "subject": self.subj(), "encounter": self.enc(s["encounter"]),
                           "effectiveDateTime": s["started"], "issued": s["reported"], "basedOn": [{"reference": sr}],
                           "result": results, "imagingStudy": [{"reference": isr}], "conclusion": rep["impression"],
                           "conclusionCode": [cc([x for x in f["codes"] if x["system"].endswith("sct")] or f["codes"])
                                              for f in s["findings"] if f["assertion"] == "present"][:5],
                           "resultsInterpreter": [{"reference": f"Practitioner/{self.fid(R['author'])}"}],
                           "performer": [{"reference": f"Practitioner/{self.fid(R.get('performer', R['author']))}"}],
                           "presentedForm": [{"contentType": "text/plain", "language": "en-US", "title": R["title"], "data": b64(R["text"]), "creation": s["reported"]},
                                             {"contentType": "application/pdf", "title": R["title"] + " (PDF)", "data": base64.b64encode(pdf).decode(), "creation": s["reported"]}]})
            self.studies[sid]["report_ref"] = dr
            mesh_refs = []
            for mesh in s.get("meshes", []):
                mesh_refs.append({"reference": self.add({
                    "resourceType": "DocumentReference", "id": self.fid(mesh["asset_id"]), "status": "current", "docStatus": "preliminary",
                    "type": {"text": "Patient-specific 3D anatomical mesh (GLB)"}, "subject": self.subj(), "date": s["reported"],
                    "description": f"{mesh.get('label', self.registry[mesh['anatomy']]['label'])} mesh from {sid} segmentation (unreviewed)",
                    "content": [{"attachment": {"contentType": "model/gltf-binary", "url": f"/patient4d/assets/{mesh['asset_id']}.glb", "title": mesh["asset_id"]}}],
                    "context": {"encounter": [self.enc(s["encounter"])], "related": [{"reference": isr}]},
                    "extension": self.ext(anatomy=[mesh["anatomy"]], source="ai_segmentation_unreviewed")})})
            ai = mesh_refs + [{"reference": self.evidence[f["id"]]["fhirRef"]} for f in s["findings"] if f.get("quantity_source", "").startswith("ai_")]
            if ai:
                self.add({"resourceType": "Provenance", "id": self.fid(f"prov_ai_{sid}"), "target": ai, "recorded": s["reported"],
                          "activity": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-DataOperation", "code": "DERIVE"}]},
                          "agent": [{"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type", "code": "assembler"}]},
                                     "who": {"reference": dev}}],
                          "entity": [{"role": "source", "what": {"reference": isr}}],
                          "reason": [{"text": "AI segmentation; NOT radiologist reviewed"}]})

    def _procedures(self):
        """Report-only procedures (no images): stress echo, cardiac catheterisation. Procedure + Observations + DiagnosticReport."""
        for pr in getattr(self.m, "PROCEDURES", []):
            pid_, R = pr["id"], self.m.REPORTS[pr["id"]]
            proc = self.add({"resourceType": "Procedure", "id": self.fid(f"proc_{pid_}"), "status": "completed", "code": cc([pr["code"]], pr["description"]),
                             "subject": self.subj(), "encounter": self.enc(pr["encounter"]), "performedPeriod": {"start": pr["started"], "end": pr["ended"]},
                             "performer": [{"actor": {"reference": f"Practitioner/{self.fid(R['author'])}"}}], "reasonCode": [{"text": pr["reason"]}]})
            results = []
            for f in pr["findings"]:
                obs = {"resourceType": "Observation", "id": self.fid(f["id"]), "status": "final",
                       "category": [{"coding": [{"system": OBS_CAT, "code": "procedure"}]}],
                       "code": cc(f["codes"], f["concept"].replace("_", " ")), "subject": self.subj(), "encounter": self.enc(pr["encounter"]),
                       "effectiveDateTime": pr["started"], "issued": pr["reported"], "bodySite": self.body_site(f["anatomy"]),
                       "partOf": [{"reference": proc}], "extension": self.ext(anatomy=f["anatomy"], severity=f["severity"], source=pr["source_type"], evidence_id=f["id"])}
                if "quantity" in f:
                    v, unit, ucum = f["quantity"]; obs["valueQuantity"] = self._qty(v, unit, ucum)
                else:
                    obs["valueCodeableConcept"] = {"coding": [{"system": "http://snomed.info/sct", "code": "52101004", "display": "Present"}
                                                              if f["assertion"] == "present" else
                                                              {"system": "http://snomed.info/sct", "code": "2667000", "display": "Absent"}]}
                if f.get("condition"):
                    obs["note"] = [{"text": f["condition"]}]
                if f.get("value"):
                    obs["component"] = [{"code": {"text": k}, **({"valueQuantity": {"value": v}} if isinstance(v, (int, float)) else {"valueString": str(v)})}
                                        for k, v in f["value"].items()]
                ref = self.add(obs); results.append({"reference": ref})
                self.ev(f["id"], ref, kind="procedure_finding", label=f["concept"], t=pr["reported"], procedure_id=pid_, source_type=pr["source_type"],
                        report_ref=f"DiagnosticReport/{self.fid(f'report_{pid_}')}", anatomy=f["anatomy"], severity=f["severity"],
                        assertion=f["assertion"], provenance="measured", f=f)
            pdf = render_pdf(self.m.INSTITUTION, R["title"], self.m.HDR, R["meta"], R["text"])
            self.docs.append((f"{pid_}_report", R["text"], pdf))
            dr = self.add({"resourceType": "DiagnosticReport", "id": self.fid(f"report_{pid_}"), "status": "final",
                           "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": pr["category"]}]}],
                           "code": cc([pr["code"]], pr["description"]), "subject": self.subj(), "encounter": self.enc(pr["encounter"]),
                           "effectiveDateTime": pr["started"], "issued": pr["reported"], "result": results, "conclusion": pr["conclusion"],
                           "resultsInterpreter": [{"reference": f"Practitioner/{self.fid(R['author'])}"}],
                           "presentedForm": [{"contentType": "text/plain", "language": "en-US", "title": R["title"], "data": b64(R["text"]), "creation": pr["reported"]},
                                             {"contentType": "application/pdf", "title": R["title"] + " (PDF)", "data": base64.b64encode(pdf).decode(), "creation": pr["reported"]}]})
            self.ev(f"report_{pid_}", dr, kind="procedure_report", label=pr["description"], t=pr["reported"], provenance="documented")

    def _notes(self):
        names = {p["id"]: f"{p['given']} {p['family']}, {p['suffix']}" for p in self.m.PRACTITIONERS}
        for n in self.m.NOTES:
            enc = self.enc_by_id[n["enc"]]
            meta = [("Note type", n["loinc"][1]), ("Encounter", f"{enc['type']} - {enc['service']}"), ("Author", names[n["author"]]),
                    ("Signed", n["t"].replace("T", " ")[:16] + " UTC")]
            pdf = render_pdf(self.m.INSTITUTION, n["title"], self.m.HDR, meta, n["text"])
            self.docs.append((n["id"], n["text"], pdf))
            self.ev(n["id"], self.add({"resourceType": "DocumentReference", "id": self.fid(n["id"]), "status": "current", "docStatus": "final",
                                       "type": {"coding": [{"system": "http://loinc.org", "code": n["loinc"][0], "display": n["loinc"][1]}], "text": n["title"]},
                                       "category": [{"coding": [{"system": "http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category", "code": "clinical-note", "display": "Clinical Note"}]}],
                                       "subject": self.subj(), "date": n["t"], "author": [{"reference": f"Practitioner/{self.fid(n['author'])}"}],
                                       "description": n["title"],
                                       "content": [{"attachment": {"contentType": "text/plain", "language": "en-US", "data": b64(n["text"]), "title": n["title"], "creation": n["t"]}},
                                                   {"attachment": {"contentType": "application/pdf", "data": base64.b64encode(pdf).decode(), "title": n["title"] + " (PDF)", "creation": n["t"]}}],
                                       "context": {"encounter": [self.enc(n["enc"])], "period": {"start": enc["start"], "end": enc["end"]}}}),
                    kind="note", label=n["title"], t=n["t"], provenance="documented")

    def _orders(self):
        for o in self.m.ORDERS:
            self.ev(o["id"], self.add({"resourceType": "ServiceRequest", "id": self.fid(o["id"]), "status": o["status"], "intent": o["intent"],
                                       "code": cc([o["code"]], o["text"]), "subject": self.subj(), "encounter": self.enc(o["enc"]), "authoredOn": o["t"],
                                       "requester": {"reference": f"Practitioner/{self.fid(o.get('requester', 'pr-raman'))}"},
                                       "reasonReference": [{"reference": self.evidence[x]["fhirRef"]} for x in o["reason_ids"]]}),
                    kind="order", label=o["text"], t=o["t"], provenance="documented")
        for o in self.m.AGENT_PROPOSALS:
            self.add({"resourceType": "ServiceRequest", "id": self.fid(o["id"]), "status": "draft", "intent": "proposal",
                      "code": {"text": o["text"]}, "subject": self.subj(), "encounter": self.enc(o.get("enc", "enc-hf-2")), "authoredOn": o["t"],
                      "reasonReference": [{"reference": self.evidence[x]["fhirRef"]} for x in o["reason_ids"]],
                      "note": [{"text": "Generated by Patient4D agent as a suggestion. Requires clinician review; not submitted."}]})

    # ================================================================ PatientState fixtures
    def patient_states(self):
        m, out = self.m, {}
        rep = {sid: st["s"]["reported"] for sid, st in self.studies.items()}
        for v, tp in enumerate(m.TIMEPOINTS, 1):
            L, asof = tp["label"], tp["asOf"]
            ev = {k: e for k, e in self.evidence.items() if e["t"] <= asof}

            def obs(kind):
                return [{"id": k, "fhirRef": e["fhirRef"], "label": e["label"], "value": e["value"], "unit": e.get("unit"), "effective": e["t"],
                         "interpretation": e.get("interpretation"), "encounterId": e.get("enc"), "provenance": e["provenance"]}
                        for k, e in sorted(ev.items(), key=lambda x: x[1]["t"]) if e["kind"] == kind]
            findings = []
            for k, e in ev.items():
                if e["kind"] == "imaging_finding":
                    f = e["f"]
                    findings.append({"id": k, "fhirRef": e["fhirRef"], "concept": f["concept"], "anatomyIds": f["anatomy"], "severity": f["severity"],
                                     "assertion": f["assertion"], "observedAt": e["t"],
                                     "source": {"type": f.get("quantity_source", "echo_report" if e["modality"] == "US" else "radiology_report"),
                                                "studyId": e["study_id"], "seriesUid": self.studies[e["study_id"]]["series_uids"][f["series"]],
                                                "instanceUid": self.studies[e["study_id"]]["first_inst"][f["series"]]},
                                     "quantity": {"value": f["quantity"][0], "unit": f["quantity"][1]} if "quantity" in f else None,
                                     "meshAssetId": f.get("mesh_asset_id"), "incidental": f.get("incidental", False), "provenance": e["provenance"]})
                elif e["kind"] == "procedure_finding":
                    f = e["f"]
                    findings.append({"id": k, "fhirRef": e["fhirRef"], "concept": f["concept"], "anatomyIds": f["anatomy"], "severity": f["severity"],
                                     "assertion": f["assertion"], "observedAt": e["t"],
                                     "source": {"type": e["source_type"], "procedureId": e["procedure_id"], "reportRef": e["report_ref"]},
                                     "quantity": {"value": f["quantity"][0], "unit": f["quantity"][1]} if "quantity" in f else None,
                                     "value": f.get("value"), "meshAssetId": None, "incidental": False, "provenance": e["provenance"]})
                elif e["kind"] == "exam":
                    findings.append({"id": k, "fhirRef": e["fhirRef"], "concept": e["label"], "anatomyIds": e["anatomy"], "assertion": "present",
                                     "observedAt": e["t"], "value": e["value"], "source": {"type": "physical_exam"}, "provenance": "documented"})
            meds = []
            for rx in m.MEDS:
                if rx["start"] > asof and rx.get("authored", rx["start"]) <= asof:
                    meds.append({"id": rx["id"], "fhirRef": self.evidence[rx["id"]]["fhirRef"], "name": rx["rxnorm"]["display"], "dose": rx["dose"],
                                 "class": rx["class"], "status": "scheduled", "start": rx["start"], "stop": None})
                if rx["start"] <= asof:
                    status = "stopped" if rx.get("stop") and rx["stop"] <= asof else "active"
                    if status == "active" and any(a <= asof < b for a, b, _ in rx.get("hold", [])):
                        status = "on-hold"
                    if status == "stopped" and rx["stop"] < m.TIMEPOINTS[max(0, v - 2)]["asOf"]:
                        continue
                    meds.append({"id": rx["id"], "fhirRef": self.evidence[rx["id"]]["fhirRef"], "name": rx["rxnorm"]["display"], "dose": rx["dose"],
                                 "class": rx["class"], "status": status, "start": rx["start"], "stop": rx.get("stop") if status == "stopped" else None})
            qs = []
            for q in m.QUESTIONS:
                st = q["status"][L]
                if st == "not_applicable":
                    continue
                evid = []
                for lbl in [t["label"] for t in m.TIMEPOINTS]:
                    evid = q.get("evidence", {}).get(lbl, evid)
                    if lbl == L:
                        break
                qs.append({"id": q["id"], "question": q["question"], "anatomyIds": q["anatomy"], "status": st, "priority": q["priority"],
                           "evidenceIds": [x for x in evid if x in ev],
                           "suggestedActions": [{"action": a, "rationale": r, "requiresClinicianReview": True} for a, r in q.get("suggested", {}).get(L, [])]})
            meshes = {}
            for sid, st in self.studies.items():
                if rep[sid] <= asof:
                    for mesh in st["s"].get("meshes", []):
                        if "label" not in mesh:
                            meshes[mesh["anatomy"]] = (mesh["asset_id"], sid)
            organs = {}
            for a, (sev, traj) in m.ORGANS[L].items():
                o = {"anatomyId": a, "severity": sev, "trajectory": traj, "findingIds": [f["id"] for f in findings if a in f["anatomyIds"]],
                     "unresolvedQuestionIds": [q["id"] for q in qs if a in q["anatomyIds"] and q["status"] in ("unresolved", "partially_resolved")]}
                o["geometry"] = ({"assetUrl": f"/patient4d/assets/{meshes[a][0]}.glb", "type": "patient_specific", "sourceStudyId": meshes[a][1]}
                                 if a in meshes else {"assetUrl": f"/patient4d/assets/generic/{a}.glb", "type": "generic"})
                for prefix, note in getattr(m, "ORGAN_NOTES", {}).get(L, {}).items():
                    if a.startswith(prefix):
                        o["note"] = note
                organs[a] = o
            studies = [{"studyId": sid, "fhirRef": st["ref"], "reportRef": st["report_ref"], "modality": st["s"]["modality"],
                        "description": st["s"]["description"], "studyInstanceUid": st["study_uid"], "started": st["s"]["started"], "reported": st["s"]["reported"]}
                       for sid, st in self.studies.items() if rep[sid] <= asof]
            tl = [{"t": e["start"], "type": "encounter", "label": e["type"], "encounterId": e["id"]} for e in m.ENCOUNTERS]
            tl += [{"t": st["s"]["reported"], "type": "imaging", "label": st["s"]["description"] + " reported", "studyId": sid} for sid, st in self.studies.items()]
            tl += [{"t": rx["start"], "type": "medication_start", "label": f"Start {rx['rxnorm']['display']} {rx['dose']}"} for rx in m.MEDS if rx["start"] > "2026-01-01"]
            tl += [{"t": rx["stop"], "type": "medication_stop", "label": f"Stop {rx['rxnorm']['display']} ({rx['stop_reason']})"} for rx in m.MEDS if rx.get("stop")]
            tl += [{"t": a["t"], "type": "administration", "label": self.evidence[a["id"]]["label"]} for a in m.MED_ADMIN]
            out[L] = {"patientId": self.pid, "caseId": self.case, "asOf": asof, "version": v, "scene": tp["scene"],
                      "currentEncounterId": max((e for e in m.ENCOUNTERS if e["start"] <= asof), key=lambda e: e["start"])["id"],
                      "vitals": obs("vital"), "laboratories": obs("lab"), "medications": meds, "findings": findings, "organs": organs,
                      "imagingStudies": studies, "clinicalQuestions": qs, "timeline": sorted([x for x in tl if x["t"] <= asof], key=lambda x: x["t"])}
        return out

    # ================================================================ OMOP + MI-CDM
    def omop(self):
        m = self.m
        T = {k: [] for k in ["person", "visit_occurrence", "condition_occurrence", "measurement", "observation", "drug_exposure",
                             "procedure_occurrence", "image_occurrence", "image_feature"]}
        pid = 1001
        P = m.PATIENT; y, mo, d = (int(x) for x in P["birthDate"].split("-"))
        T["person"].append({"person_id": pid, "gender_concept_id": 8532 if P["gender"] == "female" else 8507, "gender_source_value": P["gender"][0].upper(),
                            "year_of_birth": y, "month_of_birth": mo, "day_of_birth": d, "person_source_value": self.pid})
        visit = {}
        for i, e in enumerate(m.ENCOUNTERS):
            visit[e["id"]] = 5001 + i
            T["visit_occurrence"].append({"visit_occurrence_id": 5001 + i, "person_id": pid, "visit_concept_id": 9202,
                                          "visit_start_datetime": e["start"], "visit_end_datetime": e["end"], "visit_source_value": e["type"]})
        for i, cd in enumerate(m.CONDITIONS):
            sn = next((x for x in cd["codes"] if x["system"].endswith("sct")), cd["codes"][0])
            T["condition_occurrence"].append({"condition_occurrence_id": 7001 + i, "person_id": pid, "condition_concept_id": None,
                                              "_resolve": {"vocabulary_id": "SNOMED", "concept_code": sn["code"]}, "condition_start_datetime": cd["onset"],
                                              "condition_source_value": sn["display"], "visit_occurrence_id": visit.get(cd.get("encounter"))})
        mid, oid = 8001, 9001
        for k, e in self.evidence.items():
            if e["kind"] in ("vital", "lab") and e.get("key") != "bp":
                code = (m.VITAL_DEFS if e["kind"] == "vital" else m.LAB_DEFS)[e["key"]][0]
                T["measurement"].append({"measurement_id": mid, "person_id": pid, "measurement_concept_id": None,
                                         "_resolve": {"vocabulary_id": "LOINC", "concept_code": code}, "measurement_datetime": e["t"],
                                         "value_as_number": e["value"], "unit_source_value": e["unit"], "visit_occurrence_id": visit.get(e.get("enc")),
                                         "measurement_source_value": k}); mid += 1
        for i, rx in enumerate(m.MEDS):
            T["drug_exposure"].append({"drug_exposure_id": 4001 + i, "person_id": pid, "drug_concept_id": None,
                                       "_resolve": {"vocabulary_id": "RxNorm", "concept_code": rx["rxnorm"]["code"], "label": rx["rxnorm"]["display"]},
                                       "drug_exposure_start_datetime": rx["start"], "drug_exposure_end_datetime": rx.get("stop"),
                                       "sig": rx["dose"], "drug_type_concept_id": 32838, "_drug_type": "EHR prescription",
                                       "visit_occurrence_id": visit.get(rx["enc"]), "drug_source_value": rx["rxnorm"]["display"]})
        for pr in getattr(m, "PROCEDURES", []):
            proc = 6001 + len(T["procedure_occurrence"]) + len(m.IMAGING)
            T["procedure_occurrence"].append({"procedure_occurrence_id": proc, "person_id": pid, "procedure_concept_id": None,
                                              "_resolve": {"vocabulary_id": "LOINC" if "loinc" in pr["code"]["system"] else "SNOMED", "concept_code": pr["code"]["code"]},
                                              "procedure_datetime": pr["started"], "procedure_source_value": pr["description"], "visit_occurrence_id": visit[pr["encounter"]]})
            for f in pr["findings"]:
                if "quantity" in f:
                    lo = next((x for x in f["codes"] if "loinc" in x["system"] and x["code"]), None)
                    T["measurement"].append({"measurement_id": mid, "person_id": pid, "measurement_concept_id": None,
                                             "_resolve": {"vocabulary_id": "LOINC" if lo else "LOCAL", "concept_code": (lo or {}).get("code") or f["concept"]},
                                             "measurement_datetime": pr["started"], "value_as_number": f["quantity"][0], "unit_source_value": f["quantity"][1],
                                             "visit_occurrence_id": visit[pr["encounter"]], "measurement_source_value": f["id"],
                                             "_modifier": f.get("condition")}); mid += 1
        io, feat = 20001, 30001
        for sid, st in self.studies.items():
            s = st["s"]; proc = 6001 + len(T["procedure_occurrence"]); pc = s["procedure_code"]
            T["procedure_occurrence"].append({"procedure_occurrence_id": proc, "person_id": pid, "procedure_concept_id": None,
                                              "_resolve": {"vocabulary_id": "LOINC" if "loinc" in pc["system"] else "SNOMED", "concept_code": pc["code"]},
                                              "procedure_datetime": s["started"], "procedure_source_value": pc["display"], "visit_occurrence_id": visit[s["encounter"]]})
            so = {}
            for se in s["series"]:
                ms = self.manifest[sid]["series"][se["key"]]
                T["image_occurrence"].append({"image_occurrence_id": io, "person_id": pid, "procedure_occurrence_id": proc, "visit_occurrence_id": visit[s["encounter"]],
                                              "anatomic_site_concept_id": None, "_resolve_anatomic_site": {"vocabulary_id": "SNOMED", "concept_code": s["body_site"]["code"]},
                                              "wadors_uri": f"<DICOMWEB_BASE>/studies/{st['study_uid']}/series/{ms['series_uid']}", "local_path": f"dicom/{sid}/{se['key']}/",
                                              "image_occurrence_date": s["started"][:10], "image_study_uid": st["study_uid"], "image_series_uid": ms["series_uid"],
                                              "modality_concept_id": None, "_resolve_modality": {"vocabulary_id": "DICOM", "concept_code": ms["modality"]}})
                so[se["key"]] = io; io += 1
            for f in s["findings"]:
                rad = next((x for x in f["codes"] if "radlex" in x["system"] and x["code"]), None)
                lo = next((x for x in f["codes"] if "loinc" in x["system"]), None)
                sn = next((x for x in f["codes"] if x["system"].endswith("sct")), None)
                ai = f.get("quantity_source", "").startswith("ai_")
                if "quantity" in f:
                    T["measurement"].append({"measurement_id": mid, "person_id": pid, "measurement_concept_id": None,
                                             "_resolve": {"vocabulary_id": "LOINC" if lo else "LOCAL", "concept_code": (lo or {}).get("code") or f["concept"]},
                                             "measurement_datetime": s["started"], "value_as_number": f["quantity"][0], "unit_source_value": f["quantity"][1],
                                             "visit_occurrence_id": visit[s["encounter"]], "measurement_source_value": f["id"]})
                    tbl, eid = "measurement", mid; mid += 1
                else:
                    T["observation"].append({"observation_id": oid, "person_id": pid, "observation_concept_id": None,
                                             "_resolve": {"vocabulary_id": "SNOMED" if sn else ("RadLex" if rad else "LOCAL"), "concept_code": (sn or rad or {}).get("code") or f["concept"]},
                                             "observation_datetime": s["started"], "value_as_string": f["assertion"], "qualifier_source_value": f["severity"],
                                             "visit_occurrence_id": visit[s["encounter"]], "observation_source_value": f["id"]})
                    tbl, eid = "observation", oid; oid += 1
                T["image_feature"].append({"image_feature_id": feat, "person_id": pid, "image_occurrence_id": so[f["series"]],
                                           "image_feature_event_field_concept_id": None, "_event_table": tbl, "image_feature_event_id": eid,
                                           "image_feature_concept_id": None,
                                           "_resolve_feature": {"vocabulary_id": "RadLex" if rad else ("LOINC" if lo else "SNOMED"), "concept_code": (rad or lo or sn or {}).get("code"), "label": f["concept"]},
                                           "image_feature_type_concept_id": None, "_feature_type": "Image algorithm" if ai else "Radiology/echo report",
                                           "image_finding_concept_id": None, "image_finding_id": None, "anatomic_site_concept_id": None, "_anatomy_ids": f["anatomy"],
                                           "alg_system": "p4d://phantom-segmentation@1.0" if ai else None, "alg_datetime": s["reported"] if ai else None,
                                           "_p4d_evidence_id": f["id"]}); feat += 1
        return {"_comment": "OMOP CDM v5.4 + OHDSI Medical Imaging extension (image_occurrence, image_feature). *_concept_id null = resolve from Athena "
                            "vocabulary via '_resolve*' hints (drop '_' fields on load). 8507=MALE, 8532=FEMALE, 9202=Outpatient Visit, 32838=EHR prescription.", **T}

    # ================================================================ case spec
    def case_spec(self):
        m = self.m
        allcodes = [x for cd in m.CONDITIONS for x in cd["codes"]] + [x for s in m.IMAGING for f in s["findings"] for x in f["codes"]] + \
                   [s["procedure_code"] for s in m.IMAGING] + [e["code"] for e in m.EXAM] + [rx["rxnorm"] for rx in m.MEDS] + \
                   [a["rxnorm"] for a in m.MED_ADMIN] + [o["code"] for o in m.ORDERS] + \
                   [x for pr in getattr(m, "PROCEDURES", []) for x in [pr["code"]] + [y for f in pr["findings"] for y in f["codes"]]]
        audit = list({json.dumps([x["system"], x["code"], x["display"]]): x for x in allcodes if not x["verified"] or not x["code"]}.values())
        labs = [{"label": lbl, "encounter": eid, "t": t, **{k: self.evidence[f"lab_{k}_{lbl}"]["value"] for k in list(v) + (["egfr"] if "creat" in v else [])}}
                for lbl, eid, t, v in m.LABS]
        return {"caseId": m.CASE_ID, "fhirPatientId": self.pid, "title": getattr(m, "TITLE", "New HFrEF (outpatient) with worsening hypoxemia despite diuresis"),
                "setting": "ambulatory", "status": "draft - clinical lead review", "synthetic": True, "patient": m.PATIENT,
                "encounters": m.ENCOUNTERS, "synopsis": m.SYNOPSIS, "teachingPoints": m.TEACHING_POINTS, "demoTimepoints": m.TIMEPOINTS,
                "vitals": [{"label": l, "encounter": e, "t": t, **v} for l, e, t, v in m.VITALS], "labs": labs,
                "medications": [{k: rx[k] for k in ("id", "dose", "class", "start") } | {"drug": rx["rxnorm"]["display"], "stop": rx.get("stop"), "why": rx.get("stop_reason") or rx.get("note")} for rx in m.MEDS],
                "administrations": [{"drug": a["rxnorm"]["display"], "dose": a["dose"], "t": a["t"], "reason": a["reason"]} for a in m.MED_ADMIN],
                "imaging": [{"studyId": s["study_id"], "modality": s["modality"], "procedure": s["procedure_code"], "started": s["started"], "encounter": s["encounter"],
                             "reason": s["reason"], "report": s["report"],
                             "dicom": {k: {"series_uid": v["series_uid"], "instances": len(v["instances"]), "description": v["description"]} for k, v in self.manifest[s["study_id"]]["series"].items()},
                             "findings": [{k: f[k] for k in ("id", "concept", "anatomy", "severity", "assertion")} for f in s["findings"]]} for s in m.IMAGING],
                **({"procedures": [{"id": pr["id"], "description": pr["description"], "started": pr["started"], "encounter": pr["encounter"],
                                    "conclusion": pr["conclusion"], "findings": [{k: f[k] for k in ("id", "concept", "anatomy", "severity", "assertion")}
                                                                                 | ({"quantity": f["quantity"][:2]} if "quantity" in f else {})
                                                                                 | ({"condition": f["condition"]} if f.get("condition") else {})
                                                                                 for f in pr["findings"]]}
                                   for pr in m.PROCEDURES]} if hasattr(m, "PROCEDURES") else {}),
                "clinicalQuestions": m.QUESTIONS,
                "codeAudit": {"unverified": audit, "note": "verified=False entries drafted from memory or RadLex RID pending; confirm before release."}}


def main(name):
    m = importlib.import_module(f"cases.{name}")
    b = Builder(m)
    out = ROOT / "out" / m.CASE_ID; out.mkdir(parents=True, exist_ok=True)
    w = lambda fn, obj: (out / fn).write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    w("fhir_bundle.json", apply_overlay(b.build_fhir(), m.CASE_ID, out))   # keeps realism/ingest.py series across rebuilds
    for L, st in b.patient_states().items():
        w(f"patient_state_{L}.json", st)
    w(f"agent_golden_{getattr(m, 'AGENT_EXAMPLE_LABEL', 'T3')}.json", getattr(m, "AGENT_EXAMPLE", None) or m.AGENT_EXAMPLE_T3)
    w("omop.json", b.omop())
    w("case.json", b.case_spec())
    d = out / "documents"; d.mkdir(exist_ok=True)
    for name, text, pdf in b.docs:
        (d / f"{name}.txt").write_text(text); (d / f"{name}.pdf").write_bytes(pdf)
    w("evidence_index.json", {k: {kk: vv for kk, vv in v.items() if kk not in ("f", "med")} for k, v in b.evidence.items()})
    print(f"wrote {out}: {len(b.entries)} FHIR resources, {len(b.evidence)} evidence items")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main(sys.argv[1] if len(sys.argv) > 1 else "hf001")
