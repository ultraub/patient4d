#!/usr/bin/env python3
"""Contrast CT of the case phantom -> DICOM CT (mediastinal + lung kernel), DICOM SEG, GLB meshes, PNG previews, manifest.
  python3 imaging/ct_gen.py [hf001|hf002]"""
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
CTP = getattr(M, "CT_PROFILE", {})
OUT = HERE.parent / "out" / CASE
STUDY = common.study_of(M, "CT")
SID = STUDY["study_id"]
CT_SOP = "1.2.840.10008.5.1.4.1.1.2"

N, PIX = 384, 1.0
xs = -192 + PIX / 2 + np.arange(N) * PIX
ys = -192 + PIX / 2 + np.arange(N) * PIX
zs = np.arange(110.0, -172.0, -2.0)            # superior -> inferior, 2 mm
UP = 512 / N                                   # export 512 x 512 @ 0.75 mm
LABELS = CTP.get("labels", ["lung_right", "lung_left", "lung_right.upper_lobe", "lung_right.lower_lobe", "lung_left.lower_lobe", "heart",
                            "pleural_space_right", "pleural_space_left", "atelectasis"])


def build_volume():
    ph = Phantom(CTP.get("state", "day14_supine")); ph.calibrate(step=2.0)
    H = np.empty((len(zs), N, N), np.float32)
    lab = {k: np.zeros((len(zs), N, N), bool) for k in LABELS}
    for i in range(0, len(zs), 10):
        h, l = ph.hu(xs, ys, zs[i:i + 10], want_labels=True)
        H[i:i + 10] = h
        for k in LABELS:
            lab[k][i:i + 10] = l[k]
    vox = PIX * PIX * 2 / 1000
    vols = {k: round(float(v.sum() * vox), 1) for k, v in lab.items()}
    return H, lab, vols, ph


def write_series(H, key, series_no, desc, wc, ww, kernel):
    d = OUT / "dicom" / SID / key; d.mkdir(parents=True, exist_ok=True)
    insts, dss = [], []
    for i, z in enumerate(zs):
        img = zoom(H[i], UP, order=1)
        stored = np.clip(np.round(img) + 1024, 0, 4095).astype(np.uint16)
        uid = dicom_uid(CASE, SID, key, str(i + 1))
        ds = base_ds(CT_SOP, uid, STUDY, key, series_no, "CT", desc, i + 1)
        ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
        ds.FrameOfReferenceUID = dicom_uid(CASE, SID, "FOR")
        ds.PositionReferenceIndicator = ""
        ds.PatientPosition = "HFS"; ds.BodyPartExamined = "CHEST"
        ds.ImagePositionPatient = [float(xs[0] - PIX / 2 + PIX / UP / 2), float(ys[0] - PIX / 2 + PIX / UP / 2), float(z)]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
        ds.PixelSpacing = [PIX / UP, PIX / UP]; ds.SliceThickness = 2.0; ds.SpacingBetweenSlices = 2.0
        ds.SliceLocation = float(z)
        ds.KVP = 100; ds.XRayTubeCurrent = 180; ds.ConvolutionKernel = kernel; ds.ReconstructionDiameter = 384
        ds.ContrastBolusAgent = "Iohexol 350"; ds.ContrastBolusRoute = "IV"; ds.ContrastBolusVolume = CTP.get("contrast_ml", 80)
        ds.RescaleIntercept = -1024; ds.RescaleSlope = 1; ds.RescaleType = "HU"
        ds.WindowCenter = wc; ds.WindowWidth = ww
        ds.AcquisitionNumber = 1
        set_pixels(ds, stored)
        ds.BitsStored = 12; ds.HighBit = 11
        ds.save_as(d / f"{i + 1:04d}.dcm", enforce_file_format=True)
        insts.append({"uid": uid, "number": i + 1}); dss.append(ds)
    return {"series_uid": dicom_uid(CASE, SID, key), "modality": "CT", "sop_class": CT_SOP, "description": desc,
            "number": series_no, "instances": insts}, dss


