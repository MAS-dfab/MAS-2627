# Archived from design_ladybug_v2.gh on 2026-12-24, component 'pleated_ceiling v2' (9c8d6a33-8271-4ce4-89f1-92e0596ea7fa) - removed from the canvas (superseded / original placeholder)
"""
PLEATED CEILING v2 (Stage 5b, copy of v1). One continuous pleated PETG surface per space, built as a mesh and grouped
into tray cells (one cell = segment_mm along a pleat x one pleat side), each a closed tray that hangs from the soffit:
perforated face + side walls + its own back plate, so the cavity (face to back plate) is independent of the height.
  surface z = soffit - ridge_gap - H(x,y) - D_i * P(f)
- H(x,y): height field (how far the trays hang below the soffit): base_drop_mm + smooth bumps from height_points
  ("x,y,drop,radius" in local plan mm; drop + = lower, - = higher; cosine falloff, 0 at the radius), clamped so the
  whole pleat stays at or above lowest_mm above the floor (Stage 7 fills height_points from the analysis).
- P(f): pleat profile over the pleat phase f (0 ridge, 0.5 valley): blend 0 = V (triangle), 1 = sine, mixed between.
- Pleat phase: pitch varies sinusoidally across the room (pitch_amp, pitch_waves, pitch_phase); the ridge lines snake in
  plan by line_amp x local pitch (line_waves along the pleat over the space, line_phase shift per pleat), as in the
  facade fold. Lines stay clean while 2 pi line_amp line_phase < 1.
- D_i: cavity depth of pleat i (depth_start -> depth_end across the pleats, or pleat_depths), at most max_cavity_mm.
- Cells whose plan centre is in a keep-clear zone are left open; a service run blocks a cell only where the tray top
  would be above the run's underside. Types in ignore_types are not kept clear (lights: Stage 7).
- Each mesh face gets alpha from the panel model at its own cavity depth; a cell's alpha is area-weighted.
- Sabine estimate per space: concrete under the trays replaced by the faces, room volume below the ceiling surface.
With a flat field, blend 0, no waves, across_res 16 and along_mm = segment_mm it reproduces v1 exactly.
Keep the outputs: ceiling_mesh, cells, centroids, areas_m2, cavity_mm, height_mm, alpha, open_cells, report.
"""
import os
import json
import math
import cmath
import bisect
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


# ===== Inputs: spec, job (spaces + baseline absorption), materials =====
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
z0 = spec["room"]["floor_level"]
z_top = z0 + soffit_mm - ridge_gap_mm
angle = 0.0 if orientation_deg is None else orientation_deg
to_world = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
max_depth = max(0.0, max_cavity_mm)
K = max(2, int(across_res) // 2)            # faces across one pleat side
warnings = []

# ===== Alpha per cavity depth (2 mm steps), cached for the current panel =====
kind = str(opening_type)
key = (kind, round(opening_mm, 3), round(thickness_mm, 3), round(open_pct, 3), tuple(bands), round(c, 3))
table = sc.sticky.setdefault("pleated_ceiling_alpha", {}).setdefault(key, {})


def alpha_at(depth_mm):
    d = max(2, int(round(depth_mm / 2.0)) * 2)
    if d not in table:
        table[d] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, open_pct / 100, d / 1000, c) for fc in bands]
    return table[d]


# ===== Height field H(x, y) in local plan mm =====
bumps = []
for s in (height_points or []):
    if s is None or not str(s).strip() or str(s).strip().startswith("#"):
        continue
    v = [float(x) for x in str(s).replace(";", ",").split(",")]
    if len(v) == 4 and v[3] > 0:
        bumps.append(v)


def field(x, y):
    h = base_drop_mm
    for bx, by, drop, rad in bumps:
        r = math.hypot(x - bx, y - by)
        if r < rad:
            h += drop * 0.5 * (1 + math.cos(math.pi * r / rad))
    return max(0.0, h)


def profile(fr):
    tri = 1 - abs(1 - 2 * fr)
    sine = 0.5 * (1 - math.cos(2 * math.pi * fr))
    return (1 - blend) * tri + blend * sine


