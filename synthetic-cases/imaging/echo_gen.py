#!/usr/bin/env python3
"""
Synthetic TTE still frames (one cardiac cycle per view).  python3 imaging/echo_gen.py [hf001|hf002]
Geometry/physiology come from case.ECHO_PROFILE (defaults = HF001: dilated LV (LVEDD 64 mm), global hypokinesis,
EF ~28% (linear scale 0.896 at end-systole -> volume ratio 0.72), dilated LA, moderate central MR, plethoric IVC).
Physics-lite: echogenicity map sampled in beam (polar) space, Rayleigh speckle with depth-dependent lateral PSF,
attenuation + TGC, log compression, scan conversion.
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import common
from common import base_ds, set_pixels, dicom_uid

M = common.load_case(sys.argv)
CASE = common.CASE
OUT = HERE.parent / "out" / CASE
STUDY = common.study_of(M, "US")
SID = STUDY["study_id"]
# view geometry (mm) + physiology; HF001 values are the defaults
P = dict(hr=100, esv_ratio=0.72, wall=9.0, thick=1.0, lv_r_a4c=26, lv_half_plax=32, lv_r_psax=32, mv_half=22,
         rv_cx=-27, rv_rx=17, la_a4c=(27, 25), la_plax=(26, 24), ivc_mm=24, ivc_collapse=4, effusion=True)
P.update(getattr(M, "ECHO_PROFILE", {}))
US_SOP = "1.2.840.10008.5.1.4.1.1.6.1"
W, Hh = 800, 600
APEX = (400, 48)
DEPTH = 160.0                      # mm
PXMM = 520 / DEPTH                 # 3.25 px/mm
HALF_ANG = np.deg2rad(38)
HR = P["hr"]
K_ES = P["esv_ratio"] ** (1 / 3)   # linear scale at end-systole


def contraction(ph):
    """0 at end-diastole, 1 at end-systole (ph=0.33)."""
    if ph < 0.66:
        return 0.5 * (1 - np.cos(2 * np.pi * ph / 0.66))
    return 0.0


def ell(x, y, cx, cy, rx, ry, rot=0.0):
    c, s = np.cos(rot), np.sin(rot)
    dx, dy = x - cx, y - cy
    u, v = c * dx + s * dy, -s * dx + c * dy
    return (u / rx) ** 2 + (v / ry) ** 2


# ------------------------------------------------------------------ views: echogenicity in mm (x lateral, y depth)
BLOOD, MYO, PERI, VALVE, TISSUE = 0.035, 0.42, 1.0, 0.85, 0.22


def view_a4c(x, y, ph, a2c=False):
    s = contraction(ph); k = 1 - s * (1 - K_ES)
    E = np.full(x.shape, 0.06); E[y < 16] = 0.55                         # chest wall near field
    t = P["wall"] * (1 + 0.22 * P["thick"] * s)
    # LV (right of image), scaled about apex; base descends toward apex
    lvx, lvy, rx, ry = (0.0 if a2c else 17.0), 14 + 50 * k, P["lv_r_a4c"] * k, 50 * k
    peri = ell(x, y, 4 if not a2c else 0, 78, 64 if not a2c else 44, 78) <= 1
    E[peri] = TISSUE
    E[np.abs(ell(x, y, 4 if not a2c else 0, 78, 64 if not a2c else 44, 78) - 1) < 0.05] = PERI
    lv_wall = (ell(x, y, lvx, lvy, rx + t, ry + t) <= 1) & (y < 116 - 6 * s)
    E[lv_wall] = MYO
    if not a2c:
        rv_wall = (ell(x, y, P["rv_cx"], 80 + 3 * s, P["rv_rx"] * (1 - 0.08 * s) + 5, 36 + 5) <= 1) & (y < 116)
        E[rv_wall & ~lv_wall] = MYO * 0.9
        rv_cav = (ell(x, y, P["rv_cx"], 80 + 3 * s, P["rv_rx"] * (1 - 0.08 * s), 36) <= 1) & (y < 112)
        E[rv_cav & ~lv_wall if P.get("keep_septum") else rv_cav] = BLOOD                 # keep_septum: thick (LVH) septum stays intact
    E[(ell(x, y, lvx, lvy, rx, ry) <= 1) & (y < 112 - 6 * s)] = BLOOD
    # atria (LA dilated), interatrial septum
    ann = 114 - 6 * s
    lax, lay = P["la_a4c"]
    la = ell(x, y, lvx + (2 if not a2c else 0), ann + 26, lax, lay + 2 * s) <= 1
    E[(ell(x, y, lvx + 2, ann + 26, lax + 3, lay + 3) <= 1) & (y > ann - 2)] = MYO * 0.6
    if not a2c:
        E[(ell(x, y, -26, ann + 22, 23, 23) <= 1) & (y > ann - 2)] = MYO * 0.6
        E[(ell(x, y, -26, ann + 22, 20, 20) <= 1) & (y > ann)] = BLOOD
    E[la & (y > ann)] = BLOOD
    # mitral leaflets: open (diastole) toward apex, closed (systole) coapt slightly on LA side
    for side in (-1, 1):
        hx, hy = lvx + side * P["mv_half"] * k, ann
        if s > 0.15:
            tx, ty = lvx + side * 3, ann + 3
        else:
            open_ = 1.0 if 0.72 < ph < 0.9 or 0.92 < ph else 0.6
            tx, ty = hx - side * 6, hy - 20 * open_
        n = np.linspace(0, 1, 40)
        px, py = hx + (tx - hx) * n, hy + (ty - hy) * n
        for qx, qy in zip(px, py):
            E[(x - qx) ** 2 + (y - qy) ** 2 < 1.6 ** 2] = VALVE
    if not a2c:  # tricuspid leaflets
        for side in (-1, 1):
            hx, hy = -27 + side * 16, ann - 2
            tx, ty = (-27 + side * 2, hy + 2) if s > 0.15 else (hx - side * 5, hy - 16)
            for nn in np.linspace(0, 1, 30):
                E[(x - (hx + (tx - hx) * nn)) ** 2 + (y - (hy + (ty - hy) * nn)) ** 2 < 1.3 ** 2] = VALVE
    # small left pleural effusion lateral to LA (anechoic) - noted in report
    if P["effusion"]:
        E[(ell(x, y, 66, 150, 16, 9) <= 1)] = 0.01
    return E


def view_plax(x, y, ph):
    s = contraction(ph); k = 1 - s * (1 - K_ES)
    E = np.full(x.shape, 0.06); E[y < 16] = 0.55
    cy = 88; half = P["lv_half_plax"] * k                  # LVEDD = 2 * lv_half_plax at end-diastole
    st, pt = P["wall"] * (1 + 0.18 * P["thick"] * s), P["wall"] * (1 + 0.2 * P["thick"] * s)
    tilt = -0.12                                           # long axis slightly tilted
    yl = y - tilt * x
    body = ell(x, yl, -20, cy, 92, half + st + 26) <= 1
    E[body & (x < 40)] = TISSUE
    # RV (anterior), septum, LV cavity, posterior wall, pericardium (all as nested ellipses truncated at the base)
    base = x < 14 + 4 * s
    E[(ell(x, yl, -20, cy - half - st - 10, 80, 14) <= 1) & (x < 22)] = MYO * 0.8
    E[(ell(x, yl, -20, cy - half - st - 10, 76, 10) <= 1) & (x < 20)] = BLOOD
    E[(ell(x, yl, -20, cy, 90, half + st) <= 1) & (yl < cy) & base] = MYO
    E[(ell(x, yl, -20, cy, 90, half + pt) <= 1) & (yl >= cy) & (x < 24)] = MYO
    E[(ell(x, yl, -20, cy, 86, half) <= 1) & (x < 24)] = BLOOD
    E[(np.abs(ell(x, yl, -20, cy, 91, half + pt + 3) - 1) < 0.04) & (yl > cy)] = PERI
    # aortic root continues from septum; LA posterior to aorta
    ay = cy - half - 2
    E[(x > 12) & (x < 62) & (yl > ay - 6) & (yl < ay)] = MYO * 0.9
    E[(x > 12) & (x < 62) & (yl >= ay) & (yl < ay + 28)] = BLOOD
    E[(x > 12) & (x < 62) & (yl >= ay + 28) & (yl < ay + 32)] = MYO * 0.9
    E[(ell(x, yl, 44, ay + 58, *P["la_plax"]) <= 1) & (yl > ay + 32)] = BLOOD          # LA (HF001 48 mm)
    if s > 0.1:
        for yy_ in (ay + 3, ay + 25):
            E[(np.abs(yl - yy_) < 1.2) & (x > 18) & (x < 32)] = VALVE
    else:
        E[(np.abs(x - 22) < 1.2) & (yl > ay + 2) & (yl < ay + 26)] = VALVE
    # mitral leaflets: anterior from aortic root, posterior from posterior annulus
    for (hx, hy, L, a_open, a_closed) in ((14, ay + 30, 26, 205, 300), (24, cy + half, 14, 150, 60)):
        ang = np.deg2rad(a_closed if s > 0.15 else a_open)
        for nn in np.linspace(0, 1, 40):
            E[(x - (hx + np.cos(ang) * L * nn)) ** 2 + (yl - (hy - np.sin(ang) * L * nn)) ** 2 < 1.5 ** 2] = VALVE
    E[ell(x, y, 38, 148, 10, 10) <= 1] = BLOOD                                         # descending aorta
    E[np.abs(ell(x, y, 38, 148, 11.5, 11.5) - 1) < 0.12] = MYO
    return E


def view_psax(x, y, ph):
    s = contraction(ph); k = 1 - s * (1 - K_ES)
    E = np.full(x.shape, 0.06); E[y < 16] = 0.55
    c = (8, 86); r = P["lv_r_psax"] * k; t = P["wall"] * (1 + 0.22 * P["thick"] * s)
    E[ell(x, y, c[0], c[1], r + t + 22, r + t + 18) <= 1] = TISSUE
    E[np.abs(ell(x, y, c[0], c[1], r + t + 3, r + t + 3) - 1) < 0.05] = PERI
    rv = (ell(x, y, c[0] - 16, c[1] - 14, r + t + 16, r + t + 10) <= 1) & (ell(x, y, c[0], c[1], r + t, r + t) > 1)
    E[(ell(x, y, c[0] - 16, c[1] - 14, r + t + 21, r + t + 15) <= 1) & (ell(x, y, c[0], c[1], r + t, r + t) > 1)] = MYO * 0.85
    E[rv & (y < c[1] + 8) & (x < c[0] + 12)] = BLOOD
    E[ell(x, y, c[0], c[1], r + t, r + t) <= 1] = MYO
    E[ell(x, y, c[0], c[1], r, r) <= 1] = BLOOD
    for ang in (np.deg2rad(130), np.deg2rad(40)):                                    # papillary muscles
        px, py = c[0] + np.cos(ang) * (r - 7), c[1] + np.sin(ang) * (r - 7)
        E[ell(x, y, px, py, 6, 5) <= 1] = MYO
    return E


def view_ivc(x, y, ph):
    resp = 0.5 * (1 - np.cos(2 * np.pi * ph))                                       # inspiration fraction
    d = P["ivc_mm"] - P["ivc_collapse"] * resp                                      # HF001 24 -> 20 mm: <50% collapse
    E = np.full(x.shape, 0.30)                                                      # liver
    E[y < 12] = 0.5
    E[np.abs(ell(x, y, 0, 18, 200, 8) - 1) < 0.08] = 0.8                            # liver capsule
    cy = 70 - 0.18 * x
    E[(np.abs(y - cy) < d / 2) & (x < 46)] = BLOOD                                  # IVC
    E[(np.abs(y - cy) < d / 2 + 1.5) & (np.abs(y - cy) >= d / 2) & (x < 46)] = 0.7
    E[ell(x, y, 62, 50, 26, 22) <= 1] = BLOOD                                       # RA
    hv = np.abs((y - cy) + 0.9 * (x - 10)) < 5                                      # hepatic vein
    E[hv & (y < cy) & (y > 30) & (x > -10) & (x < 12)] = BLOOD
    E[(np.abs(y - 128) < 1.5)] = 0.9                                                # diaphragm
    return E


VIEWS = {"PLAX": view_plax, "PSAX": view_psax, "A4C": view_a4c, "A2C": lambda x, y, p: view_a4c(x, y, p, a2c=True),
         "A4C_CFD": view_a4c, "SC_IVC": view_ivc}

# ------------------------------------------------------------------ beam-space rendering
NR, NT = 620, 360
r_mm = np.linspace(0, DEPTH, NR)[:, None]
th = np.linspace(-HALF_ANG, HALF_ANG, NT)[None, :]
XB, YB = r_mm * np.sin(th), r_mm * np.cos(th)
_rng = np.random.default_rng(2026)
SPECKLE = {}


def speckle(view):
    if view not in SPECKLE:
        re = _rng.standard_normal((NR, NT)); im = _rng.standard_normal((NR, NT))
        out = np.zeros((NR, NT))
        for i in range(0, NR, 62):           # lateral PSF widens with depth
            sl = slice(i, min(NR, i + 62))
            sig = 0.8 + 2.2 * i / NR
            out[sl] = np.abs(gaussian_filter(re, (1.1, sig))[sl] + 1j * gaussian_filter(im, (1.1, sig))[sl])
        SPECKLE[view] = out / out.mean()
    return SPECKLE[view]


def beam_image(view, ph):
    E = VIEWS[view](XB, YB, ph)
    E = gaussian_filter(E, (1.2, 1.0))
    att = np.exp(-0.012 * r_mm) * (1 + 0.010 * r_mm)          # attenuation partly corrected by TGC
    I = E * speckle(view) * att
    I = np.log1p(40 * I) / np.log1p(40 * 1.6)
    I[E < 0.045] *= 0.35                                       # blood: low-level smoke
    return np.clip(I, 0, 1), E


# scan conversion map
yy, xx = np.mgrid[0:Hh, 0:W]
dx_mm, dy_mm = (xx - APEX[0]) / PXMM, (yy - APEX[1]) / PXMM
RR = np.sqrt(dx_mm ** 2 + dy_mm ** 2); TT = np.arctan2(dx_mm, dy_mm)
INSECTOR = (RR <= DEPTH) & (np.abs(TT) <= HALF_ANG) & (dy_mm > 0)
RI = RR / DEPTH * (NR - 1); TI = (TT + HALF_ANG) / (2 * HALF_ANG) * (NT - 1)


def scan_convert(B):
    out = map_coordinates(B, [RI, TI], order=1, mode="constant")
    out[~INSECTOR] = 0
    return out


def ecg(ph_arr):
    def beat(t):          # t in [0,1) one beat, R at 0.0 (end-diastole)
        v = 1.0 * np.exp(-((t - 0.0) / 0.012) ** 2) + 1.0 * np.exp(-((t - 1.0) / 0.012) ** 2)
        v -= 0.25 * np.exp(-((t - 0.03) / 0.015) ** 2)
        v += 0.28 * np.exp(-((t - 0.32) / 0.06) ** 2) + 0.12 * np.exp(-((t - 0.85) / 0.03) ** 2)
        return v
    return beat(ph_arr % 1.0)


def color_doppler(rgb, view_fn, ph, frame_rng):
    """Moderate central MR jet in systole (blue mosaic), mitral inflow in diastole (red)."""
    s = contraction(ph)
    box = (INSECTOR & (dx_mm > -8) & (dx_mm < 50) & (dy_mm > 88) & (dy_mm < 162))
    k = 1 - s * (1 - K_ES); ann = 114 - 6 * s
    if s > 0.15:
        # jet: flame from coaptation (17, ann) into LA, ~30% of LA area
        u = dy_mm - ann; v = dx_mm - 18
        jet = box & (u > 0) & (np.abs(v) < 3 + 0.26 * u) & (u < 38 * min(1, s * 1.4))
        noise = frame_rng.random(dx_mm.shape)
        mosaic = np.stack([np.where(noise > 0.6, 230, 40), np.where(noise > 0.35, 200, 60), np.where(noise < 0.75, 245, 90)], -1)
        core = jet & (np.abs(v) < 1.5 + 0.06 * u) & (u < 18)
        rgb[jet] = mosaic[jet]
        rgb[core] = (255, 250, 120)
    else:
        u = ann - dy_mm; v = dx_mm - 17
        inflow = INSECTOR & (u > -4) & (u < 34) & (np.abs(v) < 9 + 0.25 * u) & (((u - 14) / 22) ** 2 + (v / (11 + 0.25 * u)) ** 2 < 1.2)
        rgb[inflow] = (190, 35, 30)
        rgb[inflow & (np.abs(v) < 3.5) & (u < 22)] = (250, 140, 70)
    # ROI outline
    edge = box & ~((np.roll(box, 1, 0) & np.roll(box, -1, 0) & np.roll(box, 1, 1) & np.roll(box, -1, 1)))
    rgb[edge] = (200, 200, 200)
    return rgb


def annotate(img, view, ph, frame_i, n, cfd):
    d = ImageDraw.Draw(img)
    d.text((12, 10), "P4D SYNTHETIC ECHO", fill=(220, 220, 220))
    d.text((12, 26), f"{view.replace('_', ' ')}   HR {HR}   2D 3.5 MHz", fill=(200, 200, 200))
    d.text((W - 150, 10), f"Frame {frame_i}/{n}", fill=(200, 200, 200))
    d.text((W - 150, 26), f"Depth {DEPTH/10:.0f} cm", fill=(200, 200, 200))
    for cm in range(0, int(DEPTH / 10) + 1, 2):                    # depth ticks
        yp = APEX[1] + cm * 10 * PXMM
        if yp < Hh - 60:
            d.line([(W - 30, yp), (W - 20, yp)], fill=(180, 180, 180)); d.text((W - 18, yp - 6), str(cm), fill=(180, 180, 180))
    if cfd:
        for i in range(120):                                       # colour bar
            t = i / 119
            col = (int(255 * max(0, 1 - 2 * t) + 40), int(120 * (1 - abs(2 * t - 1))), int(255 * max(0, 2 * t - 1) + 40))
            d.line([(20, 120 + i), (32, 120 + i)], fill=col)
        d.text((36, 114), "+61", fill=(200, 200, 200)); d.text((36, 232), "-61 cm/s", fill=(200, 200, 200))
    # ECG with phase marker
    xs_ = np.arange(60, W - 60); tt = (xs_ - 60) / (W - 120) * 2.0
    yv = Hh - 30 - 28 * ecg(tt)
    d.line(list(zip(xs_.tolist(), yv.tolist())), fill=(40, 220, 90), width=2)
    mx = 60 + (ph % 1.0) / 2.0 * (W - 120) + (W - 120) / 2
    d.line([(mx, Hh - 70), (mx, Hh - 8)], fill=(250, 220, 40), width=2)
    return img


def render(view, ph, frame_i, n, rng):
    B, _ = beam_image(view, ph)
    g = (scan_convert(B) * 235).astype(np.uint8)
    rgb = np.stack([g, g, g], -1)
    cfd = view == "A4C_CFD"
    if cfd:
        rgb = color_doppler(rgb, VIEWS[view], ph, rng)
    img = Image.fromarray(rgb)
    return annotate(img, view, ph, frame_i, n, cfd)


def main():
    man = {"study_uid": dicom_uid(CASE, SID), "series": {}}
    prev = OUT / "previews"; prev.mkdir(parents=True, exist_ok=True)
    contact = []
    for sn, se in enumerate(STUDY["series"], 1):
        key, n = se["key"], se["frames"]
        d = OUT / "dicom" / SID / key; d.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(sn)
        phases = np.linspace(0, 1, n, endpoint=False) if key != "A4C_CFD" else np.array([0.08, 0.18, 0.28, 0.4, 0.78, 0.9])
        insts = []
        for i, ph in enumerate(phases, 1):
            img = render(key, ph, i, n, rng)
            arr = np.asarray(img)
            uid = dicom_uid(CASE, SID, key, str(i))
            ds = base_ds(US_SOP, uid, STUDY, key, sn, "US", se["description"], i)
            ds.ImageType = ["ORIGINAL", "PRIMARY", "CARDIAC"]
            ds.BodyPartExamined = "HEART"
            ds.HeartRate = HR; ds.CardiacNumberOfImages = n
            ds.TriggerTime = round(float(ph) * 60000 / HR, 1)
            ds.ImageComments = f"SYNTHETIC IMAGE - {key} still frame {i}/{n}, cardiac phase {ph:.2f} (0=end-diastole, 0.33=end-systole)"
            ds.TransducerType = "SECTOR_PHASED"
            reg = __import__("pydicom").dataset.Dataset()
            reg.RegionSpatialFormat = 1; reg.RegionDataType = 2 if key == "A4C_CFD" else 1; reg.RegionFlags = 0
            reg.RegionLocationMinX0 = 0; reg.RegionLocationMinY0 = 0; reg.RegionLocationMaxX1 = W - 1; reg.RegionLocationMaxY1 = Hh - 80
            reg.PhysicalUnitsXDirection = 3; reg.PhysicalUnitsYDirection = 3
            reg.PhysicalDeltaX = round(0.1 / PXMM, 6); reg.PhysicalDeltaY = round(0.1 / PXMM, 6)
            reg.ReferencePixelX0 = APEX[0]; reg.ReferencePixelY0 = APEX[1]
            ds.SequenceOfUltrasoundRegions = [reg]
            set_pixels(ds, arr, "RGB")
            ds.save_as(d / f"{i:04d}.dcm", enforce_file_format=True)
            insts.append({"uid": uid, "number": i, "phase": round(float(ph), 3)})
            img.save(prev / f"{SID}_{key}_{i:02d}.png") if i in (1, 4) or key == "A4C_CFD" else None
        contact.append((key, render(key, 0.0, 1, n, np.random.default_rng(0)), render(key, 0.33 if key != "SC_IVC" else 0.5, 4, n, np.random.default_rng(0))))
        man["series"][key] = {"series_uid": dicom_uid(CASE, SID, key), "modality": "US", "sop_class": US_SOP,
                              "description": se["description"], "number": sn, "instances": insts}
    # contact sheet: ED vs ES per view
    sheet = Image.new("RGB", (W * 2 // 2, Hh * len(contact) // 2))
    for r, (key, a, b) in enumerate(contact):
        sheet.paste(a.resize((W // 2, Hh // 2)), (0, r * Hh // 2)); sheet.paste(b.resize((W // 2, Hh // 2)), (W // 2, r * Hh // 2))
    sheet.save(prev / f"{SID}_contact_ED_vs_ES.png")
    p = OUT / "dicom" / "manifest.json"
    allm = json.loads(p.read_text()) if p.exists() else {}
    allm[SID] = man
    p.write_text(json.dumps(allm, indent=1))
    print("echo frames:", sum(len(s["instances"]) for s in man["series"].values()))


if __name__ == "__main__":
    main()
