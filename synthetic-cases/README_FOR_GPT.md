# Instructions for the image-generating assistant

You are generating synthetic medical images for a FICTIONAL patient (case HF001, "Marcus Delane", 64 M) for an RSNA hackathon demo.
Nothing here is real patient data. The clinical story is in `out/HF001/case.json`; the reports the images must match are in
`out/HF001/documents/CXR001_report.txt`, `ECHO001_report.txt` and `CT001_report.txt`.

## What to make
All prompts are in `realism/IMAGE_PROMPTS.md` (same content as `realism/image_prompts.json`).
1. **Chest X-ray**: `CXR001_PA.png`, `CXR001_LAT.png`.
2. **Echo**: one folder per view with frames `01.png ... NN.png`:
   `ECHO001_PLAX/` (12), `ECHO001_PSAX/` (12), `ECHO001_A4C/` (12), `ECHO001_A2C/` (12), `ECHO001_A4C_CFD/` (6), `ECHO001_SC_IVC/` (6).
3. **CT key images for slides** (optional): `slides/*.png`. These are presentation-only and are NOT put into DICOM.

## Rules
- Generate frame 01 of each echo view first, then create frames 02..NN by **editing frame 01** (or the previous frame) so the anatomy,
  probe position, sector and texture stay identical and only the cardiac phase changes. Inconsistent frames are worse than fewer frames;
  if consistency fails, deliver frames 01 (end-diastole) and 05 (end-systole) and say so.
- No burned-in names, dates, MRNs, institutions, logos or watermarks.
- Standard orientations: PA CXR with patient's right on viewer's left; A4C with the LV on the right of the image and apex at the top.
- Grayscale for CXR and B-mode echo; colour only in `ECHO001_A4C_CFD`.
- Reference compositions (cartoon phantoms with correct geometry) are in `out/HF001/previews/` (e.g. `ECHO001_A4C_01.png`, `CXR001_PA.png`).
  Use them for layout and proportions only; the output should look like a real study.
- Return everything as one zip with the folder/file names above.

## After generation (done by the team, not by you)
`python3 realism/wrap_dicom.py cxr PA CXR001_PA.png`, `... echo A4C ECHO001_A4C/` etc. swaps the pixels into the existing DICOM
files so all FHIR links stay valid. The frame count per echo view must match the numbers above.