def write_seg(dss, lab):
    import highdicom as hd
    from pydicom.sr.codedict import codes
    specs = CTP.get("seg_specs", [("lung_right", "3341006", "Right lung", "123037004", "Anatomical Structure"),
             ("lung_left", "44029006", "Left lung", "123037004", "Anatomical Structure"),
             ("heart", "80891009", "Heart", "123037004", "Anatomical Structure"),
             ("pleural_space_right", "60046008", "Pleural effusion", "49755003", "Morphologically Altered Structure"),
             ("pleural_space_left", "60046008", "Pleural effusion", "49755003", "Morphologically Altered Structure"),
             ("atelectasis", "46621007", "Atelectasis", "49755003", "Morphologically Altered Structure")])
    algo = hd.AlgorithmIdentificationSequence(name="Patient4D phantom ground truth (stands in for AI model)", version="1.0",
                                              family=codes.cid7162.ArtificialIntelligence)
    descs, masks = [], []
    for i, (k, code, meaning, cat, catm) in enumerate(specs, 1):
        lat = " right" if k.endswith("right") and "lung" not in k else " left" if k.endswith("left") and "lung" not in k else ""
        descs.append(hd.seg.SegmentDescription(
            segment_number=i, segment_label=(meaning + lat).strip()[:64],
            segmented_property_category=hd.sr.CodedConcept(cat, "SCT", catm),
            segmented_property_type=hd.sr.CodedConcept(code, "SCT", meaning),
            algorithm_type=hd.seg.SegmentAlgorithmTypeValues.AUTOMATIC, algorithm_identification=algo))
        masks.append(np.stack([zoom(lab[k][j].astype(np.uint8), UP, order=0) for j in range(len(zs))]).astype(bool))
    arr = np.stack(masks, -1)
    uid = dicom_uid(CASE, SID, "SEG_AI", "1")
    seg = hd.seg.Segmentation(
        source_images=dss, pixel_array=arr, segmentation_type=hd.seg.SegmentationTypeValues.BINARY,
        segment_descriptions=descs, series_instance_uid=dicom_uid(CASE, SID, "SEG_AI"), series_number=3,
        sop_instance_uid=uid, instance_number=1, manufacturer="Patient4D Synthetic", manufacturer_model_name="Analytic phantom v1",
        software_versions="1.0", device_serial_number="P4D-0001", series_description="AI segmentation (UNREVIEWED)")
    d = OUT / "dicom" / SID / "SEG_AI"; d.mkdir(parents=True, exist_ok=True)
    seg.save_as(d / "0001.dcm")
    return {"series_uid": dicom_uid(CASE, SID, "SEG_AI"), "modality": "SEG", "sop_class": seg.SOPClassUID,
            "description": next(x["description"] for x in STUDY["series"] if x["modality"] == "SEG"), "number": 3,
            "instances": [{"uid": uid, "number": 1}]}


COLORS = {"lung_right": (235, 170, 170, 90), "lung_left": (235, 170, 170, 90), "lung_right.upper_lobe": (240, 190, 160, 110),
          "lung_right.lower_lobe": (220, 150, 160, 110), "lung_left.lower_lobe": (220, 150, 160, 110), "heart": (200, 40, 50, 255),
          "pleural_space_right": (60, 140, 235, 200), "pleural_space_left": (60, 140, 235, 200), "atelectasis": (150, 60, 160, 230),
          "heart.left_ventricle": (205, 55, 60, 140), "lv_myocardium": (170, 30, 45, 255), "heart.left_atrium": (230, 120, 70, 230)}


