"""
CEILING LANDSCAPE v2 (Stage 7a + 7c speech tuning; copy of v1, identical when tuning_on is False). The ceiling of every space as one landscape of hanging closed PETG trays.
Words (as the user defines them): TROUGH = the surface rises towards the soffit; PEAK = it hangs down towards the floor.
Drop below the tray-top plane (soffit - ridge_gap), H(x, y) in mm, built in this order:
  1 peaks: base_drop_mm + desk_drop_mm over the desk zones (plateau inside, smooth to 0 at the zone edge over
    desk_falloff_mm) + peak_points ("x,y,drop,radius", local plan mm, cosine falloff; drop + = lower)
  2 troughs near the windows: everything x smoothstep(distance to a window wall / window_band_mm)
  3 concealed runs: along every service run H >= run height + run_clear_mm, blending out over run_blend_mm
  4 fixture troughs: at every sprinkler, smoke detector, air outlet (room spec) and light (light_points "x,y") the
    surface rises to fixture_drop_mm at the opening: flat collar (collar_mm) around a round opening (r_* per type),
    cosine blend out to dimple_radius_mm (sprinklers: at least sprinkler_min_radius_mm, trough depth at most
    sprinkler_max_depth_mm); folds fade out towards the collar.
Folds follow the landscape's contour lines: fold phase = H / contour_mm (+ optional straight background folds,
bg_pitch_mm > 0), profile blend V -> rounded, depth fold_depth_mm (the tray cavity, at most max_cavity_mm).
Where contour folds would be narrower than min_fold_mm (steep flanks) they fade out, so the mesh never aliases.
  surface z = soffit - ridge_gap - H - D * P(phase);  tray cavity = min(base_cavity_mm, space to the soffit) + D * P,
  at most max_cavity_mm (the back plate sits that far behind the face; base_cavity_mm is the speech-tuning lever).
H is clamped so the surface stays >= lowest_mm above the floor. Mesh: grid_mm plan grid; tray cells = tray_x_mm x
tray_y_mm plan grid (<= A3 bed). Every face: alpha from the panel model at its own cavity.
SPEECH TUNING (tuning_on): every tray cell gets one of three tunings (base cavity D, open area sigma), each the best
panel for one speech band (500 / 1000 / 2000 Hz) from the Stage 5a model, D in tune_cav_min_mm..max_cavity_mm, sigma
in tune_open_min_pct..tune_open_max_pct, or stays untuned (base_cavity_mm, open_pct). The mix per space maximises the
speech-weighted coverage of its DIN 18041 target (STI_WEIGHTS; B: A/V for the open office, A3: T_soll for the meeting
room; no target: the weighted absorption itself), and no speech band may absorb less than the untuned ceiling (floor).
Every mix is scored with the real cavities of its cells (base + fold), not the tuning's nominal alpha: the folds detune
the shallow tunings. If no mix beats the floor, the ceiling stays untuned. Placement is geometric: the
first ceiling reflection between every pair of talker / listener points (talker_points "x,y", or a talker_spacing_mm
grid over the space's zones, at talker_height_mm, pairs up to pair_max_mm apart) is traced; faces within reflect_tol_deg
of the mirror direction collect 1 / path^2. Cells that carry the most speech reflections get the 2000 Hz tuning, then
1000, then untuned, then 500. A cell's base cavity is set so its mean cavity (base + fold) hits the tuning depth.
Keep the outputs: ceiling_mesh, fixtures, openings, cell_outlines, cell_area, cell_alpha, cell_cavity, cell_drop,
cell_band, tuning_map, report.
"""
import os
import json
import math
import cmath
import scriptcontext as sc
import numpy as np
import Rhino.Geometry as rg
import System.Drawing as sd
from ghpythonlib import treehelpers as th

# ===== Panel absorber (Stage 5a formulas) =====
RHO, ETA = 1.204, 1.81e-5


def panel_z(f, kind, a, t, sigma, c):
    w = 2 * math.pi * f
    s = (a / 2) * math.sqrt(w * RHO / ETA)
    if kind == "hole":
        r = 32 * ETA * t / (sigma * RHO * c * a ** 2) * (math.sqrt(1 + s ** 2 / 32) + math.sqrt(2) / 32 * s * a / t)
        x = w * t / (sigma * c) * (1 + 1 / math.sqrt(9 + s ** 2 / 2) + 0.85 * a / t)
        return complex(r, x)
    q = s * cmath.sqrt(1j)
    z = 1j * w * RHO * t / (1 - cmath.tanh(q) / q) / (sigma * RHO * c)
    end_mass = -(2 * a / math.pi) * math.log(math.sin(math.pi * sigma / 2))
    return z + complex(math.sqrt(2) * s * ETA / (sigma * RHO * c * a), w * end_mass / (sigma * c))


def alpha_random(f, kind, a, t, sigma, D, c, n=15):
    z = panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)
    h = (math.pi / 2) / n
    total = 0.0
    for i in range(n):
        k = math.cos((i + 0.5) * h)
        total += 4 * z.real * k / ((1 + z.real * k) ** 2 + (z.imag * k) ** 2) * math.sin(2 * (i + 0.5) * h) * h
    return total


