"""
HF001 — New HFrEF managed as an OUTPATIENT, with persistent/worsening hypoxemia
despite effective oral diuresis and GDMT initiation.

Single source of truth. build.py -> case.json, fhir_bundle.json, patient_state_T*.json, omop.json
imaging/*.py read IMAGING from here for DICOM headers (dates, accession, study ids).

Conventions
- Every observation/finding has a stable `id` (cited by the agent as evidence).
- `anatomy` values MUST exist in shared/anatomy_registry.json.
- verified=False on a code: drafted from memory / RadLex RID pending -> confirm before release.
- Times are UTC ISO-8601 (clinic hours EST = UTC-5).
"""

CASE_ID = "HF001"
FHIR_PATIENT_ID = "p4d-clin-hf001"      # distinct from the team scaffold demo patient p4d-hf-001

PATIENT = {
    "id": FHIR_PATIENT_ID,
    "mrn": "P4D-HF001",
    "given": "Marcus",
    "family": "Delane",
    "gender": "male",
    "birthDate": "1962-03-14",
    "smoking": {"status": "former", "pack_years": 20, "quit_year": 2014},
    "address": {"city": "Columbus", "state": "OH"},
}

# ---------------------------------------------------------------- ambulatory encounters
ENCOUNTERS = [
    {"id": "enc-pcp-annual", "class": "AMB", "type": "Primary care annual visit", "start": "2026-03-10T14:00:00Z", "end": "2026-03-10T14:40:00Z",
     "service": "Primary care", "reason": "Annual visit: hypertension, type 2 diabetes follow-up"},
    {"id": "enc-pcp-sick", "class": "AMB", "type": "Primary care same-day visit", "start": "2026-11-02T15:00:00Z", "end": "2026-11-02T18:30:00Z",
     "service": "Primary care", "reason": "3 weeks progressive dyspnea, orthopnea and leg swelling"},
    {"id": "enc-phone", "class": "VR", "type": "Nurse telephone follow-up", "start": "2026-11-04T15:00:00Z", "end": "2026-11-04T15:10:00Z",
     "service": "Primary care", "reason": "48-hour diuretic check"},
    {"id": "enc-echo", "class": "AMB", "type": "Outpatient echocardiography", "start": "2026-11-05T14:30:00Z", "end": "2026-11-05T15:30:00Z",
     "service": "Cardiology - echo lab", "reason": "New heart failure symptoms; assess LV function"},
    {"id": "enc-hf-1", "class": "AMB", "type": "Heart failure clinic new patient", "start": "2026-11-06T15:00:00Z", "end": "2026-11-06T17:30:00Z",
     "service": "Cardiology - heart failure clinic", "reason": "New HFrEF, GDMT initiation"},
    {"id": "enc-hf-2", "class": "AMB", "type": "Heart failure clinic follow-up", "start": "2026-11-16T14:00:00Z", "end": "2026-11-16T20:30:00Z",
     "service": "Cardiology - heart failure clinic", "reason": "2-week follow-up after GDMT initiation; worsening dyspnea"},
]

SYNOPSIS = (
    "64-year-old man with hypertension, type 2 diabetes and a 20 pack-year former smoking history. Seen by his PCP "
    "(2 Nov) for 3 weeks of exertional dyspnea, 3-pillow orthopnea, PND, bilateral leg swelling and ~5 kg weight gain. "
    "SpO2 93% on room air, NT-proBNP 6840 pg/mL, creatinine 1.30 mg/dL. Same-day CXR: cardiomegaly, interstitial edema, "
    "small bilateral effusions. Started oral furosemide, urgent echo and heart-failure clinic referral. "
    "Outpatient TTE (5 Nov): dilated LV, global hypokinesis, LVEF 28%, moderate functional MR -> new HFrEF, etiology "
    "undetermined. HF clinic (6 Nov): lisinopril stopped, sacubitril/valsartan, metoprolol succinate and dapagliflozin "
    "started, furosemide increased; iron deficiency treated with IV ferric carboxymaltose. "
    "Follow-up (16 Nov): weight down 3.8 kg, edema 3+ -> 1+, NT-proBNP 3920, yet resting SpO2 91% and 86% on "
    "ambulation with basal dullness. Same-day CTPA: no PE; moderate bilateral effusions with compressive lower-lobe "
    "atelectasis, resolving interstitial edema, moderate coronary calcification (re-opens the ischemic question), "
    "incidental 4 mm RUL nodule."
)

TEACHING_POINTS = [
    "Improving peripheral congestion does not guarantee improving pleural/pulmonary status.",
    "Each modality resolves different questions: CXR (congestion), echo (LV function, valves, filling), CT (PE, pleura, parenchyma, coronary calcium).",
    "Cross-modality severity is not directly comparable (CXR 'small' erect vs CT 'moderate' supine effusion).",
    "GDMT initiation causes an expected small creatinine rise; distinguish from true renal injury.",
    "Coronary calcification on non-gated CT raises but does not establish ischemic etiology.",
    "Incidental findings must be tracked without derailing the primary question.",
]

SCT = "http://snomed.info/sct"; LOINC = "http://loinc.org"; ICD10 = "http://hl7.org/fhir/sid/icd-10-cm"
RXN = "http://www.nlm.nih.gov/research/umls/rxnorm"; RADLEX = "http://radlex.org"; LOCAL = "http://patient4d.example.org/CodeSystem/p4d"


def c(system, code, display, verified=True):
    return {"system": system, "code": code, "display": display, "verified": verified}


