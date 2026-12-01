"""
HF002 full-text documents: imaging and procedure reports, clinical notes.
All people and the institution are fictional. Times shown in Eastern time (EDT = UTC-4 until 1 Nov 2026, EST = UTC-5 after);
FHIR timestamps stay UTC. Numbers must stay consistent with cases/hf002.py (vitals, labs incl. computed eGFR, meds, findings).
"""

INSTITUTION = "Patient4D Synthetic Health System - Columbus, OH"

PRACTITIONERS = [
    {"id": "pr-alvarez", "given": "Maria", "family": "Alvarez", "suffix": "MD", "role": "Internal Medicine (PCP)"},
    {"id": "pr-raman", "given": "Priya", "family": "Raman", "suffix": "MD", "role": "Cardiology - Heart Failure (HFpEF clinic)"},
    {"id": "pr-okafor", "given": "Samuel", "family": "Okafor", "suffix": "MD", "role": "Cardiology - Echocardiography"},
    {"id": "pr-lindqvist", "given": "Erik", "family": "Lindqvist", "suffix": "MD", "role": "Cardiology - Cardiovascular CT"},
    {"id": "pr-marsh", "given": "Elena", "family": "Marsh", "suffix": "MD", "role": "Radiology - Cardiothoracic"},
    {"id": "pr-adeyemi", "given": "Tunde", "family": "Adeyemi", "suffix": "MD", "role": "Cardiology - Invasive Hemodynamics"},
    {"id": "pr-chen", "given": "Lauren", "family": "Chen", "suffix": "RDCS", "role": "Cardiac sonographer"},
    {"id": "pr-torres", "given": "Jamie", "family": "Torres", "suffix": "RN", "role": "Heart failure clinic nurse"},
]

HDR = "Eleanor Bennett | MRN P4D-HF002 | DOB 02/12/1959 (67 y) | Female"

