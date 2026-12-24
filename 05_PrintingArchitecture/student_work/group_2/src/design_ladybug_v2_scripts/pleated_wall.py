# Archived from design_ladybug_v2.gh on 2026-12-24, component 'pleated_wall' (2c8c5f9a-7989-490c-8345-87cb2443502c)
"""
PLEATED WALLS (Stage 6). The partitions marked design = true in the room spec become pleated PETG walls with the same
logic as the ceiling (pleated_ceiling v2): closed tray cells (perforated face + side walls + back plate) on both faces of
a central PETG septum, so each face's cavity (face to back plate, at most max_cavity_mm) is tuned like the ceiling.
In wall coordinates s (along the wall from its "from" point) and t (height above the floor):
  face offset from the wall's centre plane = septum/2 + O(s,t) + D_i * P(f)      (face +: left of from->to, face -: right)
- O(s,t): offset field (how far the trays stand out): base_offset_mm + smooth bumps from offset_points
  ("wall_name,s,t,offset,radius" mm, "*" = every wall; cosine falloff), clamped so a face stays within max_thickness/2.
- Pleats: pleat_axis_deg in the wall plane (0 = horizontal ridges, 90 = vertical), pitch with sinusoidal variation,
  blend V -> sine, snaking ridges (line_amp, line_waves, line_phase), depth_start -> depth_end across the pleats.
- Each mesh face gets alpha from the panel model at its own cavity depth.
- Sabine estimate per space: the screens' baseline absorption (acoustic_spaces counts them as both faces of the
  screens material) replaced by the PETG faces. Wall thickness is not taken out of the room volume (small).
Lengths in mm. Keep the outputs: wall_mesh, septum, cells, areas_m2, cavity_mm, alpha, report.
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
alpha_screen = lib["materials"][spec["acoustics"]["screens"]]["alpha"]
z0 = spec["room"]["floor_level"]
angle = 0.0 if orientation_deg is None else orientation_deg
to_world = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
K = max(2, int(across_res) // 2)
max_depth = max(0.0, max_cavity_mm)
half_max = max_thickness_mm / 2

kind = str(opening_type)
key = (kind, round(opening_mm, 3), round(thickness_mm, 3), round(open_pct, 3), tuple(bands), round(c, 3))
table = sc.sticky.setdefault("pleated_ceiling_alpha", {}).setdefault(key, {})  # shared with the ceiling


def alpha_at(depth_mm):
    d = max(2, int(round(depth_mm / 2.0)) * 2)
    if d not in table:
        table[d] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, open_pct / 100, d / 1000, c) for fc in bands]
    return table[d]


def profile(fr):
    tri = 1 - abs(1 - 2 * fr)
    return (1 - blend) * tri + blend * 0.5 * (1 - math.cos(2 * math.pi * fr))


bumps = []
for s_ in (offset_points or []):
    if s_ is None or not str(s_).strip() or str(s_).strip().startswith("#"):
        continue
    p = [x.strip() for x in str(s_).replace(";", ",").split(",")]
    if len(p) == 5 and float(p[4]) > 0:
        bumps.append((p[0], float(p[1]), float(p[2]), float(p[3]), float(p[4])))

soffit = spec["room"]["soffit"] if soffit_mm is None else soffit_mm
walls = [p for p in spec["partitions"] if p.get("design")]
out = {k: [] for k in ("cells", "areas", "cavs", "alphas")}
meshes, septa, lines = [], [], []
added = {}  # space name -> [delta A per band]
clamped = 0
for wall in walls:
    A2 = (wall["from"][0], wall["from"][1])
    B2 = (wall["to"][0], wall["to"][1])
    Lw = math.hypot(B2[0] - A2[0], B2[1] - A2[1])
    Hw = min(wall["height"], soffit)
    u = ((B2[0] - A2[0]) / Lw, (B2[1] - A2[1]) / Lw)
    nrm = (-u[1], u[0])

    def field(s, t):
        o = base_offset_mm
        for name, bs_, bt, off, rad in bumps:
            if name in ("*", wall["name"]):
                r = math.hypot(s - bs_, t - bt)
                if r < rad:
                    o += off * 0.5 * (1 + math.cos(math.pi * r / rad))
        return max(0.0, o)

    ad = (math.cos(math.radians(pleat_axis_deg)), math.sin(math.radians(pleat_axis_deg)))
    bd = (-ad[1], ad[0])
    corners = [(0, 0), (Lw, 0), (Lw, Hw), (0, Hw)]
    a0 = min(s * ad[0] + t * ad[1] for s, t in corners); a1 = max(s * ad[0] + t * ad[1] for s, t in corners)
    b0 = min(s * bd[0] + t * bd[1] for s, t in corners); b1 = max(s * bd[0] + t * bd[1] for s, t in corners)
    W, Lr = b1 - b0, a1 - a0
    m = max(1, int(math.ceil(Lr / segment_mm)))
    seg = Lr / m
    L_sub = max(1, int(round(seg / along_mm)))

    def pitch_at(b):
        return pleat_pitch_mm * (1 + pitch_amp * math.sin(2 * math.pi * (pitch_waves * (b - b0) / W + pitch_phase)))
    ext = 2 * pleat_pitch_mm * (1 + pitch_amp)
    bs = [b0 - ext + (W + 2 * ext) * i / 4000 for i in range(4001)]
    ps = [0.0]
    for i in range(1, len(bs)):
        ps.append(ps[-1] + (bs[i] - bs[i - 1]) * 0.5 * (1 / pitch_at(bs[i]) + 1 / pitch_at(bs[i - 1])))
    shift = (b0 - bs[0]) / pleat_pitch_mm if pitch_amp == 0 else ps[bisect.bisect_left(bs, b0)]
    ps = [p - shift for p in ps]

    def B(psi):
        if pitch_amp == 0:
            return b0 + psi * pleat_pitch_mm
        i = min(max(bisect.bisect_left(ps, psi), 1), len(ps) - 1)
        return bs[i - 1] + (psi - ps[i - 1]) / (ps[i] - ps[i - 1]) * (bs[i] - bs[i - 1])

    n = max(1, int(math.ceil(ps[bisect.bisect_left(bs, b1)] if pitch_amp else W / pleat_pitch_mm)))
    i_lo, i_hi = (-1, n + 1) if line_amp > 0 else (0, n)
    depths_in = [float(v) for v in (pleat_depths or []) if v is not None]

    def st_point(a, psi):
        b = B(psi)
        b += line_amp * pitch_at(b) * math.sin(2 * math.pi * (line_waves * (a - a0) / Lr + line_phase * psi))
        return a * ad[0] + b * bd[0], a * ad[1] + b * bd[1]

    def world(s, t, dn):
        return rg.Point3d(A2[0] + u[0] * s + nrm[0] * dn, A2[1] + u[1] * s + nrm[1] * dn, z0 + t)

    wall_mesh = rg.Mesh()
    faces_out = {k: [] for k in out}
    A_faces = [0.0] * nb
    area_total = 0.0
    for side_sign in (1, -1):
        rows = {k: [] for k in out}
        for i in range(i_lo, i_hi):
            D_i = depths_in[i % len(depths_in)] if depths_in else depth_start_mm + (depth_end_mm - depth_start_mm) * (min(max(i, 0), n - 1) / (n - 1) if n > 1 else 0)
            D_i = min(max(D_i, 0.0), max_depth)
            for half in (0, 1):
                row = {k: [] for k in out}
                for j in range(m):
                    aj = a0 + j * seg
                    grid = []
                    for l in range(L_sub + 1):
                        a = aj + seg * l / L_sub
                        for k in range(K + 1):
                            fr = half * 0.5 + 0.5 * k / K
                            s, t = st_point(a, i + fr)
                            grid.append((s, t, fr))
                    sc_ = sum(g[0] for g in grid) / len(grid)
                    tc_ = sum(g[1] for g in grid) / len(grid)
                    if not (edge_margin_mm <= sc_ <= Lw - edge_margin_mm and edge_margin_mm <= tc_ <= Hw - edge_margin_mm):
                        continue
                    o_max = half_max - septum_mm / 2 - D_i
                    mesh = rg.Mesh()
                    for s, t, fr in grid:
                        o = field(s, t)
                        if o > o_max:
                            o = max(0.0, o_max)
                            clamped += 1
                        mesh.Vertices.Add(world(s, t, side_sign * (septum_mm / 2 + o + D_i * profile(fr))))
                    al_sum = [0.0] * nb
                    cell_area = cav_sum = 0.0
                    for l in range(L_sub):
                        for k in range(K):
                            q = [l * (K + 1) + k, (l + 1) * (K + 1) + k, (l + 1) * (K + 1) + k + 1, l * (K + 1) + k + 1]
                            if side_sign < 0:
                                q = q[::-1]  # faces point away from the septum on both sides
                            mesh.Faces.AddFace(q[0], q[1], q[2], q[3])
                            p = [mesh.Vertices[v] for v in q]
                            area = 0.5 * (rg.Vector3d.CrossProduct(p[1] - p[0], p[2] - p[0]).Length + rg.Vector3d.CrossProduct(p[2] - p[0], p[3] - p[0]).Length) / 1e6
                            cav = D_i * profile(half * 0.5 + 0.5 * (k + 0.5) / K)
                            al = alpha_at(cav)
                            al_sum = [al_sum[b] + al[b] * area for b in range(nb)]
                            cell_area += area
                            cav_sum += cav * area
                    mesh.Normals.ComputeNormals()
                    mesh.Transform(to_world)
                    row["cells"].append(mesh); row["areas"].append(cell_area)
                    row["cavs"].append(cav_sum / cell_area); row["alphas"].append([al_sum[b] / cell_area for b in range(nb)])
                    A_faces = [A_faces[b] + al_sum[b] for b in range(nb)]
                    area_total += cell_area
                    wall_mesh.Append(mesh)
                for k in out:
                    rows[k].append(row[k])
        for k in out:
            faces_out[k].append(rows[k])
    for k in out:
        out[k].append(faces_out[k])
    meshes.append(wall_mesh)
    sep = rg.NurbsSurface.CreateFromCorners(world(0, 0, 0), world(Lw, 0, 0), world(Lw, Hw, 0), world(0, Hw, 0)).ToBrep()
    sep.Transform(to_world)
    septa.append(sep)
    # space of this wall (midpoint in the job's space polygons, local plan m)
    mid = ((A2[0] + B2[0]) / 2000, (A2[1] + B2[1]) / 2000)
    space = None
    for sp in job["spaces"]:
        poly = rg.Polyline()
        for x, y in zip(sp["corners"][0] + sp["corners"][0][:1], sp["corners"][1] + sp["corners"][1][:1]):
            poly.Add(x, y, 0)
        if poly.ToNurbsCurve().Contains(rg.Point3d(mid[0], mid[1], 0), rg.Plane.WorldXY, 1e-4) == rg.PointContainment.Inside:
            space = sp["name"]
    base_area = 2 * Lw * Hw / 1e6
    delta = [A_faces[b] - alpha_screen[b] * base_area for b in range(nb)]
    if space:
        added[space] = [added.get(space, [0.0] * nb)[b] + delta[b] for b in range(nb)]
    n_cells = sum(len(r) for f_ in faces_out["cells"] for r in f_)
    lines.append(f"{wall['name']}: {Lw / 1000:.2f} x {Hw / 1000:.2f} m, {n} pleats x {m} segments, {n_cells} cells (both faces) | "
                 f"PETG {area_total:.2f} m2 | in space: {space}")
    lines.append("    wall A m2   " + " | ".join(f"{bands[b]}: {A_faces[b]:5.2f}" for b in range(nb)) +
                 f" | baseline screen {alpha_screen[2] * base_area:.2f} m2 at 500 Hz")

kk = 24 * math.log(10) / c
for sp in job["spaces"]:
    if sp["name"] in added:
        A0, V0 = sp["absorption"], sp["volume"]
        A1 = [A0[b] + added[sp["name"]][b] for b in range(nb)]
        t0 = [kk * V0 / (A0[b] + 4 * air[b] * V0) for b in range(nb)]
        t1 = [kk * V0 / (A1[b] + 4 * air[b] * V0) for b in range(nb)]
        lines.append(f"{sp['name']} (walls only, ceiling not included): Sabine est. " + " | ".join(f"{bands[b]}: {t0[b]:.2f}->{t1[b]:.2f}" for b in range(nb)) + " s")

lines.insert(0, f"{len(walls)} design walls | panel {kind}s {opening_mm} mm, {thickness_mm} mm PETG, {open_pct} % open | pitch {pleat_pitch_mm:.0f} (+-{pitch_amp:.0%}), "
                f"axis {pleat_axis_deg:.0f} deg, blend {blend:.2f}, line_amp {line_amp:.2f} | depth {depth_start_mm:.0f}->{depth_end_mm:.0f} mm (max {max_depth:.0f}) | "
                f"septum {septum_mm:.0f} mm, max thickness {max_thickness_mm:.0f} mm, {len(bumps)} offset points")
if clamped:
    lines.append(f"offset field clamped at {clamped} vertices (faces kept within {half_max:.0f} mm of the centre plane)")
if 2 * math.pi * line_amp * line_phase >= 1:
    lines.append("WARNING: 2 pi line_amp line_phase >= 1, neighbouring ridge lines may cross")
report = "\n".join(lines)
wall_mesh, septum = meshes, septa
cells, areas_m2 = th.list_to_tree(out["cells"]), th.list_to_tree(out["areas"])
cavity_mm, alpha = th.list_to_tree(out["cavs"]), th.list_to_tree(out["alphas"])
ghenv.Component.Message = f"{len(walls)} walls"
