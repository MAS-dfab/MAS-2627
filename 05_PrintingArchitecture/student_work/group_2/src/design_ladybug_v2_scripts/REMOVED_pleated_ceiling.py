# Archived from design_ladybug_v2.gh on 2026-12-24, component 'pleated_ceiling' (081029d0-d22c-4247-b3c5-b93aa106ae49) - removed from the canvas (superseded / original placeholder)
"""
PLEATED CEILING (Stage 5b). One continuous pleated PETG surface per enclosed space (spaces from acoustic_spaces'
job file), later cut into printable trays (Stage 10). Straight V-pleats: ridges against the soffit (ridge_gap_mm below
it), valleys hanging down by the cavity depth of that pleat. The cavity is the air wedge between a facet and the
soffit; trays against the soffit close it (cavity at most max_cavity_mm, about 190 mm for 200 mm print height).
- pleat_pitch_mm: ridge to ridge; pleat_axis_deg: ridge direction, 0 = parallel to the front wall (local x).
- depth_start_mm -> depth_end_mm: valley depth graded across the pleats; pleat_depths (optional list) overrides it.
- segment_mm: facets are cut along the pleats into segments (the tray cells / ribs).
- Facets whose plan centre falls in a keep-clear zone or under a service run are left open (removed, listed).
  Service types in ignore_types (default "light": placeholders, Stage 7 places the lights) are not kept clear.
- Every facet gets alpha per band: the panel absorber model (Stage 5a) averaged over its wedge cavity (8 strips).
- Per space: an estimated Sabine time (baseline absorption from the job, concrete ceiling under the trays swapped for
  the facets, cavity volume taken out of the room). An estimate for comparing options, not the acoustic model.
Lengths in mm unless named _m. Keep the outputs: facets, centroids, normals, areas_m2, cavity_mm, alpha, open_facets, report.
"""
import os
import json
import math
import cmath
import scriptcontext as sc
import Rhino.Geometry as rg
from ghpythonlib import treehelpers as th

# ===== Panel absorber (the same formulas as panel_absorber, Stage 5a) =====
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


# ===== Read the spec, the job (spaces, baseline absorption) and the materials =====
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
max_depth = max(0.0, max_cavity_mm - ridge_gap_mm)
warnings = []

# ===== Alpha per cavity depth (2 mm steps), cached for the current panel settings =====
kind = str(opening_type)
key = (kind, round(opening_mm, 3), round(thickness_mm, 3), round(open_pct, 3), tuple(bands), round(c, 3))
cache = sc.sticky.setdefault("pleated_ceiling_alpha", {})
table = cache.setdefault(key, {})


def alpha_at(depth_mm):
    d = max(2, int(round(depth_mm / 2.0)) * 2)
    if d not in table:
        table[d] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, open_pct / 100, d / 1000, c) for fc in bands]
    return table[d]


def wedge_alpha(d0, d1, strips=8):
    """Facet alpha: mean over strips of the wedge cavity, from depth d0 (ridge) to d1 (valley)."""
    rows = [alpha_at(d0 + (d1 - d0) * (k + 0.5) / strips) for k in range(strips)]
    return [sum(r[b] for r in rows) / strips for b in range(nb)]


