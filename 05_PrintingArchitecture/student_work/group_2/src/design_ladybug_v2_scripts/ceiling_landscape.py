# Archived from design_ladybug_v2.gh on 2026-12-24, component 'ceiling_landscape' (0172d16f-c232-4c0a-be4e-720d2e95b11b)
"""
CEILING LANDSCAPE (Stage 7a). The ceiling of every space as one landscape of hanging closed PETG trays.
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
Keep the outputs: ceiling_mesh, fixtures, openings, cell_outlines, cell_area, cell_alpha, cell_cavity, cell_drop, report.
"""
import os
import json
import math
import cmath
import scriptcontext as sc
import Rhino.Geometry as rg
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
key = (kind, round(opening_mm, 3), round(thickness_mm, 3), round(open_pct, 3), tuple(bands), round(c, 3))
table = sc.sticky.setdefault("pleated_ceiling_alpha", {}).setdefault(key, {})


def alpha_at(depth_mm):
    d = max(2, int(round(depth_mm / 2.0)) * 2)
    if d not in table:
        table[d] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, open_pct / 100, d / 1000, c) for fc in bands]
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
            V[(i, j)] = [x, y, z_top - h - fold, cav, h]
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

    def add_face(pts, cav, hh, keys=None):
        """Adds one face (3 or 4 points), books its area, cavity, absorption and tray cell."""
        P3 = [rg.Point3d(*p_) for p_ in pts]
        if len(P3) == 3:
            area = 0.5 * rg.Vector3d.CrossProduct(P3[1] - P3[0], P3[2] - P3[0]).Length / 1e6
            plan = 0.5 * abs((P3[1].X - P3[0].X) * (P3[2].Y - P3[0].Y) - (P3[2].X - P3[0].X) * (P3[1].Y - P3[0].Y))
        else:
            area = 0.5 * (rg.Vector3d.CrossProduct(P3[1] - P3[0], P3[2] - P3[0]).Length + rg.Vector3d.CrossProduct(P3[2] - P3[0], P3[3] - P3[0]).Length) / 1e6
            plan = 0.5 * abs((P3[1].X - P3[0].X) * (P3[2].Y - P3[0].Y) - (P3[2].X - P3[0].X) * (P3[1].Y - P3[0].Y)) + \
                   0.5 * abs((P3[2].X - P3[0].X) * (P3[3].Y - P3[0].Y) - (P3[3].X - P3[0].X) * (P3[2].Y - P3[0].Y))
        al = alpha_at(cav)
        cx_ = sum(p_.X for p_ in P3) / len(P3)
        cy_ = sum(p_.Y for p_ in P3) / len(P3)
        ck = (int((cx_ - x0) // tray_x_mm), int((cy_ - y0) // tray_y_mm))
        cl = cells.setdefault(ck, [0.0, [0.0] * nb, 0.0, 0.0])
        cl[0] += area
        cl[1] = [cl[1][b] + al[b] * area for b in range(nb)]
        cl[2] += cav * area
        cl[3] += hh * area
        return area, plan / 1e6, al, sum(p_.Z for p_ in P3) / len(P3)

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
            area, plan, al, zm = add_face([(v[0], v[1], v[2]) for v in vs], sum(v[3] for v in vs) / 4, sum(v[4] for v in vs) / 4)
            A_faces = [A_faces[b] + al[b] * area for b in range(nb)]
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
            area, plan, al, zm = add_face(pts, cav, (V[k0][4] + V[k1][4] + 2 * h_rim) / 4)
            A_faces = [A_faces[b] + al[b] * area for b in range(nb)]
            kept_plan += plan
            vol_above += plan * (z0 + soffit_mm - zm) / 1000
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
    lines.append("    ceiling A m2 " + " | ".join(f"{bands[b]}: {A_faces[b]:5.1f}" for b in range(nb)))
    lines.append("    Sabine est.  " + " | ".join(f"{bands[b]}: {t0[b]:.2f}->{t1[b]:.2f}" for b in range(nb)) + " s")

lines.insert(0, f"tray base cavity {base_cavity_mm:.0f} mm | landscape: base {base_drop_mm:.0f}, desks +{desk_drop_mm:.0f} (falloff {desk_falloff_mm:.0f}), window band {window_band_mm:.0f}, "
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
ghenv.Component.Message = f"{sum(len(f) for f in fix_pts)} fixtures"