def band_alpha(fc, kind, a, t, sigma, D, c, pts=12):
    return sum(alpha_random(fc / math.sqrt(2) * 2 ** (i / (pts - 1)), kind, a, t, sigma, D, c) for i in range(pts)) / pts


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def cosfall(r, r_in, r_out):
    """1 inside r_in, cosine down to 0 at r_out."""
    if r <= r_in:
        return 1.0
    if r >= r_out:
        return 0.0
    return 0.5 * (1 + math.cos(math.pi * (r - r_in) / (r_out - r_in)))


# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
with open(job_file, encoding="utf-8") as f:
    job = json.load(f)
with open(os.path.join(folder, spec["acoustics"]["materials_file"]), encoding="utf-8") as f:
    lib = json.load(f)
bands, air, c = lib["bands_hz"], lib["air"]["attenuation_m"], lib["air"]["sound_speed_m_s"]
nb = len(bands)
alpha_concrete = lib["materials"][spec["acoustics"]["ceiling"]]["alpha"]
room = spec["room"]
L, Dp = room["length"], room["depth"]
z0 = room["floor_level"]
z_top = z0 + soffit_mm - ridge_gap_mm
angle = 0.0 if orientation_deg is None else orientation_deg
to_world = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
fold_d = min(max(fold_depth_mm, 0.0), max_cavity_mm)
h_cap = soffit_mm - ridge_gap_mm - lowest_mm            # largest drop of the tray top so the face stays >= lowest
notes = []

kind = str(opening_type)
tables = sc.sticky.setdefault("pleated_ceiling_alpha", {})


def alpha_at(depth_mm, sigma_pct=None):
    """Alpha per band for a cavity depth (2 mm steps) and open area (default: the panel's open_pct)."""
    sg = open_pct if sigma_pct is None else sigma_pct
    table = tables.setdefault((kind, round(opening_mm, 3), round(thickness_mm, 3), round(sg, 3), tuple(bands), round(c, 3)), {})
    d = max(2, int(round(depth_mm / 2.0)) * 2)
    if d not in table:
        table[d] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, sg / 100, d / 1000, c) for fc in bands]
    return table[d]


def profile(fr):
    tri = 1 - abs(1 - 2 * fr)
    return (1 - blend) * tri + blend * 0.5 * (1 - math.cos(2 * math.pi * fr))


# ===== Landscape ingredients from the spec (local plan mm) =====
walls_xy = {"front": ((0, 0), (L, 0)), "back": ((0, Dp), (L, Dp)), "left": ((0, 0), (0, Dp)), "right": ((L, 0), (L, Dp))}
window_lines = [walls_xy[w["wall"]] for w in spec["windows"]]
desk_rects = [z["rect"] for z in spec["zones"] if "desk" in z["name"]]
peaks = []
for s_ in (peak_points or []):
    if s_ is None or not str(s_).strip() or str(s_).strip().startswith("#"):
        continue
    v = [float(x) for x in str(s_).replace(";", ",").split(",")]
    if len(v) == 4 and v[3] > 0:
        peaks.append(v)
sv = spec.get("ceiling_services", {})
radius_by_type = {"light": r_light_mm, "sprinkler": r_sprinkler_mm, "smoke_detector": r_detector_mm, "diffuser": r_diffuser_mm}
fixtures = []  # (type, x, y, r)
for it in sv.get("items", []):
    if it["type"] in radius_by_type and it["type"] != "light":
        if it["shape"] == "point" or it["shape"] == "rect":
            fixtures.append((it["type"], it["at"][0], it["at"][1], radius_by_type[it["type"]]))