# ===== Keep-clear zones and service runs in the local plan (mm) =====
ignore = {s.strip() for s in str(ignore_types or "").split(",") if s.strip()}
sv = spec.get("ceiling_services", {})
zones = []  # (kind, data)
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
    L, D = spec["room"]["length"], spec["room"]["depth"]
    for i in range(int((L - dx) // sx) + 1):
        for j in range(int((D - dy) // sy) + 1):
            zones.append(("circle", (dx + i * sx, dy + j * sy, max(g["keep_clear"], 1))))
for r in sv.get("runs", []):
    if r["type"] in ignore:
        continue
    zones.append(("strip", (r["from"], r["to"], r["width"] / 2)))


def blocked(x, y):
    for kind_, dta in zones:
        if kind_ == "circle" and math.hypot(x - dta[0], y - dta[1]) <= dta[2]:
            return True
        if kind_ == "rect" and dta[0] <= x <= dta[2] and dta[1] <= y <= dta[3]:
            return True
        if kind_ == "strip":
            (ax, ay), (bx, by), half = dta
            vx, vy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy)))
            if math.hypot(x - (ax + t * vx), y - (ay + t * vy)) <= half:
                return True
    return False


# ===== Pleats per space =====
ax_dir = (math.cos(math.radians(pleat_axis_deg)), math.sin(math.radians(pleat_axis_deg)))   # along the ridges
bx_dir = (-ax_dir[1], ax_dir[0])                                                              # across the pleats
facets, cents, norms, areas, cavs, alphas, opened, ridges = [], [], [], [], [], [], [], []
lines = []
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

    a_vals = [x * ax_dir[0] + y * ax_dir[1] for x, y in zip(xs, ys)]
    b_vals = [x * bx_dir[0] + y * bx_dir[1] for x, y in zip(xs, ys)]
    a0, a1, b0, b1 = min(a_vals), max(a_vals), min(b_vals), max(b_vals)
    n = max(1, int(math.ceil((b1 - b0) / pleat_pitch_mm)))
    m = max(1, int(math.ceil((a1 - a0) / segment_mm)))
    seg = (a1 - a0) / m
    depths_in = [float(v) for v in (pleat_depths or []) if v is not None]
    sp_f, sp_c, sp_n, sp_a, sp_cv, sp_al, sp_open = [], [], [], [], [], [], []
    plan_area = petg_area = cav_vol = 0.0
    A_facets = [0.0] * nb
    clamped = 0
    for i in range(n):
        D_i = depths_in[i % len(depths_in)] if depths_in else depth_start_mm + (depth_end_mm - depth_start_mm) * (i / (n - 1) if n > 1 else 0)
        if D_i > max_depth or D_i < 0:
            clamped += 1
            D_i = min(max(D_i, 0.0), max_depth)
        bi = b0 + i * pleat_pitch_mm
        al = wedge_alpha(ridge_gap_mm, ridge_gap_mm + D_i)
        for side in (0, 1):
            u0, u1 = (bi, bi + pleat_pitch_mm / 2) if side == 0 else (bi + pleat_pitch_mm / 2, bi + pleat_pitch_mm)
            z_u0, z_u1 = (z_top, z_top - D_i) if side == 0 else (z_top - D_i, z_top)
            row_f, row_c, row_n, row_a, row_cv, row_al, row_open = [], [], [], [], [], [], []
            for j in range(m):
                aj, aj1 = a0 + j * seg, a0 + (j + 1) * seg
                corners = [(aj, u0, z_u0), (aj1, u0, z_u0), (aj1, u1, z_u1), (aj, u1, z_u1)]
                pts = [rg.Point3d(a * ax_dir[0] + b * bx_dir[0], a * ax_dir[1] + b * bx_dir[1], z) for a, b, z in corners]
                cx = sum(p.X for p in pts) / 4
                cy = sum(p.Y for p in pts) / 4
                if not inside(cx, cy):
                    continue
                srf = rg.NurbsSurface.CreateFromCorners(pts[0], pts[1], pts[2], pts[3]).ToBrep()
                srf.Transform(to_world)
                if blocked(cx, cy):
                    row_open.append(srf)
                    continue
                area_m2 = seg * math.hypot(pleat_pitch_mm / 2, D_i) / 1e6
                nrm = rg.Vector3d.CrossProduct(pts[1] - pts[0], pts[3] - pts[0])
                nrm.Unitize()
                if nrm.Z > 0:
                    nrm.Reverse()  # facing the room (down)
                nrm.Transform(to_world)
                cen = rg.Point3d(cx, cy, sum(p.Z for p in pts) / 4)
                cen.Transform(to_world)
                row_f.append(srf); row_c.append(cen); row_n.append(nrm); row_a.append(area_m2)
                row_cv.append(ridge_gap_mm + D_i / 2); row_al.append(al)
                plan_area += seg * pleat_pitch_mm / 2 / 1e6
                petg_area += area_m2
                cav_vol += seg * pleat_pitch_mm / 2 * (ridge_gap_mm + D_i / 2) / 1e9
                A_facets = [A_facets[b] + al[b] * area_m2 for b in range(nb)]
            sp_f.append(row_f); sp_c.append(row_c); sp_n.append(row_n); sp_a.append(row_a)
            sp_cv.append(row_cv); sp_al.append(row_al); sp_open.append(row_open)
    if clamped:
        warnings.append(f"{sp['name']}: {clamped} pleat depths clamped to 0..{max_depth:.0f} mm")
    facets.append(sp_f); cents.append(sp_c); norms.append(sp_n); areas.append(sp_a)
    cavs.append(sp_cv); alphas.append(sp_al); opened.append(sp_open)
    # ===== Estimated reverberation: concrete under the trays swapped for the facets, cavity out of the room =====
    A0, V0 = sp["absorption"], sp["volume"]
    A1 = [A0[b] - alpha_concrete[b] * plan_area + A_facets[b] for b in range(nb)]
    V1 = V0 - cav_vol
    k = 24 * math.log(10) / c
    t0 = [k * V0 / (A0[b] + 4 * air[b] * V0) for b in range(nb)]
    t1 = [k * V1 / (A1[b] + 4 * air[b] * V1) for b in range(nb)]
    n_open = sum(len(r) for r in sp_open)
    lines.append(f"{sp['name']}: {n} pleats x {m} segments | {sum(len(r) for r in sp_f)} facets, {n_open} left open | "
                 f"plan {plan_area:.1f} of {V0 / sp['height']:.1f} m2, PETG {petg_area:.1f} m2, cavities {cav_vol:.2f} m3")
    lines.append("    ceiling A m2 " + " | ".join(f"{bands[b]}: {A_facets[b]:5.1f}" for b in range(nb)) +
                 f" | mean alpha 250-2k {sum(A_facets[bands.index(f)] for f in (250, 500, 1000, 2000)) / 4 / max(plan_area, 1e-9):.2f} (per plan m2)")
    lines.append("    Sabine est.  " + " | ".join(f"{bands[b]}: {t0[b]:.2f}->{t1[b]:.2f}" for b in range(nb)) + " s")

z_low = z_top - max_depth
lines.insert(0, f"panel: {kind}s {opening_mm} mm, {thickness_mm} mm PETG, {open_pct} % open | pitch {pleat_pitch_mm:.0f}, axis {pleat_axis_deg:.0f} deg, "
                f"depth {depth_start_mm:.0f}->{depth_end_mm:.0f} mm (max {max_depth:.0f}) | lowest point {z_low - z0:.0f} mm above the floor"
                + (" | BELOW clear_min" if z_low - z0 < clear_min_mm - 0.5 else ""))
lines += [f"WARNING: {w}" for w in warnings]
if ignore:
    lines.append(f"not kept clear (placed in Stage 7): {', '.join(sorted(ignore))}")
report = "\n".join(lines)
facets, centroids, normals = th.list_to_tree(facets), th.list_to_tree(cents), th.list_to_tree(norms)
areas_m2, cavity_mm, alpha = th.list_to_tree(areas), th.list_to_tree(cavs), th.list_to_tree(alphas)
open_facets = th.list_to_tree(opened)
ghenv.Component.Message = f"{len(job['spaces'])} spaces | {len(warnings)} warnings"