# ======================================================================= IMAGING + PROCEDURE REPORTS
REPORTS = {
"CXR002": {
"title": "XR CHEST 2 VIEWS (PA AND LATERAL)",
"author": "pr-marsh", "ordering": "pr-alvarez",
"meta": [("Accession", "ACC-HF002-0001"), ("Exam date", "08/10/2026 11:00 EDT"), ("Signed", "08/10/2026 11:40 EDT"),
         ("Ordering", "Maria Alvarez, MD (Primary Care)"), ("Location", "Outpatient Imaging - Main Campus")],
"text": """EXAM: XR CHEST 2 VIEWS (PA AND LATERAL)

CLINICAL INDICATION: 67-year-old woman with about 4 months of progressive exertional dyspnea. Hypertension, type 2 diabetes, obesity, OSA. Never smoker. Evaluate for pulmonary congestion or lung disease.

TECHNIQUE: Upright PA and left lateral radiographs of the chest.

COMPARISON: None available.

FINDINGS:
Lines/tubes: None.
Heart and mediastinum: Mild enlargement of the cardiac silhouette, cardiothoracic ratio approximately 0.53. Mediastinal contours are within normal limits. Hila are normal in size.
Lungs: No pulmonary vascular redistribution. No interstitial or alveolar edema; no Kerley B lines. No focal consolidation, mass or suspicious nodule.
Pleura: No pleural effusion; the lateral and posterior costophrenic angles are sharp. No pneumothorax.
Bones/soft tissues: Prominent breast and chest-wall soft tissues related to body habitus, mildly increasing density over the lung bases. Mild thoracic spondylosis.
Upper abdomen: Unremarkable.

IMPRESSION:
1. Mild cardiomegaly.
2. No pulmonary edema, pleural effusion or acute cardiopulmonary process.

Electronically signed by: Elena Marsh, MD - Cardiothoracic Radiology - 08/10/2026 11:40 EDT""",
},
"ECHO002": {
"title": "TRANSTHORACIC ECHOCARDIOGRAM - COMPLETE",
"author": "pr-okafor", "ordering": "pr-alvarez", "performer": "pr-chen",
"meta": [("Accession", "ACC-HF002-0002"), ("Exam date", "08/20/2026 09:00 EDT"), ("Signed", "08/20/2026 10:00 EDT"),
         ("Ordering", "Maria Alvarez, MD"), ("Sonographer", "Lauren Chen, RDCS"), ("Location", "Outpatient Echo Lab")],
"text": """EXAM: TRANSTHORACIC ECHOCARDIOGRAM, COMPLETE (2D, M-mode, spectral and color Doppler, tissue Doppler, strain)

INDICATION: Progressive exertional dyspnea; ECG with LVH by voltage; NT-proBNP 168 pg/mL; CXR with mild cardiomegaly and no edema. Assess LV structure and function, diastolic function and filling pressures.

PATIENT DATA: Height 163 cm | Weight 93.4 kg | BMI 35.2 kg/m2 | BSA 2.06 m2 | BP 136/80 mmHg | HR 76 bpm | Rhythm: sinus
IMAGE QUALITY: Fair (body habitus). No ultrasound enhancing agent required.

MEASUREMENTS                      Value        Reference (female)
LV end-diastolic diameter (LVIDd) 4.4 cm       3.8-5.2
LV end-systolic diameter (LVIDs)  2.8 cm       2.2-3.5
Interventricular septum (IVSd)    1.3 cm       0.6-0.9
Posterior wall (LVPWd)            1.2 cm       0.6-0.9
Relative wall thickness           0.55         <= 0.42
LV mass (linear)                  203 g        67-162
LV mass index                     99 g/m2      43-95
LV EDV (biplane)                  98 mL        46-106
LV ESV (biplane)                  39 mL        14-42
LVEF (biplane method of disks)    60 %         54-74
Global longitudinal strain        -17 %        more negative than -18
LA volume index (biplane)         38 mL/m2     16-34
Aortic root (sinus)               3.1 cm       2.7-3.3
TAPSE                             21 mm        >= 17
RV basal diameter                 3.4 cm       2.5-4.1

DOPPLER                           Value
Mitral E velocity                 85 cm/s
Mitral A velocity                 95 cm/s
E/A ratio                         0.89
E deceleration time               228 ms
Septal e'                         7 cm/s
Lateral e'                        10 cm/s
Average E/e'                      10
TR peak velocity                  2.6 m/s
Estimated RA pressure             3 mmHg
Estimated RVSP                    30 mmHg

FINDINGS:
Left ventricle: Normal cavity size with concentric hypertrophy (IVSd 1.3 cm, LVPWd 1.2 cm, RWT 0.55, LV mass index 99 g/m2). Normal systolic function, LVEF 60% by biplane method of disks; GLS -17% (mildly reduced). No regional wall-motion abnormality. No LV thrombus.
Diastolic function: Grade I (impaired relaxation). E/A 0.89, DT 228 ms, septal e' 7 cm/s, lateral e' 10 cm/s, average E/e' 10. Of the three supportive criteria for elevated LA pressure (average E/e' > 14, TR velocity > 2.8 m/s, LAVI > 34 mL/m2) only LAVI is abnormal: resting LA pressure is not elevated.
Atria: Left atrium mildly to moderately dilated (LAVI 38 mL/m2). Right atrium normal.
Right ventricle: Normal size and systolic function (TAPSE 21 mm).
Mitral valve: Mild annular calcification. Trace mitral regurgitation. No stenosis.
Aortic valve: Trileaflet, mildly thickened. No stenosis or regurgitation.
Tricuspid valve: Trace tricuspid regurgitation; TR velocity 2.6 m/s, estimated RVSP 30 mmHg.
Pulmonic valve: Normal.
Pericardium: No pericardial effusion.
Aorta: Normal root and ascending aorta.
Venous: IVC 1.6 cm with > 50% inspiratory collapse (estimated RA pressure 3 mmHg).

CONCLUSIONS:
1. Normal LV size with concentric LV hypertrophy; normal systolic function, LVEF 60%.
2. Grade I diastolic dysfunction with mild-to-moderate LA enlargement; resting filling pressures not elevated.
3. Normal RV size and function; no echocardiographic evidence of pulmonary hypertension at rest.
4. No significant valvular disease.
5. Structural findings consistent with hypertensive heart disease. HFpEF probability is intermediate (H2FPEF 5; HFA-PEFF 4); resting echo cannot confirm or exclude HFpEF. A diastolic (exercise) stress echocardiogram is suggested.

Electronically signed by: Samuel Okafor, MD - Echocardiography - 08/20/2026 10:00 EDT""",
},
"CT002": {
"title": "CT ANGIOGRAPHY - CORONARY ARTERIES",
"author": "pr-lindqvist", "ordering": "pr-raman",
"meta": [("Accession", "ACC-HF002-0003"), ("Exam date", "08/27/2026 09:40 EDT"), ("Signed", "08/27/2026 12:00 EDT"),
         ("Ordering", "Priya Raman, MD (HFpEF Clinic)"), ("Location", "Heart & Vascular Center - Cardiac CT")],
"text": """EXAM: CT ANGIOGRAPHY OF THE CORONARY ARTERIES WITH CORONARY CALCIUM SCORE

CLINICAL INDICATION: 67-year-old woman with progressive exertional dyspnea (possible anginal equivalent), hypertension, type 2 diabetes, obesity and hyperlipidemia. Echo: LVEF 60%, concentric LVH. Exclude obstructive coronary artery disease.

TECHNIQUE: Non-contrast prospectively ECG-triggered calcium score acquisition followed by prospectively ECG-triggered coronary CT angiography (70-80% R-R) after 80 mL iohexol 350 mgI/mL IV, bolus-tracked in the ascending aorta. Premedication: metoprolol tartrate 50 mg PO (HR 78 -> 61 bpm) and nitroglycerin 0.8 mg SL. Full field-of-view reconstructions for extracardiac review. eGFR 62 mL/min/1.73m2 (08/10/2026).
Dose: DLP 312 mGy-cm (calcium score + CTA). Image quality: good; no significant motion artifact.

COMPARISON: Echocardiogram 08/20/2026 (report). Chest radiograph 08/10/2026.

CORONARY CALCIUM: Agatston score 42 (LAD 42; LM, LCx, RCA 0). MESA percentile approximately 62 for age, sex and race.

CORONARY ARTERIES: Right dominant.
Left main: Normal; no plaque.
LAD: Partially calcified plaque in the proximal segment with mild (25-49%) stenosis. No positive remodeling, low-attenuation plaque, napkin-ring sign or spotty calcification. Mid and distal LAD and diagonals without plaque.
Left circumflex and obtuse marginals: No plaque.
RCA and PDA: No plaque.

CARDIAC: Concentric LV wall thickening, basal septum 13 mm, with normal LV cavity size. Left atrium enlarged. Right heart normal in size. No pericardial effusion. Aortic valve mildly thickened without calcification. Mild mitral annular calcification. No intracardiac thrombus.

EXTRACARDIAC: Main pulmonary artery 2.6 cm (normal). Thoracic aorta normal in caliber. Lungs clear without consolidation, nodule or interstitial thickening. No pleural effusion. Diffuse hepatic steatosis (liver 38 HU vs spleen 52 HU). No acute osseous abnormality.

IMPRESSION:
1. Mild non-obstructive coronary artery disease: partially calcified proximal LAD plaque with 25-49% stenosis, no high-risk plaque features. CAD-RADS 2. Coronary calcium score 42 (62nd percentile). Obstructive CAD is unlikely to explain the patient's dyspnea; preventive therapy is recommended.
2. Concentric LV wall thickening and left atrial enlargement, concordant with echocardiography.
3. No pleural effusion; normal pulmonary artery caliber.
4. Diffuse hepatic steatosis. Clinical correlation and fibrosis risk assessment (e.g. FIB-4) suggested.

Electronically signed by: Erik Lindqvist, MD - Cardiovascular CT - 08/27/2026 12:00 EDT""",
},
"STRESS002": {
"title": "DIASTOLIC STRESS ECHOCARDIOGRAM (SUPINE BICYCLE)",
"author": "pr-okafor", "ordering": "pr-raman", "performer": "pr-chen",
"meta": [("Exam date", "09/03/2026 09:15 EDT"), ("Signed", "09/03/2026 10:30 EDT"), ("Ordering", "Priya Raman, MD (HFpEF Clinic)"),
         ("Sonographer", "Lauren Chen, RDCS"), ("Location", "Outpatient Echo Lab - Stress")],
"text": """EXAM: DIASTOLIC STRESS ECHOCARDIOGRAM - SEMI-SUPINE BICYCLE ERGOMETRY

INDICATION: Exertional dyspnea with LVEF 60% and concentric LVH; resting LA pressure normal; intermediate HFpEF probability (H2FPEF 5, HFA-PEFF 4). Assess exercise diastolic function and inducible ischemia.

PROTOCOL: Semi-supine bicycle starting at 25 W, increasing 25 W every 3 minutes. Total exercise time 6 minutes, peak workload 50 W. Stopped for dyspnea (Borg 7/10) that reproduced her usual symptom. No chest pain, arrhythmia or ST changes.
Medications: usual; no beta-blocker.

HEMODYNAMICS            Rest         Peak (50 W)    Recovery 3 min
Heart rate (bpm)        76           118            90
Blood pressure (mmHg)   140/82       186/90         150/84
SpO2 (%)                97           95             97

DIASTOLIC DOPPLER       Rest         Peak (50 W)
Mitral E (cm/s)         85           120
Septal e' (cm/s)        7            6
Lateral e' (cm/s)       10           8
Average E/e'            10           17.1
TR peak velocity (m/s)  2.6          3.4
Estimated PASP (mmHg)   30           51 (assumed RA 5)

WALL MOTION: Normal at rest. With exercise, all segments became hyperdynamic with a decrease in LV cavity size. No inducible regional wall-motion abnormality.

CONCLUSIONS:
1. Abnormal diastolic stress test. Dyspnea reproduced at a low workload (50 W) with a rise in average E/e' from 10 to 17.1 (>= 15) and failure of e' to augment, indicating exercise-induced elevation of LV filling pressure.
2. Exercise TR velocity 3.4 m/s (borderline for the 3.4 m/s threshold); estimated PASP 51 mmHg at peak.
3. No inducible wall-motion abnormality at the workload achieved (submaximal for ischemia: 77% of age-predicted maximum heart rate).
4. Together with the resting echo (HFA-PEFF 4 + 2 stress points = 6), findings support HFpEF. Given obesity and the borderline TR velocity, invasive exercise hemodynamics would confirm the diagnosis and define the pulmonary hemodynamic phenotype if management depends on it.

Electronically signed by: Samuel Okafor, MD - Echocardiography - 09/03/2026 10:30 EDT""",
},
"RHC002": {
"title": "RIGHT HEART CATHETERIZATION WITH EXERCISE",
"author": "pr-adeyemi", "ordering": "pr-raman",
"meta": [("Procedure date", "09/17/2026 09:00 EDT"), ("Signed", "09/17/2026 11:30 EDT"), ("Ordering", "Priya Raman, MD (HFpEF Clinic)"),
         ("Location", "Cardiac Catheterization Laboratory")],
"text": """PROCEDURE: RIGHT HEART CATHETERIZATION AT REST AND WITH SUPINE BICYCLE EXERCISE (INVASIVE CARDIOPULMONARY HEMODYNAMICS)

INDICATION: Exertional dyspnea (NYHA II) with LVEF 60%, concentric LVH and LA enlargement. Normal resting LA pressure by echo; abnormal diastolic stress echo (peak E/e' 17.1, TR 3.4 m/s). Obesity (BMI 35) may confound symptoms. Confirm or exclude HFpEF and characterize pulmonary hemodynamics.

PROCEDURE DETAILS: Informed consent obtained. Moderate sedation not used (exercise study). Ultrasound-guided right internal jugular venous access with a 7 Fr sheath; 7 Fr balloon-tipped catheter. Right radial arterial line for systemic pressure and arterial saturation. Pressures recorded at end-expiration, zeroed at mid-chest. Cardiac output by direct Fick (measured VO2) at rest and at peak. Supine cycle ergometry from 20 W in 10 W steps every 3 minutes to symptom limitation. No complications; sheath removed with manual hemostasis. Estimated blood loss < 5 mL.

HEMODYNAMICS                     Rest          Peak exercise (50 W)
Heart rate (bpm)                 74            116
Systemic BP (mmHg)               134/78        182/88
Right atrium mean (mmHg)         6             14
RV (mmHg)                        32/7          58/15
PA (mmHg) s/d (mean)             32/14 (21)    58/30 (42)
PCWP mean (mmHg)                 14            29 (v wave 38)
PA saturation (%)                72            48
Arterial saturation (%)          97            95
Cardiac output, Fick (L/min)     5.2           8.0
Cardiac index (L/min/m2)         2.5           3.9
PVR (WU)                         1.3           1.6
Transpulmonary gradient (mmHg)   7             13

Derived exercise indices:
PCWP/CO slope = (29 - 14) / (8.0 - 5.2) = 5.4 mmHg/L/min (abnormal > 2)
mPAP/CO slope = (42 - 21) / (8.0 - 5.2) = 7.5 mmHg/L/min (abnormal > 3)

FINDINGS:
1. Normal resting right- and left-sided filling pressures (RA 6, PCWP 14 mmHg) and normal resting pulmonary pressures (mPAP 21 mmHg) and PVR (1.3 WU). Normal resting cardiac index.
2. Marked exercise-induced rise in PCWP to 29 mmHg at a low workload, with a large v wave, and an abnormal PCWP/CO slope (5.4).
3. Exercise-induced pulmonary hypertension (mPAP/CO slope 7.5) that is post-capillary: PVR remains normal with exercise (1.6 WU).
4. Appropriate rise in cardiac output (chronotropic response 116 bpm).

CONCLUSION: Heart failure with preserved ejection fraction confirmed by invasive exercise hemodynamics (exercise PCWP >= 25 mmHg). Exercise-induced isolated post-capillary pulmonary hypertension; no pre-capillary component. Euvolemic at rest.

Electronically signed by: Tunde Adeyemi, MD - Invasive Hemodynamics - 09/17/2026 11:30 EDT""",
},
}

