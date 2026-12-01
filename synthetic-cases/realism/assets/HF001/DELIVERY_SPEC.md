# HF001 realism images: delivery spec (for the image generator)

Deliver PNGs only (no DICOM needed). Claude Code wraps them with `realism/ingest.py`.
Rules for every image: no burned-in text, names, dates, measurements, calipers or logos; no composites; one view per file.
Clinical source of truth = `out/HF001/documents/*_report.txt` + `out/HF001/case.json`. Images should match the reports, not the reverse.

| Folder / file name | Kind | Notes |
|---|---|---|
| `CXR001/CXR001_PA_v2.png` | still, grayscale | Revision of v1: more evident small bilateral effusions (blunted CP angles, R > L), interstitial edema, Kerley B lines. CTR ~0.54. |
| `CXR001/CXR001_LAT_v1.png` | still, grayscale | Left lateral, same patient look as the PA; posterior CP angle blunting. |
| `ECHO001/PLAX/01.png ... NN.png` | cine frames | Same heart in every frame, one cardiac cycle starting at end-diastole. Any frame count (12 recommended); state the frame interval (e.g. 50 ms). |
| `ECHO001/PSAX/`, `A4C/`, `A2C/`, `SC_IVC/` | cine frames | As above. Valve timing: mitral closed from end-diastole through systole and isovolumic relaxation, open in rapid filling and atrial kick; at HR 100 E and A largely fuse; aortic valve (PLAX) opens in systole only. IVC 2.4 cm, collapses < 50 % with respiration. |
| `ECHO001/A4C_CFD/` | cine frames, colour | Moderate central MR jet in systole only; normal-colour inflow in diastole. |
| `CT001/CT001_PA_level.png`, `CT001_ventricles.png`, `CT001_bases.png` | stills, grayscale | Axial CTA, mediastinal window: PA 32 mm without filling defect; dilated LV; moderate bilateral effusions with compressive lower-lobe atelectasis (R 650 mL > L 410 mL). |

Report back for each set: generator/model name, date, and anything you could not satisfy (e.g. frame-to-frame consistency).
