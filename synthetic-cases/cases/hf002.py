"""
HF002 - Obesity-phenotype HFpEF in a 67-year-old woman: exertional dyspnea with normal resting filling pressures,
diagnosed by diastolic stress echo and confirmed by invasive exercise hemodynamics. Fully ambulatory.

Single source of truth (same contract as cases/hf001.py). Clinical draft from the team's GPT handoff (HF002 case.json),
completed and reconciled by the clinical lead's decisions (2026-11-30):
  - CT002 = coronary CTA between resting echo and stress echo (excludes obstructive CAD; gives the 3D twin its anatomy)
  - amlodipine from the annual visit, semaglutide + empagliflozin at diagnosis, spironolactone at follow-up
  - stress echo and exercise RHC are report-only procedures (structured measurements, no images); no Doppler images

Times are UTC; clinic is Eastern (EDT = UTC-4 until 1 Nov 2026, EST = UTC-5 after).
"""

CASE_ID = "HF002"
FHIR_PATIENT_ID = "p4d-clin-hf002"
TITLE = "Obesity-phenotype HFpEF (outpatient): exertional dyspnea, normal resting filling pressures, confirmed by exercise RHC"

PATIENT = {
    "id": FHIR_PATIENT_ID,
    "mrn": "P4D-HF002",
    "given": "Eleanor",
    "family": "Bennett",
    "gender": "female",
    "birthDate": "1959-02-12",
    "smoking": {"status": "never"},
    "address": {"city": "Columbus", "state": "OH"},
}

# ---------------------------------------------------------------- ambulatory encounters
ENCOUNTERS = [
    {"id": "enc-pcp-annual", "class": "AMB", "type": "Primary care annual visit", "start": "2026-03-10T13:30:00Z", "end": "2026-03-10T14:10:00Z",
     "service": "Primary care", "reason": "Annual visit: hypertension, type 2 diabetes, obesity, obstructive sleep apnea"},
    {"id": "enc-pcp-dyspnea", "class": "AMB", "type": "Primary care visit", "start": "2026-08-10T14:00:00Z", "end": "2026-08-10T15:45:00Z",
     "service": "Primary care", "reason": "Progressive exertional dyspnea for about 4 months"},
    {"id": "enc-echo", "class": "AMB", "type": "Outpatient echocardiography", "start": "2026-08-20T13:00:00Z", "end": "2026-08-20T14:00:00Z",
     "service": "Cardiology - echo lab", "reason": "Exertional dyspnea; LVH on ECG; assess LV structure, function and filling pressures"},
    {"id": "enc-cards-1", "class": "AMB", "type": "Cardiology new patient", "start": "2026-08-20T15:00:00Z", "end": "2026-08-20T16:00:00Z",
     "service": "Cardiology - HFpEF clinic", "reason": "Exertional dyspnea with preserved ejection fraction"},
    {"id": "enc-ccta", "class": "AMB", "type": "Coronary CT angiography", "start": "2026-08-27T13:00:00Z", "end": "2026-08-27T14:30:00Z",
     "service": "Cardiology - cardiac CT", "reason": "Exclude obstructive coronary artery disease"},
    {"id": "enc-stress", "class": "AMB", "type": "Diastolic stress echocardiography", "start": "2026-09-03T13:00:00Z", "end": "2026-09-03T14:30:00Z",
     "service": "Cardiology - echo lab", "reason": "Exertional dyspnea, intermediate HFpEF probability"},
    {"id": "enc-cards-2", "class": "AMB", "type": "Cardiology follow-up", "start": "2026-09-03T15:00:00Z", "end": "2026-09-03T15:40:00Z",
     "service": "Cardiology - HFpEF clinic", "reason": "Review coronary CTA and stress echocardiogram"},
    {"id": "enc-rhc", "class": "AMB", "type": "Invasive exercise hemodynamics (outpatient)", "start": "2026-09-17T12:00:00Z", "end": "2026-09-17T17:00:00Z",
     "service": "Cardiology - cardiac catheterization laboratory", "reason": "Confirm or exclude HFpEF; characterize pulmonary hemodynamics"},
    {"id": "enc-phone", "class": "VR", "type": "Nurse telephone follow-up", "start": "2026-10-15T14:00:00Z", "end": "2026-10-15T14:15:00Z",
     "service": "Cardiology - HFpEF clinic", "reason": "Semaglutide tolerance and dose escalation"},
    {"id": "enc-cards-3", "class": "AMB", "type": "Cardiology follow-up", "start": "2026-11-19T15:00:00Z", "end": "2026-11-19T15:45:00Z",
     "service": "Cardiology - HFpEF clinic", "reason": "Follow-up after HFpEF treatment initiation"},
]
ENCOUNTER_LEAD = {"enc-pcp-annual": "pr-alvarez", "enc-pcp-dyspnea": "pr-alvarez", "enc-echo": "pr-chen", "enc-cards-1": "pr-raman",
                  "enc-ccta": "pr-lindqvist", "enc-stress": "pr-okafor", "enc-cards-2": "pr-raman", "enc-rhc": "pr-adeyemi",
                  "enc-phone": "pr-torres", "enc-cards-3": "pr-raman"}

SYNOPSIS = (
    "67-year-old woman, never smoker, with hypertension, type 2 diabetes, obesity (BMI 35) and obstructive sleep apnea on CPAP. "
    "Annual visit (10 Mar): no dyspnea, BP 146/86 on losartan -> amlodipine added. From April, progressive exertional dyspnea; by 10 Aug "
    "she stops after one flight of stairs. No orthopnea/PND, trace ankle edema (amlodipine), clear lungs, JVP not raised. ECG: LVH by voltage. "
    "NT-proBNP 168 pg/mL (low for symptoms; obesity lowers natriuretic peptides). CXR: mild cardiomegaly, no edema or effusion. "
    "TTE (20 Aug): LVEF 60%, concentric LVH (LVMI 99 g/m2, RWT 0.55), LAVI 38 mL/m2, grade I diastolic dysfunction with normal resting "
    "LA pressure; H2FPEF 5 and HFA-PEFF 4 (intermediate). Coronary CTA (27 Aug): CAC 42, mild proximal LAD plaque (CAD-RADS 2), LVH, LA "
    "enlargement, hepatic steatosis, no effusion. Diastolic stress echo (3 Sep): symptoms at 50 W, peak average E/e' 17.1, TR 3.4 m/s, no "
    "inducible wall-motion abnormality. Exercise RHC (17 Sep): normal resting hemodynamics (PCWP 14, mPAP 21, PVR 1.3 WU); at 50 W PCWP 29 "
    "mmHg, PCWP/CO slope 5.4 -> HFpEF confirmed, exercise-induced post-capillary PH. Started empagliflozin and semaglutide; no loop "
    "diuretic (euvolemic). Follow-up (19 Nov): NYHA I-II, weight -2.6 kg, NT-proBNP 132; spironolactone added."
)

TEACHING_POINTS = [
    "Preserved EF and a normal resting echo do not exclude heart failure: HFpEF may be unmasked only with exercise.",
    "Obesity lowers natriuretic peptides; an NT-proBNP of 168 pg/mL does not rule out HFpEF in a patient with a BMI of 35.",
    "H2FPEF and HFA-PEFF scores frame pre-test probability; intermediate scores call for diastolic stress testing or invasive exercise hemodynamics.",
    "Exercise PCWP >= 25 mmHg (and a PCWP/CO slope > 2 mmHg/L/min) is the reference standard for HFpEF.",
    "Exclude obstructive CAD as the cause of exertional dyspnea; coronary CTA also shows LVH and LA size.",
    "Therapy targets the phenotype: SGLT2 inhibitor, GLP-1 RA for obesity, MRA, BP control, CPAP, and exercise training; no loop diuretic when euvolemic.",
]

SCT = "http://snomed.info/sct"; LOINC = "http://loinc.org"; ICD10 = "http://hl7.org/fhir/sid/icd-10-cm"
RXN = "http://www.nlm.nih.gov/research/umls/rxnorm"; RADLEX = "http://radlex.org"; LOCAL = "http://patient4d.example.org/CodeSystem/p4d"