# ======================================================================= CLINICAL NOTES
NOTES = [
{"id": "note_pcp_annual", "enc": "enc-pcp-annual", "t": "2026-03-10T14:10:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Primary Care - Annual Visit", "author": "pr-alvarez",
 "text": """PRIMARY CARE - ANNUAL VISIT
Date: 03/10/2026 09:30 EDT | Provider: Maria Alvarez, MD

SUBJECTIVE
67-year-old woman for annual follow-up of hypertension, type 2 diabetes, hyperlipidemia, obesity and obstructive sleep apnea. Feels well. Walks her dog 20 minutes daily without dyspnea, chest pain or palpitations. No orthopnea or leg swelling. Home BP readings mostly 140-150/84-90. Uses CPAP nightly (download: 5.8 h/night average, residual AHI 3). Retired school librarian. Never smoker; alcohol rarely. Mother had heart failure in her 80s.

MEDICATIONS
- Losartan 100 mg PO daily
- Metformin 1000 mg PO twice daily
- Atorvastatin 20 mg PO daily
- CPAP nightly

EXAMINATION
BP 146/86 (repeat 144/86) | HR 74 | RR 14 | SpO2 98% RA | T 36.6 C | Wt 93.0 kg | Ht 163 cm | BMI 35.0
Well appearing. JVP not raised. Heart regular, no murmur. Lungs clear. No edema.

DATA (today)
Na 140, K 4.3, Cl 103, CO2 26, BUN 15, Cr 0.98 (eGFR 63), glucose 142. A1c 7.1%. LDL 92 mg/dL. ALT 48, AST 36, albumin 4.1. Hgb 13.0, WBC 6.8, Plt 254. Urine albumin/creatinine 38 mg/g.

ASSESSMENT AND PLAN
1. Hypertension, above goal on maximal-dose ARB. ADD amlodipine 5 mg PO daily. Home BP log; recheck in 3 months. Goal < 130/80.
2. Type 2 diabetes, A1c 7.1% on metformin, with moderately increased albuminuria (UACR 38, A2) and eGFR 63. Continue losartan at maximal dose. Discussed adding an SGLT2 inhibitor for kidney and cardiovascular protection and a GLP-1 receptor agonist for weight and glycemia; she prefers to focus on diet and walking first and revisit at the next visit.
3. Obesity, BMI 35.0. Lifestyle counseling (Mediterranean-style diet, 150 min/week activity). Nutrition referral offered.
4. Hyperlipidemia: LDL 92 on atorvastatin 20 mg. Continue; reassess intensity at next visit.
5. Obstructive sleep apnea: adherent to CPAP, well controlled.
6. Mildly raised ALT with obesity and diabetes: likely metabolic dysfunction-associated steatotic liver disease; repeat liver tests at next visit.
7. Health maintenance: mammogram and colonoscopy up to date. Influenza and RSV vaccines in the fall.

Return in 3 months or sooner as needed.

Maria Alvarez, MD - Internal Medicine"""},

{"id": "note_pcp_v1", "enc": "enc-pcp-dyspnea", "t": "2026-08-10T15:45:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Primary Care - Visit for Exertional Dyspnea", "author": "pr-alvarez",
 "text": """PRIMARY CARE - VISIT FOR EXERTIONAL DYSPNEA
Date: 08/10/2026 10:00 EDT (addended 11:45 EDT with CXR and labs) | Provider: Maria Alvarez, MD

CHIEF COMPLAINT: Shortness of breath with exertion.

HISTORY OF PRESENT ILLNESS
Since about April she has had progressive breathlessness with exertion. She now has to stop after one flight of stairs and walks her dog more slowly; previously no limitation. No dyspnea at rest, orthopnea, PND, chest pain or pressure, palpitations, presyncope, cough, wheeze, fever or hemoptysis. Mild ankle swelling in the evenings since the spring (amlodipine started in March). Weight stable. Adherent to CPAP. No leg pain or recent immobilization.

MEDICATIONS: Losartan 100 mg daily, amlodipine 5 mg daily, metformin 1000 mg BID, atorvastatin 20 mg daily, CPAP.

EXAMINATION
BP 138/82 | HR 82 | RR 18 | SpO2 97% RA at rest, 96% after walking the corridor | T 36.7 C | Wt 93.4 kg | BMI 35.2
JVP about 7 cm H2O, hepatojugular reflux negative. Heart regular, S4 present, no murmur. Lungs clear to auscultation with no crackles, wheeze or dullness. Trace bilateral ankle edema.

DATA
ECG: sinus rhythm 80 bpm, PR 172 ms, QRS 92 ms, QTc 438 ms; LVH by Cornell voltage (23 mm) with nonspecific lateral T-wave flattening; no Q waves.
Office spirometry: FEV1 92% predicted, FVC 94% predicted, FEV1/FVC 0.78 (normal).
Labs: NT-proBNP 168 pg/mL; hs-troponin I 6 ng/L; Na 139, K 4.4, Cl 102, CO2 27, BUN 17, Cr 1.00 (eGFR 62), glucose 151; Hgb 13.1, WBC 7.0, Plt 248; TSH 2.2; albumin 4.0.
CXR PA/lateral (today): mild cardiomegaly (CTR about 0.53); no edema or pleural effusion.

ASSESSMENT
67-year-old woman with hypertension, diabetes, obesity and OSA with 4 months of progressive exertional dyspnea (NYHA II). No congestion on examination or CXR. NT-proBNP is only mildly raised, but obesity lowers natriuretic peptide levels, so heart failure with preserved ejection fraction is not excluded; the ECG shows LVH. Differential: HFpEF (high-risk profile: age, obesity, hypertension, diabetes), coronary artery disease presenting as exertional dyspnea, deconditioning/obesity, pulmonary hypertension, suboptimally treated OSA. Anemia, thyroid disease and obstructive lung disease are excluded by today's tests. The trace ankle edema is most likely amlodipine-related.

PLAN
1. Transthoracic echocardiogram.
2. Cardiology referral (HFpEF clinic).
3. Continue current medications. No diuretic: no clinical congestion.
4. Return precautions: dyspnea at rest, chest pain, orthopnea, syncope.

Maria Alvarez, MD - Internal Medicine"""},

{"id": "note_cards_1", "enc": "enc-cards-1", "t": "2026-08-20T16:00:00Z", "loinc": ("11488-4", "Consult note"),
 "title": "Cardiology (HFpEF Clinic) - New Patient Consultation", "author": "pr-raman",
 "text": """CARDIOLOGY - HFpEF CLINIC NEW PATIENT CONSULTATION
Date: 08/20/2026 11:00 EDT | Provider: Priya Raman, MD | Referred by: Maria Alvarez, MD

REASON FOR CONSULTATION: Exertional dyspnea with preserved ejection fraction.

HISTORY: As per Dr. Alvarez's note of 08/10. Four to five months of exertional dyspnea, now stopping after one flight of stairs (NYHA II). No angina, orthopnea or PND. Never smoker. Mother had heart failure. CPAP-adherent OSA.

MEDICATIONS: Losartan 100 mg daily, amlodipine 5 mg daily, metformin 1000 mg BID, atorvastatin 20 mg daily, CPAP.

EXAMINATION: BP 138/80 | HR 78 | RR 16 | SpO2 97% | Wt 93.4 kg | BMI 35.2. JVP 7 cm. S4, no murmur. Lungs clear. Trace ankle edema.

DATA
TTE today: LVEF 60%, concentric LVH (IVSd 1.3, LVPWd 1.2 cm, RWT 0.55, LVMI 99 g/m2), LAVI 38 mL/m2, grade I diastolic dysfunction (E/A 0.89, septal e' 7, lateral e' 10, E/e' 10), TR 2.6 m/s (RVSP 30), IVC 1.6 cm collapsing. GLS -17%.
NT-proBNP 168 pg/mL (08/10). ECG: sinus rhythm, LVH by voltage. CXR: mild cardiomegaly, no edema.

HFpEF PROBABILITY
H2FPEF score 5: obesity (BMI > 30) 2, two antihypertensives 1, age > 60 1, E/e' > 9 1; no AF, PASP not > 35 mmHg. Intermediate-to-high probability.
HFA-PEFF score 4: functional 1 (E/e' 9-14), morphological 2 (LAVI > 34 mL/m2; concentric LVH), natriuretic peptide 1 (NT-proBNP 125-220). Intermediate: further testing recommended.

ASSESSMENT
1. Exertional dyspnea with preserved LVEF, concentric LVH and LA enlargement in a woman with obesity, hypertension, diabetes and OSA. Resting filling pressures are normal; HFpEF is likely but not established. Exercise testing is needed.
2. Coronary disease not excluded: diabetes, hypertension, hyperlipidemia; dyspnea may be an anginal equivalent.
3. Hypertension, improved on losartan plus amlodipine.
4. Obesity, BMI 35.2.

PLAN
1. Coronary CT angiography with calcium score to evaluate for obstructive CAD.
2. Diastolic (supine bicycle) stress echocardiogram after the CCTA.
3. No diuretic: euvolemic.
4. Continue current medications. Encourage daily walking within symptom limits.
5. Follow-up after testing.

Priya Raman, MD - Heart Failure Cardiology"""},

{"id": "note_cards_2", "enc": "enc-cards-2", "t": "2026-09-03T15:40:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Cardiology (HFpEF Clinic) - Follow-up after CCTA and Stress Echo", "author": "pr-raman",
 "text": """CARDIOLOGY - HFpEF CLINIC FOLLOW-UP
Date: 09/03/2026 11:00 EDT | Provider: Priya Raman, MD

INTERVAL HISTORY: Symptoms unchanged (NYHA II). Tolerated the CT and stress test well.

RESULTS
Coronary CTA 08/27: CAC 42 (LAD), mild partially calcified proximal LAD plaque 25-49%, CAD-RADS 2, no high-risk features. Concentric LV thickening, LA enlargement, no effusion, PA 2.6 cm. Diffuse hepatic steatosis.
Diastolic stress echo today: dyspnea reproduced at 50 W; average E/e' 10 -> 17.1; e' failed to augment (septal 7 -> 6, lateral 10 -> 8 cm/s); TR 2.6 -> 3.4 m/s (est. PASP 51); no inducible wall-motion abnormality. BP 140/82 -> 186/90 (hypertensive response).

ASSESSMENT
1. Exertional dyspnea explained by exercise-induced elevation of LV filling pressure: diastolic stress echo is positive (HFA-PEFF 4 + 2 = 6). HFpEF is very likely. Because she is obese (which alone can cause exertional dyspnea), the exercise TR velocity is only borderline and treatment choices (particularly whether a diuretic or pulmonary vasodilator would ever be considered) depend on the hemodynamic phenotype, I recommend confirmation with invasive exercise hemodynamics. She agrees.
2. Non-obstructive CAD (CAD-RADS 2) with diabetes: obstructive CAD does not explain her symptoms. Intensify lipid lowering: increase atorvastatin to 40 mg daily (target LDL < 70 mg/dL). Aspirin for primary prevention discussed; not started given bleeding risk vs. benefit at her age.
3. Hypertensive exercise BP response; resting BP at goal on two agents.
4. Hepatic steatosis on CT with ALT 48, AST 36 (03/10). FIB-4 = 1.37 (low risk for age > 65 threshold 2.0). PCP to follow; weight loss is the main treatment.

PLAN
1. Right heart catheterization with supine bicycle exercise (scheduled 09/17).
2. STOP atorvastatin 20 mg; START atorvastatin 40 mg daily.
3. Continue losartan, amlodipine, metformin, CPAP.
4. Follow-up on the day of the catheterization.

Priya Raman, MD - Heart Failure Cardiology"""},

{"id": "note_cards_rhc", "enc": "enc-rhc", "t": "2026-09-17T16:50:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Cardiology (HFpEF Clinic) - Diagnosis and Treatment Plan after Exercise RHC", "author": "pr-raman",
 "text": """CARDIOLOGY - HFpEF CLINIC: POST-CATHETERIZATION VISIT
Date: 09/17/2026 12:50 EDT | Provider: Priya Raman, MD

Seen in recovery after an uncomplicated right heart catheterization with exercise (Dr. Adeyemi). Right IJ site clean, no hematoma.

PRE-PROCEDURE LABS (today): Na 139, K 4.3, Cl 102, CO2 26, BUN 16, Cr 0.97 (eGFR 64), glucose 138; Hgb 12.9, WBC 6.9, Plt 251.

HEMODYNAMICS
Rest: RA 6, PA 32/14 (21), PCWP 14 mmHg, CO 5.2 L/min (CI 2.5), PVR 1.3 WU.
Peak 50 W: RA 14, PA 58/30 (42), PCWP 29 mmHg (v 38), CO 8.0 L/min, PVR 1.6 WU.
PCWP/CO slope 5.4 mmHg/L/min; mPAP/CO slope 7.5 mmHg/L/min.

ASSESSMENT
1. Heart failure with preserved ejection fraction, CONFIRMED (exercise PCWP 29 mmHg, >= 25). Obesity/cardiometabolic phenotype with concentric LVH, LA enlargement and exercise-induced post-capillary pulmonary hypertension; NYHA II. Euvolemic at rest (RA 6, PCWP 14).
2. Non-obstructive CAD (CAD-RADS 2) on atorvastatin 40 mg.
3. Type 2 diabetes (A1c 7.1%) with albuminuria; obesity (BMI 35.1); OSA on CPAP; hypertension at goal at rest.

PLAN (shared decision-making with the patient)
1. START empagliflozin 10 mg PO daily (HFpEF, diabetes, albuminuria). Sick-day rules, genital hygiene and hydration reviewed. Low hypoglycemia risk with metformin.
2. START semaglutide 0.25 mg SC once weekly for 4 weeks, then escalate every 4 weeks as tolerated toward 2.4 mg weekly (obesity-phenotype HFpEF with diabetes). GI side effects discussed. Nurse call in 4 weeks for dose escalation.
3. No loop diuretic: euvolemic at rest. Reassess if congestion develops.
4. Continue losartan 100 mg, amlodipine 5 mg (consider replacing with spironolactone if BP allows), atorvastatin 40 mg, metformin 1000 mg BID, CPAP.
5. Supervised exercise training to be arranged at the next visit. Sleep medicine review of CPAP pressures given exercise pulmonary pressures (agent suggestion noted; will consider).
6. Follow-up in 2 months with BMP, NT-proBNP, A1c, lipids and UACR.

Priya Raman, MD - Heart Failure Cardiology"""},

{"id": "note_tel", "enc": "enc-phone", "t": "2026-10-15T14:15:00Z", "loinc": ("34109-9", "Note"),
 "title": "Nurse Telephone Call - Semaglutide Dose Escalation", "author": "pr-torres",
 "text": """NURSE TELEPHONE CALL
Date: 10/15/2026 10:00 EDT | Jamie Torres, RN (HFpEF Clinic)

Four-week call after starting empagliflozin and semaglutide.
Semaglutide 0.25 mg weekly: mild nausea after the first two doses, now resolved; eating smaller meals. No vomiting, abdominal pain or constipation.
Empagliflozin: no dizziness, genital symptoms or urinary infection.
Home weight 91.9 kg (from 93.2 kg on 09/17). Home BP 126-134/74-80. Dyspnea slightly better on stairs. No edema or orthopnea.

Per Dr. Raman's protocol: INCREASE semaglutide to 0.5 mg SC once weekly starting with the next dose. Patient verbalized understanding, has pen supply. Next escalation discussed at clinic visit 11/19.

Jamie Torres, RN"""},

{"id": "note_cards_3", "enc": "enc-cards-3", "t": "2026-11-19T15:45:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Cardiology (HFpEF Clinic) - Follow-up", "author": "pr-raman",
 "text": """CARDIOLOGY - HFpEF CLINIC FOLLOW-UP
Date: 11/19/2026 10:00 EST | Provider: Priya Raman, MD

INTERVAL HISTORY
Two months after HFpEF diagnosis. Now climbs two flights of stairs before stopping (previously one) and walks her dog for 30 minutes. No orthopnea, PND or edema. Semaglutide 0.5 mg weekly since 10/15, tolerated. Empagliflozin tolerated. Adherent to CPAP.

MEDICATIONS: Empagliflozin 10 mg daily; semaglutide 0.5 mg SC weekly; losartan 100 mg daily; amlodipine 5 mg daily; atorvastatin 40 mg daily; metformin 1000 mg BID; CPAP.

EXAMINATION: BP 128/76 | HR 72 | RR 15 | SpO2 98% | T 36.6 C | Wt 90.8 kg (-2.6 kg since 08/10) | BMI 34.2. JVP not raised. Lungs clear. No edema.

DATA (today): NT-proBNP 132 pg/mL (168 in August). Na 140, K 4.4, Cl 103, CO2 25, BUN 19, Cr 1.04 (eGFR 59; expected early SGLT2-inhibitor change from 64), glucose 118, Mg 2.0. Hgb 13.3. A1c 6.8%. LDL 64 mg/dL. ALT 31, AST 25, albumin 4.2. UACR 24 mg/g (38 in March).

ASSESSMENT
1. HFpEF, obesity phenotype: improved, NYHA I-II. Weight -2.6 kg; NT-proBNP and albuminuria lower; euvolemic.
2. Hypertension at goal.
3. Type 2 diabetes improved (A1c 7.1 -> 6.8%).
4. Non-obstructive CAD: LDL 64, at goal.
5. Hepatic steatosis: transaminases normalizing with weight loss.

PLAN
1. START spironolactone 12.5 mg PO daily (HFpEF; K 4.4, eGFR 59). BMP at 1 and 4 weeks; hold if K > 5.5 or Cr rises > 30%.
2. Continue empagliflozin 10 mg and semaglutide; increase semaglutide to 1 mg weekly in December if tolerated, then continue escalation toward 2.4 mg.
3. Continue losartan, amlodipine, atorvastatin 40 mg, metformin, CPAP. If BP falls below 115 systolic on spironolactone, stop amlodipine first.
4. Referral to a 12-week supervised exercise training program.
5. Return in 3 months.

Priya Raman, MD - Heart Failure Cardiology"""},
]