# ===== Keep-clear zones and runs (local plan mm) =====
ignore = {s.strip() for s in str(ignore_types or "").split(",") if s.strip()}
sv = spec.get("ceiling_services", {})
zones, runs = [], []
for it in sv.get("items", []):
    if it["type"] in ignore:
        continue
    k = it.get("keep_clear", 0)
    if it["shape"] == "point":
        zones.append(("circle", (it["at"][0], it["at"][1], max(k, 1))))
    elif it["shape"] == "rect":
        (cx, cy), (w, d) = it["at"], it["size"]
        zones.append(("rect", (cx - w / 2 - k, cy - d / 2 - k, cx + w / 2 + k, cy + d / 2 + k)))
    else:
        zones.append(("strip", (it["from"], it["to"], it["width"] / 2 + k)))
for g in sv.get("grids", []):
    if g["type"] in ignore:
        continue
    (sx, sy), (dx, dy) = g["spacing"], g["start"]
    for i in range(int((spec["room"]["length"] - dx) // sx) + 1):
        for j in range(int((spec["room"]["depth"] - dy) // sy) + 1):
            zones.append(("circle", (dx + i * sx, dy + j * sy, max(g["keep_clear"], 1))))
for r in sv.get("runs", []):
    if r["type"] not in ignore:
        runs.append((r["from"], r["to"], r["width"] / 2, r["height"]))


def in_strip(x, y, a, b, half):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy)))
    return math.hypot(x - (a[0] + t * vx), y - (a[1] + t * vy)) <= half


def blocked(x, y, drop_here):
    for kind_, d in zones:
        if (kind_ == "circle" and math.hypot(x - d[0], y - d[1]) <= d[2]) or \
           (kind_ == "rect" and d[0] <= x <= d[2] and d[1] <= y <= d[3]) or \
           (kind_ == "strip" and in_strip(x, y, d[0], d[1], d[2])):
            return True
    for a, b, half, height in runs:  # the tray top must hang below the run's underside
        if in_strip(x, y, a, b, half) and ridge_gap_mm + drop_here < height:
            return True
    return False


# ===== Pleats per space =====
ad = (math.cos(math.radians(pleat_axis_deg)), math.sin(math.radians(pleat_axis_deg)))   # along the ridges
bd = (-ad[1], ad[0])                                                                      # across
out = {k: [] for k in ("cells", "cents", "areas", "cavs", "hts", "alphas", "opened")}
meshes, lines = [], []
clamped_pts = 0
for sp in job["spaces"]:
    xs, ys = [x * 1000 for x in sp["corners"][0]], [y * 1000 for y in sp["corners"][1]]
    poly = rg.Polyline()  # rg.Polyline(list) picks the wrong .NET constructor in CPython
    for x, y in zip(xs + xs[:1], ys + ys[:1]):
        poly.Add(x, y, 0)
    crv = poly.ToNurbsCurve()

    def inside(x, y):
        p = rg.Point3d(x, y, 0)
        if crv.Contains(p, rg.Plane.WorldXY, 0.1) != rg.PointContainment.Inside:
            return False
        return crv.PointAt(crv.ClosestPoint(p)[1]).DistanceTo(p) >= edge_margin_mm

    a_vals = [x * ad[0] + y * ad[1] for x, y in zip(xs, ys)]
    b_vals = [x * bd[0] + y * bd[1] for x, y in zip(xs, ys)]
    a0, a1, b0, b1 = min(a_vals), max(a_vals), min(b_vals), max(b_vals)
    W, Lr = b1 - b0, a1 - a0
    m = max(1, int(math.ceil(Lr / segment_mm)))
    seg = Lr / m
    L_sub = max(1, int(round(seg / along_mm)))

    # pitch along b and its inverse: phase psi(b) = integral db / p(b); B(psi) by interpolation
    def pitch_at(b):
        return pleat_pitch_mm * (1 + pitch_amp * math.sin(2 * math.pi * (pitch_waves * (b - b0) / W + pitch_phase)))
    ext = 2 * pleat_pitch_mm * (1 + pitch_amp)
    nb_s = 4000
    bs = [b0 - ext + (W + 2 * ext) * i / nb_s for i in range(nb_s + 1)]
    ps = [0.0]
    for i in range(1, len(bs)):
        ps.append(ps[-1] + (bs[i] - bs[i - 1]) * 0.5 * (1 / pitch_at(bs[i]) + 1 / pitch_at(bs[i - 1])))
    # constant pitch: ridges start exactly at b0 (as in v1)
    shift = (b0 - bs[0]) / pleat_pitch_mm if pitch_amp == 0 else ps[bisect.bisect_left(bs, b0)]
    ps = [p - shift for p in ps]

    def B(psi):
        if pitch_amp == 0:
            return b0 + psi * pleat_pitch_mm
        i = min(max(bisect.bisect_left(ps, psi), 1), len(ps) - 1)
        t = (psi - ps[i - 1]) / (ps[i] - ps[i - 1])
        return bs[i - 1] + t * (bs[i] - bs[i - 1])

    n = int(math.ceil(ps[bisect.bisect_left(bs, b1)] if pitch_amp else W / pleat_pitch_mm))
    n = max(1, n)
    i_lo = -1 if line_amp > 0 else 0
    i_hi = n + 1 if line_amp > 0 else n
    depths_in = [float(v) for v in (pleat_depths or []) if v is not None]

    def plan_point(a, psi):
        b = B(psi)
        b += line_amp * pitch_at(b) * math.sin(2 * math.pi * (line_waves * (a - a0) / Lr + line_phase * psi))
        return a * ad[0] + b * bd[0], a * ad[1] + b * bd[1]

    space_mesh = rg.Mesh()
    rows = {k: [] for k in out}
    kept_plan = petg_area = vol_below = 0.0
    A_faces = [0.0] * nb
    for i in range(i_lo, i_hi):
        D_i = depths_in[i % len(depths_in)] if depths_in else depth_start_mm + (depth_end_mm - depth_start_mm) * (min(max(i, 0), n - 1) / (n - 1) if n > 1 else 0)
        D_i = min(max(D_i, 0.0), max_depth)
        for side in (0, 1):
            row = {k: [] for k in out}
            for j in range(m):
                aj = a0 + j * seg
                # vertex grid of this cell: (L_sub+1) along x (K+1) across
                grid = []
                for l in range(L_sub + 1):
                    a = aj + seg * l / L_sub
                    for k in range(K + 1):
                        fr = side * 0.5 + 0.5 * k / K
                        x, y = plan_point(a, i + fr)
                        grid.append((x, y, fr))
                cx = sum(g[0] for g in grid) / len(grid)
                cy = sum(g[1] for g in grid) / len(grid)
                if not inside(cx, cy):
                    continue
                h_cell = field(cx, cy)
                h_max = soffit_mm - ridge_gap_mm - lowest_mm - D_i
                mesh = rg.Mesh()
                for x, y, fr in grid:
                    h = field(x, y)
                    if h > h_max:
                        h = max(0.0, h_max)
                        clamped_pts += 1
                    mesh.Vertices.Add(x, y, z_top - h - D_i * profile(fr))
                cell_area = cell_plan = 0.0
                al_sum = [0.0] * nb
                cav_sum = vol_cell = 0.0
                for l in range(L_sub):
                    for k in range(K):
                        q = [l * (K + 1) + k, (l + 1) * (K + 1) + k, (l + 1) * (K + 1) + k + 1, l * (K + 1) + k + 1]
                        mesh.Faces.AddFace(q[0], q[1], q[2], q[3])
                        p = [mesh.Vertices[v] for v in q]
                        area = 0.5 * (rg.Vector3d.CrossProduct(p[1] - p[0], p[2] - p[0]).Length + rg.Vector3d.CrossProduct(p[2] - p[0], p[3] - p[0]).Length) / 1e6
                        plan = 0.5 * abs((p[1].X - p[0].X) * (p[2].Y - p[0].Y) - (p[2].X - p[0].X) * (p[1].Y - p[0].Y)) + \
                               0.5 * abs((p[2].X - p[0].X) * (p[3].Y - p[0].Y) - (p[3].X - p[0].X) * (p[2].Y - p[0].Y))
                        fr_c = side * 0.5 + 0.5 * (k + 0.5) / K
                        cav = D_i * profile(fr_c)
                        al = alpha_at(cav)
                        al_sum = [al_sum[b] + al[b] * area for b in range(nb)]
                        cell_area += area
                        cav_sum += cav * area
                        z_mid = sum(v.Z for v in p) / 4
                        vol_cell += plan / 1e6 * (z0 + soffit_mm - z_mid) / 1000
                        cell_plan += plan / 1e6
                mesh.Normals.ComputeNormals()
                mesh.Transform(to_world)
                if blocked(cx, cy, h_cell):
                    row["opened"].append(mesh)
                    continue
                cen = rg.Point3d(cx, cy, z_top - h_cell - D_i * 0.5)
                cen.Transform(to_world)
                row["cells"].append(mesh); row["cents"].append(cen); row["areas"].append(cell_area)
                row["cavs"].append(cav_sum / cell_area); row["hts"].append(h_cell)
                row["alphas"].append([al_sum[b] / cell_area for b in range(nb)])
                petg_area += cell_area
                kept_plan += cell_plan
                vol_below += vol_cell
                A_faces = [A_faces[b] + al_sum[b] for b in range(nb)]
                space_mesh.Append(mesh)
            for k in out:
                rows[k].append(row[k])
    for k in out:
        out[k].append(rows[k])
    meshes.append(space_mesh)
    # ===== Estimated reverberation (room volume below the ceiling surface) =====
    A0, V0 = sp["absorption"], sp["volume"]
    A1 = [A0[b] - alpha_concrete[b] * kept_plan + A_faces[b] for b in range(nb)]
    V1 = V0 - vol_below
    kk = 24 * math.log(10) / c
    t0 = [kk * V0 / (A0[b] + 4 * air[b] * V0) for b in range(nb)]
    t1 = [kk * V1 / (A1[b] + 4 * air[b] * V1) for b in range(nb)]
    n_cells = sum(len(r) for r in rows["cells"])
    n_open = sum(len(r) for r in rows["opened"])
    lines.append(f"{sp['name']}: {n} pleats x {m} segments | {n_cells} cells, {n_open} left open | "
                 f"plan {kept_plan:.1f} of {V0 / sp['height']:.1f} m2, PETG {petg_area:.1f} m2, volume above the surface {vol_below:.2f} m3")
    lines.append("    ceiling A m2 " + " | ".join(f"{bands[b]}: {A_faces[b]:5.1f}" for b in range(nb)) +
                 f" | mean alpha 250-2k {sum(A_faces[bands.index(f)] for f in (250, 500, 1000, 2000)) / 4 / max(kept_plan, 1e-9):.2f} (per plan m2)")
    lines.append("    Sabine est.  " + " | ".join(f"{bands[b]}: {t0[b]:.2f}->{t1[b]:.2f}" for b in range(nb)) + " s")

low = min((v.Z for msh in meshes for v in msh.Vertices), default=z_top)
lines.insert(0, f"panel: {kind}s {opening_mm} mm, {thickness_mm} mm PETG, {open_pct} % open | pitch {pleat_pitch_mm:.0f} (+-{pitch_amp:.0%}), axis {pleat_axis_deg:.0f} deg, "
                f"blend {blend:.2f}, line_amp {line_amp:.2f} | depth {depth_start_mm:.0f}->{depth_end_mm:.0f} mm (max {max_depth:.0f}) | "
                f"{len(bumps)} height points, base drop {base_drop_mm:.0f} | lowest point {low - z0:.0f} mm above the floor (limit {lowest_mm:.0f})")
if clamped_pts:
    lines.append(f"height field clamped at {clamped_pts} vertices (pleats kept above {lowest_mm:.0f} mm)")
if 2 * math.pi * line_amp * line_phase >= 1:
    lines.append("WARNING: 2 pi line_amp line_phase >= 1, neighbouring ridge lines may cross")
if ignore:
    lines.append(f"not kept clear (placed in Stage 7): {', '.join(sorted(ignore))}")
report = "\n".join(lines)
ceiling_mesh = meshes
cells, centroids, areas_m2 = th.list_to_tree(out["cells"]), th.list_to_tree(out["cents"]), th.list_to_tree(out["areas"])
cavity_mm, height_mm, alpha = th.list_to_tree(out["cavs"]), th.list_to_tree(out["hts"]), th.list_to_tree(out["alphas"])
open_cells = th.list_to_tree(out["opened"])
ghenv.Component.Message = f"{len(job['spaces'])} spaces | lowest {low - z0:.0f} mm"
