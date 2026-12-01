#!/usr/bin/env python3
"""Write image-generation prompts (one per DICOM instance) -> realism/image_prompts.json + realism/IMAGE_PROMPTS.md"""
import json, math
from pathlib import Path

HERE = Path(__file__).parent
K_ES = 0.72 ** (1 / 3)

def contraction(ph):
    return 0.5 * (1 - math.cos(2 * math.pi * ph / 0.66)) if ph < 0.66 else 0.0

def phase_desc(ph):
    s = contraction(ph)
    if ph == 0: return "end-diastole (QRS on ECG)", s
    if ph < 0.30: return "early-to-mid systole", s
    if ph < 0.37: return "end-systole (end of T wave)", s
    if ph < 0.50: return "isovolumic relaxation / early diastole", s
    if ph < 0.66: return "rapid filling (mitral E wave)", s
    if ph < 0.85: return "diastasis", s
    return "late diastole / atrial contraction (mitral A wave)", s

STYLE_US = ("Photorealistic transthoracic echocardiography still frame as displayed on a modern cardiac ultrasound machine: grayscale B-mode, "
            "fan-shaped sector with the apex at the top centre on a pure black background, realistic speckle texture, near-field chest-wall "
            "reverberation, slight lateral blurring with depth, small depth scale ticks on the right edge, single-lead green ECG trace along the bottom "
            "with a vertical yellow cursor marking the current phase. No patient name, no dates, no institution, no logos, no watermark. 4:3 landscape.")
STYLE_XR = ("Photorealistic digital chest radiograph (DR detector), clinical exposure and processing, grayscale only, bones bright, lungs dark, "
            "fine lung markings and rib cortices visible, natural noise. No text, no labels, no side markers, no patient information, no lines or devices.")
PATIENT = "Adult male aged 64, BMI 27, no implanted devices."
CONSIST = ("Keep EXACTLY the same anatomy, probe position, sector size, depth and grey-level appearance as the previous frame of this view; "
           "change ONLY the cardiac phase described.")

VIEWS = {
 "PLAX": ("parasternal long-axis view: right ventricular outflow at top, interventricular septum, LV cavity in the middle running from the apex on the "
          "LEFT of the image to the mitral valve, aortic root and aortic valve on the RIGHT with the left atrium below the aorta, descending aorta as a "
          "small circle behind the left atrium. Depth 16 cm."),
 "PSAX": ("parasternal short-axis view at mid-papillary level: circular left ventricle with a ring of myocardium and two papillary muscles (at "
          "roughly 4 and 8 o'clock), crescent-shaped right ventricle wrapping antero-laterally on the upper-left. Depth 16 cm."),
 "A4C": ("apical four-chamber view: apex at the top; LEFT VENTRICLE on the RIGHT side of the image, right ventricle on the left; left atrium bottom right, "
         "right atrium bottom left; mitral and tricuspid valves at the AV junction; interventricular and interatrial septa vertical in the midline. Depth 16 cm."),
 "A2C": ("apical two-chamber view: apex at the top; left ventricle only (anterior wall on the right, inferior wall on the left), mitral valve and "
         "left atrium below; no right heart visible. Depth 16 cm."),
}
DISEASE = ("Pathology: markedly dilated, spherical left ventricle (end-diastolic diameter 6.4 cm) with normal wall thickness and GLOBAL, uniform "
           "hypokinesis (LVEF about 28%: the walls barely thicken and move inward only slightly, no single akinetic segment); severely enlarged "
           "left atrium; right ventricle normal in size with mildly reduced motion; thin structurally normal mitral leaflets that are tethered toward the apex.")


