#!/usr/bin/env python3
"""Erect chest radiograph (PA + left lateral) as digitally reconstructed radiographs of the case phantom.
  python3 imaging/cxr_gen.py [hf001|hf002]"""
import json, sys, time
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import phantom
from phantom import Phantom
import common
from common import base_ds, set_pixels, dicom_uid

M = common.load_case(sys.argv)
CASE = common.CASE
if hasattr(M, "PHANTOM"):
    phantom.configure(M.PHANTOM)
OUT = HERE.parent / "out" / CASE
STUDY = common.study_of(M, "DX")
SID = STUDY["study_id"]
DX_SOP = "1.2.840.10008.5.1.4.1.1.1.1"
STEP = 1.0
FOV_Y = getattr(M, "CXR_FOV_Y", 165)
xs = np.arange(-210, 210, STEP); ys = np.arange(-FOV_Y, FOV_Y, STEP); zs = np.arange(170, -180, -STEP)


def mu(H):
    # linear attenuation (1/mm) ~ effective 60 keV; extra for bone (photoelectric)
    m = 0.0205 * (1 + H / 1000.0)
    m += np.where(H > 150, (H - 150) * 0.000008, 0)
    return np.clip(m, 0, None)


def project():
    ph = Phantom(getattr(M, "CXR_STATE", "day0_erect")); ph.calibrate(step=3.0)
    pa = np.zeros((len(zs), len(xs)), np.float32)
    lat = np.zeros((len(zs), len(ys)), np.float32)
    for i in range(0, len(zs), 8):
        pa[i:i + 8] = mu(ph.hu(xs, ys, zs[i:i + 8], arms=True)).sum(1) * STEP
        lat[i:i + 8] = mu(ph.hu(xs, ys, zs[i:i + 8], arms=False)).sum(2) * STEP
    return pa, lat, ph


def radiograph(P, scale, out_px=0.2):
    img = zoom(P, scale / out_px, order=3)
    lo, hi = np.percentile(img, 0.5), np.percentile(img, 99.7)
    v = np.clip((img - lo) / (hi - lo), 0, 1)
    base = gaussian_filter(v, 250)
    v = 0.55 * v + 0.45 * (v - base) + 0.25         # mild large-kernel equalisation
    v = v + 0.6 * (v - gaussian_filter(v, 3.0))     # edge enhancement
    lo, hi = np.percentile(v, 1), np.percentile(v, 99.5)
    v = np.clip((v - lo) / (hi - lo), 0, 1) ** 1.15
    rng = np.random.default_rng(11)
    v = v + gaussian_filter(rng.standard_normal(v.shape).astype(np.float32), 0.8) * 0.012
    return np.clip(v * 4095, 0, 4095).astype(np.uint16)


def write(img, key, series_no, desc, view_pos, laterality_note):
    d = OUT / "dicom" / SID / key; d.mkdir(parents=True, exist_ok=True)
    uid = dicom_uid(CASE, SID, key, "1")
    ds = base_ds(DX_SOP, uid, STUDY, key, series_no, "DX", desc, 1)
    ds.ImageType = ["ORIGINAL", "PRIMARY"]
    ds.PresentationIntentType = "FOR PRESENTATION"
    ds.ViewPosition = view_pos; ds.PatientOrientation = ["L", "F"] if view_pos == "PA" else ["P", "F"]
    ds.BodyPartExamined = "CHEST"; ds.KVP = 120; ds.ExposureInuAs = 2000
    ds.DistanceSourceToDetector = 1800; ds.DistanceSourceToPatient = 1650
    ds.ImagerPixelSpacing = [0.2, 0.2]; ds.PixelSpacing = [0.2, 0.2]
    ds.WindowCenter = 2048; ds.WindowWidth = 4096
    ds.RescaleIntercept = 0; ds.RescaleSlope = 1
    ds.Laterality = ""; ds.ImageLaterality = "U"
    ds.SeriesDescription = desc; ds.AcquisitionDeviceProcessingDescription = laterality_note
    set_pixels(ds, img)
    ds.BitsStored = 12; ds.HighBit = 11
    ds.save_as(d / "0001.dcm", enforce_file_format=True)
    return {"series_uid": dicom_uid(CASE, SID, key), "modality": "DX", "sop_class": DX_SOP, "description": desc,
            "number": series_no, "instances": [{"uid": uid, "number": 1}]}


def ctr(P):
    """cardiothoracic ratio estimated from phantom geometry at heart level (for report consistency)."""
    return None


def main():
    t = time.time()
    pa, lat, ph = project()
    print("projected", f"{time.time()-t:.0f}s", "eff levels", ph.eff_level)
    # PA: image columns = x ascending -> patient right on viewer's left (standard)
    pa_img = radiograph(pa, STEP)
    # lateral (left lateral): anterior on viewer's left -> columns y ascending (y- = anterior)
    lat_img = radiograph(lat, STEP)
    man = {"study_uid": dicom_uid(CASE, SID), "series": {}}
    man["series"]["PA"] = write(pa_img, "PA", 1, "CHEST PA", "PA", "erect PA, 180 cm")
    man["series"]["LAT"] = write(lat_img, "LAT", 2, "CHEST LAT", "LL", "erect left lateral")
    d = OUT / "previews"; d.mkdir(parents=True, exist_ok=True)
    for name, im in ((f"{SID}_PA.png", pa_img), (f"{SID}_LAT.png", lat_img)):
        Image.fromarray((im / 16).astype(np.uint8)).save(d / name)
    p = OUT / "dicom" / "manifest.json"
    allm = json.loads(p.read_text()) if p.exists() else {}
    allm[SID] = man
    p.write_text(json.dumps(allm, indent=1))
    print("done", f"{time.time()-t:.0f}s", pa_img.shape, lat_img.shape)


if __name__ == "__main__":
    main()