def c(system, code, display, verified=True):
    return {"system": system, "code": code, "display": display, "verified": verified}


# ---------------------------------------------------------------- conditions
CONDITIONS = [
    {"id": "cond_htn", "onset": "2010-04-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "38341003", "Hypertensive disorder"), c(ICD10, "I10", "Essential (primary) hypertension")]},
    {"id": "cond_t2dm", "onset": "2014-06-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "44054006", "Diabetes mellitus type 2"), c(ICD10, "E11.9", "Type 2 diabetes mellitus without complications")]},
    {"id": "cond_hld", "onset": "2014-06-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "55822004", "Hyperlipidemia"), c(ICD10, "E78.5", "Hyperlipidemia, unspecified")]},
    {"id": "cond_obesity", "onset": "2012-01-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "414916001", "Obesity", verified=False), c(ICD10, "E66.9", "Obesity, unspecified"),
               c(ICD10, "Z68.35", "Body mass index [BMI] 35.0-35.9, adult")]},
    {"id": "cond_osa", "onset": "2019-05-01", "status": "active", "category": "problem-list-item",
     "codes": [c(SCT, "78275009", "Obstructive sleep apnea syndrome", verified=False), c(ICD10, "G47.33", "Obstructive sleep apnea (adult) (pediatric)")]},
    {"id": "cond_doe", "onset": "2026-08-10T14:30:00Z", "status": "active", "category": "encounter-diagnosis", "encounter": "enc-pcp-dyspnea",
     "codes": [c(SCT, "60845006", "Dyspnea on exertion", verified=False), c(ICD10, "R06.09", "Other forms of dyspnea")]},
    {"id": "cond_cad", "onset": "2026-08-27T16:00:00Z", "status": "active", "category": "problem-list-item", "encounter": "enc-ccta",
     "evidence": ["ct_cac", "ct_lad_plaque"],
     "codes": [c(SCT, "53741008", "Coronary arteriosclerosis"), c(ICD10, "I25.10", "Atherosclerotic heart disease of native coronary artery without angina pectoris")]},
    {"id": "cond_steatosis", "onset": "2026-08-27T16:00:00Z", "status": "active", "category": "problem-list-item", "encounter": "enc-ccta",
     "codes": [c(SCT, "197321007", "Steatosis of liver", verified=False), c(ICD10, "K76.0", "Fatty (change of) liver, not elsewhere classified")]},
    {"id": "cond_hf", "onset": "2026-09-17T15:30:00Z", "status": "active", "category": "problem-list-item", "encounter": "enc-rhc",
     "evidence": ["rhc_pcwp_peak", "rhc_pcwp_co_slope", "stress_ee_peak", "echo_lvef"],
     "codes": [c(SCT, "446221000", "Heart failure with normal ejection fraction", verified=False), c(SCT, "84114007", "Heart failure"),
               c(ICD10, "I50.32", "Chronic diastolic (congestive) heart failure")]},
]

# ---------------------------------------------------------------- medications (outpatient prescriptions)
HF_MED_CLASSES = ("SGLT2i", "MRA", "GLP-1 RA")
MEDS = [
    {"id": "rx_losartan", "rxnorm": c(RXN, "52175", "losartan"), "dose": "100 mg PO once daily", "start": "2018-03-01", "class": "ARB",
     "enc": "enc-pcp-annual"},
    {"id": "rx_metformin", "rxnorm": c(RXN, "6809", "metformin"), "dose": "1000 mg PO twice daily", "start": "2014-06-15", "class": "biguanide",
     "enc": "enc-pcp-annual"},
    {"id": "rx_atorva20", "rxnorm": c(RXN, "83367", "atorvastatin"), "dose": "20 mg PO once daily", "start": "2014-06-15",
     "stop": "2026-09-03T15:40:00Z", "stop_reason": "Dose increased (non-obstructive CAD on coronary CTA, diabetes)", "class": "statin", "enc": "enc-pcp-annual"},
    {"id": "rx_amlodipine", "rxnorm": c(RXN, "17767", "amlodipine"), "dose": "5 mg PO once daily", "start": "2026-03-10T14:10:00Z",
     "note": "Added for BP 146/86 on losartan 100 mg", "class": "calcium channel blocker", "enc": "enc-pcp-annual"},
    {"id": "rx_atorva40", "rxnorm": c(RXN, "83367", "atorvastatin"), "dose": "40 mg PO once daily", "start": "2026-09-03T15:40:00Z",
     "class": "statin", "enc": "enc-cards-2"},
    {"id": "rx_empagliflozin", "rxnorm": c(RXN, "1545653", "empagliflozin", verified=False), "dose": "10 mg PO once daily",
     "start": "2026-09-17T17:00:00Z", "note": "HFpEF (EMPEROR-Preserved); also T2DM and albuminuria", "class": "SGLT2i", "enc": "enc-rhc"},
    {"id": "rx_sema025", "rxnorm": c(RXN, "1991302", "semaglutide", verified=False), "dose": "0.25 mg SC once weekly (escalation step 1)",
     "start": "2026-09-17T17:00:00Z", "stop": "2026-10-15T14:15:00Z", "stop_reason": "Dose escalated after 4 weeks",
     "note": "Obesity-phenotype HFpEF with T2DM (STEP-HFpEF DM); escalate every 4 weeks toward 2.4 mg as tolerated", "class": "GLP-1 RA", "enc": "enc-rhc"},
    {"id": "rx_sema05", "rxnorm": c(RXN, "1991302", "semaglutide", verified=False), "dose": "0.5 mg SC once weekly (escalation step 2)",
     "start": "2026-10-15T14:15:00Z", "class": "GLP-1 RA", "enc": "enc-phone"},
    {"id": "rx_spironolactone", "rxnorm": c(RXN, "9997", "spironolactone"), "dose": "12.5 mg PO once daily", "start": "2026-11-19T15:45:00Z",
     "note": "K 4.4, eGFR 59; BMP at 1 and 4 weeks", "class": "MRA", "enc": "enc-cards-3"},
]

MED_ADMIN = [  # in-clinic administrations (CCTA premedication + contrast)
    {"id": "ma_metoprolol", "rxnorm": c(RXN, "6918", "metoprolol tartrate"), "dose": (50, "mg"), "route": "PO",
     "t": "2026-08-27T13:05:00Z", "enc": "enc-ccta", "reason": "Heart-rate control before coronary CTA (HR 78 -> 61)"},
    {"id": "ma_ntg", "rxnorm": c(RXN, "4917", "nitroglycerin"), "dose": (0.8, "mg"), "route": "SL",
     "t": "2026-08-27T13:38:00Z", "enc": "enc-ccta", "reason": "Coronary vasodilation for coronary CTA"},
    {"id": "ma_contrast", "rxnorm": c(RXN, None, "iohexol 350 mgI/mL", verified=False), "dose": (80, "mL"), "route": "IV",
     "t": "2026-08-27T13:40:00Z", "enc": "enc-ccta", "reason": "Coronary CTA contrast"},
]

# ---------------------------------------------------------------- vitals
VITAL_DEFS = {
    "hr": ("8867-4", "Heart rate", "beats/min", "/min"),
    "rr": ("9279-1", "Respiratory rate", "breaths/min", "/min"),
    "spo2": ("59408-5", "Oxygen saturation in Arterial blood by Pulse oximetry", "%", "%"),
    "sbp": ("8480-6", "Systolic blood pressure", "mmHg", "mm[Hg]"),
    "dbp": ("8462-4", "Diastolic blood pressure", "mmHg", "mm[Hg]"),
    "temp": ("8310-5", "Body temperature", "Cel", "Cel"),
    "weight": ("29463-7", "Body weight", "kg", "kg"),
    "height": ("8302-2", "Body height", "cm", "cm"),
    "bmi": ("39156-5", "Body mass index (BMI) [Ratio]", "kg/m2", "kg/m2"),
}
VITALS = [
    ("annual", "enc-pcp-annual", "2026-03-10T13:35:00Z", dict(hr=74, rr=14, spo2=98, sbp=146, dbp=86, temp=36.6, weight=93.0, height=163)),
    ("v1", "enc-pcp-dyspnea", "2026-08-10T14:05:00Z", dict(hr=82, rr=18, spo2=97, sbp=138, dbp=82, temp=36.7, weight=93.4, height=163)),
    ("echo", "enc-echo", "2026-08-20T13:05:00Z", dict(hr=76, sbp=136, dbp=80, weight=93.4, height=163)),
    ("cards1", "enc-cards-1", "2026-08-20T15:05:00Z", dict(hr=78, rr=16, spo2=97, sbp=138, dbp=80, weight=93.4, height=163)),
    ("stress", "enc-stress", "2026-09-03T13:05:00Z", dict(hr=76, spo2=97, sbp=140, dbp=82)),
    ("rhc", "enc-rhc", "2026-09-17T12:10:00Z", dict(hr=74, rr=16, spo2=97, sbp=134, dbp=78, temp=36.6, weight=93.2, height=163)),
    ("v3", "enc-cards-3", "2026-11-19T15:05:00Z", dict(hr=72, rr=15, spo2=98, sbp=128, dbp=76, temp=36.6, weight=90.8, height=163)),
]

# ---------------------------------------------------------------- labs (female reference ranges; eGFR CKD-EPI 2021 computed by build.py)
LAB_DEFS = {  # key: (loinc, display, unit, ucum, (low, high), panel)
    "ntprobnp": ("33762-6", "NT-proBNP [Mass/volume] in Serum or Plasma", "pg/mL", "pg/mL", (0, 125), "cardiac"),
    "hstni": ("89579-7", "Troponin I.cardiac [Mass/volume] in Serum or Plasma by High sensitivity method", "ng/L", "ng/L", (0, 16), "cardiac"),
    "na": ("2951-2", "Sodium [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (135, 145), "BMP"),
    "k": ("2823-3", "Potassium [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (3.5, 5.1), "BMP"),
    "cl": ("2075-0", "Chloride [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (98, 107), "BMP"),
    "co2": ("2028-9", "Carbon dioxide, total [Moles/volume] in Serum or Plasma", "mmol/L", "mmol/L", (22, 29), "BMP"),
    "bun": ("3094-0", "Urea nitrogen [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (7, 20), "BMP"),
    "creat": ("2160-0", "Creatinine [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (0.5, 1.1), "BMP"),
    "egfr": ("98979-8", "Glomerular filtration rate/1.73 sq M.predicted [Volume Rate/Area] in Serum, Plasma or Blood by Creatinine-based formula (CKD-EPI 2021)", "mL/min/1.73m2", "mL/min/{1.73_m2}", (60, 200), "BMP"),
    "glucose": ("2345-7", "Glucose [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (70, 99), "BMP"),
    "mg": ("19123-9", "Magnesium [Mass/volume] in Serum or Plasma", "mg/dL", "mg/dL", (1.7, 2.2), "BMP"),
    "hgb": ("718-7", "Hemoglobin [Mass/volume] in Blood", "g/dL", "g/dL", (12.0, 15.5), "CBC"),
    "wbc": ("6690-2", "Leukocytes [#/volume] in Blood by Automated count", "10*3/uL", "10*3/uL", (4.0, 11.0), "CBC"),
    "plt": ("777-3", "Platelets [#/volume] in Blood by Automated count", "10*3/uL", "10*3/uL", (150, 400), "CBC"),
    "a1c": ("4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood", "%", "%", (4.0, 5.6), "diabetes"),
    "ldl": ("13457-7", "Cholesterol in LDL [Mass/volume] in Serum or Plasma by calculation", "mg/dL", "mg/dL", (0, 100), "lipids"),
    "tsh": ("3016-3", "Thyrotropin [Units/volume] in Serum or Plasma", "m[IU]/L", "m[IU]/L", (0.4, 4.5), "dyspnea work-up"),
    "alt": ("1742-6", "Alanine aminotransferase [Enzymatic activity/volume] in Serum or Plasma", "U/L", "U/L", (7, 56), "hepatic"),
    "ast": ("1920-8", "Aspartate aminotransferase [Enzymatic activity/volume] in Serum or Plasma", "U/L", "U/L", (10, 40), "hepatic"),
    "alb": ("1751-7", "Albumin [Mass/volume] in Serum or Plasma", "g/dL", "g/dL", (3.5, 5.0), "hepatic"),
    "uacr": ("9318-7", "Albumin/Creatinine [Mass Ratio] in Urine", "mg/g", "mg/g", (0, 30), "renal"),
}
LAB_VERIFY = {"hstni", "egfr"}
LABS = [  # (label, encounter, time, values)
    ("annual", "enc-pcp-annual", "2026-03-10T14:00:00Z",
     dict(na=140, k=4.3, cl=103, co2=26, bun=15, creat=0.98, glucose=142, hgb=13.0, wbc=6.8, plt=254, a1c=7.1, ldl=92,
          alt=48, ast=36, alb=4.1, uacr=38)),
    ("v1", "enc-pcp-dyspnea", "2026-08-10T14:40:00Z",
     dict(ntprobnp=168, hstni=6, na=139, k=4.4, cl=102, co2=27, bun=17, creat=1.00, glucose=151, hgb=13.1, wbc=7.0, plt=248, tsh=2.2, alb=4.0)),
    ("rhc", "enc-rhc", "2026-09-17T12:20:00Z",
     dict(na=139, k=4.3, cl=102, co2=26, bun=16, creat=0.97, glucose=138, hgb=12.9, wbc=6.9, plt=251)),
    ("v3", "enc-cards-3", "2026-11-19T15:10:00Z",
     dict(ntprobnp=132, na=140, k=4.4, cl=103, co2=25, bun=19, creat=1.04, glucose=118, mg=2.0, hgb=13.3, a1c=6.8, ldl=64,
          alt=31, ast=25, alb=4.2, uacr=24)),
]

EXAM = [
    {"id": "exam_edema_v1", "enc": "enc-pcp-dyspnea", "t": "2026-08-10T14:15:00Z", "code": c(SCT, "102572006", "Edema of lower extremity", verified=False),
     "value": "Trace bilateral ankle edema (amlodipine started in March)", "anatomy": ["lower_extremities"]},
    {"id": "exam_jvp_v1", "enc": "enc-pcp-dyspnea", "t": "2026-08-10T14:15:00Z", "code": c(LOCAL, "jvp", "Jugular venous pressure estimate"),
     "value": "JVP about 7 cm H2O; hepatojugular reflux negative", "anatomy": ["heart.right_atrium"]},
    {"id": "exam_lung_v1", "enc": "enc-pcp-dyspnea", "t": "2026-08-10T14:15:00Z", "code": c(LOCAL, "lung_exam", "Lung auscultation/percussion"),
     "value": "Clear to auscultation bilaterally; no crackles, wheeze or dullness", "anatomy": ["lung_left", "lung_right"]},
    {"id": "exam_nyha_cards1", "enc": "enc-cards-1", "t": "2026-08-20T15:15:00Z", "code": c(LOCAL, "nyha", "NYHA functional class"),
     "value": "NYHA class II (dyspnea climbing one flight of stairs)", "anatomy": ["heart"]},
    {"id": "exam_edema_v3", "enc": "enc-cards-3", "t": "2026-11-19T15:15:00Z", "code": c(SCT, "102572006", "Edema of lower extremity", verified=False),
     "value": "No peripheral edema", "anatomy": ["lower_extremities"]},
    {"id": "exam_nyha_v3", "enc": "enc-cards-3", "t": "2026-11-19T15:15:00Z", "code": c(LOCAL, "nyha", "NYHA functional class"),
     "value": "NYHA class I-II (two flights of stairs before stopping)", "anatomy": ["heart"]},
]

ECG = {"id": "ecg_v1", "enc": "enc-pcp-dyspnea", "t": "2026-08-10T14:25:00Z",
       "text": "Sinus rhythm 80 bpm, PR 172 ms, QRS 92 ms, QTc 438 ms; LVH by Cornell voltage (RaVL + SV3 = 23 mm) with nonspecific lateral T-wave flattening; no pathological Q waves"}

# ---------------------------------------------------------------- imaging
IMAGING = [
    {
        "study_id": "CXR002", "accession": "ACC-HF002-0001", "modality": "DX", "encounter": "enc-pcp-dyspnea",
        "ordered": "2026-08-10T14:30:00Z", "started": "2026-08-10T15:00:00Z", "reported": "2026-08-10T15:40:00Z",
        "procedure_code": c(LOINC, "36643-5", "XR Chest 2 Views"), "body_site": c(SCT, "51185008", "Thoracic structure"),
        "description": "XR CHEST 2 VIEWS",
        "reason": "Progressive exertional dyspnea; evaluate for congestion or lung disease",
        "series": [{"key": "PA", "modality": "DX", "description": "CHEST PA"}, {"key": "LAT", "modality": "DX", "description": "CHEST LAT"}],
        "report": {
            "findings": ("Mild cardiomegaly (cardiothoracic ratio approximately 0.53). No pulmonary vascular congestion. No interstitial or "
                         "alveolar edema. No pleural effusion; costophrenic angles are sharp. Breast and soft-tissue attenuation from body habitus "
                         "over the lung bases. No consolidation or pneumothorax."),
            "impression": "1. Mild cardiomegaly.\n2. No pulmonary edema or pleural effusion."},
        "findings": [
            {"id": "cxr_cardiomegaly", "concept": "cardiomegaly", "anatomy": ["heart"], "severity": "mild", "assertion": "present", "series": "PA",
             "value": {"ctr": 0.53}, "codes": [c(SCT, "8186001", "Cardiomegaly"), c(RADLEX, None, "cardiomegaly (RID lookup pending)", verified=False)]},
            {"id": "cxr_no_edema", "concept": "pulmonary_edema", "anatomy": ["lung_left", "lung_right"], "severity": "normal", "assertion": "absent",
             "series": "PA", "codes": [c(SCT, "19242006", "Pulmonary edema"), c(RADLEX, "RID4867", "cardiogenic pulmonary edema")]},
            {"id": "cxr_no_effusion", "concept": "pleural_effusion", "anatomy": ["pleural_space_right", "pleural_space_left"], "severity": "normal",
             "assertion": "absent", "series": "LAT", "codes": [c(SCT, "60046008", "Pleural effusion"), c(RADLEX, "RID34539", "pleural effusion")]},
            {"id": "cxr_no_consol", "concept": "consolidation", "anatomy": ["lung_left", "lung_right"], "severity": "normal", "assertion": "absent",
             "series": "PA", "codes": [c(RADLEX, None, "consolidation (RID lookup pending)", verified=False)]},
        ],
    },
    {
        "study_id": "ECHO002", "accession": "ACC-HF002-0002", "modality": "US", "encounter": "enc-echo",
        "ordered": "2026-08-10T15:45:00Z", "started": "2026-08-20T13:00:00Z", "reported": "2026-08-20T14:00:00Z",
        "procedure_code": c(SCT, "433236007", "Transthoracic echocardiography", verified=False), "body_site": c(SCT, "80891009", "Heart structure"),
        "description": "TRANSTHORACIC ECHO COMPLETE",
        "reason": "Exertional dyspnea, LVH on ECG; assess LV structure/function and filling pressures",
        "series": [
            {"key": "PLAX", "modality": "US", "description": "PLAX 2D", "frames": 12},
            {"key": "PSAX", "modality": "US", "description": "PSAX mid-papillary 2D", "frames": 12},
            {"key": "A4C", "modality": "US", "description": "A4C 2D", "frames": 12},
            {"key": "A2C", "modality": "US", "description": "A2C 2D", "frames": 12},
            {"key": "SC_IVC", "modality": "US", "description": "Subcostal IVC", "frames": 6},
        ],
        "report": {
            "findings": ("LV: normal cavity size (LVIDd 4.4 cm), concentric hypertrophy (IVSd 1.3 cm, LVPWd 1.2 cm, RWT 0.55, LVMI 99 g/m2). "
                         "LVEF 60% (biplane); GLS -17%. No regional wall-motion abnormality.\n"
                         "Diastolic function: grade I (impaired relaxation); E/A 0.89, septal e' 7, lateral e' 10 cm/s, average E/e' 10; "
                         "resting LA pressure not elevated.\nLA: mildly to moderately dilated (LAVI 38 mL/m2).\n"
                         "RV: normal size and function (TAPSE 21 mm). TR velocity 2.6 m/s, RVSP 30 mmHg (RAP 3).\n"
                         "Valves: trace MR and TR; no stenosis.\nIVC 1.6 cm with > 50% collapse. No pericardial effusion."),
            "impression": ("1. Normal LV size with concentric LV hypertrophy; LVEF 60%.\n"
                           "2. Grade I diastolic dysfunction with mild-moderate LA enlargement; resting filling pressures not elevated.\n"
                           "3. Normal RV function; no echocardiographic evidence of pulmonary hypertension at rest.\n"
                           "4. H2FPEF 5 / HFA-PEFF 4 (intermediate): consider diastolic stress testing.")},
        "findings": [
            {"id": "echo_lvef", "concept": "lv_ejection_fraction", "anatomy": ["heart.left_ventricle"], "severity": "normal", "assertion": "present",
             "series": "A4C", "quantity": (60, "%", "%"), "method": "Biplane method of disks",
             "codes": [c(LOINC, "18043-0", "Left ventricular Ejection fraction by US")]},
            {"id": "echo_lvh", "concept": "concentric_lv_hypertrophy", "anatomy": ["heart.left_ventricle"], "severity": "mild", "assertion": "present",
             "series": "PLAX", "quantity": (99, "g/m2", "g/m2"), "value": {"IVSd_cm": 1.3, "LVPWd_cm": 1.2, "LVIDd_cm": 4.4, "RWT": 0.55, "LV_mass_g": 203},
             "codes": [c(SCT, "55827005", "Left ventricular hypertrophy", verified=False)]},
            {"id": "echo_gls", "concept": "lv_global_longitudinal_strain", "anatomy": ["heart.left_ventricle"], "severity": "mild", "assertion": "present",
             "series": "A4C", "quantity": (-17, "%", "%"), "codes": [c(LOCAL, "lv_gls", "LV global longitudinal strain", verified=False)]},
            {"id": "echo_la", "concept": "left_atrial_enlargement", "anatomy": ["heart.left_atrium"], "severity": "mild", "assertion": "present",
             "series": "A4C", "quantity": (38, "mL/m2", "mL/m2"), "codes": [c(LOCAL, "lavi", "Left atrial volume index (map to LOINC/DICOM CID 12200)", verified=False)]},
            {"id": "echo_diastolic", "concept": "diastolic_dysfunction", "anatomy": ["heart.left_ventricle", "heart.left_atrium"], "severity": "mild",
             "assertion": "present", "series": "A4C",
             "value": {"grade": "I", "E_cm_s": 85, "A_cm_s": 95, "E_over_A": 0.89, "DT_ms": 228, "septal_e_prime": 7, "lateral_e_prime": 10,
                       "E_over_e_prime": 10, "resting_LAP": "not elevated"},
             "codes": [c(LOCAL, "lv_diastolic_dysfunction", "LV diastolic dysfunction", verified=False)]},
            {"id": "echo_tr", "concept": "tricuspid_regurgitation_peak_velocity", "anatomy": ["pulmonary_arteries", "heart.right_ventricle"],
             "severity": "normal", "assertion": "present", "series": "A4C", "quantity": (2.6, "m/s", "m/s"), "value": {"RVSP_mmHg": 30, "RAP_mmHg": 3},
             "codes": [c(LOCAL, "tr_vmax", "Tricuspid regurgitation peak velocity", verified=False)]},
            {"id": "echo_rv", "concept": "rv_systolic_dysfunction", "anatomy": ["heart.right_ventricle"], "severity": "normal", "assertion": "absent",
             "series": "A4C", "value": {"TAPSE_mm": 21}, "codes": [c(LOCAL, "rv_dysfunction", "RV systolic dysfunction", verified=False)]},
            {"id": "echo_ivc", "concept": "ivc_plethora", "anatomy": ["heart.right_atrium"], "severity": "normal", "assertion": "absent",
             "series": "SC_IVC", "value": {"IVC_cm": 1.6, "collapse": ">50%", "est_RAP_mmHg": 3},
             "codes": [c(LOCAL, "ivc_plethoric", "Plethoric IVC", verified=False)]},
        ],
    },
    {
        "study_id": "CT002", "accession": "ACC-HF002-0003", "modality": "CT", "encounter": "enc-ccta",
        "ordered": "2026-08-20T15:50:00Z", "started": "2026-08-27T13:40:00Z", "reported": "2026-08-27T16:00:00Z",
        "procedure_code": c(LOINC, None, "CT angiography heart/coronary arteries W contrast IV (LOINC lookup pending)", verified=False),
        "body_site": c(SCT, "41801008", "Coronary artery structure"),
        "description": "CTA CORONARY ARTERIES",
        "reason": "Exertional dyspnea in a woman with diabetes and hypertension; exclude obstructive CAD",
        "series": [
            {"key": "AX_CCTA", "modality": "CT", "description": "CCTA 2.0mm axial"},
            {"key": "AX_LUNG", "modality": "CT", "description": "Lung kernel 2.0mm axial (full FOV)"},
            {"key": "SEG_AI", "modality": "SEG", "description": "AI segmentation: lungs, heart, LV myocardium, left atrium (UNREVIEWED)", "derived": True},
        ],
        "report": {
            "findings": ("Coronary calcium score (Agatston) 42, all in the LAD (MESA 62nd percentile). Left main normal. LAD: mild (25-49%) partially "
                         "calcified plaque in the proximal segment, no high-risk features. LCx and RCA without plaque. CAD-RADS 2.\n"
                         "Heart: concentric LV wall thickening (basal septum 13 mm); LA enlarged; no pericardial effusion. Main PA 2.6 cm.\n"
                         "Extracardiac: lungs clear; no pleural effusion. Diffuse hepatic steatosis (liver 38 HU, spleen 52 HU)."),
            "impression": ("1. Mild non-obstructive CAD (proximal LAD 25-49%); CAD-RADS 2. CAC 42.\n"
                           "2. Concentric LV wall thickening and LA enlargement, consistent with echo.\n"
                           "3. No pleural effusion; normal main PA caliber.\n4. Hepatic steatosis.")},
        "findings": [
            {"id": "ct_cac", "concept": "coronary_artery_calcium_score", "anatomy": ["coronary_arteries"], "severity": "mild", "assertion": "present",
             "series": "AX_CCTA", "quantity": (42, "Agatston", "{Agatston'U}"), "value": {"vessels": ["LAD"], "MESA_percentile": 62},
             "codes": [c(LOCAL, "cac_agatston", "Coronary artery calcium score (Agatston) - map to LOINC", verified=False)]},
            {"id": "ct_lad_plaque", "concept": "coronary_stenosis", "anatomy": ["coronary_arteries"], "severity": "mild", "assertion": "present",
             "series": "AX_CCTA", "value": {"segment": "proximal LAD", "stenosis": "25-49%", "plaque": "partially calcified", "CAD_RADS": "2", "high_risk_features": "none"},
             "codes": [c(SCT, "53741008", "Coronary arteriosclerosis"), c(LOCAL, "cad_rads_2", "CAD-RADS 2 (mild stenosis 25-49%)", verified=False)]},
            {"id": "ct_lvh", "concept": "lv_wall_thickening", "anatomy": ["heart.left_ventricle"], "severity": "mild", "assertion": "present",
             "series": "AX_CCTA", "quantity": (13, "mm", "mm"), "mesh_asset_id": "HF002_CT002_lv_myocardium_v1",
             "codes": [c(SCT, "55827005", "Left ventricular hypertrophy", verified=False)]},
            {"id": "ct_la", "concept": "left_atrial_enlargement", "anatomy": ["heart.left_atrium"], "severity": "mild", "assertion": "present",
             "series": "AX_CCTA", "mesh_asset_id": "HF002_CT002_left_atrium_v1",
             "codes": [c(LOCAL, "la_enlargement", "Left atrial enlargement", verified=False)]},
            {"id": "ct_no_effusion", "concept": "pleural_effusion", "anatomy": ["pleural_space_right", "pleural_space_left"], "severity": "normal",
             "assertion": "absent", "series": "AX_CCTA", "codes": [c(SCT, "60046008", "Pleural effusion"), c(RADLEX, "RID34539", "pleural effusion")]},
            {"id": "ct_pa", "concept": "main_pulmonary_artery_diameter", "anatomy": ["pulmonary_arteries"], "severity": "normal", "assertion": "present",
             "series": "AX_CCTA", "quantity": (2.6, "cm", "cm"), "codes": [c(LOCAL, "mpa_diameter", "Main pulmonary artery diameter", verified=False)]},
            {"id": "ct_steatosis", "concept": "hepatic_steatosis", "anatomy": ["liver"], "severity": "mild", "assertion": "present", "series": "AX_CCTA",
             "incidental": True, "value": {"liver_HU": 38, "spleen_HU": 52}, "codes": [c(SCT, "197321007", "Steatosis of liver", verified=False)]},
        ],
        "meshes": [
            {"asset_id": "HF002_CT002_lung_left_v1", "anatomy": "lung_left"},
            {"asset_id": "HF002_CT002_lung_right_v1", "anatomy": "lung_right"},
            {"asset_id": "HF002_CT002_heart_v1", "anatomy": "heart"},
            {"asset_id": "HF002_CT002_left_ventricle_v1", "anatomy": "heart.left_ventricle"},
            {"asset_id": "HF002_CT002_left_atrium_v1", "anatomy": "heart.left_atrium"},
            {"asset_id": "HF002_CT002_lv_myocardium_v1", "anatomy": "heart.left_ventricle", "label": "lv_myocardium"},
        ],
    },
]

# ---------------------------------------------------------------- report-only procedures (no images)
PROCEDURES = [
    {
        "id": "STRESS002", "encounter": "enc-stress", "started": "2026-09-03T13:15:00Z", "ended": "2026-09-03T14:15:00Z",
        "reported": "2026-09-03T14:30:00Z", "category": "CUS", "source_type": "stress_echo_report",
        "code": c(SCT, None, "Diastolic stress echocardiography, supine bicycle (code lookup pending)", verified=False),
        "description": "DIASTOLIC STRESS ECHOCARDIOGRAM (SUPINE BICYCLE)",
        "reason": "Exertional dyspnea with preserved EF; intermediate H2FPEF (5) and HFA-PEFF (4)",
        "conclusion": ("Abnormal diastolic stress test: dyspnea reproduced at 50 W with peak average E/e' 17.1 (>= 15) and TR velocity 3.4 m/s. "
                       "No inducible wall-motion abnormality. Findings support exercise-induced elevation of LV filling pressure (HFpEF)."),
        "findings": [
            {"id": "stress_workload", "concept": "peak_workload", "anatomy": ["heart"], "severity": "moderate", "assertion": "present",
             "quantity": (50, "W", "W"), "condition": "Peak exercise, 6 min supine bicycle; stopped for dyspnea", "value": {"peak_HR": 118, "peak_BP": "186/90"},
             "codes": [c(LOCAL, "stress_peak_workload", "Peak exercise workload", verified=False)]},
            {"id": "stress_ee_rest", "concept": "average_E_over_e_prime", "anatomy": ["heart.left_ventricle", "heart.left_atrium"], "severity": "normal",
             "assertion": "present", "quantity": (10, "ratio", "1"), "condition": "Rest", "value": {"E_cm_s": 85, "septal_e_prime": 7, "lateral_e_prime": 10},
             "codes": [c(LOCAL, "avg_e_over_e_prime", "Average mitral E/e' ratio", verified=False)]},
            {"id": "stress_ee_peak", "concept": "average_E_over_e_prime", "anatomy": ["heart.left_ventricle", "heart.left_atrium"], "severity": "moderate",
             "assertion": "present", "quantity": (17.1, "ratio", "1"), "condition": "Peak exercise 50 W",
             "value": {"E_cm_s": 120, "septal_e_prime": 6, "lateral_e_prime": 8},
             "codes": [c(LOCAL, "avg_e_over_e_prime", "Average mitral E/e' ratio", verified=False)]},
            {"id": "stress_tr_peak", "concept": "tricuspid_regurgitation_peak_velocity", "anatomy": ["pulmonary_arteries", "heart.right_ventricle"],
             "severity": "mild", "assertion": "present", "quantity": (3.4, "m/s", "m/s"), "condition": "Peak exercise 50 W",
             "value": {"est_PASP_mmHg": 51, "assumed_RAP_mmHg": 5}, "codes": [c(LOCAL, "tr_vmax", "Tricuspid regurgitation peak velocity", verified=False)]},
            {"id": "stress_no_wma", "concept": "inducible_wall_motion_abnormality", "anatomy": ["heart.left_ventricle", "coronary_arteries"],
             "severity": "normal", "assertion": "absent", "condition": "Peak exercise 50 W",
             "codes": [c(LOCAL, "inducible_wma", "Inducible regional wall-motion abnormality", verified=False)]},
        ],
    },
    {
        "id": "RHC002", "encounter": "enc-rhc", "started": "2026-09-17T13:00:00Z", "ended": "2026-09-17T14:30:00Z",
        "reported": "2026-09-17T15:30:00Z", "category": "CTH", "source_type": "cath_report",
        "code": c(SCT, "40403005", "Right heart cardiac catheterization", verified=False),
        "description": "RIGHT HEART CATHETERIZATION WITH SUPINE BICYCLE EXERCISE",
        "reason": "Abnormal diastolic stress echo with borderline TR velocity and obesity; confirm HFpEF and characterize pulmonary hemodynamics",
        "conclusion": ("Normal resting hemodynamics (RA 6, mPAP 21, PCWP 14 mmHg, CI 2.5, PVR 1.3 WU). With 50 W supine exercise PCWP rose to 29 mmHg "
                       "(PCWP/CO slope 5.4 mmHg/L/min) and mPAP to 42 mmHg (mPAP/CO slope 7.5): HFpEF confirmed, with exercise-induced "
                       "post-capillary pulmonary hypertension and no pre-capillary component."),
        "findings": [
            {"id": "rhc_ra_rest", "concept": "right_atrial_pressure", "anatomy": ["heart.right_atrium"], "severity": "normal", "assertion": "present",
             "quantity": (6, "mmHg", "mm[Hg]"), "condition": "Rest, end-expiration", "codes": [c(LOCAL, "ra_mean", "Right atrial mean pressure", verified=False)]},
            {"id": "rhc_mpap_rest", "concept": "mean_pulmonary_artery_pressure", "anatomy": ["pulmonary_arteries"], "severity": "normal", "assertion": "present",
             "quantity": (21, "mmHg", "mm[Hg]"), "condition": "Rest, end-expiration", "value": {"PA_systolic": 32, "PA_diastolic": 14},
             "codes": [c(LOCAL, "mpap", "Mean pulmonary artery pressure", verified=False)]},
            {"id": "rhc_pcwp_rest", "concept": "pulmonary_capillary_wedge_pressure", "anatomy": ["heart.left_atrium"], "severity": "normal", "assertion": "present",
             "quantity": (14, "mmHg", "mm[Hg]"), "condition": "Rest, end-expiration", "codes": [c(LOCAL, "pcwp", "Pulmonary capillary wedge pressure", verified=False)]},
            {"id": "rhc_co_rest", "concept": "cardiac_output", "anatomy": ["heart"], "severity": "normal", "assertion": "present",
             "quantity": (5.2, "L/min", "L/min"), "condition": "Rest (direct Fick)", "value": {"CI_L_min_m2": 2.5, "PA_sat_pct": 72},
             "codes": [c(LOCAL, "cardiac_output", "Cardiac output", verified=False)]},
            {"id": "rhc_pvr", "concept": "pulmonary_vascular_resistance", "anatomy": ["pulmonary_arteries"], "severity": "normal", "assertion": "present",
             "quantity": (1.3, "WU", "[wood'U]"), "condition": "Rest", "codes": [c(LOCAL, "pvr", "Pulmonary vascular resistance", verified=False)]},
            {"id": "rhc_ra_peak", "concept": "right_atrial_pressure", "anatomy": ["heart.right_atrium"], "severity": "mild", "assertion": "present",
             "quantity": (14, "mmHg", "mm[Hg]"), "condition": "Peak exercise 50 W, end-expiration", "codes": [c(LOCAL, "ra_mean", "Right atrial mean pressure", verified=False)]},
            {"id": "rhc_mpap_peak", "concept": "mean_pulmonary_artery_pressure", "anatomy": ["pulmonary_arteries"], "severity": "moderate", "assertion": "present",
             "quantity": (42, "mmHg", "mm[Hg]"), "condition": "Peak exercise 50 W, end-expiration", "value": {"PA_systolic": 58, "PA_diastolic": 30},
             "codes": [c(LOCAL, "mpap", "Mean pulmonary artery pressure", verified=False)]},
            {"id": "rhc_pcwp_peak", "concept": "pulmonary_capillary_wedge_pressure", "anatomy": ["heart.left_atrium", "heart.left_ventricle"], "severity": "severe",
             "assertion": "present", "quantity": (29, "mmHg", "mm[Hg]"), "condition": "Peak exercise 50 W, end-expiration (diagnostic threshold >= 25)",
             "value": {"v_wave_mmHg": 38}, "codes": [c(LOCAL, "pcwp", "Pulmonary capillary wedge pressure", verified=False)]},
            {"id": "rhc_co_peak", "concept": "cardiac_output", "anatomy": ["heart"], "severity": "normal", "assertion": "present",
             "quantity": (8.0, "L/min", "L/min"), "condition": "Peak exercise 50 W (direct Fick)", "value": {"PA_sat_pct": 48, "HR": 116},
             "codes": [c(LOCAL, "cardiac_output", "Cardiac output", verified=False)]},
            {"id": "rhc_pcwp_co_slope", "concept": "pcwp_cardiac_output_slope", "anatomy": ["heart.left_ventricle", "heart.left_atrium"], "severity": "severe",
             "assertion": "present", "quantity": (5.4, "mmHg/(L/min)", "mm[Hg]/(L/min)"), "condition": "Rest to peak (abnormal > 2)",
             "codes": [c(LOCAL, "pcwp_co_slope", "PCWP/cardiac output slope", verified=False)]},
            {"id": "rhc_mpap_co_slope", "concept": "mpap_cardiac_output_slope", "anatomy": ["pulmonary_arteries"], "severity": "moderate",
             "assertion": "present", "quantity": (7.5, "mmHg/(L/min)", "mm[Hg]/(L/min)"), "condition": "Rest to peak (abnormal > 3)",
             "codes": [c(LOCAL, "mpap_co_slope", "mPAP/cardiac output slope", verified=False)]},
        ],
    },
]

# ---------------------------------------------------------------- notes (full text in hf002_docs.py)
from cases.hf002_docs import NOTES, REPORTS, PRACTITIONERS, INSTITUTION, HDR  # noqa: E402

ORDERS = [
    {"id": "order_stress", "enc": "enc-cards-1", "t": "2026-08-20T15:50:00Z", "status": "completed", "intent": "order", "requester": "pr-raman",
     "code": c(SCT, None, "Diastolic stress echocardiography", verified=False), "text": "Diastolic (supine bicycle) stress echocardiography",
     "reason_ids": ["echo_diastolic", "exam_nyha_cards1"]},
    {"id": "order_rhc", "enc": "enc-cards-2", "t": "2026-09-03T15:35:00Z", "status": "completed", "intent": "order", "requester": "pr-raman",
     "code": c(SCT, "40403005", "Right heart cardiac catheterization", verified=False), "text": "Right heart catheterization with supine bicycle exercise",
     "reason_ids": ["stress_ee_peak", "stress_tr_peak"]},
    {"id": "order_bmp", "enc": "enc-cards-3", "t": "2026-11-19T15:40:00Z", "status": "active", "intent": "order", "requester": "pr-raman",
     "code": c(LOINC, "51990-0", "Basic metabolic panel - Blood", verified=False), "text": "BMP at 1 and 4 weeks (MRA started)", "reason_ids": ["lab_k_v3"]},
    {"id": "order_exercise", "enc": "enc-cards-3", "t": "2026-11-19T15:40:00Z", "status": "active", "intent": "order", "requester": "pr-raman",
     "code": c(SCT, None, "Supervised exercise training", verified=False), "text": "Supervised exercise training program (12 weeks)",
     "reason_ids": ["rhc_pcwp_peak", "exam_nyha_v3"]},
]
AGENT_PROPOSALS = [
    {"id": "draft_sleep", "enc": "enc-rhc", "t": "2026-09-17T16:45:00Z", "text": "Sleep medicine: CPAP adherence download and pressure review - proposed",
     "reason_ids": ["rhc_mpap_peak"]},
    {"id": "draft_fib4", "enc": "enc-cards-2", "t": "2026-09-03T15:30:00Z", "text": "Hepatic steatosis: FIB-4 and hepatology/PCP follow-up - proposed",
     "reason_ids": ["ct_steatosis", "lab_alt_annual", "lab_ast_annual"]},
]

# ---------------------------------------------------------------- clinical questions
QUESTIONS = [
    {"id": "q_dyspnea", "question": "What is causing her exertional dyspnea?", "anatomy": ["heart", "lung_left", "lung_right"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "unresolved", "T2": "partially_resolved", "T3": "partially_resolved", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T1": ["exam_lung_v1", "lab_ntprobnp_v1", "cxr_no_edema", "cxr_cardiomegaly", "ecg_v1"],
                  "T2": ["echo_lvef", "echo_lvh", "echo_la", "echo_diastolic", "ct_lad_plaque"],
                  "T3": ["echo_lvef", "stress_ee_peak", "stress_tr_peak", "stress_no_wma"],
                  "T4": ["rhc_pcwp_rest", "rhc_pcwp_peak", "rhc_pcwp_co_slope"]},
     "suggested": {"T1": [("Transthoracic echocardiography", "Exertional dyspnea, LVH on ECG; NT-proBNP 168 is unreliable with BMI 35")],
                   "T2": [("Diastolic (exercise) stress echocardiography", "H2FPEF 5 / HFA-PEFF 4: intermediate probability; resting LA pressure normal")],
                   "T3": [("Invasive exercise hemodynamics (RHC)", "Peak E/e' 17.1 abnormal but TR 3.4 m/s borderline and obesity confounds symptoms")]}},
    {"id": "q_lv", "question": "What are LV structure and systolic function?", "anatomy": ["heart.left_ventricle"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "unresolved", "T2": "characterized", "T3": "characterized", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T1": ["ecg_v1", "cxr_cardiomegaly"], "T2": ["echo_lvef", "echo_lvh", "echo_gls", "ct_lvh"]}},
    {"id": "q_cad", "question": "Is obstructive coronary disease contributing?", "anatomy": ["coronary_arteries"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "unresolved", "T2": "characterized", "T3": "characterized", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T2": ["ct_cac", "ct_lad_plaque"], "T3": ["ct_cac", "ct_lad_plaque", "stress_no_wma"]},
     "suggested": {"T1": [("Coronary CTA", "Exertional dyspnea may be an anginal equivalent in a woman with diabetes and hypertension")],
                   "T2": [("Intensify statin (atorvastatin 40 mg)", "Non-obstructive CAD (CAD-RADS 2) with diabetes; LDL 92")]}},
    {"id": "q_filling", "question": "Are LV filling pressures elevated at rest or with exercise?", "anatomy": ["heart.left_ventricle", "heart.left_atrium"],
     "priority": "high",
     "status": {"T0": "not_applicable", "T1": "unresolved", "T2": "partially_resolved", "T3": "partially_resolved", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T2": ["echo_diastolic", "echo_la"], "T3": ["echo_diastolic", "stress_ee_rest", "stress_ee_peak"],
                  "T4": ["rhc_pcwp_rest", "rhc_pcwp_peak", "rhc_pcwp_co_slope"]}},
    {"id": "q_ph", "question": "Is there pulmonary hypertension or pulmonary vascular disease?", "anatomy": ["pulmonary_arteries", "heart.right_ventricle"],
     "priority": "medium",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "partially_resolved", "T3": "partially_resolved", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T2": ["echo_tr", "echo_rv", "ct_pa"], "T3": ["echo_tr", "stress_tr_peak"], "T4": ["rhc_mpap_rest", "rhc_pvr", "rhc_mpap_peak", "rhc_mpap_co_slope"]}},
    {"id": "q_volume", "question": "Is she congested at rest (is a loop diuretic needed)?", "anatomy": ["lower_extremities", "lung_left", "lung_right"],
     "priority": "medium",
     "status": {"T0": "not_applicable", "T1": "unresolved", "T2": "characterized", "T3": "characterized", "T4": "characterized", "T5": "characterized"},
     "evidence": {"T1": ["exam_edema_v1", "exam_jvp_v1", "cxr_no_edema", "cxr_no_effusion"], "T2": ["echo_ivc", "cxr_no_edema", "ct_no_effusion"],
                  "T4": ["rhc_ra_rest", "rhc_pcwp_rest", "echo_ivc"], "T5": ["exam_edema_v3", "vital_weight_v3"]}},
    {"id": "q_treatment", "question": "Which therapies target her HFpEF phenotype?", "anatomy": ["heart"], "priority": "high",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "not_applicable", "T3": "not_applicable", "T4": "partially_resolved", "T5": "characterized"},
     "evidence": {"T4": ["rx_empagliflozin", "rx_sema025", "rhc_pcwp_peak"], "T5": ["rx_empagliflozin", "rx_sema05", "rx_spironolactone", "vital_weight_v3",
                                                                                     "lab_ntprobnp_v3", "exam_nyha_v3"]},
     "suggested": {"T4": [("SGLT2 inhibitor", "HFpEF (EMPEROR-Preserved, DELIVER); also T2DM with albuminuria"),
                          ("GLP-1 receptor agonist (semaglutide)", "Obesity-phenotype HFpEF with T2DM (STEP-HFpEF DM)"),
                          ("Supervised exercise training", "Improves exercise capacity in HFpEF")],
                   "T5": [("Mineralocorticoid receptor antagonist (spironolactone)", "TOPCAT (Americas); K 4.4, eGFR 59"),
                          ("BMP at 1 and 4 weeks", "MRA started")]}},
    {"id": "q_liver", "question": "Incidental hepatic steatosis: what follow-up?", "anatomy": ["liver"], "priority": "low",
     "status": {"T0": "not_applicable", "T1": "not_applicable", "T2": "partially_resolved", "T3": "partially_resolved", "T4": "partially_resolved", "T5": "characterized"},
     "evidence": {"T2": ["ct_steatosis", "lab_alt_annual", "lab_ast_annual"], "T5": ["ct_steatosis", "lab_alt_v3", "lab_ast_v3", "vital_weight_v3"]},
     "suggested": {"T2": [("Calculate FIB-4", "Steatosis on CT; ALT 48, AST 36")]}},
]

TIMEPOINTS = [
    {"label": "T0", "asOf": "2026-03-10T14:10:00Z", "scene": "Annual visit: cardiometabolic risk factors, no dyspnea"},
    {"label": "T1", "asOf": "2026-08-10T15:45:00Z", "scene": "PCP: exertional dyspnea; CXR without edema, NT-proBNP 168"},
    {"label": "T2", "asOf": "2026-08-27T16:00:00Z", "scene": "Resting echo and coronary CTA: preserved EF, LVH, LA enlargement, non-obstructive CAD"},
    {"label": "T3", "asOf": "2026-09-03T15:40:00Z", "scene": "Diastolic stress echo abnormal; referred for exercise RHC"},
    {"label": "T4", "asOf": "2026-09-17T17:00:00Z", "scene": "Exercise RHC confirms HFpEF; SGLT2i and GLP-1 RA started"},
    {"label": "T5", "asOf": "2026-11-19T15:45:00Z", "scene": "Follow-up: symptoms and weight improved; MRA added"},
]

ORGANS = {
    "T0": {"heart": ("unknown", "unknown"), "lung_left": ("normal", "stable"), "lung_right": ("normal", "stable"),
           "kidneys": ("mild", "stable"), "liver": ("unknown", "unknown"), "lower_extremities": ("normal", "stable")},
    "T1": {"heart": ("mild", "unknown"), "heart.left_ventricle": ("unknown", "unknown"), "lung_left": ("normal", "stable"),
           "lung_right": ("normal", "stable"), "kidneys": ("mild", "stable"), "liver": ("unknown", "unknown"), "lower_extremities": ("mild", "unknown")},
    "T2": {"heart": ("mild", "unknown"), "heart.left_ventricle": ("mild", "unknown"), "heart.left_atrium": ("mild", "unknown"),
           "coronary_arteries": ("mild", "unknown"), "pulmonary_arteries": ("normal", "unknown"), "lung_left": ("normal", "stable"),
           "lung_right": ("normal", "stable"), "kidneys": ("mild", "stable"), "liver": ("mild", "unknown"), "lower_extremities": ("mild", "stable")},
    "T3": {"heart": ("mild", "stable"), "heart.left_ventricle": ("moderate", "unknown"), "heart.left_atrium": ("mild", "stable"),
           "coronary_arteries": ("mild", "stable"), "pulmonary_arteries": ("mild", "unknown"), "lung_left": ("normal", "stable"),
           "lung_right": ("normal", "stable"), "kidneys": ("mild", "stable"), "liver": ("mild", "stable"), "lower_extremities": ("mild", "stable")},
    "T4": {"heart": ("moderate", "stable"), "heart.left_ventricle": ("moderate", "stable"), "heart.left_atrium": ("moderate", "unknown"),
           "heart.right_atrium": ("normal", "stable"), "coronary_arteries": ("mild", "stable"), "pulmonary_arteries": ("mild", "stable"),
           "lung_left": ("normal", "stable"), "lung_right": ("normal", "stable"), "kidneys": ("mild", "stable"), "liver": ("mild", "stable"),
           "lower_extremities": ("mild", "stable")},
    "T5": {"heart": ("moderate", "improving"), "heart.left_ventricle": ("moderate", "improving"), "heart.left_atrium": ("moderate", "stable"),
           "heart.right_atrium": ("normal", "stable"), "coronary_arteries": ("mild", "stable"), "pulmonary_arteries": ("mild", "stable"),
           "lung_left": ("normal", "stable"), "lung_right": ("normal", "stable"), "kidneys": ("mild", "improving"), "liver": ("mild", "improving"),
           "lower_extremities": ("normal", "improving")},
}
ORGAN_NOTES = {L: {"heart.left_ventricle": "Severity reflects exercise hemodynamics; resting echo and resting RHC are normal."} for L in ("T4", "T5")}

AGENT_EXAMPLE_LABEL = "T4"
AGENT_EXAMPLE = {
    "question": "Does she have HFpEF, and what should we start?",
    "response": {
        "assessment": ("Yes. Resting studies were non-diagnostic (LVEF 60%, concentric LVH, LAVI 38, grade I diastolic dysfunction, NT-proBNP 168 "
                       "with BMI 35; H2FPEF 5, HFA-PEFF 4). Diastolic stress echo was abnormal (peak E/e' 17.1) and exercise RHC confirms HFpEF: "
                       "PCWP 14 -> 29 mmHg at 50 W, PCWP/CO slope 5.4, with normal resting PVR (1.3 WU). Coronary CTA shows only mild "
                       "non-obstructive CAD and stress echo had no ischemia. She is euvolemic at rest (RA 6), so no loop diuretic is needed."),
        "evidence_ids": ["echo_lvef", "echo_lvh", "echo_la", "lab_ntprobnp_v1", "stress_ee_peak", "rhc_pcwp_rest", "rhc_pcwp_peak",
                         "rhc_pcwp_co_slope", "rhc_pvr", "rhc_ra_rest", "ct_lad_plaque", "stress_no_wma"],
        "resolved_questions": ["q_dyspnea", "q_filling", "q_ph", "q_cad"],
        "remaining_questions": [
            {"question_id": "q_treatment", "question": "Will SGLT2i + GLP-1 RA improve symptoms and weight; when to add an MRA?", "priority": "high"},
            {"question_id": "q_liver", "question": "Follow-up of hepatic steatosis", "priority": "low"},
        ],
        "suggested_actions": [
            {"action": "Start empagliflozin 10 mg daily", "rationale": "HFpEF (EMPEROR-Preserved); T2DM with albuminuria", "requires_clinician_review": True},
            {"action": "Start semaglutide 0.25 mg weekly with monthly escalation", "rationale": "Obesity-phenotype HFpEF with T2DM (STEP-HFpEF DM)", "requires_clinician_review": True},
            {"action": "Supervised exercise training; reinforce CPAP adherence", "rationale": "Exercise-induced hemodynamic phenotype; OSA", "requires_clinician_review": True},
        ],
        "visual_commands": [
            {"action": "set_timepoint", "timepoint": "2026-09-17T17:00:00Z"},
            {"action": "show_relationships", "anatomyIds": ["heart.left_ventricle", "heart.left_atrium", "pulmonary_arteries"]},
            {"action": "open_study", "studyId": "CT002", "evidenceIds": ["ct_lvh", "ct_la"]},
        ],
    },
}

# ---------------------------------------------------------------- phantom + generator profiles (imaging/*.py)
PHANTOM = {
    # local heart frame (l: base->apex, p: LV->RV, q: anterior); LV cavity 44 mm, wall 13 mm (concentric LVH); LA moderately enlarged
    "LV": ((6, -13, 0), (52, 22, 23)), "RV": ((-2, 30, 6), (44, 14, 32)),
    "LA": ((-62, -8, -14), (23, 25, 24)), "RA": ((-52, 30, 6), (22, 21, 25)),
    "LV_WALL": 13.0, "PA_R": 13, "CAC": ((3,), ()), "CAC_R": 1.6, "NO_NODULE": True, "NO_NODES": True,
    "FAT_MM": 28.0, "BREASTS": True, "LIVER_HU": 38.0, "RNG_SEED": 1959,
    "STATES": {
        "erect_euvolemic": dict(posture="erect", eff_ml={"R": 0, "L": 0}, edema=0.0, ceph=1.0, atel_mm=0, contrast=False),
        "ccta_supine": dict(posture="supine", eff_ml={"R": 0, "L": 0}, edema=0.0, ceph=1.0, atel_mm=0, contrast=True, phase="coronary"),
    },
}
CXR_STATE = "erect_euvolemic"
CXR_FOV_Y = 190                    # lateral view: room for anterior soft tissue (breasts, obesity)
CT_PROFILE = {
    "state": "ccta_supine", "contrast_ml": 80,
    "labels": ["lung_right", "lung_left", "heart", "heart.left_ventricle", "lv_myocardium", "heart.left_atrium"],
    "seg_specs": [("lung_right", "3341006", "Right lung", "123037004", "Anatomical Structure"),
                  ("lung_left", "44029006", "Left lung", "123037004", "Anatomical Structure"),
                  ("heart", "80891009", "Heart", "123037004", "Anatomical Structure"),
                  ("lv_myocardium", "87878005", "Left ventricle", "123037004", "Anatomical Structure"),
                  ("heart.left_atrium", "82471001", "Left atrium", "123037004", "Anatomical Structure")],
}
ECHO_PROFILE = dict(hr=76, esv_ratio=0.40, wall=12.5, thick=1.8, lv_r_a4c=19, lv_half_plax=22, lv_r_psax=22, mv_half=17,
                    rv_cx=-33, rv_rx=14, la_a4c=(24, 22), la_plax=(22, 19), ivc_mm=16, ivc_collapse=9, effusion=False, keep_septum=True)