for g in sv.get("grids", []):
    if g["type"] in radius_by_type:
        (sx, sy), (dx, dy) = g["spacing"], g["start"]
        for i in range(int((L - dx) // sx) + 1):
            for j in range(int((Dp - dy) // sy) + 1):
                fixtures.append((g["type"], dx + i * sx, dy + j * sy, radius_by_type[g["type"]]))
for s_ in (light_points or []):
    if s_ is None or not str(s_).strip() or str(s_).strip().startswith("#"):
        continue
    v = [float(x) for x in str(s_).replace(";", ",").split(",")]
    if len(v) >= 2:
        fixtures.append(("light", v[0], v[1], r_light_mm))
runs = [(r["from"], r["to"], r["width"] / 2, r["height"]) for r in sv.get("runs", [])]


def seg_dist(x, y, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy)))
    return math.hypot(x - (a[0] + t * vx), y - (a[1] + t * vy))


def rect_inside_depth(x, y, r):
    """> 0 inside the rectangle (distance to its nearest edge), < 0 outside."""
    return min(x - r[0], r[2] - x, y - r[1], r[3] - y)


def run_need(x, y):
    """(required drop, weight) of the concealed runs at (x, y): the tray tops stay under every run."""
    need, wmax = 0.0, 0.0
    for a, b, half, height in runs:
        w = cosfall(seg_dist(x, y, a, b), half, half + run_blend_mm)
        if w > wmax:
            need, wmax = height + run_clear_mm, w
    return need, wmax


def base_field(x, y):
    """Steps 1-2: peaks and window troughs."""
    h = base_drop_mm
    for r in desk_rects:
        d = rect_inside_depth(x, y, r)
        if d > 0:
            h += desk_drop_mm * smooth(d / max(desk_falloff_mm, 1))
    for px, py, drop, rad in peaks:
        h += drop * cosfall(math.hypot(x - px, y - py), 0, rad)
    if window_lines and window_band_mm > 0:
        h *= smooth(min(seg_dist(x, y, a, b) for a, b in window_lines) / window_band_mm)
    return max(0.0, h)


def with_runs(x, y, h):
    """Step 3 (last): concealed runs win over everything else."""
    need, w = run_need(x, y)
    return max(h, need * w + h * (1 - w)) if w > 0 else h


# fixture troughs: target drop at the rim, radius of the dimple
fix_data = []
for t_, fx, fy, r in fixtures:
    h_here = base_field(fx, fy)
    R = max(dimple_radius_mm, r + collar_mm + 100)
    h_rim = min(fixture_drop_mm, h_here)
    if t_ == "sprinkler":
        R = max(R, sprinkler_min_radius_mm)
        h_rim = max(h_rim, h_here - sprinkler_max_depth_mm)
    h_rim = with_runs(fx, fy, h_rim)  # a fixture under a run sits below it
    fix_data.append((t_, fx, fy, r, r + collar_mm, R, h_rim))


def field(x, y, fix_list):
    """Final drop H and fold fade at (x, y); only the fixtures of this space shape it."""
    h = base_field(x, y)
    fade = 0.0
    for t_, fx, fy, r, r_col, R, h_rim in fix_list:
        d = math.hypot(x - fx, y - fy)
        if d < R:
            w = cosfall(d, r_col, R)
            h = min(h, h * (1 - w) + h_rim * w)
            fade = max(fade, w)
    return with_runs(x, y, h), fade


def fold_phase(x, y, h):
    p = h / max(contour_mm, 1e-6)
    if bg_pitch_mm > 0:
        ax = (math.cos(math.radians(bg_axis_deg)), math.sin(math.radians(bg_axis_deg)))
        p += (-x * ax[1] + y * ax[0]) / bg_pitch_mm
    return p


TUNE_BANDS = (500, 1000, 2000)
STI_WEIGHTS = (0.230, 0.233, 0.309)  # IEC 60268-16:2020 Table A.1, octave factors alpha (used relative to each other)
TUNE_ORDER = (2000, 1000, 0, 500)    # placement order from most to least speech reflections; 0 = untuned
MIX_STEPS = 20                       # mixes in 1 / 20 = 5 % steps


def tuning_library():
    """Best (cavity D, open area sigma) for each speech band, from the panel model (cached)."""
    key = ("lib", kind, round(opening_mm, 3), round(thickness_mm, 3), tune_cav_min_mm, max_cavity_mm, tune_open_min_pct,
           tune_open_max_pct, tuple(bands), round(c, 3))
    if key in tables:
        return tables[key]
    sigmas = [x for x in (0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20) if tune_open_min_pct <= x <= tune_open_max_pct] or [open_pct]
    depths = list(range(int(tune_cav_min_mm), int(max_cavity_mm) + 1, 5))
    lib_ = {}
    for fb in TUNE_BANDS:
        b = bands.index(fb)
        best = max((alpha_at(D, sg)[b], -D, sg) for D in depths for sg in sigmas)
        lib_[fb] = (-best[1], best[2], alpha_at(-best[1], best[2]))
    tables[key] = lib_
    return lib_


def tuned_cavity(base, room_up, fold):
    """Cavity (mm) behind a face of a tuned cell: the cell's base cavity (limited by the space to the soffit) + the fold."""
    return min(max_cavity_mm, min(base, room_up) + fold)


def required_absorption(sp, V0):
    """DIN 18041 absorption needed per speech band for this space (None: no target)."""
    t = None
    for key_, v in spec["acoustics"].get("targets", {}).items():
        if key_ in sp["name"]:
            t = v
            break
    if t is None:
        t = spec["acoustics"].get("default_target", "none")
    H = soffit_mm / 1000
    if t in ("B3", "B4", "B5"):
        kb = {"B3": 3.13, "B4": 2.13, "B5": 1.47}[t]
        need = 1 / (kb + 4.69 * math.log10(H)) if H > 2.5 else {"B3": 0.20, "B4": 0.25, "B5": 0.30}[t]
        return [need * V0 for _ in TUNE_BANDS]
    if t == "A3":
        T = 0.32 * math.log10(V0) - 0.17
        return [k_sab * V0 / T - 4 * air[bands.index(f)] * V0 for f in TUNE_BANDS]
    return None


def talkers_in(sp):
    """Talker / listener points (local mm, at talker_height_mm) inside the space: given points, or a grid over its zones."""
    xs_, ys_ = [x * 1000 for x in sp["corners"][0]], [y * 1000 for y in sp["corners"][1]]
    edges_ = list(zip(list(zip(xs_, ys_)), list(zip(xs_[1:] + xs_[:1], ys_[1:] + ys_[:1]))))

    def in_poly(x, y):
        odd = False
        for (ax_, ay_), (bx_, by_) in edges_:
            if (ay_ > y) != (by_ > y) and x < ax_ + (y - ay_) * (bx_ - ax_) / (by_ - ay_):
                odd = not odd
        return odd
    pts_ = []
    given = [str(s_) for s_ in (talker_points or []) if s_ is not None and str(s_).strip() and not str(s_).strip().startswith("#")]
    if given:
        for s_ in given:
            v = [float(x) for x in s_.replace(";", ",").split(",")]
            if in_poly(v[0], v[1]):
                pts_.append((v[0], v[1]))
    else:
        for z in spec["zones"]:
            x0_, y0_, x1_, y1_ = z["rect"]
            if not in_poly((x0_ + x1_) / 2, (y0_ + y1_) / 2):
                continue
            nx_ = max(1, int((x1_ - x0_) // talker_spacing_mm)); ny_ = max(1, int((y1_ - y0_) // talker_spacing_mm))
            for i in range(nx_):
                for j in range(ny_):
                    pts_.append((x0_ + (i + 0.5) * (x1_ - x0_) / nx_, y0_ + (j + 0.5) * (y1_ - y0_) / ny_))
    return [np.array([x, y, z0 + talker_height_mm]) for x, y in pts_]


tuning_maps, bands_out, face_w, space_faces = [], [], [], []

# ===== Mesh every space =====
k_sab = 24 * math.log(10) / c
meshes, fix_pts, open_crvs, outlines, c_area, c_alpha, c_cav, c_drop, lines = [], [], [], [], [], [], [], [], []
clamped = 0
min_fold_width_seen = [1e9]
for sp in job["spaces"]:
    xs, ys = [x * 1000 for x in sp["corners"][0]], [y * 1000 for y in sp["corners"][1]]
    poly = rg.Polyline()  # rg.Polyline(list) picks the wrong .NET constructor in CPython
    for x, y in zip(xs + xs[:1], ys + ys[:1]):
        poly.Add(x, y, 0)
    crv = poly.ToNurbsCurve()
    edges = list(zip(list(zip(xs, ys)), list(zip(xs[1:] + xs[:1], ys[1:] + ys[:1]))))

    def inside(x, y):
        """Point in the space polygon (ray casting) and at least edge_margin_mm from its edges."""
        odd = False
        for (ax_, ay_), (bx_, by_) in edges:
            if (ay_ > y) != (by_ > y) and x < ax_ + (y - ay_) * (bx_ - ax_) / (by_ - ay_):
                odd = not odd
        return odd and min(seg_dist(x, y, a, b) for a, b in edges) >= edge_margin_mm

    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    nx, ny = int(math.ceil((x1 - x0) / grid_mm)), int(math.ceil((y1 - y0) / grid_mm))
    gx, gy = (x1 - x0) / nx, (y1 - y0) / ny
    my_fix = [f for f in fix_data if crv.Contains(rg.Point3d(f[1], f[2], 0), rg.Plane.WorldXY, 0.1) == rg.PointContainment.Inside]
    # vertices: drop, fold, snap onto fixture rims
    Hg, Fg = {}, {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            Hg[(i, j)], Fg[(i, j)] = field(x0 + i * gx, y0 + j * gy, my_fix)
    V = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + i * gx, y0 + j * gy
            h, fade = Hg[(i, j)], Fg[(i, j)]
            # contour folds narrower than min_fold_mm fade out (steep flanks of troughs and runs)
            gxh = (Hg[(min(i + 1, nx), j)] - Hg[(max(i - 1, 0), j)]) / ((min(i + 1, nx) - max(i - 1, 0)) * gx)
            gyh = (Hg[(i, min(j + 1, ny))] - Hg[(i, max(j - 1, 0))]) / ((min(j + 1, ny) - max(j - 1, 0)) * gy)
            slope = math.hypot(gxh, gyh)
            width = contour_mm / slope if slope > 1e-9 else 1e9
            min_fold_width_seen[0] = min(min_fold_width_seen[0], width)
            D = fold_d * (1 - fade) * smooth((width - min_fold_mm) / max(min_fold_mm, 1))
            if h > h_cap - D:
                h = max(0.0, h_cap - D)
                clamped += 1
            ph = fold_phase(x, y, h)
            fold = D * profile(ph - math.floor(ph))
            # tray cavity: base cavity behind the face (limited by the space up to the soffit) + the fold
            cav = min(max_cavity_mm, min(base_cavity_mm, h + ridge_gap_mm) + fold)
            V[(i, j)] = [x, y, z_top - h - fold, cav, h, fold]
    # openings: grid faces near a fixture are taken out and replaced by a ring from the surrounding grid edge
    # to an exact circle (radius r) at the rim height, so every opening is a clean round hole at the fixture
    cut = {}
    for fi, (t_, fx, fy, r, r_col, R, h_rim) in enumerate(my_fix):
        rc = r + 1.5 * max(gx, gy)
        for i in range(max(0, int((fx - rc - x0) // gx) - 1), min(nx, int((fx + rc - x0) // gx) + 2)):
            for j in range(max(0, int((fy - rc - y0) // gy) - 1), min(ny, int((fy + rc - y0) // gy) + 2)):
                if any(math.hypot(V[k][0] - fx, V[k][1] - fy) < rc for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    cut[(i, j)] = fi
    mesh = rg.Mesh()
    index = {}
    cells = {}
    kept_plan = vol_above = 0.0
    A_faces = [0.0] * nb

    def vid(k):
        if k not in index:
            v = V[k]
            index[k] = mesh.Vertices.Add(v[0], v[1], v[2])
        return index[k]

    faces_rec = []  # (cell, area, plan, cav, drop, fold, room space above (h + gap), centroid, normal)

    def add_face(pts, cav, hh, fold=0.0):
        """Records one face (3 or 4 points): area, plan, cavity, drop, fold, centroid and normal (down)."""
        P3 = [rg.Point3d(*p_) for p_ in pts]
        if len(P3) == 3:
            area = 0.5 * rg.Vector3d.CrossProduct(P3[1] - P3[0], P3[2] - P3[0]).Length / 1e6
            plan = 0.5 * abs((P3[1].X - P3[0].X) * (P3[2].Y - P3[0].Y) - (P3[2].X - P3[0].X) * (P3[1].Y - P3[0].Y))
        else:
            area = 0.5 * (rg.Vector3d.CrossProduct(P3[1] - P3[0], P3[2] - P3[0]).Length + rg.Vector3d.CrossProduct(P3[2] - P3[0], P3[3] - P3[0]).Length) / 1e6
            plan = 0.5 * abs((P3[1].X - P3[0].X) * (P3[2].Y - P3[0].Y) - (P3[2].X - P3[0].X) * (P3[1].Y - P3[0].Y)) + \
                   0.5 * abs((P3[2].X - P3[0].X) * (P3[3].Y - P3[0].Y) - (P3[3].X - P3[0].X) * (P3[2].Y - P3[0].Y))
        cx_ = sum(p_.X for p_ in P3) / len(P3)
        cy_ = sum(p_.Y for p_ in P3) / len(P3)
        cz_ = sum(p_.Z for p_ in P3) / len(P3)
        ck = (int((cx_ - x0) // tray_x_mm), int((cy_ - y0) // tray_y_mm))
        nrm = rg.Vector3d.CrossProduct(P3[1] - P3[0], P3[2] - P3[0])
        nrm.Unitize()
        if nrm.Z > 0:
            nrm.Reverse()
        faces_rec.append((ck, area, plan / 1e6, cav, hh, fold, hh + ridge_gap_mm, (cx_, cy_, cz_), (nrm.X, nrm.Y, nrm.Z)))
        return area, plan / 1e6, None, cz_

    ring_edges = {}
    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            vs = [V[k] for k in q]
            cx = sum(v[0] for v in vs) / 4
            cy = sum(v[1] for v in vs) / 4
            if not inside(cx, cy):
                continue
            if (i, j) in cut:
                ring_edges.setdefault(cut[(i, j)], set()).add((i, j))
                continue
            ids = [vid(k) for k in q]
            mesh.Faces.AddFace(ids[0], ids[1], ids[2], ids[3])
            area, plan, al, zm = add_face([(v[0], v[1], v[2]) for v in vs], sum(v[3] for v in vs) / 4, sum(v[4] for v in vs) / 4, sum(v[5] for v in vs) / 4)
            kept_plan += plan
            vol_above += plan * (z0 + soffit_mm - zm) / 1000
    # the ring of every opening: boundary of the cut faces (sorted by angle) zipped to the rim circle
    for fi, faces_cut in ring_edges.items():
        t_, fx, fy, r, r_col, R, h_rim = my_fix[fi]
        bnd = set()
        for (i, j) in faces_cut:
            for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                ii, jj = k
                around = [(ii - 1, jj - 1), (ii, jj - 1), (ii - 1, jj), (ii, jj)]
                if any(0 <= a_[0] < nx and 0 <= a_[1] < ny and a_ not in cut and inside(x0 + (a_[0] + 0.5) * gx, y0 + (a_[1] + 0.5) * gy) for a_ in around):
                    bnd.add(k)
        if len(bnd) < 8:
            notes.append(f"{t_} at {fx:.0f},{fy:.0f}: opening too close to an edge, left closed")
            continue
        loop = sorted(bnd, key=lambda k: math.atan2(V[k][1] - fy, V[k][0] - fx))
        z_rim = z_top - h_rim
        rim = []
        for k in loop:
            a_ = math.atan2(V[k][1] - fy, V[k][0] - fx)
            rim.append(mesh.Vertices.Add(fx + r * math.cos(a_), fy + r * math.sin(a_), z_rim))
        for n_ in range(len(loop)):
            k0, k1 = loop[n_], loop[(n_ + 1) % len(loop)]
            ids = [vid(k0), vid(k1), rim[(n_ + 1) % len(loop)], rim[n_]]
            mesh.Faces.AddFace(ids[0], ids[1], ids[2], ids[3])
            pts = [(V[k0][0], V[k0][1], V[k0][2]), (V[k1][0], V[k1][1], V[k1][2])]
            pts += [(mesh.Vertices[rim[(n_ + 1) % len(loop)]].X, mesh.Vertices[rim[(n_ + 1) % len(loop)]].Y, z_rim),
                    (mesh.Vertices[rim[n_]].X, mesh.Vertices[rim[n_]].Y, z_rim)]
            cav = min(max_cavity_mm, (V[k0][3] + V[k1][3]) / 2)
            area, plan, al, zm = add_face(pts, cav, (V[k0][4] + V[k1][4] + 2 * h_rim) / 4, (V[k0][5] + V[k1][5]) / 4)
            kept_plan += plan
            vol_above += plan * (z0 + soffit_mm - zm) / 1000
    # ===== Absorption per face: the panel's open area, or the tray cell's speech tuning (7c) =====
    cell_tune, cell_base, tune_lines = {}, {}, []
    if tuning_on and faces_rec:
        tunings = tuning_library()
        speech = [bands.index(f) for f in TUNE_BANDS]
        A0, V0 = sp["absorption"], sp["volume"]
        A_other = [A0[b] - alpha_concrete[b] * kept_plan for b in range(nb)]
        A_req = required_absorption(sp, V0)
        # speech reflections between talker / listener pairs, per face
        pts_t = talkers_in(sp)
        C = np.array([f_[7] for f_ in faces_rec]); Nn = np.array([f_[8] for f_ in faces_rec])
        w = np.zeros(len(faces_rec))
        cos_tol = math.cos(math.radians(reflect_tol_deg))
        n_pairs = 0
        for a_ in range(len(pts_t)):
            U = pts_t[a_][None, :] - C
            dU = np.sqrt((U * U).sum(1)); Uh = U / dU[:, None]
            for b_ in range(a_ + 1, len(pts_t)):
                if np.linalg.norm(pts_t[a_] - pts_t[b_]) > pair_max_mm:
                    continue
                n_pairs += 1
                Vv = pts_t[b_][None, :] - C
                dV = np.sqrt((Vv * Vv).sum(1)); Vh = Vv / dV[:, None]
                Bi = Uh + Vh
                Bi /= np.sqrt((Bi * Bi).sum(1))[:, None]
                hit = (Bi * Nn).sum(1) >= cos_tol
                w[hit] += 2.0 / ((dU[hit] + dV[hit]) / 1000.0) ** 2
        face_w.append(w)
        cell_w, cell_a, cell_f = {}, {}, {}
        for f_, wf in zip(faces_rec, w):
            ck = f_[0]
            cell_w[ck] = cell_w.get(ck, 0.0) + wf * f_[1]
            cell_a[ck] = cell_a.get(ck, 0.0) + f_[1]
            cell_f[ck] = cell_f.get(ck, 0.0) + f_[5] * f_[1]
        order = sorted(cell_a, key=lambda k_: (-cell_w[k_], k_))
        total_a = sum(cell_a.values())
        # real absorption of every cell under every option, summed along the placement order
        rank = {ck: n_ for n_, ck in enumerate(order)}
        base_of = {(ck, fb): max(2.0, tunings[fb][0] - cell_f[ck] / cell_a[ck]) for ck in order for fb in TUNE_BANDS}
        A_cell = np.zeros((len(TUNE_ORDER), len(order), 3))
        for f_ in faces_rec:
            ck, area = f_[0], f_[1]
            for o_, fb in enumerate(TUNE_ORDER):
                al = alpha_at(tuned_cavity(base_of[(ck, fb)], f_[6], f_[5]), tunings[fb][1]) if fb else alpha_at(f_[3])
                A_cell[o_, rank[ck]] += [al[b] * area for b in speech]
        A_run = np.concatenate([np.zeros((len(TUNE_ORDER), 1, 3)), np.cumsum(A_cell, axis=1)], axis=1)
        area_run = np.concatenate([[0.0], np.cumsum([cell_a[ck] for ck in order])])
        # (c) speech weights on (a) the coverage of the target, with the untuned ceiling as floor in every band
        wgt = np.array(STI_WEIGHTS) / sum(STI_WEIGHTS)
        other = np.array([A_other[b] for b in speech])
        need = np.array(A_req) if A_req else None
        floor = A_run[TUNE_ORDER.index(0), -1]

        def mix_score(A_sp):
            """Speech-weighted coverage (a band past its target counts as 1); without a target the weighted absorption."""
            return float((wgt * (np.minimum(1.0, (other + A_sp) / need) if A_req else A_sp)).sum())

        ends = [int(n_) for n_ in np.searchsorted(area_run, np.arange(MIX_STEPS + 1) / MIX_STEPS * total_a - 1e-9)]
        best_s, best_ends, best_A = mix_score(floor), (0, 0, len(order), len(order)), floor     # start: all untuned
        for i1 in range(MIX_STEPS + 1):
            for i2 in range(i1, MIX_STEPS + 1):
                for i3 in range(i2, MIX_STEPS + 1):
                    cuts = (0, ends[i1], ends[i2], ends[i3], len(order))
                    A_sp = sum(A_run[o_, cuts[o_ + 1]] - A_run[o_, cuts[o_]] for o_ in range(len(TUNE_ORDER)))
                    if (A_sp >= floor - 1e-9).all() and mix_score(A_sp) > best_s + 1e-9:
                        best_s, best_ends, best_A = mix_score(A_sp), cuts[1:], A_sp
        for n_, ck in enumerate(order):
            fb = TUNE_ORDER[next(o_ for o_, e_ in enumerate(best_ends) if n_ < e_)]
            if fb:
                cell_tune[ck] = (fb, tunings[fb][0], tunings[fb][1])
                cell_base[ck] = base_of[(ck, fb)]
        mix = {fb: sum(cell_a[ck] for ck in order if cell_tune.get(ck, (0,))[0] == fb) / total_a for fb in TUNE_ORDER}
        reflective = sum(1 for ck in cell_a if cell_w[ck] > 0)
        tune_lines.append(f"    tuning mix 500 / 1000 / 2000 Hz / untuned: {mix[500]:.0%} / {mix[1000]:.0%} / {mix[2000]:.0%} / {mix[0]:.0%} of the ceiling"
                          + f" | {len(pts_t)} talker points, {n_pairs} pairs, {reflective} of {len(cell_a)} cells carry speech reflections")
        tune_lines.append("    speech A m2, untuned -> tuned " + " | ".join(f"{f}: {floor[k_]:.2f}->{best_A[k_]:.2f}" for k_, f in enumerate(TUNE_BANDS))
                          + (f" | speech-weighted coverage of the DIN target {mix_score(floor):.1%} -> {best_s:.1%}" if A_req else
                             f" | no target: weighted absorption {mix_score(floor):.2f} -> {best_s:.2f} m2"))
    cells = {}
    A_faces = [0.0] * nb
    for (ck, area, plan, cav, hh, fold, room_up, cen, nrm) in faces_rec:
        if ck in cell_tune:
            fb, D_t, sg_t = cell_tune[ck]
            cav = tuned_cavity(cell_base[ck], room_up, fold)
            al = alpha_at(cav, sg_t)
        else:
            al = alpha_at(cav)
        A_faces = [A_faces[b] + al[b] * area for b in range(nb)]
        cl = cells.setdefault(ck, [0.0, [0.0] * nb, 0.0, 0.0])
        cl[0] += area
        cl[1] = [cl[1][b] + al[b] * area for b in range(nb)]
        cl[2] += cav * area
        cl[3] += hh * area
    # tuning map: one coloured quad per tray cell at its mean height
    tmap = rg.Mesh()
    colours = {2000: sd.Color.FromArgb(220, 60, 60), 1000: sd.Color.FromArgb(240, 170, 40), 500: sd.Color.FromArgb(60, 110, 220)}
    for ck, (area_, _al, _cv, h_sum) in cells.items():
        zc = z_top - h_sum / area_ - 5
        xa, ya = x0 + ck[0] * tray_x_mm, y0 + ck[1] * tray_y_mm
        k0 = tmap.Vertices.Count
        for px, py in ((xa, ya), (xa + tray_x_mm, ya), (xa + tray_x_mm, ya + tray_y_mm), (xa, ya + tray_y_mm)):
            tmap.Vertices.Add(px, py, zc)
            tmap.VertexColors.Add(colours.get(cell_tune.get(ck, (0,))[0], sd.Color.FromArgb(160, 160, 160)))
        tmap.Faces.AddFace(k0, k0 + 1, k0 + 2, k0 + 3)
    tmap.Transform(to_world)
    tuning_maps.append(tmap)
    bands_out.append([cell_tune.get(ck, (0,))[0] for ck in sorted(cells)])
    space_faces.append(faces_rec)
    mesh.Flip(True, True, True)  # faces point down into the room
    mesh.Normals.ComputeNormals()
    mesh.Transform(to_world)
    meshes.append(mesh)
    sp_fix, sp_open = [], []
    for t_, fx, fy, r, r_col, R, h_rim in my_fix:
        p = rg.Point3d(fx, fy, z_top - h_rim)
        circ = rg.Circle(rg.Plane(p, rg.Vector3d.ZAxis), r).ToNurbsCurve()
        p.Transform(to_world)
        circ.Transform(to_world)
        sp_fix.append(p)
        sp_open.append(circ)
    fix_pts.append(sp_fix)
    open_crvs.append(sp_open)
    sp_out, sp_a, sp_al, sp_cv, sp_dr = [], [], [], [], []
    for (ix, iy), (area, al_sum, cav_sum, h_sum) in sorted(cells.items()):
        rect = rg.Rectangle3d(rg.Plane(rg.Point3d(x0 + ix * tray_x_mm, y0 + iy * tray_y_mm, z_top), rg.Vector3d.ZAxis), tray_x_mm, tray_y_mm).ToNurbsCurve()
        rect.Transform(to_world)
        sp_out.append(rect); sp_a.append(area); sp_al.append([a / area for a in al_sum])
        sp_cv.append(cav_sum / area); sp_dr.append(h_sum / area)
    outlines.append(sp_out); c_area.append(sp_a); c_alpha.append(sp_al); c_cav.append(sp_cv); c_drop.append(sp_dr)
    # estimated reverberation (concrete under the ceiling replaced, room volume below the surface)
    A0, V0 = sp["absorption"], sp["volume"]
    A1 = [A0[b] - alpha_concrete[b] * kept_plan + A_faces[b] for b in range(nb)]
    V1 = V0 - vol_above
    t0 = [k_sab * V0 / (A0[b] + 4 * air[b] * V0) for b in range(nb)]
    t1 = [k_sab * V1 / (A1[b] + 4 * air[b] * V1) for b in range(nb)]
    zs = [mesh.Vertices[i].Z for i in range(mesh.Vertices.Count)]
    counts = {}
    for f_ in my_fix:
        counts[f_[0]] = counts.get(f_[0], 0) + 1
    lines.append(f"{sp['name']}: {mesh.Faces.Count} faces, {len(cells)} tray cells | openings " +
                 ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + f" ({sum(math.pi * f_[3] ** 2 for f_ in my_fix) / 1e6:.3f} m2 open) | "
                 f"surface {min(zs) - z0:.0f}..{max(zs) - z0:.0f} mm above the floor | room volume above it {vol_above:.1f} m3")
    lines += tune_lines
    lines.append("    ceiling A m2 " + " | ".join(f"{bands[b]}: {A_faces[b]:5.1f}" for b in range(nb)))
    lines.append("    Sabine est.  " + " | ".join(f"{bands[b]}: {t0[b]:.2f}->{t1[b]:.2f}" for b in range(nb)) + " s")

if tuning_on:
    lib_ = tuning_library()
    lines.insert(0, "speech tunings (cavity D, open area -> nominal alpha 500 / 1000 / 2000 Hz): " + " | ".join(
        f"{fb} Hz: D {lib_[fb][0]:.0f} mm, {lib_[fb][1]:g} % -> {lib_[fb][2][bands.index(500)]:.2f} / {lib_[fb][2][bands.index(1000)]:.2f} / {lib_[fb][2][bands.index(2000)]:.2f}"
        for fb in TUNE_BANDS))
lines.insert(0, f"tray base cavity {base_cavity_mm:.0f} mm{' (set per cell by the speech tuning)' if tuning_on else ''} | landscape: base {base_drop_mm:.0f}, desks +{desk_drop_mm:.0f} (falloff {desk_falloff_mm:.0f}), window band {window_band_mm:.0f}, "
                f"{len(peaks)} peak points, runs +{run_clear_mm:.0f} | folds: contour {contour_mm:.0f} mm, depth {fold_d:.0f}, blend {blend:.2f}"
                + (f", background pitch {bg_pitch_mm:.0f}" if bg_pitch_mm > 0 else "") +
                f" | {len(fix_data)} fixtures | grid {grid_mm:.0f}, trays {tray_x_mm:.0f} x {tray_y_mm:.0f}")
if clamped:
    lines.append(f"drop clamped at {clamped} vertices (surface kept >= {lowest_mm:.0f} mm above the floor)")
if min_fold_mm < 3 * grid_mm:
    lines.append(f"NOTE: min_fold_mm {min_fold_mm:.0f} is under 3 grid cells ({3 * grid_mm:.0f} mm): folds that narrow alias on the mesh")
lines.append(f"folds narrower than {min_fold_mm:.0f} mm faded out (narrowest contour spacing in the field {min_fold_width_seen[0]:.0f} mm)")
report = "\n".join(lines)
ceiling_mesh = meshes
fixtures, openings = th.list_to_tree(fix_pts), th.list_to_tree(open_crvs)
cell_outlines, cell_area = th.list_to_tree(outlines), th.list_to_tree(c_area)
cell_alpha, cell_cavity, cell_drop = th.list_to_tree(c_alpha), th.list_to_tree(c_cav), th.list_to_tree(c_drop)
cell_band, tuning_map = th.list_to_tree(bands_out), tuning_maps
ghenv.Component.Message = f"{sum(len(f) for f in fix_pts)} fixtures"
