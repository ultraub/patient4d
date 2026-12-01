#!/usr/bin/env python3
"""Export conditioning inputs for realistic generators (run on any machine; no GPU needed).
- CT001_labelmap.nii.gz : phantom ground-truth label map on the CT grid (384x384x141, 1x1x2 mm, LPS->RAS handled)
  -> remap labels to MAISI's label_dict.json indices (see label_table.json) and use as ControlNet condition.
- prompts.json          : text/parameter conditioning for CXR (RoentGen-class) and echo (EchoNet-Synthetic / EchoFlow-class).
"""
import json, sys
from pathlib import Path
import numpy as np, nibabel as nib
HERE = Path(__file__).parent; ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "imaging"), str(ROOT)]
import ct_gen  # reuses the exact CT grid + phantom

ORDER = ["lung_right", "lung_left", "heart", "pleural_space_right", "pleural_space_left", "atelectasis"]

def main():
    H, lab, vols, _ = ct_gen.build_volume()
    lm = np.zeros(H.shape, np.uint8)
    for i, k in enumerate(ORDER, 1):
        lm[lab[k]] = i
    # body / bone masks from HU help MAISI keep the body outline and skeleton
    lm[(lm == 0) & (H > 250)] = 7
    lm[(lm == 0) & (H > -500)] = 8
    vol = np.transpose(lm, (2, 1, 0))[:, :, ::-1]          # (x, y, z ascending)
    aff = np.diag([-1.0, -1.0, 2.0, 1.0])                   # LPS->RAS flip of x,y; 1 mm in-plane, 2 mm slices
    aff[:3, 3] = [-ct_gen.xs[0], -ct_gen.ys[0], ct_gen.zs[-1]]
    nib.save(nib.Nifti1Image(vol, aff), HERE / "CT001_labelmap.nii.gz")
    (HERE / "label_table.json").write_text(json.dumps({
        "labels": {str(i): k for i, k in enumerate(ORDER, 1)} | {"7": "bone (HU>250)", "8": "other body soft tissue"},
        "note": "Remap to MAISI label_dict.json (e.g. lungs -> its lung-lobe labels, heart, pleural effusion if present in your MAISI version); "
                "keep voxel spacing 1x1x2 mm and dims 384x384x141 so outputs drop straight into wrap_dicom.py.",
        "ground_truth_volumes_mL": vols}, indent=2))
    print("wrote CT001_labelmap.nii.gz", lm.shape, vols)

if __name__ == "__main__":
    main()
