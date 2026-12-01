"""
Analytic thoracic phantom (patient coordinates, DICOM LPS, mm). Defaults = HF001; other cases call configure(case.PHANTOM).
  x: + toward patient LEFT     y: + toward POSTERIOR     z: + toward SUPERIOR
Evaluated slab-by-slab so it can be sampled at any resolution (CT volume, DRR for CXR).

States
  day0_erect   : CXR day 0 - small effusions layering inferiorly (erect), interstitial edema, cephalization
  day14_supine : CTPA day 14 - moderate effusions layering posteriorly, compressive LL atelectasis,
                 mild residual edema, contrast in pulmonary arteries/right heart
"""
import numpy as np
from scipy.ndimage import gaussian_filter

RNG_SEED = 1962

STATES = {
    "day0_erect":   dict(posture="erect",  eff_ml={"R": 160, "L": 100}, edema=1.0, ceph=1.35, atel_mm=0,  contrast=False),
    "day14_supine": dict(posture="supine", eff_ml={"R": 650, "L": 410}, edema=0.35, ceph=1.0, atel_mm=16, contrast=True),
}
LV_WALL = 9.0                 # LV wall thickness (mm) = outer-ellipsoid growth
FAT_MM = 0.0                  # extra subcutaneous fat (obesity)
BREASTS = False
LIVER_HU = 62.0
# contrast HU by bolus phase: "pulmonary" (CTPA, HF001) or "coronary" (CCTA: left heart/aorta bright, right heart washed by saline)
CONTRAST_HU = {"pulmonary": dict(LA=210, LV=190, RA=330, RV=380, AORTA=210, PA=420, SVC=650, IVC=120, PV=200, COR=160, VESS=330),
               "coronary": dict(LA=420, LV=440, RA=210, RV=240, AORTA=460, PA=290, SVC=130, IVC=110, PV=420, COR=420, VESS=330)}

# ---------------------------------------------------------------- small geometry helpers
def ell2(x, y, cx, cy, a, b):
    return ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2


def seg_dist(P, a, b):
    """distance from points P (...,3) to segment a-b"""
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    proj = a + t[..., None] * ab
    return np.linalg.norm(P - proj, axis=-1)


def polyline(pts, r):
    pts = [np.array(p, float) for p in pts]
    rs = r if isinstance(r, (list, tuple)) else [r] * (len(pts) - 1)
    return [(pts[i], pts[i + 1], rs[i]) for i in range(len(pts) - 1)]


# heart local frame
L_AX = np.array([0.62, -0.50, -0.42]); L_AX /= np.linalg.norm(L_AX)               # base -> apex
_p = np.array([-0.75, -0.55, 0.15]); P_AX = _p - (_p @ L_AX) * L_AX; P_AX /= np.linalg.norm(P_AX)  # LV -> RV
Q_AX = np.cross(L_AX, P_AX)
if Q_AX[1] > 0:  # make Q point anterior
    Q_AX = -Q_AX
HEART_C = np.array([24.0, -18.0, -50.0])


def to_local(X, Y, Z):
    dx, dy, dz = X - HEART_C[0], Y - HEART_C[1], Z - HEART_C[2]
    return (dx * L_AX[0] + dy * L_AX[1] + dz * L_AX[2],
            dx * P_AX[0] + dy * P_AX[1] + dz * P_AX[2],
            dx * Q_AX[0] + dy * Q_AX[1] + dz * Q_AX[2])


def local_to_world(l, p, q):
    return HEART_C + l * L_AX + p * P_AX + q * Q_AX


def ellipsoid(l, p, q, c, s, grow=0.0):
    return ((l - c[0]) / (s[0] + grow)) ** 2 + ((p - c[1]) / (s[1] + grow)) ** 2 + ((q - c[2]) / (s[2] + grow)) ** 2 <= 1


# chambers (local coords centre, semi-axes) - dilated LV (LVEDD ~64 mm), enlarged LA
LV = ((6, -13, 0), (58, 32, 33))
RV = ((-2, 27, 6), (46, 15, 34))
LA = ((-62, -8, -14), (26, 29, 28))
RA = ((-52, 30, 6), (25, 24, 28))