def write_meshes(lab):
    import trimesh
    from skimage.measure import marching_cubes
    d = OUT / "meshes"; d.mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene(); index = []
    by_label = {m.get("label", m["anatomy"]): m for m in STUDY["meshes"]}
    for k, m in by_label.items():
        vol = gaussian_filter(lab[k][:, ::2, ::2].astype(np.float32), 1.0)
        vol = np.pad(vol, 1)
        v, f, _, _ = marching_cubes(vol, 0.5, spacing=(2.0, 2.0, 2.0))
        v -= 2.0
        z = zs[0] - v[:, 0]; y = ys[0] + v[:, 1]; x = xs[0] + v[:, 2]
        # LPS (mm) -> glTF (m): X = patient left, Y = superior, Z = anterior
        verts = np.stack([x, z, -y], 1) / 1000.0
        mesh = trimesh.Trimesh(verts, f[:, ::-1], process=True)
        trimesh.smoothing.filter_taubin(mesh, iterations=10)
        mesh.fix_normals()
        mesh.visual.face_colors = COLORS[k]
        mesh.export(d / f"{m['asset_id']}.glb")
        scene.add_geometry(mesh, node_name=k, geom_name=m["asset_id"])
        index.append({"asset_id": m["asset_id"], "anatomy": m["anatomy"], "label": k, "file": f"meshes/{m['asset_id']}.glb",
                      "faces": int(len(mesh.faces)), "volume_mL": round(float(abs(mesh.volume)) * 1e6, 1)})
    scene.export(d / f"{CASE}_{SID}_thorax_scene.glb")
    (d / "mesh_index.json").write_text(json.dumps({"coordinate_system": "glTF meters; X=patient left, Y=superior, Z=anterior; origin = CT isocentre (DICOM LPS 0,0,0)",
                                                    "source": f"DICOM {SID} {STUDY['series'][0]['key']}, FrameOfReference " + dicom_uid(CASE, SID, "FOR"),
                                                    "meshes": index}, indent=2))
    return index


def previews(H_cta, H_lung):
    d = OUT / "previews"; d.mkdir(parents=True, exist_ok=True)
    w = lambda a, c, ww: (np.clip((a - (c - ww / 2)) / ww, 0, 1) * 255).astype(np.uint8)
    tiles = []
    for zz in (60, 20, -20, -60):
        i = int(np.argmin(abs(zs - zz)))
        tiles.append(np.concatenate([w(H_cta[i], 100, 700), w(H_lung[i], -600, 1500)], 1))
    Image.fromarray(np.concatenate(tiles, 0)).resize((768, 1536)).save(d / f"{SID}_axial_key_slices.png")
    cor = np.repeat(H_cta[:, 200, :], 2, 0); sag = np.repeat(H_cta[:, :, 120], 2, 0)
    Image.fromarray(np.concatenate([w(cor, 40, 500), w(sag, 40, 500)], 1)).save(d / f"{SID}_coronal_sagittal.png")


def main():
    t = time.time()
    H, lab, vols, ph = build_volume()
    print("volume", H.shape, f"{time.time()-t:.0f}s", vols)
    rng = np.random.default_rng(7)
    Hs = gaussian_filter(H, (0.4, 0.7, 0.7))
    n = gaussian_filter(rng.standard_normal(H.shape).astype(np.float32), (0, 0.6, 0.6)); n /= n.std()
    H_cta = Hs + 14 * n
    H_lung = Hs + 0.9 * (Hs - gaussian_filter(Hs, (0, 1.2, 1.2))) + 26 * n
    del n
    man = {"study_uid": dicom_uid(CASE, SID), "series": {}}
    med, lun = STUDY["series"][0], STUDY["series"][1]
    s1, dss = write_series(H_cta, med["key"], 1, med["description"], 100, 700, "STANDARD")
    man["series"][med["key"]] = s1
    s2, _ = write_series(H_lung, lun["key"], 2, lun["description"], -600, 1500, "LUNG")
    man["series"][lun["key"]] = s2
    print("dicom written", f"{time.time()-t:.0f}s")
    man["series"]["SEG_AI"] = write_seg(dss, lab)
    print("seg written", f"{time.time()-t:.0f}s")
    man["meshes"] = write_meshes(lab)
    man["ground_truth_volumes_mL"] = vols
    previews(H_cta, H_lung)
    p = OUT / "dicom" / "manifest.json"
    allm = json.loads(p.read_text()) if p.exists() else {}
    allm[SID] = man
    p.write_text(json.dumps(allm, indent=1))
    print("done", f"{time.time()-t:.0f}s")


if __name__ == "__main__":
    main()
