# Archived from design_ladybug_v2.gh on 2026-12-25, component 'acoustic_spaces' (d88edb92-48b5-4644-8da0-fb05b0ea0ed5)
"""
ACOUSTIC SPACES (Stage 4). Splits the office into enclosed spaces at the full and glass partitions, collects every
surface's area and material, and gives the reverberation time per octave band with Sabine and Eyring (the same
formulas, sound speed and air absorption as pyroomacoustics, so its check can be compared number for number).
Materials: data/acoustic_materials.json (pyroomacoustics database), chosen in room_spec -> acoustics.
Targets (DIN 18041, check against the standard): A3 = T_soll 0.32 lg V - 0.17 s, +-20 % at 250-2000 Hz;
B3 / B4 / B5 = A/V at least 1 / (k + 4.69 lg h) with k 3.13 / 2.13 / 1.47 (h > 2.5 m; else 0.20 / 0.25 / 0.30).
Screens and railings count as absorbing objects (both faces) in the space they stand in. Lengths in metres here.
Keep the outputs: report, spaces, rt_sabine, rt_eyring, job_file.
"""
import os
import json
import math
import Rhino.Geometry as rg
from ghpythonlib import treehelpers as th

# ===== Read the spec and the materials =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
ac = spec["acoustics"]
with open(os.path.join(folder, ac["materials_file"]), encoding="utf-8") as f:
    lib = json.load(f)
bands, air, c = lib["bands_hz"], lib["air"]["attenuation_m"], lib["air"]["sound_speed_m_s"]
nb = len(bands)


def alpha(surface):
    return lib["materials"][ac[surface]]["alpha"]


