# Image gallery

JPG copies (max 1024 px) for viewing on GitHub only. **Not for measurement and not loadable into a viewer**: the DICOM originals
(with UIDs, pixel spacing and HU) are in the release [`synthetic-cases-data-v2`](https://github.com/ultraub/patient4d/releases/tag/synthetic-cases-data-v2). All images are synthetic.

## HF001 - New HFrEF (outpatient)

### AI-generated images (realism layer, default display in the chart except CT)

**CXR001 - CHEST PA** (CXR001_PA_AI, v1; clinical review: accepted)

<img src="HF001/ai/CXR001_PA_v1.jpg" width="360">

<sub>Cardiomegaly (CTR ~0.54) and hilar prominence match the report. Small effusions / Kerley B lines subtler than reported; lungs appear mildly hyperinflated. GPT to supply revised v2 with more evident effusions and interstitial edema.</sub>

**CXR001 - CHEST LAT** (CXR001_LAT_AI, v1; clinical review: accepted)

<img src="HF001/ai/CXR001_LAT_v1.jpg" width="360">

<sub>Cardiomegaly with reduced retrosternal clear space, basal interstitial markings. Posterior costophrenic sulcus not clearly blunted (report: small effusions). Generated independently of the PA - body habitus similar but not guaranteed identical.</sub>

**CT001 - CTA CHEST KEY IMAGES** (CT001_KEY_AI, v2; clinical review: accepted)

<img src="HF001/ai/CT001_PA_level_v2.jpg" width="360">
<img src="HF001/ai/CT001_ventricles_v2.jpg" width="360">
<img src="HF001/ai/CT001_bases_v2.jpg" width="360">

<sub>v2 replaces v1. Matches: opacified PAs without filling defect; contrast-filled chambers with visible myocardium, dilated LV; bilateral dependent effusions R > L with compressive lower-lobe atelectasis and air bronchograms; standard mediastinal window; correct laterality. Differs: basal R effusion looks moderate-to-large; no coronary calcium visible; 8-bit, no HU. Full phantom CT stays default (user decision 2026-11-30).</sub>

**ECHO001 - PLAX 2D** (ECHO001_PLAX_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_PLAX_v1.jpg" width="360">

<sub>Correct PLAX orientation; dilated LV, severely enlarged LA, thin mitral leaflets, aortic root. Single still, phase unspecified. Still image, not a cine; uncalibrated (no depth scale).</sub>

**ECHO001 - PSAX mid-papillary 2D** (ECHO001_PSAX_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_PSAX_v1.jpg" width="360">

<sub>Circular dilated LV with both papillary muscles, RV crescent anterior. Single still. Still image, not a cine; uncalibrated (no depth scale).</sub>

**ECHO001 - A4C 2D** (ECHO001_A4C_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_A4C_v1.jpg" width="360">

<sub>Best of 3 A4C candidates: dilated spherical LV, normal-size RV, biatrial enlargement (LA > RA), AV valves closed. Alternates with malformed RV / extra chambers kept unregistered in _not_registered/. Still image, not a cine; uncalibrated (no depth scale).</sub>

**ECHO001 - A2C 2D** (ECHO001_A2C_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_A2C_v1.jpg" width="360">

<sub>LV and LA only (correct for A2C); severely enlarged LA; mitral leaflets visible. Still image, not a cine; uncalibrated (no depth scale).</sub>

**ECHO001 - A4C color Doppler mitral** (ECHO001_A4C_CFD_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_A4C_CFD_v1.jpg" width="360">

<sub>Central MR jet into enlarged LA with aliasing core, consistent with moderate MR. Colour box outline drawn; no colour bar or velocity scale (no text by design). Still image, not a cine; uncalibrated (no depth scale).</sub>

**ECHO001 - Subcostal IVC** (ECHO001_SC_IVC_AI, v1; clinical review: accepted)

<img src="HF001/ai/ECHO001_SC_IVC_v1.jpg" width="360">

<sub>Dilated IVC entering RA with hepatic vein confluence. Single still - respiratory collapse (<50%) cannot be shown. Still image, not a cine; uncalibrated (no depth scale).</sub>

### Computed phantom images (source of all measurements, segmentation and 3D)

**CT axial key slices (left: mediastinal window, right: lung window)**

<img src="HF001/phantom/CT001_axial_key_slices.jpg" width="360">

**CT coronal and sagittal reformats**

<img src="HF001/phantom/CT001_coronal_sagittal.jpg" width="360">

**3D meshes derived from the CT segmentation**

<img src="HF001/phantom/CT001_meshes.jpg" width="360">

**Chest X-ray lateral**

<img src="HF001/phantom/CXR001_LAT.jpg" width="360">

**Chest X-ray PA**

<img src="HF001/phantom/CXR001_PA.jpg" width="360">

**Echo A2C frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_A2C_01.jpg" width="360">

**Echo A2C frame 4 (systole)**

<img src="HF001/phantom/ECHO001_A2C_04.jpg" width="360">

**Echo A4C frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_A4C_01.jpg" width="360">

**Echo A4C frame 4 (systole)**

<img src="HF001/phantom/ECHO001_A4C_04.jpg" width="360">

**Echo A4C CFD frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_A4C_CFD_01.jpg" width="360">

**Echo A4C CFD frame 2**

<img src="HF001/phantom/ECHO001_A4C_CFD_02.jpg" width="360">

**Echo A4C CFD frame 3**

<img src="HF001/phantom/ECHO001_A4C_CFD_03.jpg" width="360">

**Echo A4C CFD frame 4**

<img src="HF001/phantom/ECHO001_A4C_CFD_04.jpg" width="360">

**Echo A4C CFD frame 5**

<img src="HF001/phantom/ECHO001_A4C_CFD_05.jpg" width="360">

**Echo A4C CFD frame 6**

<img src="HF001/phantom/ECHO001_A4C_CFD_06.jpg" width="360">

**Echo PLAX frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_PLAX_01.jpg" width="360">

**Echo PLAX frame 4 (systole)**

<img src="HF001/phantom/ECHO001_PLAX_04.jpg" width="360">

**Echo PSAX frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_PSAX_01.jpg" width="360">

**Echo PSAX frame 4 (systole)**

<img src="HF001/phantom/ECHO001_PSAX_04.jpg" width="360">

**Echo SC IVC frame 1 (end-diastole)**

<img src="HF001/phantom/ECHO001_SC_IVC_01.jpg" width="360">

**Echo SC IVC frame 4 (systole)**

<img src="HF001/phantom/ECHO001_SC_IVC_04.jpg" width="360">

**Echo contact sheet: end-diastole (left) vs end-systole (right) per view**

<img src="HF001/phantom/ECHO001_contact_ED_vs_ES.jpg" width="360">

## HF002 - Obesity-phenotype HFpEF (outpatient)

### AI-generated images (realism layer, default display in the chart except CT)

**CXR002 - CHEST PA** (CXR002_PA_AI, v1; clinical review: pending)

<img src="HF002/ai/CXR002_PA_v1.jpg" width="360">

<sub>Mild cardiomegaly matches report. Slight right costophrenic blunting although the report states no effusion (flagged by GPT). Body habitus looks slimmer and less female than the patient (BMI 35, female).</sub>

**CXR002 - CHEST LAT** (CXR002_LAT_AI, v1; clinical review: pending)

<img src="HF002/ai/CXR002_LAT_v1.jpg" width="360">

<sub>Normal lateral; no posterior effusion; consistent with report. Body habitus looks slimmer and less female than the patient (BMI 35, female).</sub>

**ECHO002 - PLAX 2D** (ECHO002_PLAX_AI, v1; clinical review: pending)

<img src="HF002/ai/ECHO002_PLAX_v1.jpg" width="360">

<sub>LA enlarged; LV wall thickening less obvious than reported (IVSd 1.3 cm). Single still, uncalibrated.</sub>

**ECHO002 - PSAX mid-papillary 2D** (ECHO002_PSAX_AI, v1; clinical review: pending)

<img src="HF002/ai/ECHO002_PSAX_v1.jpg" width="360">

<sub>Concentric LV hypertrophy with small cavity and papillary muscles - good match. Single still.</sub>

**ECHO002 - A4C 2D** (ECHO002_A4C_AI, v1; clinical review: pending)

<img src="HF002/ai/ECHO002_A4C_v1.jpg" width="360">

<sub>Thick LV walls, normal RV, enlarged LA (RA also looks enlarged; report says RA normal). Single still.</sub>

**ECHO002 - A2C 2D** (ECHO002_A2C_AI, v1; clinical review: pending)

<img src="HF002/ai/ECHO002_A2C_v1.jpg" width="360">

<sub>LV and LA only (correct view); LA looks larger than LAVI 38 mL/m2 implies. Single still.</sub>

**ECHO002 - Subcostal IVC** (ECHO002_SC_IVC_AI, v1; clinical review: pending)

<img src="HF002/ai/ECHO002_SC_IVC_v1.jpg" width="360">

<sub>Normal-calibre IVC entering RA with hepatic vein; respiratory collapse cannot be shown in a still.</sub>

**CT002 - CCTA KEY IMAGES** (CT002_KEY_AI, v1; clinical review: pending)

<img src="HF002/ai/CT002_PA_level_v1.jpg" width="360">
<img src="HF002/ai/CT002_ventricular_level_v1.jpg" width="360">
<img src="HF002/ai/CT002_basal_level_v1.jpg" width="360">

<sub>Coronary-phase contrast (left heart bright), thick septum, normal PA, no effusion - consistent. Hepatic steatosis and proximal LAD plaque not visible; axial key images, not coronary reformats. Full phantom CT stays default. Body habitus looks slimmer and less female than the patient (BMI 35, female).</sub>

### Computed phantom images (source of all measurements, segmentation and 3D)

**CT axial key slices (left: mediastinal window, right: lung window)**

<img src="HF002/phantom/CT002_axial_key_slices.jpg" width="360">

**CT coronal and sagittal reformats**

<img src="HF002/phantom/CT002_coronal_sagittal.jpg" width="360">

**Chest X-ray lateral**

<img src="HF002/phantom/CXR002_LAT.jpg" width="360">

**Chest X-ray PA**

<img src="HF002/phantom/CXR002_PA.jpg" width="360">

**Echo A2C frame 1 (end-diastole)**

<img src="HF002/phantom/ECHO002_A2C_01.jpg" width="360">

**Echo A2C frame 4 (systole)**

<img src="HF002/phantom/ECHO002_A2C_04.jpg" width="360">

**Echo A4C frame 1 (end-diastole)**

<img src="HF002/phantom/ECHO002_A4C_01.jpg" width="360">

**Echo A4C frame 4 (systole)**

<img src="HF002/phantom/ECHO002_A4C_04.jpg" width="360">

**Echo PLAX frame 1 (end-diastole)**

<img src="HF002/phantom/ECHO002_PLAX_01.jpg" width="360">

**Echo PLAX frame 4 (systole)**

<img src="HF002/phantom/ECHO002_PLAX_04.jpg" width="360">

**Echo PSAX frame 1 (end-diastole)**

<img src="HF002/phantom/ECHO002_PSAX_01.jpg" width="360">

**Echo PSAX frame 4 (systole)**

<img src="HF002/phantom/ECHO002_PSAX_04.jpg" width="360">

**Echo SC IVC frame 1 (end-diastole)**

<img src="HF002/phantom/ECHO002_SC_IVC_01.jpg" width="360">

**Echo SC IVC frame 4 (systole)**

<img src="HF002/phantom/ECHO002_SC_IVC_04.jpg" width="360">

**Echo contact sheet: end-diastole (left) vs end-systole (right) per view**

<img src="HF002/phantom/ECHO002_contact_ED_vs_ES.jpg" width="360">