# ---------------------------------------------------------------- conditions
CONDITIONS = [
    {"id": "cond_htn", "onset": "2012-05-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "38341003", "Hypertensive disorder"), c(ICD10, "I10", "Essential (primary) hypertension")]},
    {"id": "cond_t2dm", "onset": "2016-09-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "44054006", "Diabetes mellitus type 2"), c(ICD10, "E11.9", "Type 2 diabetes mellitus without complications")]},
    {"id": "cond_hld", "onset": "2016-09-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "55822004", "Hyperlipidemia"), c(ICD10, "E78.5", "Hyperlipidemia, unspecified")]},
    {"id": "cond_hf", "onset": "2026-11-05T15:30:00Z", "status": "active", "category": "problem-list-item", "encounter": "enc-echo",
     "evidence": ["echo_lvef", "cxr_edema", "lab_ntprobnp_v1"],
     "codes": [c(SCT, "703272007", "Heart failure with reduced ejection fraction", verified=False), c(SCT, "84114007", "Heart failure"),
               c(ICD10, "I50.21", "Acute systolic (congestive) heart failure"), c(RADLEX, "RID34795", "heart failure")]},
    {"id": "cond_hypox", "onset": "2026-11-02T15:20:00Z", "status": "active", "category": "encounter-diagnosis", "encounter": "enc-pcp-sick",
     "codes": [c(SCT, "389087006", "Hypoxemia"), c(ICD10, "R09.02", "Hypoxemia")]},
    {"id": "cond_effusion", "onset": "2026-11-02T17:30:00Z", "status": "active", "category": "encounter-diagnosis", "encounter": "enc-pcp-sick",
     "evidence": ["cxr_effusion", "ct_eff_r", "ct_eff_l"],
     "codes": [c(SCT, "60046008", "Pleural effusion"), c(ICD10, "J91.8", "Pleural effusion in other conditions classified elsewhere"),
               c(RADLEX, "RID34539", "pleural effusion")]},
    {"id": "cond_iron", "onset": "2026-11-06T16:00:00Z", "status": "active", "category": "encounter-diagnosis", "encounter": "enc-hf-1",
     "codes": [c(SCT, "35240004", "Iron deficiency", verified=False), c(ICD10, "E61.1", "Iron deficiency")]},
    {"id": "cond_nodule", "onset": "2026-11-16T19:30:00Z", "status": "active", "category": "problem-list-item", "encounter": "enc-hf-2",
     "codes": [c(SCT, "427359005", "Solitary nodule of lung", verified=False), c(ICD10, "R91.1", "Solitary pulmonary nodule")]},
]

# ---------------------------------------------------------------- medications (outpatient prescriptions)
# status as of the final timepoint; start/stop drive PatientState medication lists per timepoint
MEDS = [
    {"id": "rx_lisinopril", "rxnorm": c(RXN, "29046", "lisinopril"), "dose": "20 mg PO once daily", "start": "2014-06-01",
     "stop": "2026-11-06T16:30:00Z", "stop_reason": "Switched to ARNI (36-h washout before sacubitril/valsartan)", "class": "ACEi", "enc": "enc-pcp-annual"},
    {"id": "rx_metformin", "rxnorm": c(RXN, "6809", "metformin"), "dose": "1000 mg PO twice daily", "start": "2016-09-15",
     "hold": [("2026-11-16T19:00:00Z", "2026-11-18T19:00:00Z", "Held 48 h after iodinated contrast")], "class": "biguanide", "enc": "enc-pcp-annual"},
    {"id": "rx_atorva20", "rxnorm": c(RXN, "83367", "atorvastatin"), "dose": "20 mg PO once daily", "start": "2016-09-15",
     "stop": "2026-11-16T20:00:00Z", "stop_reason": "Dose increased (coronary calcification)", "class": "statin", "enc": "enc-pcp-annual"},
    {"id": "rx_furosemide40d", "rxnorm": c(RXN, "4603", "furosemide"), "dose": "40 mg PO once daily", "start": "2026-11-02T18:00:00Z",
     "stop": "2026-11-06T16:30:00Z", "stop_reason": "Dose increased", "class": "loop diuretic", "enc": "enc-pcp-sick"},
    {"id": "rx_furosemide40bid", "rxnorm": c(RXN, "4603", "furosemide"), "dose": "40 mg PO twice daily", "start": "2026-11-06T16:30:00Z",
     "class": "loop diuretic", "enc": "enc-hf-1"},
    {"id": "rx_arni", "rxnorm": c(RXN, None, "sacubitril 24 mg / valsartan 26 mg", verified=False), "dose": "24/26 mg PO twice daily",
     "authored": "2026-11-06T16:30:00Z", "start": "2026-11-08T17:00:00Z", "note": "Start after 36-h ACE-inhibitor washout", "class": "ARNI", "enc": "enc-hf-1"},
    {"id": "rx_metoprolol", "rxnorm": c(RXN, "6918", "metoprolol"), "dose": "metoprolol succinate ER 25 mg PO once daily",
     "start": "2026-11-06T16:30:00Z", "class": "beta-blocker", "enc": "enc-hf-1"},
    {"id": "rx_dapagliflozin", "rxnorm": c(RXN, "1488564", "dapagliflozin", verified=False), "dose": "10 mg PO once daily",
     "start": "2026-11-06T16:30:00Z", "class": "SGLT2i", "enc": "enc-hf-1"},
    {"id": "rx_spironolactone", "rxnorm": c(RXN, "9997", "spironolactone"), "dose": "12.5 mg PO once daily",
     "start": "2026-11-16T20:00:00Z", "note": "K 4.7, eGFR >30; recheck BMP in 1 week", "class": "MRA", "enc": "enc-hf-2"},
    {"id": "rx_atorva40", "rxnorm": c(RXN, "83367", "atorvastatin"), "dose": "40 mg PO once daily", "start": "2026-11-16T20:00:00Z",
     "class": "statin", "enc": "enc-hf-2"},
]

MED_ADMIN = [  # in-clinic administrations
    {"id": "ma_fcm", "rxnorm": c(RXN, None, "ferric carboxymaltose", verified=False), "dose": (750, "mg"), "route": "IV",
     "t": "2026-11-06T17:00:00Z", "enc": "enc-hf-1", "reason": "Iron deficiency in HFrEF (ferritin 62, TSAT 14%)"},
    {"id": "ma_contrast", "rxnorm": c(RXN, None, "iohexol 350 mgI/mL", verified=False), "dose": (80, "mL"), "route": "IV",
     "t": "2026-11-16T18:30:00Z", "enc": "enc-hf-2", "reason": "CTPA contrast"},
]

# ---------------------------------------------------------------- vitals
VITAL_DEFS = {
    "hr": ("8867-4", "Heart rate", "beats/min", "/min"),
    "rr": ("9279-1", "Respiratory rate", "breaths/min", "/min"),
    "spo2": ("59408-5", "Oxygen saturation in Arterial blood by Pulse oximetry", "%", "%"),
    "spo2_amb": ("59408-5", "Oxygen saturation by pulse oximetry - during ambulation", "%", "%"),
    "sbp": ("8480-6", "Systolic blood pressure", "mmHg", "mm[Hg]"),
    "dbp": ("8462-4", "Diastolic blood pressure", "mmHg", "mm[Hg]"),
    "temp": ("8310-5", "Body temperature", "Cel", "Cel"),
    "weight": ("29463-7", "Body weight", "kg", "kg"),
    "height": ("8302-2", "Body height", "cm", "cm"),
    "bmi": ("39156-5", "Body mass index (BMI) [Ratio]", "kg/m2", "kg/m2"),
}
# (label, encounter, time, values) - room air throughout (outpatient)
VITALS = [
    ("annual", "enc-pcp-annual", "2026-03-10T14:05:00Z", dict(hr=78, rr=14, spo2=97, sbp=142, dbp=88, temp=36.7, weight=83.4, height=178)),
    ("v1", "enc-pcp-sick", "2026-11-02T15:10:00Z", dict(hr=104, rr=22, spo2=93, sbp=146, dbp=90, temp=36.9, weight=88.2, height=178)),
    ("echo", "enc-echo", "2026-11-05T14:35:00Z", dict(hr=100, sbp=138, dbp=86, weight=87.6)),
    ("v2", "enc-hf-1", "2026-11-06T15:10:00Z", dict(hr=98, rr=20, spo2=94, sbp=134, dbp=84, temp=36.8, weight=87.0, height=178)),
    ("v3", "enc-hf-2", "2026-11-16T14:10:00Z", dict(hr=88, rr=22, spo2=91, spo2_amb=86, sbp=112, dbp=72, temp=37.0, weight=84.4, height=178)),
]

# ---------------------------------------------------------------- labs (eGFR computed CKD-EPI 2021 from creatinine)
LAB_DEFS = {  # key: (loinc, display, unit, ucum, (low, high), panel)
    "ntprobnp": ("33762-6", "NT-proBNP [Mass/volume] in Serum or Plasma", "pg/mL", "pg/mL", (0, 125), "cardiac"),
    "hstni": ("89579-7", "Troponin I.cardiac [Mass/volume] in Serum or Plasma by High sensitivity method", "ng/L", "ng/L", (0, 20), "cardiac"),
    "na": ("2951-2", "Sodium [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (135, 145), "BMP"),
    "k": ("2823-3", "Potassium [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (3.5, 5.1), "BMP"),
    "cl": ("2075-0", "Chloride [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (98, 107), "BMP"),
    "co2": ("2028-9", "Carbon dioxide, total [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (22, 29), "BMP"),
    "bun": ("3094-0", "Urea nitrogen [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (7, 20), "BMP"),
    "creat": ("2160-0", "Creatinine [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (0.7, 1.3), "BMP"),
    "egfr": ("98979-8", "Glomerular filtration rate/1.73 sq M.predicted [Volume Rate/Area] in Serum, Plasma or Blood by Creatinine-based formula (CKD-EPI 2021)", "mL/min/1.73m2", "mL/min/{1.73_m2}", (60, 200), "BMP"),
    "glucose": ("2345-7", "Glucose [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (70, 99), "BMP"),
    "mg": ("19123-9", "Magnesium [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (1.7, 2.2), "BMP"),
    "hgb": ("718-7", "Hemoglobin [Mass/volume] in Blood", "g/dL", "g/dL", (13.5, 17.5), "CBC"),
    "wbc": ("6690-2", "Leukocytes [#/volume] in Blood by Automated count", "10*3/uL", "10*3/uL", (4.0, 11.0), "CBC"),
    "plt": ("777-3", "Platelets [#/volume] in Blood by Automated count", "10*3/uL", "10*3/uL", (150, 400), "CBC"),
    "a1c": ("4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood", "%", "%", (4.0, 5.6), "diabetes"),
    "ldl": ("13457-7", "Cholesterol in LDL [Mass/volume] in Serum or Plasma by calculation", "mg/dL", "mg/dL", (0, 100), "lipids"),
    "tsh": ("3016-3", "Thyrotropin [Units/volume] in Serum or Plasma", "m[IU]/L", "m[IU]/L", (0.4, 4.5), "HF work-up"),
    "ferritin": ("2276-4", "Ferritin [Mass/volume] in Serum or Plasma", "ng/mL", "ng/mL", (30, 400), "HF work-up"),
    "tsat": ("2502-3", "Iron saturation [Mass Fraction] in Serum or Plasma", "%", "%", (20, 50), "HF work-up"),
    "alt": ("1742-6", "Alanine aminotransferase [Enzymatic activity/volume] in Serum or Plasma", "U/L", "U/L", (7, 56), "hepatic"),
    "ast": ("1920-8", "Aspartate aminotransferase [Enzymatic activity/volume] in Serum or Plasma", "U/L", "U/L", (10, 40), "hepatic"),
    "alb": ("1751-7", "Albumin [Mass/volume] in Serum or Plasma", "g/dL", "g/dL", (3.5, 5.0), "hepatic"),
    "uacr": ("9318-7", "Albumin/Creatinine [Mass Ratio] in Urine", "mg/g", "mg/g", (0, 30), "renal"),
}
LAB_VERIFY = {"hstni", "egfr"}
LABS = [  # (label, encounter, time, values)
    ("annual", "enc-pcp-annual", "2026-03-10T14:30:00Z",
     dict(na=139, k=4.3, cl=102, co2=26, bun=16, creat=1.00, glucose=148, hgb=14.1, wbc=7.2, plt=241, a1c=7.2, ldl=96, alt=28, ast=24, alb=4.2, uacr=42)),
    ("v1", "enc-pcp-sick", "2026-11-02T16:00:00Z",
     dict(ntprobnp=6840, hstni=26, na=135, k=4.4, cl=100, co2=25, bun=28, creat=1.30, glucose=162, mg=2.0, hgb=12.8, wbc=7.9, plt=228,
          tsh=2.1, alt=44, ast=39, alb=3.7)),
    ("v2", "enc-hf-1", "2026-11-06T15:30:00Z",
     dict(na=136, k=4.2, cl=99, co2=27, bun=30, creat=1.35, glucose=151, mg=1.9, ferritin=62, tsat=14, a1c=7.6)),
    ("v3", "enc-hf-2", "2026-11-16T14:30:00Z",
     dict(ntprobnp=3920, na=136, k=4.7, cl=98, co2=29, bun=34, creat=1.42, glucose=139, mg=1.9, hgb=12.9, wbc=8.1, plt=236)),
]

EXAM = [
    {"id": "exam_edema_v1", "enc": "enc-pcp-sick", "t": "2026-11-02T15:20:00Z", "code": c(SCT, "102572006", "Edema of lower extremity", verified=False),
     "value": "3+ pitting edema to mid-shin, bilateral", "anatomy": ["lower_extremities"]},
    {"id": "exam_jvp_v1", "enc": "enc-pcp-sick", "t": "2026-11-02T15:20:00Z", "code": c(LOCAL, "jvp", "Jugular venous pressure estimate"),
     "value": "JVP 12 cm H2O, positive hepatojugular reflux", "anatomy": ["heart.right_atrium"]},
    {"id": "exam_lung_v1", "enc": "enc-pcp-sick", "t": "2026-11-02T15:20:00Z", "code": c(LOCAL, "lung_exam", "Lung auscultation/percussion"),
     "value": "Bibasilar crackles; no dullness", "anatomy": ["lung_left", "lung_right"]},
    {"id": "exam_edema_v2", "enc": "enc-hf-1", "t": "2026-11-06T15:20:00Z", "code": c(SCT, "102572006", "Edema of lower extremity", verified=False),
     "value": "2+ pitting edema, bilateral", "anatomy": ["lower_extremities"]},
    {"id": "exam_edema_v3", "enc": "enc-hf-2", "t": "2026-11-16T14:20:00Z", "code": c(SCT, "102572006", "Edema of lower extremity", verified=False),
     "value": "1+ ankle edema, bilateral", "anatomy": ["lower_extremities"]},
    {"id": "exam_lung_v3", "enc": "enc-hf-2", "t": "2026-11-16T14:20:00Z", "code": c(LOCAL, "lung_exam", "Lung auscultation/percussion"),
     "value": "Dull to percussion and decreased breath sounds both bases R>L; crackles minimal", "anatomy": ["pleural_space_right", "pleural_space_left"]},
    {"id": "exam_nyha_v3", "enc": "enc-hf-2", "t": "2026-11-16T14:20:00Z", "code": c(LOCAL, "nyha", "NYHA functional class"),
     "value": "NYHA class III (was III on 6 Nov)", "anatomy": ["heart"]},
]

ECG = {"id": "ecg_v1", "enc": "enc-pcp-sick", "t": "2026-11-02T15:30:00Z",
       "text": "Sinus tachycardia 104 bpm, PR 168 ms, QRS 128 ms nonspecific intraventricular conduction delay, QTc 462 ms, poor R-wave progression, no acute ST changes"}

# ---------------------------------------------------------------- imaging
IMAGING = [
    {
        "study_id": "CXR001", "accession": "ACC-HF001-0001", "modality": "DX", "encounter": "enc-pcp-sick",
        "ordered": "2026-11-02T15:40:00Z", "started": "2026-11-02T16:45:00Z", "reported": "2026-11-02T17:30:00Z",
        "procedure_code": c(LOINC, "36643-5", "XR Chest 2 Views"), "body_site": c(SCT, "51185008", "Thoracic structure"),
        "description": "XR CHEST 2 VIEWS",
        "reason": "Dyspnea, orthopnea, edema; evaluate for pulmonary edema",
        "series": [{"key": "PA", "modality": "DX", "description": "CHEST PA"}, {"key": "LAT", "modality": "DX", "description": "CHEST LAT"}],
        "report": {
            "findings": ("Heart is enlarged (cardiothoracic ratio approximately 0.54). Upper-lobe pulmonary venous redistribution. "
                         "Bilateral interstitial opacities with peribronchial cuffing and Kerley B lines at the lung bases. Small bilateral "
                         "pleural effusions with blunting of the costophrenic angles, right greater than left; posterior blunting on the lateral "
                         "view. No focal consolidation. No pneumothorax."),
            "impression": ("1. Mild cardiomegaly with interstitial pulmonary edema, consistent with congestive heart failure.\n"
                           "2. Small bilateral pleural effusions, right greater than left.")},
        "findings": [
            {"id": "cxr_cardiomegaly", "concept": "cardiomegaly", "anatomy": ["heart"], "severity": "mild", "assertion": "present", "series": "PA",
             "value": {"ctr": 0.54}, "codes": [c(SCT, "8186001", "Cardiomegaly"), c(RADLEX, None, "cardiomegaly (RID lookup pending)", verified=False)]},
            {"id": "cxr_edema", "concept": "interstitial_pulmonary_edema", "anatomy": ["lung_left", "lung_right"], "severity": "moderate",
             "assertion": "present", "series": "PA", "codes": [c(SCT, "19242006", "Pulmonary edema"), c(RADLEX, "RID4867", "cardiogenic pulmonary edema")]},
            {"id": "cxr_congestion", "concept": "pulmonary_venous_congestion", "anatomy": ["lung_left", "lung_right"], "severity": "moderate",
             "assertion": "present", "series": "PA", "codes": [c(RADLEX, "RID4863", "congestion")]},
            {"id": "cxr_effusion", "concept": "pleural_effusion", "anatomy": ["pleural_space_right", "pleural_space_left"], "severity": "mild",
             "assertion": "present", "series": "LAT", "laterality": "bilateral, R>L",
             "codes": [c(SCT, "60046008", "Pleural effusion"), c(RADLEX, "RID34539", "pleural effusion")]},
            {"id": "cxr_no_ptx", "concept": "pneumothorax", "anatomy": ["pleural_space_right", "pleural_space_left"], "severity": "normal",
             "assertion": "absent", "series": "PA", "codes": [c(RADLEX, "RID5352", "pneumothorax")]},
            {"id": "cxr_no_consol", "concept": "consolidation", "anatomy": ["lung_left", "lung_right"], "severity": "normal", "assertion": "absent",
             "series": "PA", "codes": [c(RADLEX, None, "consolidation (RID lookup pending)", verified=False)]},
        ],
    },
    {
        "study_id": "ECHO001", "accession": "ACC-HF001-0002", "modality": "US", "encounter": "enc-echo",
        "ordered": "2026-11-02T18:00:00Z", "started": "2026-11-05T14:30:00Z", "reported": "2026-11-05T15:30:00Z",
        "procedure_code": c(SCT, "433236007", "Transthoracic echocardiography", verified=False), "body_site": c(SCT, "80891009", "Heart structure"),
        "description": "TRANSTHORACIC ECHO COMPLETE",
        "reason": "New heart failure symptoms; assess LV/RV function, valves, filling pressures",
        "series": [  # still frames across one cardiac cycle per view
            {"key": "PLAX", "modality": "US", "description": "PLAX 2D", "frames": 12},
            {"key": "PSAX", "modality": "US", "description": "PSAX mid-papillary 2D", "frames": 12},
            {"key": "A4C", "modality": "US", "description": "A4C 2D", "frames": 12},
            {"key": "A2C", "modality": "US", "description": "A2C 2D", "frames": 12},
            {"key": "A4C_CFD", "modality": "US", "description": "A4C color Doppler mitral", "frames": 6},
            {"key": "SC_IVC", "modality": "US", "description": "Subcostal IVC", "frames": 6},
        ],
        "report": {
            "findings": ("LV: dilated (LVEDD 6.4 cm), normal wall thickness. Global hypokinesis without a clear regional pattern. "
                         "LVEF 28% (biplane method of disks). Grade III (restrictive) diastolic dysfunction, E/A 2.3, average E/e' 18.\n"
                         "LA: severely dilated (LAVI 48 mL/m2).\nRV: normal size, mildly reduced function (TAPSE 15 mm).\n"
                         "Mitral valve: structurally normal leaflets; moderate functional (secondary) MR with central jet.\n"
                         "Aortic valve: trileaflet, no stenosis or regurgitation.\nTricuspid: mild TR; RVSP 48 mmHg assuming RAP 15.\n"
                         "IVC: 2.4 cm, <50% inspiratory collapse.\nPericardium: no effusion. Small left pleural effusion noted."),
            "impression": ("1. Dilated LV with severely reduced systolic function, LVEF 28%, global hypokinesis.\n"
                           "2. Elevated LV filling pressures (restrictive filling, E/e' 18); severe LA enlargement.\n"
                           "3. Moderate functional mitral regurgitation.\n"
                           "4. Mildly reduced RV function; estimated RVSP 48 mmHg; elevated RA pressure.")},
        "findings": [
            {"id": "echo_lvef", "concept": "lv_ejection_fraction", "anatomy": ["heart.left_ventricle"], "severity": "severe", "assertion": "present",
             "series": "A4C", "quantity": (28, "%", "%"), "method": "Biplane method of disks",
             "codes": [c(LOINC, "18043-0", "Left ventricular Ejection fraction by US")]},
            {"id": "echo_lv_dilation", "concept": "lv_dilation", "anatomy": ["heart.left_ventricle"], "severity": "moderate", "assertion": "present",
             "series": "PLAX", "quantity": (6.4, "cm", "cm"), "codes": [c(LOCAL, "lvedd", "LV end-diastolic diameter (map to LOINC/DICOM CID 12200)", verified=False)]},
            {"id": "echo_global_hk", "concept": "global_hypokinesis", "anatomy": ["heart.left_ventricle"], "severity": "severe", "assertion": "present",
             "series": "A4C", "codes": [c(LOCAL, "lv_global_hypokinesis", "LV global hypokinesis", verified=False)]},
            {"id": "echo_filling", "concept": "elevated_lv_filling_pressure", "anatomy": ["heart.left_ventricle", "heart.left_atrium"], "severity": "severe",
             "assertion": "present", "series": "A4C", "value": {"E_over_e_prime": 18, "E_over_A": 2.3, "LAVI_mL_m2": 48},
             "codes": [c(LOCAL, "lv_filling_pressure_elevated", "Elevated LV filling pressure", verified=False)]},
            {"id": "echo_mr", "concept": "mitral_regurgitation", "anatomy": ["heart.mitral_valve"], "severity": "moderate", "assertion": "present",
             "series": "A4C_CFD", "value": {"mechanism": "functional/secondary"}, "codes": [c(SCT, "48724000", "Mitral valve regurgitation")]},
            {"id": "echo_rv", "concept": "rv_systolic_dysfunction", "anatomy": ["heart.right_ventricle"], "severity": "mild", "assertion": "present",
             "series": "A4C", "value": {"TAPSE_mm": 15, "RVSP_mmHg": 48}, "codes": [c(LOCAL, "rv_dysfunction", "RV systolic dysfunction", verified=False)]},
            {"id": "echo_ivc", "concept": "ivc_plethora", "anatomy": ["heart.right_atrium"], "severity": "moderate", "assertion": "present",
             "series": "SC_IVC", "value": {"IVC_cm": 2.4, "collapse": "<50%", "est_RAP_mmHg": 15},
             "codes": [c(LOCAL, "ivc_plethoric", "Plethoric IVC", verified=False)]},
        ],
    },
    {
        "study_id": "CT001", "accession": "ACC-HF001-0003", "modality": "CT", "encounter": "enc-hf-2",
        "ordered": "2026-11-16T15:10:00Z", "started": "2026-11-16T18:30:00Z", "reported": "2026-11-16T19:30:00Z",
        "procedure_code": c(LOINC, "79077-4", "CTA Pulmonary arteries for pulmonary embolus W contrast IV"), "body_site": c(SCT, "51185008", "Thoracic structure"),
        "description": "CTA CHEST PE PROTOCOL",
        "reason": "Resting SpO2 91% / 86% ambulating despite diuresis and improving edema; evaluate for PE and pleural/parenchymal cause",
        "series": [
            {"key": "AX_CTA", "modality": "CT", "description": "CTA PE 2.0mm axial"},
            {"key": "AX_LUNG", "modality": "CT", "description": "Lung kernel 2.0mm axial"},
            {"key": "SEG_AI", "modality": "SEG", "description": "AI segmentation: lungs, heart, effusion, atelectasis (UNREVIEWED)", "derived": True},
        ],
        "report": {
            "findings": ("Pulmonary arteries: adequately opacified to the subsegmental level. No filling defect to suggest pulmonary embolism. "
                         "Main pulmonary artery 3.2 cm (dilated). RV/LV diameter ratio 0.9.\n"
                         "Pleura: moderate bilateral pleural effusions, right greater than left, layering, simple fluid attenuation, no pleural "
                         "thickening or enhancement.\n"
                         "Lungs: compressive atelectasis of the bilateral lower lobes, right greater than left. Smooth interlobular septal thickening "
                         "and mild ground-glass, decreased compared with the 2 Nov radiograph appearance. No consolidation outside atelectatic lung. "
                         "4 mm solid nodule right upper lobe.\n"
                         "Heart: cardiomegaly, LV predominant. No pericardial effusion. Moderate coronary artery calcification involving the LAD and RCA.\n"
                         "Mediastinum: mildly enlarged reactive-appearing mediastinal nodes up to 11 mm short axis.\nUpper abdomen: no acute finding."),
            "impression": ("1. No pulmonary embolism.\n"
                           "2. Moderate bilateral pleural effusions (R>L) with compressive lower-lobe atelectasis, likely the principal contributor to "
                           "hypoxemia; interstitial edema has improved.\n"
                           "3. Cardiomegaly and dilated main pulmonary artery, suggestive of pulmonary hypertension.\n"
                           "4. Moderate coronary artery calcification (LAD, RCA).\n"
                           "5. 4 mm RUL solid nodule. Former smoker (high risk): optional CT at 12 months per Fleischner 2017.")},
        "findings": [
            {"id": "ct_no_pe", "concept": "pulmonary_embolism", "anatomy": ["pulmonary_arteries"], "severity": "normal", "assertion": "absent",
             "series": "AX_CTA", "codes": [c(RADLEX, "RID4834", "pulmonary embolism")]},
            {"id": "ct_eff_r", "concept": "pleural_effusion", "anatomy": ["pleural_space_right"], "severity": "moderate", "assertion": "present",
             "series": "AX_CTA", "quantity": (650, "mL", "mL"), "quantity_source": "ai_segmentation_unreviewed", "mesh_asset_id": "HF001_CT001_effusion_right_v1",
             "codes": [c(SCT, "60046008", "Pleural effusion"), c(RADLEX, "RID34539", "pleural effusion")]},
            {"id": "ct_eff_l", "concept": "pleural_effusion", "anatomy": ["pleural_space_left"], "severity": "moderate", "assertion": "present",
             "series": "AX_CTA", "quantity": (410, "mL", "mL"), "quantity_source": "ai_segmentation_unreviewed", "mesh_asset_id": "HF001_CT001_effusion_left_v1",
             "codes": [c(SCT, "60046008", "Pleural effusion"), c(RADLEX, "RID34539", "pleural effusion")]},
            {"id": "ct_atelectasis", "concept": "compressive_atelectasis", "anatomy": ["lung_right.lower_lobe", "lung_left.lower_lobe"], "severity": "moderate",
             "assertion": "present", "series": "AX_LUNG", "laterality": "bilateral, R>L", "mesh_asset_id": "HF001_CT001_atelectasis_v1",
             "codes": [c(SCT, "46621007", "Atelectasis"), c(RADLEX, "RID28493", "atelectasis")]},
            {"id": "ct_edema", "concept": "interstitial_pulmonary_edema", "anatomy": ["lung_left", "lung_right"], "severity": "mild", "assertion": "present",
             "series": "AX_LUNG", "codes": [c(SCT, "19242006", "Pulmonary edema"), c(RADLEX, "RID4867", "cardiogenic pulmonary edema")]},
            {"id": "ct_pa_dilated", "concept": "dilated_main_pulmonary_artery", "anatomy": ["pulmonary_arteries"], "severity": "mild", "assertion": "present",
             "series": "AX_CTA", "quantity": (3.2, "cm", "cm"), "codes": [c(LOCAL, "mpa_dilated", "Dilated main pulmonary artery", verified=False)]},
            {"id": "ct_cac", "concept": "coronary_artery_calcification", "anatomy": ["coronary_arteries"], "severity": "moderate", "assertion": "present",
             "series": "AX_CTA", "value": {"vessels": ["LAD", "RCA"], "method": "visual, non-gated"},
             "codes": [c(RADLEX, None, "coronary artery calcification (RID lookup pending)", verified=False)]},
            {"id": "ct_cardiomegaly", "concept": "cardiomegaly", "anatomy": ["heart"], "severity": "moderate", "assertion": "present", "series": "AX_CTA",
             "mesh_asset_id": "HF001_CT001_heart_v1", "codes": [c(SCT, "8186001", "Cardiomegaly")]},
            {"id": "ct_nodule", "concept": "pulmonary_nodule", "anatomy": ["lung_right.upper_lobe"], "severity": "mild", "assertion": "present",
             "series": "AX_LUNG", "quantity": (4, "mm", "mm"), "incidental": True,
             "value": {"type": "solid", "recommendation": "Fleischner 2017, high-risk, <6 mm: optional CT at 12 months"},
             "codes": [c(LOCAL, "lung_nodule", "Pulmonary nodule (map to RadLex)", verified=False)]},
        ],
        "meshes": [
            {"asset_id": "HF001_CT001_lung_left_v1", "anatomy": "lung_left"},
            {"asset_id": "HF001_CT001_lung_right_v1", "anatomy": "lung_right"},
            {"asset_id": "HF001_CT001_rul_v1", "anatomy": "lung_right.upper_lobe"},
            {"asset_id": "HF001_CT001_rll_v1", "anatomy": "lung_right.lower_lobe"},
            {"asset_id": "HF001_CT001_lll_v1", "anatomy": "lung_left.lower_lobe"},
            {"asset_id": "HF001_CT001_heart_v1", "anatomy": "heart"},
            {"asset_id": "HF001_CT001_effusion_right_v1", "anatomy": "pleural_space_right"},
            {"asset_id": "HF001_CT001_effusion_left_v1", "anatomy": "pleural_space_left"},
            {"asset_id": "HF001_CT001_atelectasis_v1", "anatomy": "lung_right.lower_lobe", "label": "atelectasis"},
        ],
    },
]

# ---------------------------------------------------------------- notes (full text in hf001_docs.py)
from cases.hf001_docs import NOTES, REPORTS, PRACTITIONERS, INSTITUTION, HDR  # noqa: E402

# Orders placed at v3 (real orders, clinician-entered) and agent proposals (draft)
ORDERS = [
    {"id": "order_thora", "enc": "enc-hf-2", "t": "2026-11-16T20:10:00Z", "status": "active", "intent": "order",
     "code": c(SCT, "91602002", "Thoracentesis", verified=False), "text": "US-guided right therapeutic thoracentesis with pleural fluid analysis",
     "reason_ids": ["ct_eff_r", "vital_spo2_amb_v3"]},
    {"id": "order_o2", "enc": "enc-hf-2", "t": "2026-11-16T20:12:00Z", "status": "active", "intent": "order",
     "code": c(SCT, "57485005", "Oxygen therapy", verified=False), "text": "Home oxygen 2 L/min via nasal cannula with exertion",
     "reason_ids": ["vital_spo2_amb_v3"]},
    {"id": "order_bmp", "enc": "enc-hf-2", "t": "2026-11-16T20:10:00Z", "status": "active", "intent": "order",
     "code": c(LOINC, "51990-0", "Basic metabolic panel - Blood", verified=False), "text": "BMP in 1 week (MRA started)", "reason_ids": ["lab_k_v3"]},
]
AGENT_PROPOSALS = [
    {"id": "draft_cmr", "t": "2026-11-16T19:45:00Z", "text": "MR Heart with and without contrast (LGE) - proposed",
     "reason_ids": ["ct_cac", "echo_lvef"]},
    {"id": "draft_ccta", "t": "2026-11-16T19:45:00Z", "text": "Ischemic evaluation: coronary CTA vs invasive angiography - proposed",
     "reason_ids": ["ct_cac", "echo_global_hk"]},
]

# ---------------------------------------------------------------- clinical questions
QUESTIONS = [
    {"id": "q_congestion", "question": "Is there pulmonary congestion/edema?", "anatomy": ["lung_left", "lung_right"], "priority": "high",
     "status": {"T0": "unresolved", "T1": "characterized", "T2": "characterized", "T3": "characterized"},
     "evidence": {"T0": ["exam_lung_v1", "lab_ntprobnp_v1"], "T1": ["cxr_edema", "cxr_congestion"], "T3": ["cxr_edema", "ct_edema"]},
     "suggested": {"T0": [("Chest radiograph (2 views)", "Dyspnea, orthopnea, crackles, NT-proBNP 6840")]}},
    {"id": "q_lv_function", "question": "What is LV systolic function?", "anatomy": ["heart.left_ventricle"], "priority": "high",
     "status": {"T0": "unresolved", "T1": "partially_resolved", "T2": "characterized", "T3": "characterized"},
     "evidence": {"T0": ["lab_ntprobnp_v1"], "T1": ["cxr_cardiomegaly", "lab_ntprobnp_v1"], "T2": ["echo_lvef", "echo_global_hk"]},
     "suggested": {"T0": [("Transthoracic echocardiography", "Suspected new HF; LVEF determines phenotype and therapy")],
                   "T1": [("Transthoracic echocardiography", "CXR suggests HF but cannot assess LV function")]}},
    {"id": "q_valves", "question": "Is there significant valvular disease contributing?", "anatomy": ["heart.mitral_valve"], "priority": "medium",
     "status": {"T0": "unresolved", "T1": "unresolved", "T2": "characterized", "T3": "characterized"}, "evidence": {"T2": ["echo_mr"]}},
    {"id": "q_etiology", "question": "What is the etiology of LV dysfunction (ischemic vs non-ischemic)?", "anatomy": ["heart.left_ventricle", "coronary_arteries"],
     "priority": "high", "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "unresolved", "T3": "partially_resolved"},
     "evidence": {"T2": ["echo_global_hk"], "T3": ["echo_global_hk", "ct_cac"]},
     "suggested": {"T2": [("Ischemic evaluation (coronary CTA or invasive angiography)", "New HFrEF requires exclusion of CAD"),
                          ("Cardiac MRI with LGE", "Distinguishes ischemic scar from non-ischemic patterns")],
                   "T3": [("Ischemic evaluation (coronary CTA or invasive angiography)", "Moderate LAD/RCA calcification raises pretest probability of CAD"),
                          ("Cardiac MRI with LGE", "Tissue characterization; viability if CAD confirmed")]}},
    {"id": "q_renal", "question": "Is the creatinine rise renal injury or expected hemodynamic change with GDMT/diuresis?", "anatomy": ["kidneys"],
     "priority": "medium", "status": {"T0": "unresolved", "T1": "unresolved", "T2": "partially_resolved", "T3": "partially_resolved"},
     "evidence": {"T0": ["lab_creat_annual", "lab_creat_v1"], "T2": ["lab_creat_v2", "lab_egfr_v2"], "T3": ["lab_creat_v3", "lab_egfr_v3", "lab_k_v3"]},
     "suggested": {"T3": [("Repeat BMP in 1 week", "MRA started; Cr 1.42, K 4.7")]}},
    {"id": "q_hypoxemia", "question": "Why is the patient hypoxemic despite effective diuresis?",
     "anatomy": ["lung_left", "lung_right", "pleural_space_left", "pleural_space_right", "pulmonary_arteries"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "not_applicable", "T3": "partially_resolved"},
     "evidence": {"T3": ["vital_spo2_v3", "vital_spo2_amb_v3", "vital_weight_v3", "exam_edema_v3", "exam_lung_v3", "ct_no_pe", "ct_eff_r", "ct_eff_l", "ct_atelectasis"]},
     "suggested": {"T3": [("US-guided right therapeutic thoracentesis", "Moderate effusion with compressive atelectasis; SpO2 86% ambulating"),
                          ("Pleural fluid analysis (Light's criteria)", "Confirm transudate; exclude alternate cause")]}},
    {"id": "q_pe", "question": "Is there pulmonary embolism?", "anatomy": ["pulmonary_arteries"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "not_applicable", "T3": "characterized"}, "evidence": {"T3": ["ct_no_pe"]}},
    {"id": "q_rv_ph", "question": "Is there RV dysfunction or pulmonary hypertension?", "anatomy": ["heart.right_ventricle", "pulmonary_arteries"],
     "priority": "medium", "status": {"T0": "unresolved", "T1": "unresolved", "T2": "partially_resolved", "T3": "partially_resolved"},
     "evidence": {"T0": ["exam_jvp_v1"], "T2": ["echo_rv"], "T3": ["echo_rv", "ct_pa_dilated"]}},
    {"id": "q_nodule", "question": "Incidental RUL nodule: what follow-up?", "anatomy": ["lung_right.upper_lobe"], "priority": "low",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "not_applicable", "T3": "characterized"}, "evidence": {"T3": ["ct_nodule"]}},
]

TIMEPOINTS = [
    {"label": "T0", "asOf": "2026-11-02T16:15:00Z", "scene": "PCP visit: suspected new HF, labs back, no imaging yet"},
    {"label": "T1", "asOf": "2026-11-02T18:30:00Z", "scene": "Chest radiograph available; oral diuretic started"},
    {"label": "T2", "asOf": "2026-11-06T17:30:00Z", "scene": "Echo available; HF clinic starts GDMT"},
    {"label": "T3", "asOf": "2026-11-16T20:30:00Z", "scene": "Follow-up: improving edema, worsening SpO2; CTPA available"},
]

ORGANS = {
    "T0": {"heart": ("unknown", "unknown"), "heart.left_ventricle": ("unknown", "unknown"), "heart.right_atrium": ("moderate", "unknown"),
           "lung_left": ("moderate", "unknown"), "lung_right": ("moderate", "unknown"),
           "pleural_space_left": ("unknown", "unknown"), "pleural_space_right": ("unknown", "unknown"),
           "kidneys": ("mild", "worsening"), "lower_extremities": ("severe", "worsening")},
    "T1": {"heart": ("moderate", "unknown"), "heart.left_ventricle": ("unknown", "unknown"), "heart.right_atrium": ("moderate", "unknown"),
           "lung_left": ("moderate", "unknown"), "lung_right": ("moderate", "unknown"),
           "pleural_space_left": ("mild", "unknown"), "pleural_space_right": ("mild", "unknown"),
           "kidneys": ("mild", "worsening"), "lower_extremities": ("severe", "unknown")},
    "T2": {"heart": ("severe", "unknown"), "heart.left_ventricle": ("severe", "unknown"), "heart.left_atrium": ("severe", "unknown"),
           "heart.mitral_valve": ("moderate", "unknown"), "heart.right_ventricle": ("mild", "unknown"), "heart.right_atrium": ("moderate", "unknown"),
           "lung_left": ("moderate", "unknown"), "lung_right": ("moderate", "unknown"),
           "pleural_space_left": ("mild", "unknown"), "pleural_space_right": ("mild", "unknown"),
           "kidneys": ("mild", "stable"), "lower_extremities": ("moderate", "improving")},
    "T3": {"heart": ("severe", "stable"), "heart.left_ventricle": ("severe", "stable"), "heart.left_atrium": ("severe", "stable"),
           "heart.mitral_valve": ("moderate", "stable"), "heart.right_ventricle": ("mild", "stable"), "heart.right_atrium": ("moderate", "improving"),
           "coronary_arteries": ("moderate", "unknown"), "pulmonary_arteries": ("mild", "unknown"),
           "lung_left": ("moderate", "improving"), "lung_right": ("moderate", "improving"),
           "lung_left.lower_lobe": ("moderate", "unknown"), "lung_right.lower_lobe": ("moderate", "unknown"), "lung_right.upper_lobe": ("mild", "unknown"),
           "pleural_space_left": ("moderate", "unknown"), "pleural_space_right": ("moderate", "unknown"),
           "kidneys": ("mild", "stable"), "lower_extremities": ("mild", "improving")},
}

ORGAN_NOTES = {"T3": {"pleural_space": "CXR 'small' (erect, T1) vs CT 'moderate' (supine, T3) are different modalities; trajectory left unknown."}}

AGENT_EXAMPLE_T3 = {
    "question": "Why is this patient still hypoxic despite diuresis?",
    "response": {
        "assessment": ("Systemic congestion is improving (weight -3.8 kg, edema 3+ to 1+, NT-proBNP 6840 to 3920) but resting SpO2 fell 93% to 91% "
                       "and desaturates to 86% ambulating. CTPA excludes PE and shows moderate bilateral effusions with compressive lower-lobe "
                       "atelectasis, the most likely explanation; interstitial edema has improved."),
        "evidence_ids": ["vital_weight_v3", "exam_edema_v3", "lab_ntprobnp_v3", "vital_spo2_v3", "vital_spo2_amb_v3",
                         "ct_no_pe", "ct_eff_r", "ct_eff_l", "ct_atelectasis", "ct_edema"],
        "resolved_questions": ["q_pe"],
        "remaining_questions": [
            {"question_id": "q_hypoxemia", "question": "Will drainage of the effusions correct the hypoxemia?", "priority": "high"},
            {"question_id": "q_etiology", "question": "Is the cardiomyopathy ischemic given coronary calcification?", "priority": "high"},
        ],
        "suggested_actions": [
            {"action": "US-guided right therapeutic thoracentesis with fluid analysis", "rationale": "Moderate effusion, compressive atelectasis, exertional desaturation", "requires_clinician_review": True},
            {"action": "Plan ischemic evaluation", "rationale": "New HFrEF with moderate LAD/RCA calcification", "requires_clinician_review": True},
        ],
        "visual_commands": [
            {"action": "set_timepoint", "timepoint": "2026-11-16T20:30:00Z"},
            {"action": "show_relationships", "anatomyIds": ["pleural_space_right", "pleural_space_left", "lung_right.lower_lobe", "lung_left.lower_lobe"]},
            {"action": "open_study", "studyId": "CT001", "evidenceIds": ["ct_eff_r"]},
        ],
    },
}
