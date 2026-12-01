"""
HF001 full-text documents: imaging reports and clinical notes.
All people and the institution are fictional. Times shown in Eastern time (UTC-5); FHIR timestamps stay UTC.
Numbers must stay consistent with cases/hf001.py (vitals, labs, meds, imaging findings).
"""

INSTITUTION = "Patient4D Synthetic Health System - Columbus, OH"

PRACTITIONERS = [
    {"id": "pr-whitfield", "given": "Dana", "family": "Whitfield", "suffix": "MD", "role": "Internal Medicine (PCP)"},
    {"id": "pr-raman", "given": "Priya", "family": "Raman", "suffix": "MD", "role": "Cardiology - Advanced Heart Failure"},
    {"id": "pr-okafor", "given": "Samuel", "family": "Okafor", "suffix": "MD", "role": "Cardiology - Echocardiography"},
    {"id": "pr-marsh", "given": "Elena", "family": "Marsh", "suffix": "MD", "role": "Radiology - Cardiothoracic"},
    {"id": "pr-chen", "given": "Lauren", "family": "Chen", "suffix": "RDCS", "role": "Cardiac sonographer"},
    {"id": "pr-torres", "given": "Jamie", "family": "Torres", "suffix": "RN", "role": "Heart failure clinic nurse"},
]

HDR = "Marcus Delane | MRN P4D-HF001 | DOB 03/14/1962 (64 y) | Male"