room = spec["room"]
L, D = room["length"] / 1000, room["depth"] / 1000
H = (room["soffit"] if soffit_mm is None else soffit_mm) / 1000
z0 = room["floor_level"]
angle = 0.0 if orientation_deg is None else orientation_deg
to_world = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
to_local = rg.Transform.Rotation(-math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
tol = 1e-3

# ===== Plan regions: room outline + full / glass partitions (local plan, metres) =====
outline = rg.Polyline()  # rg.Polyline(list) picks the wrong .NET constructor in CPython
for x, y in ((0, 0), (L, 0), (L, D), (0, D), (0, 0)):
    outline.Add(x, y, 0)
walls_2d, objects = [], []
for p in spec["partitions"]:
    a = rg.Point3d(p["from"][0] / 1000, p["from"][1] / 1000, 0)
    b = rg.Point3d(p["to"][0] / 1000, p["to"][1] / 1000, 0)
    if p["type"] in ("full", "glass") and p["height"] / 1000 >= H - 1e-6:
        walls_2d.append((rg.Line(a, b), p["type"], p["name"]))
    else:  # screens, railings and walls under the soffit: objects inside a space
        objects.append((rg.Line(a, b), min(p["height"] / 1000, H), p["name"]))
curves = [outline.ToNurbsCurve()] + [rg.LineCurve(w[0]) for w in walls_2d]
regions = rg.Curve.CreateBooleanRegions(curves, rg.Plane.WorldXY, False, tol)
region_curves = [regions.RegionCurves(i)[0] for i in range(regions.RegionCount)] if regions and regions.RegionCount else [outline.ToNurbsCurve()]

# ===== Windows in local plan: (wall line, interval along it, height) =====
win = []
for w in windows:
    bb = w.GetBoundingBox(to_local)
    x0, x1, y0, y1 = bb.Min.X / 1000, bb.Max.X / 1000, bb.Min.Y / 1000, bb.Max.Y / 1000
    win.append(((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, (bb.Max.Z - bb.Min.Z) / 1000))


def glass_on(p, q):
    """Window area on the wall segment p-q (axis-aligned room walls): overlap length x window height."""
    area = 0.0
    for cx, cy, wx, wy, h in win:
        if abs(p.Y - q.Y) < tol and abs(cy - p.Y) < 0.5 and wy < tol:      # wall along x
            lo, hi = sorted((p.X, q.X))
            area += max(0.0, min(hi, cx + wx / 2) - max(lo, cx - wx / 2)) * h
        elif abs(p.X - q.X) < tol and abs(cx - p.X) < 0.5 and wx < tol:    # wall along y
            lo, hi = sorted((p.Y, q.Y))
            area += max(0.0, min(hi, cy + wy / 2) - max(lo, cy - wy / 2)) * h
    return area


def sabine(V, A, m):
    return (24 * math.log(10) / c) * V / (A + 4 * m * V)


def eyring(V, S, A, m):
    return -(24 * math.log(10) / c) * V / (S * math.log(1 - A / S) - 4 * m * V)


def target_for(name):
    for key, t in ac.get("targets", {}).items():
        if key in name:
            return t
    return ac.get("default_target", "none")


# ===== Every space: surfaces, absorption per band, reverberation, target =====
zones_local = [(z["name"], rg.Point3d((z["rect"][0] + z["rect"][2]) / 2000, (z["rect"][1] + z["rect"][3]) / 2000, 0)) for z in spec["zones"]]
spaces, sab_all, eyr_all, lines, job_spaces = [], [], [], [], []
for crv in region_curves:
    if crv.ClosedCurveOrientation(rg.Plane.WorldXY) == rg.CurveOrientation.Clockwise:
        crv.Reverse()
    ok, poly = crv.TryGetPolyline()
    pts = list(poly)[:-1]
    area = rg.AreaMassProperties.Compute(crv).Area
    inside = lambda pt: crv.Contains(pt, rg.Plane.WorldXY, tol) == rg.PointContainment.Inside
    # name: zones inside, else the partitions around it
    names = [n for n, cpt in zones_local if inside(cpt)]
    seg_walls = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        mid = (p + q) / 2
        hit = next((w for w in walls_2d if w[0].DistanceTo(mid, True) < tol), None)
        seg_walls.append((p, q, hit))
    if not names:  # no zone inside: the partition name that bounds it most often (e.g. booths)
        around = [w[2][2] for w in seg_walls if w[2]]
        names = [max(set(around), key=around.count)] if around else ["space"]
    base = name = "+".join(names)
    k = 2
    while name in [s["name"] for s in job_spaces]:
        name, k = f"{base}_{k}", k + 1
    # surfaces
    walls_alpha, A = [], [0.0] * nb
    wall_area = glass_area = 0.0
    for p, q, hit in seg_walls:
        seg = p.DistanceTo(q) * H
        if hit is None:
            g = min(glass_on(p, q), seg)
            a_seg = [(alpha("walls")[b] * (seg - g) + alpha("windows")[b] * g) / seg for b in range(nb)]
            glass_area += g
        else:
            a_seg = alpha("partitions_full" if hit[1] == "full" else "partitions_glass")
        walls_alpha.append(a_seg)
        wall_area += seg
        A = [A[b] + a_seg[b] * seg for b in range(nb)]
    obj_area = sum(2 * ln.Length * h for ln, h, _ in objects if inside(ln.PointAt(0.5)))
    floor_eff = [min(0.99, (alpha("floor")[b] * area + alpha("screens")[b] * obj_area) / area) for b in range(nb)]
    A = [A[b] + (floor_eff[b] + alpha("ceiling")[b]) * area for b in range(nb)]
    V, S = area * H, 2 * area + wall_area
    sab = [sabine(V, A[b], air[b]) for b in range(nb)]
    eyr = [eyring(V, S, A[b], air[b]) for b in range(nb)]
    # target
    t = target_for(name)
    mid_b = [bands.index(f) for f in (250, 500, 1000, 2000)]
    if t == "A3":
        t_soll = 0.32 * math.log10(V) - 0.17
        ok_t = all(0.8 * t_soll <= sab[b] <= 1.2 * t_soll for b in mid_b)
        verdict = f"A3: T_soll {t_soll:.2f} s, 250-2000 Hz {'within' if ok_t else 'outside'} +-20 %" + ("" if 30 <= V <= 5000 else " (V outside 30-5000 m3)")
    elif t in ("B3", "B4", "B5"):
        k = {"B3": 3.13, "B4": 2.13, "B5": 1.47}[t]
        need = 1 / (k + 4.69 * math.log10(H)) if H > 2.5 else {"B3": 0.20, "B4": 0.25, "B5": 0.30}[t]
        have = sum(A[b] for b in mid_b) / len(mid_b) / V
        verdict = f"{t}: A/V {have:.3f} needs >= {need:.3f} -> {'pass' if have >= need else 'fail'} (needs {need * V:.0f} m2, has {have * V:.0f} m2 at 250-2000 Hz)"
    else:
        verdict = "no target"
    # source and receivers: interior points at least 0.6 m from the walls, 1.2 m high
    grid = [rg.Point3d(x * 0.5, y * 0.5, 0) for x in range(int(L / 0.5) + 1) for y in range(int(D / 0.5) + 1)]
    grid = [g for g in grid if inside(g) and crv.PointAt(crv.ClosestPoint(g)[1]).DistanceTo(g) >= 0.6]
    centre = rg.AreaMassProperties.Compute(crv).Centroid
    src = min(grid, key=lambda g: g.DistanceTo(centre)) if grid else centre
    far = sorted(grid, key=lambda g: g.DistanceTo(src))
    rcv = [far[-1], far[len(far) // 2]] if len(far) >= 3 else [centre + rg.Vector3d(0.6, 0, 0)]
    job_spaces.append({"name": name, "corners": [[p.X for p in pts], [p.Y for p in pts]], "height": H,
                       "walls_alpha": walls_alpha, "floor_alpha": floor_eff, "ceiling_alpha": alpha("ceiling"),
                       "source": [src.X, src.Y, 1.2], "receivers": [[r.X, r.Y, 1.2] for r in rcv],
                       "volume": V, "surface": S, "absorption": A, "sabine": sab, "eyring": eyr, "target": verdict})
    sab_all.append(sab)
    eyr_all.append(eyr)
    lines.append(f"{name}: {area:.1f} m2, V {V:.0f} m3, S {S:.0f} m2 (walls {wall_area:.0f}, of which glass {glass_area:.1f}), screens {obj_area:.1f} m2")
    lines.append("    A m2    " + " | ".join(f"{bands[b]}: {A[b]:5.1f}" for b in range(nb)))
    lines.append("    Sabine  " + " | ".join(f"{bands[b]}: {sab[b]:4.2f}" for b in range(nb)) + " s")
    lines.append("    Eyring  " + " | ".join(f"{bands[b]}: {eyr[b]:4.2f}" for b in range(nb)) + " s")
    lines.append(f"    {verdict}")
    out_crv = crv.DuplicateCurve()
    out_crv.Transform(rg.Transform.Scale(rg.Point3d.Origin, 1000))
    out_crv.Translate(rg.Vector3d(0, 0, z0))
    out_crv.Transform(to_world)
    spaces.append(out_crv)

# ===== Job file for the pyroomacoustics check =====
job = {"fs": 16000, "bands_hz": bands, "scattering": 0.1, "max_order": 3, "n_rays": 20000, "receiver_radius": 0.5,
       "temperature_c": lib["air"]["temperature_c"], "humidity_pct": lib["air"]["humidity_pct"], "spaces": job_spaces}
job_file = os.path.join(folder, "acoustic_job.json")
with open(job_file, "w", encoding="utf-8") as f:
    json.dump(job, f, indent=1)
total = sum(rg.AreaMassProperties.Compute(cv).Area for cv in region_curves)
lines.insert(0, f"{len(spaces)} spaces, {total:.2f} m2 in total (room {L * D:.2f} m2) | materials: {lib['source']}")
report = "\n".join(lines)
rt_sabine = th.list_to_tree(sab_all)
rt_eyring = th.list_to_tree(eyr_all)
ghenv.Component.Message = f"{len(spaces)} spaces | job written"