def echo_frames(view, n=12):
    out = []
    for i in range(n):
        ph = i / n
        desc, s = phase_desc(ph)
        k = 1 - s * (1 - K_ES)
        lvedd = 6.4 * k
        mv = ("mitral leaflets CLOSED, coapting slightly on the atrial side of the annulus" if s > 0.15 else
              "mitral leaflets WIDE OPEN into the LV (E wave)" if 0.5 <= ph < 0.66 else
              "mitral leaflets partially open (A wave)" if ph >= 0.85 else
              "mitral leaflets partly open" if ph > 0.37 else "mitral leaflets just closing")
        av = (" Aortic valve cusps OPEN." if (s > 0.15 and view == "PLAX") else " Aortic valve closed." if view == "PLAX" else "")
        if view == "PSAX":
            mv = "mitral orifice not in plane"
        prompt = (f"{STYLE_US} {VIEWS[view]} {DISEASE} Cardiac phase: frame {i+1} of {n}, {desc}, heart rate 100 bpm, sinus rhythm. "
                  f"LV internal diameter in this frame about {lvedd:.1f} cm (end-diastole 6.4 cm, end-systole 5.7 cm); {mv}.{av} {PATIENT}"
                  + (f" {CONSIST}" if i else " This is the FIRST frame of the series and sets the reference appearance."))
        out.append({"series": f"ECHO001/{view}", "file": f"ECHO001_{view}/{i+1:02d}.png", "phase": round(ph, 3),
                    "lv_diameter_cm": round(lvedd, 2), "size": "1200x900", "prompt": prompt})
    return out


def cfd_frames():
    out = []
    for i, ph in enumerate([0.08, 0.18, 0.28, 0.4, 0.78, 0.9]):
        sys_ = contraction(ph) > 0.15
        color = ("Colour-flow Doppler box (trapezoid outlined in thin grey) over the mitral valve and left atrium. SYSTOLE: a central mitral "
                 "regurgitant jet arising at leaflet coaptation and extending into the left atrium as a turbulent mosaic (blue with green/yellow aliasing), "
                 "jet area about 30% of the left atrium (moderate secondary MR), narrow vena contracta about 4-5 mm. Mitral leaflets closed."
                 if sys_ else
                 "Colour-flow Doppler box (trapezoid outlined in thin grey) over the mitral valve and left atrium. DIASTOLE: laminar red/orange mitral "
                 "inflow streaming from the left atrium through the open leaflets toward the LV apex; no regurgitant jet.")
        prompt = (f"{STYLE_US} Colour Doppler mode with a red-over-blue velocity colour bar (+61/-61 cm/s) at the upper left. {VIEWS['A4C']} {DISEASE} "
                  f"{color} Frame {i+1} of 6. {PATIENT}" + (f" {CONSIST}" if i else ""))
        out.append({"series": "ECHO001/A4C_CFD", "file": f"ECHO001_A4C_CFD/{i+1:02d}.png", "phase": ph, "size": "1200x900", "prompt": prompt})
    return out


def ivc_frames():
    out = []
    for i in range(6):
        resp = 0.5 * (1 - math.cos(2 * math.pi * i / 6))
        d = 24 - 4 * resp
        prompt = (f"{STYLE_US} Subcostal view of the inferior vena cava: homogeneous liver parenchyma filling most of the sector, the IVC as a dark anechoic "
                  f"tube running obliquely toward the right atrium at the upper right, a hepatic vein joining it, the diaphragm as a bright curved line lower in the image. "
                  f"Plethoric IVC: diameter in this frame {d:.1f} mm (maximum 24 mm, less than 50% collapse with respiration); respiratory phase "
                  f"{'inspiration' if resp > 0.5 else 'expiration'}. Frame {i+1} of 6. {PATIENT}" + (f" {CONSIST}" if i else ""))
        out.append({"series": "ECHO001/SC_IVC", "file": f"ECHO001_SC_IVC/{i+1:02d}.png", "ivc_mm": round(d, 1), "size": "1200x900", "prompt": prompt})
    return out