# ======================================================================= IMAGING REPORTS
REPORTS = {
"CXR001": {
"title": "XR CHEST 2 VIEWS (PA AND LATERAL)",
"author": "pr-marsh", "ordering": "pr-whitfield",
"meta": [("Accession", "ACC-HF001-0001"), ("Exam date", "11/02/2026 11:45 EST"), ("Signed", "11/02/2026 12:30 EST"),
         ("Ordering", "Dana Whitfield, MD (Primary Care)"), ("Location", "Outpatient Imaging - Main Campus")],
"text": """EXAM: XR CHEST 2 VIEWS (PA AND LATERAL)

CLINICAL INDICATION: 64-year-old man with 3 weeks of progressive dyspnea on exertion, orthopnea and bilateral leg swelling. SpO2 93% on room air. Evaluate for pulmonary edema.

TECHNIQUE: Upright PA and left lateral radiographs of the chest.

COMPARISON: None available.

FINDINGS:
Lines/tubes: None.
Heart and mediastinum: The cardiac silhouette is enlarged with a cardiothoracic ratio of approximately 0.54, left ventricular configuration. Mediastinal contours are otherwise within normal limits. Hila are prominent and indistinct, compatible with vascular engorgement.
Lungs: Upper-lobe pulmonary venous redistribution (cephalization). Bilateral interstitial opacities with peribronchial cuffing and indistinct vascular margins. Kerley B lines at both lung bases laterally. No focal consolidation. No suspicious pulmonary nodule or mass is identified on this examination.
Pleura: Small bilateral pleural effusions with blunting of the lateral costophrenic angles and a meniscus, right slightly greater than left. Posterior costophrenic sulcus blunting on the lateral view. No pneumothorax.
Bones/soft tissues: No acute osseous abnormality. Mild thoracic spondylosis.
Upper abdomen: Unremarkable.

IMPRESSION:
1. Mild cardiomegaly with interstitial pulmonary edema and pulmonary venous redistribution, consistent with congestive heart failure.
2. Small bilateral pleural effusions, right slightly greater than left.
3. No focal consolidation or pneumothorax.

Recommendation: Echocardiography for assessment of cardiac function, as clinically indicated.

Electronically signed by: Elena Marsh, MD - Cardiothoracic Radiology - 11/02/2026 12:30 EST
Preliminary result communicated to Dr. Whitfield by secure message at 12:32 EST.""",
},
"ECHO001": {
"title": "TRANSTHORACIC ECHOCARDIOGRAM - COMPLETE",
"author": "pr-okafor", "ordering": "pr-whitfield", "performer": "pr-chen",
"meta": [("Accession", "ACC-HF001-0002"), ("Exam date", "11/05/2026 09:30 EST"), ("Signed", "11/05/2026 10:30 EST"),
         ("Ordering", "Dana Whitfield, MD"), ("Sonographer", "Lauren Chen, RDCS"), ("Location", "Outpatient Echo Lab")],
"text": """EXAM: TRANSTHORACIC ECHOCARDIOGRAM, COMPLETE (2D, M-mode, spectral and color Doppler)

INDICATION: New heart failure symptoms; NT-proBNP 6840 pg/mL; CXR with cardiomegaly and interstitial edema. Assess LV/RV function, valves and filling pressures.

PATIENT DATA: Height 178 cm | Weight 87.6 kg | BSA 2.08 m2 | BP 138/86 mmHg | HR 100 bpm | Rhythm: sinus tachycardia
IMAGE QUALITY: Adequate. No ultrasound enhancing agent used.

MEASUREMENTS                      Value        Reference (male)
LV end-diastolic diameter (LVIDd) 6.4 cm       4.2-5.8
LV end-systolic diameter (LVIDs)  5.7 cm       2.5-4.0
Interventricular septum (IVSd)    0.9 cm       0.6-1.0
Posterior wall (LVPWd)            0.9 cm       0.6-1.0
LV EDV (biplane)                  210 mL       62-150
LV ESV (biplane)                  151 mL       21-61
LV EDV index                      101 mL/m2    34-74
LVEF (biplane method of disks)    28 %         52-72
Global longitudinal strain        -8.5 %       more negative than -18
LV mass index                     118 g/m2     49-115
LA volume index (biplane)         48 mL/m2     16-34
Aortic root (sinus)               3.4 cm       3.1-3.7
Ascending aorta                   3.3 cm       < 3.8
TAPSE                             15 mm        >= 17
RV S' (tissue Doppler)            8.5 cm/s     >= 9.5
RV basal diameter                 4.0 cm       2.5-4.1

DOPPLER                           Value
Mitral E velocity                 110 cm/s
Mitral A velocity                 48 cm/s
E/A ratio                         2.3
E deceleration time               130 ms
Septal e'                         5.0 cm/s
Lateral e'                        7.2 cm/s
Average E/e'                      18
TR peak velocity                  2.88 m/s
Estimated RA pressure             15 mmHg
Estimated RVSP                    48 mmHg
MR vena contracta                 0.45 cm
MR EROA (PISA)                    0.25 cm2
MR regurgitant volume             38 mL
LVOT VTI                          12 cm

FINDINGS:
Left ventricle: Moderately dilated with normal wall thickness. Severely reduced systolic function, LVEF 28% by biplane method of disks. Global hypokinesis without a clear regional (coronary-territory) pattern; no akinetic or aneurysmal segments. No LV thrombus seen. Global longitudinal strain -8.5%.
Diastolic function: Grade III (restrictive) diastolic dysfunction with elevated LV filling pressure (E/A 2.3, DT 130 ms, average E/e' 18, LAVI 48 mL/m2).
Right ventricle: Normal size. Mildly reduced systolic function (TAPSE 15 mm, RV S' 8.5 cm/s).
Atria: Left atrium severely dilated (LAVI 48 mL/m2). Right atrium mildly dilated.
Mitral valve: Structurally normal leaflets with apical tethering. Moderate functional (secondary) mitral regurgitation, central jet (VC 0.45 cm, EROA 0.25 cm2, RVol 38 mL).
Aortic valve: Trileaflet, mildly thickened. No aortic stenosis. No aortic regurgitation.
Tricuspid valve: Normal structure. Mild tricuspid regurgitation.
Pulmonic valve: Trace pulmonic regurgitation.
Pericardium: No pericardial effusion.
Aorta: Normal aortic root and ascending aorta dimensions.
Venous: IVC dilated at 2.4 cm with less than 50% inspiratory collapse, consistent with elevated RA pressure (estimated 15 mmHg).
Extracardiac: Small left pleural effusion incidentally noted.

CONCLUSIONS:
1. Moderately dilated left ventricle with severely reduced systolic function, LVEF 28%, global hypokinesis. Pattern does not localize to a coronary territory; ischemic etiology is not excluded.
2. Grade III diastolic dysfunction with elevated LV filling pressures; severe left atrial enlargement.
3. Moderate functional (secondary) mitral regurgitation.
4. Mildly reduced RV systolic function; estimated RVSP 48 mmHg with elevated RA pressure.
5. No prior study for comparison.

Critical/new finding (new LVEF <= 35%) communicated to Dr. Whitfield and to the Heart Failure Clinic (Dr. Raman) at 10:35 EST; HF clinic appointment arranged for 11/06/2026.

Electronically signed by: Samuel Okafor, MD - Echocardiography - 11/05/2026 10:30 EST""",
},
"CT001": {
"title": "CTA CHEST - PULMONARY EMBOLISM PROTOCOL",
"author": "pr-marsh", "ordering": "pr-raman",
"meta": [("Accession", "ACC-HF001-0003"), ("Exam date", "11/16/2026 13:30 EST"), ("Signed", "11/16/2026 14:30 EST"),
         ("Ordering", "Priya Raman, MD (Heart Failure Clinic)"), ("Location", "Outpatient CT - Heart & Vascular Center")],
"text": """EXAM: CT ANGIOGRAPHY CHEST, PULMONARY EMBOLISM PROTOCOL

CLINICAL INDICATION: New HFrEF (LVEF 28%) on GDMT and oral diuresis with 3.8 kg weight loss and improving peripheral edema, but worsening hypoxemia (SpO2 91% at rest, 86% with ambulation on room air). Evaluate for pulmonary embolism and pleural/parenchymal cause.

TECHNIQUE: Helical CT of the chest from the thoracic inlet through the upper abdomen following intravenous administration of 80 mL iohexol 350 mgI/mL, bolus-tracked to the main pulmonary artery. Axial 2.0 mm reconstructions in soft-tissue and lung kernels; coronal and sagittal reformats. eGFR 55 mL/min/1.73m2 on the day of the exam; contrast administered per institutional protocol.
Dose: CTDIvol 8.1 mGy; DLP 290 mGy-cm.

COMPARISON: Chest radiograph 11/02/2026. Echocardiogram 11/05/2026 (report).

FINDINGS:
Pulmonary arteries: Diagnostic opacification to the subsegmental level (main PA 420 HU). No filling defect to suggest pulmonary embolism. The main pulmonary artery is dilated, measuring 3.2 cm. RV/LV diameter ratio 0.9. No reflux of contrast into the hepatic veins.
Heart: Cardiomegaly, left ventricular predominant, with left atrial enlargement. No pericardial effusion. Moderate coronary artery calcification involving the left anterior descending and right coronary arteries (non-gated exam; Agatston score not calculated).
Aorta and great vessels: Normal caliber thoracic aorta without dissection. Conventional arch branching.
Mediastinum and hila: Mildly enlarged mediastinal lymph nodes, the largest subcarinal measuring 11 mm in short axis, likely reactive in the setting of heart failure. No hilar mass. Esophagus unremarkable.
Pleura: Moderate bilateral pleural effusions, right greater than left, layering dependently, of simple fluid attenuation (approximately 10-15 HU). No pleural thickening, nodularity or enhancement. No loculation.
Lungs and airways: Compressive atelectasis of the dependent right and left lower lobes adjacent to the effusions, right greater than left; the atelectatic lung enhances normally. Smooth interlobular septal thickening and mild ground-glass opacity, predominantly basilar, decreased relative to the interstitial pattern on the 11/02/2026 radiograph. No consolidation outside the atelectatic lung. A 4 mm solid nodule is present in the right upper lobe (series 2, image 25). Central airways are patent.
Upper abdomen: Limited evaluation. The liver is normal in size; no ascites. Visualized adrenal glands are normal.
Bones and soft tissues: No suspicious osseous lesion. Mild degenerative change of the thoracic spine.

IMPRESSION:
1. No pulmonary embolism.
2. Moderate bilateral pleural effusions (right greater than left) with compressive atelectasis of both lower lobes; this is the most likely principal contributor to the patient's hypoxemia. Interstitial edema has improved compared with 11/02/2026.
3. Cardiomegaly with left atrial enlargement. Dilated main pulmonary artery (3.2 cm), suggestive of pulmonary hypertension, concordant with echocardiographic RVSP.
4. Moderate coronary artery calcification (LAD, RCA). In the setting of new cardiomyopathy, this raises the pretest probability of coronary artery disease; dedicated evaluation is suggested as clinically appropriate.
5. 4 mm solid right upper lobe nodule. Patient is a former smoker (high risk). Per Fleischner Society 2017 guidelines, optional CT at 12 months.
6. Mildly enlarged mediastinal lymph nodes, likely reactive.

ADDENDUM (automated, not radiologist-verified): AI segmentation of pleural fluid estimates volumes of 650 mL (right) and 410 mL (left). These are algorithm estimates and have not been reviewed by the interpreting radiologist.

Findings discussed with Dr. Raman by telephone at 14:28 EST.

Electronically signed by: Elena Marsh, MD - Cardiothoracic Radiology - 11/16/2026 14:30 EST""",
},
}