# great vessels (world)
AORTA = polyline([local_to_world(-52, 2, 12), (-12, -24, -8), (-16, -26, 25), (-8, -16, 52), (8, 10, 60), (20, 34, 52),
                  (22, 47, 30), (22, 52, -40), (18, 50, -230)], [15, 16, 16, 15, 14, 13, 13, 12])
PA_TRUNK = polyline([local_to_world(-30, 32, 28), (14, -34, -12), (17, -26, 8), (18, -10, 20)], 16)   # main PA 32 mm
LPA = polyline([(18, -10, 20), (40, 4, 24), (56, 16, 16)], 11)
RPA = polyline([(18, -10, 20), (-6, 2, 17), (-34, 9, 11), (-50, 12, 4)], 11)
SVC = polyline([(-36, -8, 130), (-36, -12, 40), (-34, -14, -10)], 10)
IVC = polyline([(-20, 10, -200), (-22, 4, -95)], 13)
PVEINS = polyline([local_to_world(-62, -8, -14), (-45, 18, -28)], 6) + polyline([local_to_world(-62, -8, -14), (-42, 22, -45)], 6) + \
         polyline([local_to_world(-62, -8, -14), (55, 20, -20)], 6) + polyline([local_to_world(-62, -8, -14), (52, 24, -40)], 6)
TRACHEA = polyline([(0, -8, 190), (0, 0, 80), (0, 12, 14)], 8)
BRONCHI = polyline([(0, 12, 14), (-26, 15, 2), (-48, 18, -10)], 6) + polyline([(0, 12, 14), (34, 18, -4), (52, 20, -18)], 5)
ESOPH = polyline([(6, 30, 190), (10, 34, 40), (16, 38, -60), (30, 20, -110)], 8)

# coronary arteries on heart surface (local coords)
def _lad():
    pts = []
    for l in np.linspace(-40, 58, 14):
        q = 34 * np.sqrt(max(0.0, 1 - ((l - 6) / 66) ** 2)) + 8
        pts.append(local_to_world(l, 10, q))
    return pts


def _rca():
    pts = []
    for ang in np.linspace(0.2, 2.6, 12):
        pts.append(local_to_world(-36, 14 + 40 * np.sin(ang), 40 * np.cos(ang)))
    return pts


LAD_PTS, RCA_PTS = _lad(), _rca()
CORONARY = polyline(LAD_PTS, 1.8) + polyline(RCA_PTS, 1.8)
CAC = [LAD_PTS[i] for i in (2, 3, 5, 7)] + [RCA_PTS[i] for i in (2, 4, 5, 8)]     # calcified plaques
CAC_R = 2.2
NODULE = (np.array([-72.0, -18.0, 62.0]), 2.0)                                       # 4 mm RUL
NODES = [(np.array([4.0, 24.0, 0.0]), (7, 5.5, 6)), (np.array([-24.0, -6.0, 32.0]), (5.5, 4.5, 5))]  # 11 mm subcarinal


def configure(profile):
    """Per-case anatomy. Only keys present are changed, so HF001 (no profile) keeps the original geometry exactly."""
    global LV, RV, LA, RA, LV_WALL, STATES, CAC, CAC_R, NODULE, NODES, FAT_MM, BREASTS, LIVER_HU, RNG_SEED, PA_TRUNK, LPA, RPA, PVEINS
    g = globals()
    for k in ("LV", "RV", "LA", "RA", "LV_WALL", "STATES", "FAT_MM", "BREASTS", "LIVER_HU", "RNG_SEED", "CAC_R"):
        if k in profile:
            g[k] = profile[k]
    if "PA_R" in profile:
        PA_TRUNK = polyline([local_to_world(-30, 32, 28), (14, -34, -12), (17, -26, 8), (18, -10, 20)], profile["PA_R"])
        LPA = polyline([(18, -10, 20), (40, 4, 24), (56, 16, 16)], profile["PA_R"] * 0.69)
        RPA = polyline([(18, -10, 20), (-6, 2, 17), (-34, 9, 11), (-50, 12, 4)], profile["PA_R"] * 0.69)
    if "CAC" in profile:
        lad, rca = profile["CAC"]
        CAC = [LAD_PTS[i] for i in lad] + [RCA_PTS[i] for i in rca]
    if profile.get("NO_NODULE"):
        NODULE = None
    if profile.get("NO_NODES"):
        NODES = []