CXR = [
 {"series": "CXR001/PA", "file": "CXR001_PA.png", "size": "2048x1700 (landscape) or 1700x2048 portrait detector", "prompt":
  f"{STYLE_XR} Upright posteroanterior (PA) chest radiograph, full inspiration, both lungs fully included from apices to costophrenic angles, "
  f"scapulae rotated off the lungs, patient's right on the viewer's left. {PATIENT} Findings: mild cardiomegaly with left-ventricular configuration "
  "(cardiothoracic ratio about 0.54); upper-lobe pulmonary venous redistribution (cephalization); prominent, indistinct hila; bilateral "
  "interstitial edema with peribronchial cuffing and hazy vessel margins; short horizontal Kerley B lines at both lateral lung bases; SMALL bilateral "
  "pleural effusions blunting the lateral costophrenic angles with a meniscus, right slightly larger than left; no focal consolidation; "
  "no pneumothorax; normal mediastinal width; no nodules visible."},
 {"series": "CXR001/LAT", "file": "CXR001_LAT.png", "size": "1700x2048 portrait", "prompt":
  f"{STYLE_XR} Upright LEFT LATERAL chest radiograph of the same patient, arms raised forward out of the lung fields, anterior chest on the viewer's "
  f"LEFT, spine on the right. {PATIENT} Findings: enlarged cardiac silhouette filling the retrosternal-to-retrocardiac space; interstitial edema; "
  "small bilateral pleural effusions blunting the POSTERIOR costophrenic sulci with fluid tracking a short distance up the posterior chest wall; "
  "thoracic vertebral bodies of normal height; no pneumothorax."},
]

CT_SLIDES = [  # presentation only - NOT for DICOM replacement (a 2D generator cannot keep 141 slices consistent)
 {"file": "slides/CT001_axial_lower.png", "prompt": "Photorealistic axial contrast-enhanced CT pulmonary angiogram slice at the level of the cardiac "
  "ventricles, mediastinal window (W 400 / L 40), standard radiological orientation (patient's right on viewer's left, anterior at top), black background, "
  "no text. 64-year-old man: enlarged heart; MODERATE bilateral pleural effusions layering dependently in the posterior chest, right larger than left, "
  "simple fluid density; bright enhancing compressed (atelectatic) lower-lobe lung floating just anterior to each effusion; bright contrast in pulmonary "
  "arteries with no filling defect; small calcified plaque along the left anterior descending artery."},
 {"file": "slides/CT001_axial_PA.png", "prompt": "Photorealistic axial CT pulmonary angiogram slice at the pulmonary artery bifurcation, mediastinal window, "
  "standard radiological orientation, black background, no text. Dilated main pulmonary artery (3.2 cm, larger than the adjacent ascending aorta) "
  "densely opacified with contrast and NO filling defect; posterior layering bilateral pleural effusions, right larger than left."},
 {"file": "slides/CT001_coronal_lung.png", "prompt": "Photorealistic coronal reformatted chest CT in lung window (W 1500 / L -600), black background, no text. "
  "Bilateral basal pleural effusions with adjacent compressive atelectasis of both lower lobes, right greater than left; mild smooth interlobular septal "
  "thickening and faint ground-glass at the bases; enlarged heart; otherwise normal lung parenchyma; a tiny 4 mm nodule in the right upper lobe."},
]


def main():
    items = CXR + [f for v in ("PLAX", "PSAX", "A4C", "A2C") for f in echo_frames(v)] + cfd_frames() + ivc_frames()
    (HERE / "image_prompts.json").write_text(json.dumps({"dicom_replacement": items, "presentation_only": CT_SLIDES}, indent=2))
    md = ["# HF001 image-generation prompts", "",
          f"{len(items)} images replace the DICOM pixels (`realism/wrap_dicom.py`); {len(CT_SLIDES)} CT images are for slides only.", ""]
    cur = None
    for it in items:
        if it["series"] != cur:
            cur = it["series"]; md += ["", f"## {cur}", ""]
        md += [f"**{it['file']}**", "", "> " + it["prompt"], ""]
    md += ["", "## CT key images (presentation only, do NOT put in DICOM)", ""]
    for it in CT_SLIDES:
        md += [f"**{it['file']}**", "", "> " + it["prompt"], ""]
    (HERE / "IMAGE_PROMPTS.md").write_text("\n".join(md))
    print(len(items), "DICOM prompts,", len(CT_SLIDES), "slide prompts")


if __name__ == "__main__":
    main()