# ======================================================================= CLINICAL NOTES
NOTES = [
{"id": "note_pcp_annual", "enc": "enc-pcp-annual", "t": "2026-03-10T14:40:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Primary Care - Annual Visit", "author": "pr-whitfield",
 "text": """PRIMARY CARE - ANNUAL VISIT
Date: 03/10/2026 09:00 EST | Provider: Dana Whitfield, MD

SUBJECTIVE
64-year-old man for annual follow-up of hypertension, type 2 diabetes and hyperlipidemia. Feels well. Walks 20-30 minutes most days without dyspnea or chest pain. No orthopnea or edema. Home BP readings 135-145/85-90. Adherent to medications. Diet "could be better". Alcohol 2-3 beers/week. Former smoker, 20 pack-years, quit 2014.

MEDICATIONS
- Lisinopril 20 mg PO daily
- Metformin 1000 mg PO twice daily
- Atorvastatin 20 mg PO daily
Allergies: No known drug allergies.

OBJECTIVE
BP 142/88 | HR 78 | RR 14 | SpO2 97% RA | T 36.7 C | Wt 83.4 kg | Ht 178 cm | BMI 26.3
General: well appearing. Neck: no JVD. Heart: regular, no murmur or gallop. Lungs: clear. Extremities: no edema. Feet: monofilament intact, pulses palpable.
Labs (today): Na 139, K 4.3, Cl 102, CO2 26, BUN 16, Cr 1.00 (eGFR 85), glucose 148, A1c 7.2%, LDL 96, ALT 28, AST 24, albumin 4.2, Hgb 14.1, WBC 7.2, Plt 241, urine albumin/creatinine 42 mg/g.

ASSESSMENT AND PLAN
1. Hypertension, not at goal (<130/80). Discussed sodium restriction and activity; will reassess home readings in 3 months and uptitrate if persistently above goal.
2. Type 2 diabetes, A1c 7.2%, with moderately increased albuminuria (UACR 42). Continue metformin. Discussed SGLT2 inhibitor for renal/cardiovascular protection; patient prefers to revisit at next visit.
3. Hyperlipidemia. LDL 96 on atorvastatin 20; continue, recheck 6 months.
4. Former smoker, 20 pack-years, quit 12 years ago: meets USPSTF criteria for lung cancer screening (age 50-80, >=20 pack-years, quit within 15 years). Low-dose CT discussed; patient will consider.
5. Health maintenance: influenza vaccine given today.
Return in 6 months or sooner as needed.

Dana Whitfield, MD - Internal Medicine"""},

{"id": "note_pcp_v1", "enc": "enc-pcp-sick", "t": "2026-11-02T18:20:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Primary Care - Same-Day Visit", "author": "pr-whitfield",
 "text": """PRIMARY CARE - SAME-DAY VISIT
Date: 11/02/2026 10:00 EST | Provider: Dana Whitfield, MD

CHIEF COMPLAINT: Shortness of breath and leg swelling for 3 weeks.

HISTORY OF PRESENT ILLNESS
64-year-old man with HTN, T2DM, HLD and a 20 pack-year former smoking history (quit 2014) presenting with 3 weeks of progressive exertional dyspnea. He now becomes short of breath after one flight of stairs (previously walked 30 min without limitation). Sleeps on 3 pillows for the past 10 days and has woken twice nightly gasping for air. Bilateral ankle and leg swelling for 2 weeks; shoes and belt tighter. Home scale shows ~5 kg gain over 3 weeks. Mild dry cough when lying flat. No chest pain or pressure, palpitations, syncope, fever, hemoptysis, calf pain or recent travel. A viral URI ~6 weeks ago resolved. No NSAID use. Alcohol 2-3 beers/week; no other substances.

PAST MEDICAL HISTORY: Hypertension (2012), type 2 diabetes (2016), hyperlipidemia (2016). No known heart disease.
MEDICATIONS: Lisinopril 20 mg daily; metformin 1000 mg BID; atorvastatin 20 mg daily. NKDA.
FAMILY HISTORY: Father MI at 70. Mother with hypertension. No known cardiomyopathy or sudden death.
SOCIAL HISTORY: Retired warehouse supervisor. Lives with wife. Former smoker 20 pack-years.

REVIEW OF SYSTEMS: As per HPI; otherwise negative.

PHYSICAL EXAMINATION
BP 146/90 | HR 104 regular | RR 22 | SpO2 93% on room air | T 36.9 C | Wt 88.2 kg (+4.8 kg since March)
General: mildly dyspneic speaking full sentences, sitting upright.
Neck: JVP 12 cm H2O; positive hepatojugular reflux.
Heart: tachycardic, regular; S3 present; 2/6 holosystolic murmur at the apex radiating to the axilla; PMI displaced laterally.
Lungs: bibasilar inspiratory crackles to the lower third bilaterally; no wheeze; no dullness.
Abdomen: soft, mild hepatomegaly, no ascites.
Extremities: 3+ pitting edema to mid-shin bilaterally; warm; no calf tenderness.

DATA
ECG: sinus tachycardia 104 bpm, PR 168 ms, QRS 128 ms nonspecific intraventricular conduction delay, QTc 462 ms, poor R-wave progression V1-V3, no acute ST-T changes. No prior ECG for comparison.
Labs (point-of-care/stat): NT-proBNP 6840 pg/mL | hs-troponin I 26 ng/L (single value; no chest pain) | Na 135 | K 4.4 | Cl 100 | CO2 25 | BUN 28 | Cr 1.30 (baseline 1.00; eGFR 61) | glucose 162 | Mg 2.0 | Hgb 12.8 | WBC 7.9 | Plt 228 | TSH 2.1 | ALT 44 | AST 39 | albumin 3.7
Chest radiograph (today): mild cardiomegaly, interstitial edema with cephalization and Kerley B lines, small bilateral effusions; no consolidation or pneumothorax.

ASSESSMENT
New-onset heart failure with volume overload (NYHA class III), likely new cardiomyopathy; LV function not yet characterized. Differential for etiology includes ischemic, hypertensive, post-viral/myocarditis, alcohol-related and tachycardia-mediated cardiomyopathy. Mild hypoxemia (SpO2 93% RA) without respiratory distress; hemodynamically stable; troponin mildly elevated without anginal symptoms or ischemic ECG changes, consistent with chronic myocardial injury from HF rather than ACS.
Mild AKI vs. cardiorenal physiology (Cr 1.00 -> 1.30).

PLAN
1. Shared decision-making regarding ED evaluation vs. outpatient management. Patient is stable, ambulatory, SpO2 >= 92% at rest, normotensive, with reliable follow-up and home scale; he prefers outpatient management. Agreed plan with strict return precautions.
2. Start furosemide 40 mg PO once daily. Daily morning weights; call if gain > 1 kg/day or 2 kg/week, or if no weight loss in 3 days.
3. Sodium < 2 g/day; fluid 1.5-2 L/day.
4. Urgent transthoracic echocardiogram (scheduled 11/05). Urgent Heart Failure Clinic referral.
5. Continue lisinopril 20 mg daily for now; continue metformin and atorvastatin. Avoid NSAIDs.
6. Repeat BMP at HF clinic visit.
7. Pulse oximeter at home; ED if SpO2 < 90%, chest pain, worsening dyspnea at rest, syncope.
8. Hold alcohol pending evaluation.
Nurse call-back in 48 hours to review weights and symptoms.

Dana Whitfield, MD - Internal Medicine"""},

{"id": "note_tel_v1", "enc": "enc-phone", "t": "2026-11-04T15:00:00Z", "loinc": ("34109-9", "Note"),
 "title": "Nurse Telephone Call", "author": "pr-torres",
 "text": """NURSE TELEPHONE NOTE
Date: 11/04/2026 10:00 EST | Jamie Torres, RN (on behalf of Dr. Whitfield)

48-hour call-back after initiation of furosemide 40 mg daily. Patient reports morning weights 88.2 -> 88.0 -> 87.8 kg. Urinating more. Orthopnea slightly improved (2-3 pillows). Ankles still swollen. Home SpO2 92-94% at rest. No chest pain, syncope or palpitations. Taking all medications as prescribed; following sodium restriction.
Reviewed return precautions. Confirmed echocardiogram 11/05 at 09:30 and Heart Failure Clinic 11/06 at 10:00. Patient verbalized understanding.

Jamie Torres, RN"""},

{"id": "note_hf_v2", "enc": "enc-hf-1", "t": "2026-11-06T17:20:00Z", "loinc": ("11488-4", "Consult note"),
 "title": "Heart Failure Clinic - New Patient Consultation", "author": "pr-raman",
 "text": """HEART FAILURE CLINIC - NEW PATIENT CONSULTATION
Date: 11/06/2026 10:00 EST | Provider: Priya Raman, MD | Referring: Dana Whitfield, MD
Reason for referral: New heart failure with reduced ejection fraction.

HISTORY OF PRESENT ILLNESS
64-year-old man with HTN, T2DM, HLD and 20 pack-year former tobacco use referred after presenting to primary care on 11/02 with 3 weeks of progressive dyspnea, orthopnea, PND and edema with ~5 kg weight gain. NT-proBNP 6840; CXR with interstitial edema and small effusions. Started furosemide 40 mg daily with modest response (weight 88.2 -> 87.0 kg). TTE 11/05: LVEF 28%, LVIDd 6.4 cm, global hypokinesis, grade III diastolic dysfunction, moderate functional MR, RVSP 48 mmHg. Today: still dyspneic walking one block (NYHA III), 2 pillows, no PND for 2 nights. No angina, palpitations or presyncope. No family history of cardiomyopathy or sudden death. Alcohol 2-3 beers/week, now abstaining.

MEDICATIONS ON ARRIVAL: furosemide 40 mg daily; lisinopril 20 mg daily; metformin 1000 mg BID; atorvastatin 20 mg daily.

EXAMINATION
BP 134/84 | HR 98 regular | RR 20 | SpO2 94% RA | T 36.8 C | Wt 87.0 kg | BMI 27.5
JVP 10 cm H2O. S3 present; 2/6 apical holosystolic murmur. Fine bibasilar crackles. Abdomen soft. 2+ pitting edema to the ankles/lower shins. Extremities warm ("warm and wet" profile).

DATA
Labs today: Na 136, K 4.2, Cl 99, CO2 27, BUN 30, Cr 1.35 (eGFR 59), glucose 151, Mg 1.9, ferritin 62 ng/mL, transferrin saturation 14%, A1c 7.6%.
ECG 11/02: sinus tachycardia, QRS 128 ms nonspecific IVCD (not LBBB).
TTE 11/05 and CXR 11/02 personally reviewed (see reports).

ASSESSMENT
1. Heart failure with reduced ejection fraction (LVEF 28%), new diagnosis, ACC/AHA stage C, NYHA class III, volume overloaded but warm. Etiology undetermined: risk factors for ischemic disease (diabetes, hypertension, former smoker, family history), but global rather than regional dysfunction; differential includes non-ischemic dilated cardiomyopathy (hypertensive, post-viral, alcohol-related) and tachycardia contribution.
2. Moderate functional mitral regurgitation, likely secondary to LV dilation; reassess after GDMT optimization.
3. Iron deficiency without significant anemia (ferritin 62, TSAT 14%; Hgb 12.8) - meets HF criteria for IV iron.
4. Creatinine 1.00 -> 1.35, likely cardiorenal/hemodynamic; stable since 11/02.
5. Type 2 diabetes, A1c 7.6% - SGLT2 inhibitor indicated for both HF and diabetes.

PLAN
GDMT initiation:
- STOP lisinopril today (last dose this morning).
- START sacubitril/valsartan 24/26 mg PO BID on 11/08 at 12:00 (after 36-hour ACE-inhibitor washout). Patient counseled on angioedema risk and washout.
- START metoprolol succinate 25 mg PO daily (euvolemia not yet achieved but warm, HR 98, BP adequate; low starting dose).
- START dapagliflozin 10 mg PO daily (counseled on genital hygiene, sick-day rules, hold before procedures).
- INCREASE furosemide to 40 mg PO BID.
- Mineralocorticoid antagonist deferred until potassium/creatinine recheck.
Iron: ferric carboxymaltose 750 mg IV given in clinic today.
Ischemic evaluation: plan once closer to euvolemia (coronary CTA vs invasive angiography); consider cardiac MRI for tissue characterization.
Device: ICD/CRT not indicated now; reassess LVEF after >= 3 months of optimized GDMT.
Education: HF nurse education completed (daily weights, 2 g sodium, fluid 1.5-2 L, symptom diary, medication schedule). Alcohol abstinence advised.
Follow-up: HF clinic in 10 days with BMP, Mg and NT-proBNP. Call for weight gain > 1 kg/day, SpO2 < 90%, worsening dyspnea, lightheadedness.

Priya Raman, MD - Advanced Heart Failure and Transplant Cardiology"""},

{"id": "note_infusion_v2", "enc": "enc-hf-1", "t": "2026-11-06T17:25:00Z", "loinc": ("34746-8", "Nurse note"),
 "title": "Infusion Nursing Note - IV Iron", "author": "pr-torres",
 "text": """INFUSION NURSING NOTE
Date: 11/06/2026 12:00 EST | Jamie Torres, RN | Ordering: Priya Raman, MD

Medication: ferric carboxymaltose 750 mg in 250 mL 0.9% sodium chloride IV over 15 minutes via 22G right forearm PIV.
Indication: iron deficiency in HFrEF (ferritin 62 ng/mL, TSAT 14%).
Pre-infusion: BP 132/82, HR 96, SpO2 94% RA. Post-infusion (30 min observation): BP 128/80, HR 94, SpO2 94% RA.
Tolerated without hypersensitivity reaction, extravasation or hypotension. PIV removed, site clean.
Education: possible transient hypophosphatemia; report new skin discoloration at site. Heart failure self-care teaching reinforced; patient demonstrated understanding of new medication schedule and sacubitril/valsartan start on 11/08.

Jamie Torres, RN"""},

{"id": "note_hf_v3", "enc": "enc-hf-2", "t": "2026-11-16T20:15:00Z", "loinc": ("11506-3", "Progress note"),
 "title": "Heart Failure Clinic - Follow-up", "author": "pr-raman",
 "text": """HEART FAILURE CLINIC - FOLLOW-UP
Date: 11/16/2026 09:00 EST (addended 15:15 EST after CT) | Provider: Priya Raman, MD

INTERVAL HISTORY
Seen 11/06 for new HFrEF (LVEF 28%). Since then: lisinopril stopped; sacubitril/valsartan 24/26 mg BID started 11/08; metoprolol succinate 25 mg daily, dapagliflozin 10 mg daily and furosemide 40 mg BID started 11/06; IV ferric carboxymaltose 750 mg given 11/06. Tolerating all medications; no lightheadedness, angioedema or genital infection. Weight trend 87.0 -> 84.4 kg. Leg swelling much better; orthopnea improved (2 pillows).
HOWEVER, breathlessness has not improved in proportion: dyspnea walking ~1 block and new dyspnea at rest some evenings. Home SpO2 89-92% at rest. Dry cough. No fever, chest pain, hemoptysis, calf pain or immobilization.

MEDICATIONS: sacubitril/valsartan 24/26 mg BID; metoprolol succinate 25 mg daily; dapagliflozin 10 mg daily; furosemide 40 mg BID; metformin 1000 mg BID; atorvastatin 20 mg daily.

EXAMINATION
BP 112/72 | HR 88 regular | RR 22 | SpO2 91% RA at rest, 86% RA after 2-minute walk | T 37.0 C | Wt 84.4 kg (-3.8 kg since 11/02)
JVP 8 cm H2O. S3 softer. Lungs: dullness to percussion and decreased breath sounds at both bases, right greater than left; minimal crackles. 1+ ankle edema. Warm extremities.

DATA
Labs today: NT-proBNP 3920 (from 6840) | Na 136 | K 4.7 | Cl 98 | CO2 29 | BUN 34 | Cr 1.42 (eGFR 55) | glucose 139 | Mg 1.9 | Hgb 12.9 | WBC 8.1 | Plt 236.
CTA chest PE protocol (today, 13:30): no pulmonary embolism; moderate bilateral pleural effusions (R > L) with compressive lower-lobe atelectasis; interstitial edema improved; dilated main PA 3.2 cm; moderate LAD/RCA calcification; 4 mm RUL solid nodule; reactive mediastinal nodes. AI-estimated effusion volumes 650 mL (R) and 410 mL (L), not radiologist-verified.

ASSESSMENT
1. HFrEF (LVEF 28%), NYHA III, improving systemic congestion (weight, edema, JVP, NT-proBNP) on early GDMT.
2. Worsening hypoxemia despite effective diuresis: PE excluded. Explained predominantly by moderate bilateral pleural effusions with compressive atelectasis (residual pleural congestion). Exertional desaturation to 86%.
3. Creatinine 1.35 -> 1.42 and K 4.7: expected hemodynamic change after ARNI/SGLT2i and diuresis; acceptable (< 30% rise).
4. Moderate coronary calcification with new cardiomyopathy: ischemic etiology now more likely and must be evaluated.
5. Incidental 4 mm RUL nodule in a former smoker.
6. Pulmonary hypertension, likely group 2 (post-capillary), RVSP 48 and PA 3.2 cm.

PLAN
1. Ultrasound-guided RIGHT therapeutic thoracentesis via Interventional Radiology (requested for 11/18), remove up to 1.5 L; send fluid for cell count, protein, LDH, glucose, pH, cytology (Light's criteria; expect transudate). Hold dapagliflozin morning of procedure.
2. Ambulatory oxygen qualification today (SpO2 86% with exertion): home O2 2 L/min with exertion until reassessed post-thoracentesis.
3. Continue furosemide 40 mg BID; recheck response after thoracentesis.
4. START spironolactone 12.5 mg PO daily (K 4.7, eGFR 55). BMP and Mg in 1 week.
5. Continue sacubitril/valsartan 24/26 mg BID (uptitrate at next visit if BP allows), metoprolol succinate 25 mg, dapagliflozin 10 mg.
6. INCREASE atorvastatin to 40 mg daily. Discuss aspirin after ischemic evaluation.
7. Hold metformin for 48 hours after iodinated contrast (resume 11/18 if renal function stable).
8. Ischemic evaluation: coronary CTA vs invasive coronary angiography after thoracentesis and further decongestion; cardiac MRI with LGE for etiology and viability.
9. Pulmonary nodule: per Fleischner 2017 (high-risk, < 6 mm), optional CT at 12 months; will coordinate with lung cancer screening program.
10. Return to HF clinic in 1 week after thoracentesis. ED precautions reviewed.

Priya Raman, MD - Advanced Heart Failure and Transplant Cardiology"""},
]