def body_axes(z):
    a = np.where(z > 95, np.interp(z, [95, 125, 150, 165], [160, 192, 120, 62]), 160)
    b = np.where(z > 95, np.interp(z, [95, 125, 150, 165], [114, 108, 80, 56]), 114)
    return a, b


def cavity_axes(z):
    f = np.clip(1 - ((z - 20) / 98.0) ** 2, 0, 1) ** 0.6
    f = np.where(z < 20, 1.0, f)
    return 133 * np.maximum(f, 0.05 * (z < 117)), 92 * np.maximum(f, 0.05 * (z < 117))


CAV_YC = 6.0


def diaphragm_z(x, y):
    dr = np.sqrt((x + 62) ** 2 + ((y - 0) * 1.05) ** 2)
    dl = np.sqrt((x - 66) ** 2 + ((y - 0) * 1.05) ** 2)
    zr = -46 - 62 * (dr / 100) ** 2
    zl = -62 - 62 * (dl / 100) ** 2
    zc = -78 - 0.004 * x ** 2
    return np.maximum(np.maximum(zr, zl), zc)


class Phantom:
    def __init__(self, state):
        self.name = state
        self.p = STATES[state]
        self.rng = np.random.default_rng(RNG_SEED)
        self.vessels = self._vessel_tree()
        self.eff_level = {}

    # ------------------------------------------------------------ lung vessel tree
    def _vessel_tree(self):
        rng = np.random.default_rng(RNG_SEED)
        segs = []
        hila = {"R": (np.array([-50, 12, 4.0]), -1), "L": (np.array([56, 16, 16.0]), 1)}
        dirs = [(0.15, -0.1, 1), (0.5, -0.8, 0.3), (1, 0, 0.1), (0.4, 0.7, -0.5), (0.35, 0.1, -1), (0.3, 0.8, 0.4), (0.6, -0.5, -0.6),
                (0.7, 0.3, 0.7), (0.8, -0.3, -0.2), (0.2, 0.5, -0.9), (0.5, 0.2, 0.9), (0.9, 0.4, -0.4)]
        for side, (h, sgn) in hila.items():
            for d in dirs:
                d = np.array([d[0] * sgn, d[1], d[2]], float)
                self._grow(segs, h, d / np.linalg.norm(d), 5.0, 34, 0, rng)
        # peripheral arteries/veins: short radial segments seeded throughout the thorax (clipped to lung at paint time)
        for _ in range(5000):
            p = np.array([rng.uniform(-140, 140), rng.uniform(-90, 100), rng.uniform(-115, 112)])
            h = hila["R"][0] if p[0] < 4 else hila["L"][0]
            v = p - h; dist = np.linalg.norm(v)
            if dist < 25:
                continue
            d = v / dist + rng.normal(0, 0.25, 3); d /= np.linalg.norm(d)
            r = float(np.clip(2.6 - dist / 55, 0.55, 2.2) * rng.uniform(0.75, 1.15))
            segs.append((p, p + d * rng.uniform(10, 24), r))
        return segs

    def _grow(self, segs, p0, d, r, length, gen, rng):
        if gen > 6 or r < 0.55:
            return
        p1 = p0 + d * length
        segs.append((p0, p1, r))
        for _ in range(2):
            nd = d + rng.normal(0, 0.45, 3)
            nd /= np.linalg.norm(nd)
            self._grow(segs, p1, nd, r * 0.72, length * 0.82, gen + 1, rng)

    # ------------------------------------------------------------ base masks
    def masks(self, X, Y, Z):
        a, b = body_axes(Z)
        ac, bc = cavity_axes(Z)
        body = ell2(X, Y, 0, 0, a, b) <= 1
        if FAT_MM:
            body = ell2(X, Y, 0, 0, a + FAT_MM, b + 0.8 * FAT_MM) <= 1
        if BREASTS:
            for s_ in (-1, 1):
                body |= ((X - s_ * 74) / 60) ** 2 + ((Y + b + 0.8 * FAT_MM - 2) / 44) ** 2 + ((Z + 38) / 56) ** 2 <= 1
        inner = ell2(X, Y, 0, 0, a - 15, b - 13) <= 1
        rcav = np.sqrt(ell2(X, Y, 0, CAV_YC, ac, bc))
        spine_notch = (((X / 38) ** 2 + ((Y - 78) / 34) ** 2) <= 1) | ((np.abs(X) < 16) & (Y > 50))
        cavity = (rcav <= 1) & ~spine_notch & (Z < 117) & (Z > -140)
        zd = diaphragm_z(X, Y)
        above = Z > zd
        l, p, q = to_local(X, Y, Z)
        lv_o = ellipsoid(l, p, q, LV[0], LV[1], LV_WALL)
        rv_o = ellipsoid(l, p, q, RV[0], RV[1], 4)
        la_o = ellipsoid(l, p, q, LA[0], LA[1], 3)
        ra_o = ellipsoid(l, p, q, RA[0], RA[1], 3)
        heart = lv_o | rv_o | la_o | ra_o
        heart_fat = ellipsoid(l, p, q, (0, 4, 2), (84, 58, 56)) & ~heart & (Z > zd - 5)
        medi_w = np.interp(Z, [-45, 0, 40, 80, 120], [30, 40, 36, 28, 22])
        mediast = (ell2(X, Y, 3, 8, medi_w, 64) <= 1) & (Z > -50)
        lung_space = cavity & above & ~mediast & ~heart & ~heart_fat & ~spine_notch
        return dict(body=body, inner=inner, cavity=cavity, rcav=rcav, above=above, zd=zd, heart=heart, heart_fat=heart_fat,
                    mediast=mediast, lung_space=lung_space, l=l, p=p, q=q, lv_o=lv_o, rv_o=rv_o, la_o=la_o, ra_o=ra_o)

    # ------------------------------------------------------------ effusion
    def fluid(self, m, X, Y, Z, side):
        sidemask = m["lung_space"] & ((X < 4) if side == "R" else (X >= 4))
        edge = np.clip((m["rcav"] - 0.80) / 0.2, 0, 1)
        lvl = self.eff_level[side]
        if self.p["posture"] == "supine":
            return sidemask & (Y > lvl + 0.45 * np.maximum(Z + 60, 0) - 22 * edge ** 2)
        # erect: fluid sits on the hemidiaphragm as a lateral/posterior wedge (blunted costophrenic angle + meniscus)
        wedge = np.clip((m["rcav"] - 0.55) / 0.45, 0, 1) ** 2
        return sidemask & (Z < m["zd"] + lvl * wedge)

    def calibrate(self, step=3.0):
        xs = np.arange(-150, 150, step); ys = np.arange(-110, 110, step); zs = np.arange(-140, 120, step)
        Z, Y, X = np.meshgrid(zs, ys, xs, indexing="ij")
        m = self.masks(X, Y, Z)
        vox = step ** 3 / 1000.0
        for side, target in self.p["eff_ml"].items():
            if target == 0:                                   # no effusion: level beyond any lung voxel
                self.eff_level[side] = 1e6 if self.p["posture"] == "supine" else -1e6
                continue
            lo, hi = (-120, 120) if self.p["posture"] == "supine" else (0, 200)
            for _ in range(30):
                mid = (lo + hi) / 2
                self.eff_level[side] = mid
                v = self.fluid(m, X, Y, Z, side).sum() * vox
                if self.p["posture"] == "supine":
                    lo, hi = (mid, hi) if v > target else (lo, mid)
                else:
                    lo, hi = (lo, mid) if v > target else (mid, hi)
            self.eff_level[side] = (lo + hi) / 2

    # ------------------------------------------------------------ tubes / spheres rasteriser
    @staticmethod
    def paint_tubes(out, X, Y, Z, segs, value, within=None, scale=1.0, zscale_fn=None):
        P = None
        zmin, zmax = Z.min(), Z.max()
        for a, b, r in segs:
            rr = r * scale * (zscale_fn((a[2] + b[2]) / 2) if zscale_fn else 1)
            if max(a[2], b[2]) + rr < zmin or min(a[2], b[2]) - rr > zmax:
                continue
            lo = np.minimum(a, b) - rr - 1; hi = np.maximum(a, b) + rr + 1
            sel = ((X[0, 0, :] >= lo[0]) & (X[0, 0, :] <= hi[0]))
            sely = ((Y[0, :, 0] >= lo[1]) & (Y[0, :, 0] <= hi[1]))
            selz = ((Z[:, 0, 0] >= lo[2]) & (Z[:, 0, 0] <= hi[2]))
            if not (sel.any() and sely.any() and selz.any()):
                continue
            ix, iy, iz = np.where(sel)[0], np.where(sely)[0], np.where(selz)[0]
            sx, sy, sz = slice(ix[0], ix[-1] + 1), slice(iy[0], iy[-1] + 1), slice(iz[0], iz[-1] + 1)
            Pl = np.stack(np.broadcast_arrays(X[sz, sy, sx], Y[sz, sy, sx], Z[sz, sy, sx]), -1)
            hit = seg_dist(Pl, a, b) <= rr
            if within is not None:
                hit &= within[sz, sy, sx]
            out[sz, sy, sx][hit] = value if np.isscalar(value) else value[sz, sy, sx][hit]
        return out

    # ------------------------------------------------------------ HU evaluation
    def hu(self, xs, ys, zs, want_labels=False, arms=True):
        self._arms = arms
        Z, Y, X = np.meshgrid(zs, ys, xs, indexing="ij", sparse=False)
        Z = Z.astype(np.float32); Y = Y.astype(np.float32); X = X.astype(np.float32)
        m = self.masks(X, Y, Z)
        st = self.p
        con = st["contrast"]
        C = CONTRAST_HU[st.get("phase", "pulmonary")]
        H = np.full(X.shape, -1000.0, np.float32)
        H[m["body"]] = -95.0                                     # subcutaneous fat
        H[m["inner"]] = 42.0                                     # chest wall muscle
        # abdomen under diaphragm
        cav_ab = (m["rcav"] <= 1.02) & ~m["above"] & m["inner"]
        H[cav_ab] = LIVER_HU                                     # liver/spleen
        stom = ((X - 62) ** 2 + (Y + 10) ** 2 + (Z - (m["zd"] - 28)) ** 2 < 34 ** 2) & cav_ab
        H[stom] = 25.0
        gas_axis = Z if st["posture"] == "erect" else -Y
        gas_ref = (m["zd"] - 16) if st["posture"] == "erect" else 12.0
        H[stom & (gas_axis > gas_ref)] = -1000.0
        # lungs
        rng = np.random.default_rng(RNG_SEED + int(zs[0] * 10) + 100000)
        base = -865.0 + (55.0 * (Y + 90) / 180 if st["posture"] == "supine" else 40.0 * (-Z - 20) / 160)
        edema = st["edema"]
        nz = gaussian_filter(rng.standard_normal(X.shape).astype(np.float32), 1.6) - gaussian_filter(rng.standard_normal(X.shape).astype(np.float32), 3.2)
        septal = (np.abs(nz) < 0.012) & (m["rcav"] > 0.72) & (Z < 10)
        lung = m["lung_space"].copy()
        tex = gaussian_filter(rng.standard_normal(X.shape).astype(np.float32), 2.5) * 120
        H[lung] = base[lung] + 140 * edema + tex[lung]
        H[lung & septal] += 260 * edema
        # fissures
        obl = np.abs(Z - (-20 + 0.75 * Y)) < 0.8
        hor = (np.abs(Z - 5) < 0.8) & (Z > -20 + 0.75 * Y) & (X < 4)
        H[lung & (obl | hor)] = -560
        # Kerley B lines (day 0): short horizontal septa at lateral bases
        if edema > 0.6:
            ac_, _ = cavity_axes(Z)
            kb = (np.abs(X) > 0.86 * ac_) & (np.abs(Y - CAV_YC) < 35) & (np.abs(((Z + 400) % 11) - 5.5) < 0.7) & (Z < -25) & (Z > -110)
            H[lung & kb] = -200
        # mediastinum + heart
        H[m["mediast"] & m["cavity"]] = -85.0
        H[m["heart_fat"]] = -90.0
        H[m["heart"]] = 105.0
        l, p, q = m["l"], m["p"], m["q"]
        H[ellipsoid(l, p, q, *LA)] = C["LA"] if con else 42
        H[ellipsoid(l, p, q, *LV)] = C["LV"] if con else 42
        H[ellipsoid(l, p, q, *RA)] = C["RA"] if con else 42
        H[ellipsoid(l, p, q, *RV) & ~m["lv_o"]] = C["RV"] if con else 42
        # great vessels
        self.paint_tubes(H, X, Y, Z, AORTA, C["AORTA"] if con else 45)
        self.paint_tubes(H, X, Y, Z, PA_TRUNK + LPA + RPA, C["PA"] if con else 45)
        self.paint_tubes(H, X, Y, Z, SVC, C["SVC"] if con else 45)
        self.paint_tubes(H, X, Y, Z, IVC, C["IVC"] if con else 45)
        self.paint_tubes(H, X, Y, Z, PVEINS, C["PV"] if con else 45)
        self.paint_tubes(H, X, Y, Z, CORONARY, C["COR"] if con else 45)
        self.paint_tubes(H, X, Y, Z, [(c, c + 0.1, CAC_R) for c in CAC], 850)
        # airways / esophagus
        self.paint_tubes(H, X, Y, Z, TRACHEA + BRONCHI, 60, scale=1.25)
        self.paint_tubes(H, X, Y, Z, TRACHEA + BRONCHI, -1000)
        self.paint_tubes(H, X, Y, Z, ESOPH, 35)
        # lung vessels (cephalization: bigger in upper zones on day 0)
        ceph = st["ceph"]
        self.paint_tubes(H, X, Y, Z, self.vessels, C["VESS"] if con else 40, within=lung,
                         zscale_fn=lambda zz: ceph if zz > 15 else 1.0)
        # nodes, nodule
        for c, s in NODES:
            H[((X - c[0]) / s[0]) ** 2 + ((Y - c[1]) / s[1]) ** 2 + ((Z - c[2]) / s[2]) ** 2 <= 1] = 40
        if NODULE is not None:
            c, r = NODULE
            H[(X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2 <= r ** 2] = 45
        # effusions + compressive atelectasis
        fl = {s: self.fluid(m, X, Y, Z, s) for s in ("R", "L")}
        lower = Z < (-20 + 0.75 * Y)
        atel = np.zeros_like(lung)
        if st["atel_mm"]:
            for s in ("R", "L"):
                t = st["atel_mm"] * (1.0 if s == "R" else 0.75)
                sidem = (X < 4) if s == "R" else (X >= 4)
                lv = self.eff_level[s] + 0.45 * np.maximum(Z + 60, 0)
                near = lung & sidem & lower & ~fl[s] & (Y > lv - t - 22 * np.clip((m["rcav"] - 0.8) / 0.2, 0, 1) ** 2)
                atel |= near
            H[atel] = 115 if con else 38
        for s in ("R", "L"):
            H[fl[s]] = 12.0
        # bones
        self._bones(H, X, Y, Z, m)
        # CT table
        H[(np.abs(Y - 142) < 3) & (np.abs(X) < 210)] = 180 if st["posture"] == "supine" else H[(np.abs(Y - 142) < 3) & (np.abs(X) < 210)]
        if not want_labels:
            return H
        lungR = lung & (X < 4) & ~fl["R"]; lungL = lung & (X >= 4) & ~fl["L"]
        labels = {
            "lung_right": lungR, "lung_left": lungL,
            "lung_right.upper_lobe": lungR & ~lower & (Z > 5),
            "lung_right.lower_lobe": lungR & lower, "lung_left.lower_lobe": lungL & lower,
            "heart": m["heart"], "pleural_space_right": fl["R"], "pleural_space_left": fl["L"], "atelectasis": atel,
            "heart.left_ventricle": m["lv_o"], "heart.left_atrium": m["la_o"],
            "lv_myocardium": m["lv_o"] & ~ellipsoid(l, p, q, *LV) & ~ellipsoid(l, p, q, *RV),
        }
        return H, labels

    def _bones(self, H, X, Y, Z, m):
        ac, bc = cavity_axes(np.clip(Z, -200, 105))
        r = np.sqrt(ell2(X, Y, 0, CAV_YC, ac, bc))
        phi = np.arctan2(X, Y - CAV_YC)          # 0 = posterior, +-pi anterior
        aphi = np.abs(phi)
        for k in range(12):
            zk = 112 - 22.5 * k
            rz = zk - 95 * (1 - np.cos(aphi)) / 2
            dz = np.abs(Z - rz)
            band = (dz < 5.5) & (r > 1.035) & (r < 1.095) & (aphi < (0.78 * np.pi if k < 7 else 0.6 * np.pi)) & (np.abs(X) > 20)
            H[band] = 300
            H[band & ((dz > 4.0) | (r < 1.045) | (r > 1.085))] = 750          # cortex
            cart = (dz < 5) & (r > 1.035) & (r < 1.09) & (aphi >= 0.78 * np.pi) & (k < 7) & (np.abs(X) > 12)
            H[cart] = 130
        # spine
        vb = ((X ** 2 + (Y - 70) ** 2) < 19 ** 2) & (Z < 175)
        disc = (np.abs(((Z + 1000) % 26) - 13) > 11.5)
        H[vb] = 190; H[vb & disc] = 80
        H[vb & ((X ** 2 + (Y - 70) ** 2) > 16.5 ** 2)] = 480
        post = (np.abs(X) < 7) & (Y > 86) & (Y < 122) & (Z < 175)
        trans = (np.abs(X) < 30) & (np.abs(Y - 88) < 4) & (np.abs(((Z + 1000) % 26) - 13) < 3.5) & (Z < 175)
        lam = (np.abs(X) < 16) & (np.abs(Y - 92) < 4) & (Z < 175)
        H[post | trans | lam] = 360
        H[(X ** 2 + (Y - 96) ** 2) < 8 ** 2] = 20
        # sternum
        H[(np.abs(X) < 15) & (Y > -112) & (Y < -98) & (Z > -110) & (Z < 62)] = 360
        # scapulae
        scap = (np.abs(np.abs(X) - 92) < 36) & (np.abs(Y - (96 + 0.12 * (np.abs(X) - 60))) < 4) & (Z > 10) & (Z < 102)
        H[scap & m["body"]] = 430
        # clavicles + humeral heads
        for s in (-1, 1):
            seg = polyline([(s * 16, -98, 106), (s * 70, -88, 118), (s * 138, -50, 126)], 7)
            self.paint_tubes(H, X, Y, Z, seg, 560)
            if self.p["posture"] != "erect" or not self._arms:
                continue                                  # CT / lateral CXR: arms raised out of the field
            arm = [(np.array([s * 186, 6, 120.0]), np.array([s * 196, 10, 40.0]), 44)]
            sh = (((X - s * 178) / 50) ** 2 + ((Y - 4) / 54) ** 2 + ((Z - 112) / 72) ** 2 <= 1)
            H[sh & (H < -500)] = 40
            self.paint_tubes(H, X, Y, Z, arm, 40)
            H[((X - s * 176) ** 2 + (Y - 4) ** 2 + (Z - 122) ** 2) < 24 ** 2] = 520
            self.paint_tubes(H, X, Y, Z, [(np.array([s * 186, 6, 120.0]), np.array([s * 196, 10, 40.0]), 12)], 600)
