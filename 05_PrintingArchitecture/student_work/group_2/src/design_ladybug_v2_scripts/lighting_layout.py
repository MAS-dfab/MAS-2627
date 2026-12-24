# Archived from design_ladybug_v2.gh on 2026-12-24, component 'lighting_layout' (a14426f8-3e3f-4a14-9f1d-bb1c38e8b3ba)
"""
LIGHTING LAYOUT (Stage 7b). Generic round downlights per zone, placed so the lighting target is met AT NIGHT (no
daylight), and placed where daylight falls short most often when several layouts qualify.
- Luminaire: lumens, beam_deg (full angle at half intensity) -> I(theta) = I0 cos^n theta, n = ln 0.5 / ln cos(beam/2),
  I0 = lumens (n + 1) / (2 pi) (all flux downwards). Mounted at the trough rim: soffit - ridge_gap - fixture_drop.
- Work plane = the zone's sensor height. Direct: E = I0 cos^(n+1) theta / d^2. Indirect (uniform): N lumens rho /
  (S (1 - rho)), S = the space's surfaces, rho = area-weighted reflectance. Both x maintenance factor mf.
- Targets per zone (sliders, EN 12464-1, check): desks / drawing / meeting / booths / model / kitchen -> Em, U0.
  A layout qualifies if mean E >= Em and Emin / mean >= U0 on the zone's task area (sensors at least border_mm from
  the walls of the space; EN 12464-1 border band). Lights closer than min_gap_mm to another fixture are nudged out.
- Candidates: rows x columns over the zone (spacing <= shr x mounting height above the work plane) with small offsets;
  lights keep min_gap_mm from sprinklers, detectors and air outlets. Fewest lights win; among those, the most daylight
  shortfall at the lights (daylight shortfall = share of occupied hours with daylight below Em, from the annual results).
  The search is conservative (a zone counts only its own lights' interreflection over the whole space), so every zone
  that qualifies in the search also qualifies with all the lights of its space switched on.
- Report per zone: lights, night mean / min / U0 (all lights of the space), daylight autonomy at Em, estimated yearly
  full-load hours of the zone's lights (daylight-linked dimming).
Keep the outputs: light_points ("x,y" local plan mm, for ceiling_landscape), lights, e_night, shortfall, report.
"""
import os
import json
import math
import numpy as np
import Rhino.Geometry as rg
from ghpythonlib import treehelpers as th

# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
with open(job_file, encoding="utf-8") as f:
    job = json.load(f)
z0 = spec["room"]["floor_level"]
angle = 0.0 if orientation_deg is None else orientation_deg
to_world = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
to_local = rg.Transform.Rotation(-math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
z_mount = soffit_mm - ridge_gap_mm - fixture_drop_mm          # above the floor
half = math.radians(beam_deg / 2)
n_exp = math.log(0.5) / math.log(math.cos(half))
I0 = lumens * (n_exp + 1) / (2 * math.pi)                       # cd
targets = {"desks": (Em_desks_lx, U0_work), "drawing": (Em_drawing_lx, U0_drawing), "meeting": (Em_meeting_lx, U0_work),
           "booths": (Em_booths_lx, U0_work), "model": (Em_model_lx, U0_work), "kitchen": (Em_kitchen_lx, U0_kitchen)}


def target_for(zone_name):
    for key_, v in targets.items():
        if key_ in zone_name:
            return v
    return (Em_desks_lx, U0_work)


def e_direct(sx, sy, lx, ly, h_m):
    """Direct illuminance (lux) on a horizontal plane h_m (mm) below the lights, sensors (sx, sy) x lights (lx, ly)."""
    dx = sx[:, None] - lx[None, :]
    dy = sy[:, None] - ly[None, :]
    h = h_m / 1000.0
    d2 = (dx * dx + dy * dy) / 1e6 + h * h
    cos_t = h / np.sqrt(d2)
    return (I0 * cos_t ** (n_exp + 1) / d2).sum(axis=1)


# ===== Sensors per zone (local plan), daylight shortfall from the annual results =====
names = [str(n) for n in grid_names.AllData()]
pos = th.tree_to_list(positions)
sun_up = [int(float(h)) for h in open(os.path.join(results_folder, "sun-up-hours.txt")).read().split()]
occ = np.array([float(v) for v in occupancy]) >= 0.1
zone_spec = {z["name"]: z for z in spec["zones"]}
other = []  # sprinklers, detectors, air outlets
sv = spec.get("ceiling_services", {})
for it in sv.get("items", []):
    if it["type"] in ("sprinkler", "smoke_detector", "diffuser") and "at" in it:
        other.append(it["at"])
for g in sv.get("grids", []):
    (sxp, syp), (dxp, dyp) = g["spacing"], g["start"]
    for i in range(int((spec["room"]["length"] - dxp) // sxp) + 1):
        for j in range(int((spec["room"]["depth"] - dyp) // syp) + 1):
            other.append((dxp + i * sxp, dyp + j * syp))
other = np.array(other, dtype=float) if other else np.zeros((0, 2))

zones = []
warnings = []
for g_name, pts in zip(names, pos):
    if not g_name.startswith("dl_"):
        continue
    zname = g_name[3:]
    zs = zone_spec[zname]
    loc = []
    for p in pts:
        q = rg.Point3d(p); q.Transform(to_local); loc.append((q.X, q.Y))
    loc = np.array(loc)
    Em, U0 = target_for(zname)
    npy = os.path.join(results_folder, "__static_apertures__", "default", "total", g_name + ".npy")
    if os.path.isfile(npy):
        ill = np.load(npy)
        if ill.shape[0] != len(loc):
            warnings.append(f"{zname}: annual results have {ill.shape[0]} sensors, the grid {len(loc)}: re-run the annual daylight")
            short = np.ones(len(loc))
        else:
            full = np.zeros((ill.shape[0], 8760)); full[:, sun_up] = ill
            short = (full[:, occ] < Em).mean(axis=1)
    else:
        warnings.append(f"{zname}: no annual results, shortfall taken as 1")
        short = np.ones(len(loc))
    # space of the zone (for the indirect light) from the job polygons
    cx, cy = (zs["rect"][0] + zs["rect"][2]) / 2, (zs["rect"][1] + zs["rect"][3]) / 2
    space = None
    for sp in job["spaces"]:
        poly = rg.Polyline()
        for x, y in zip(sp["corners"][0] + sp["corners"][0][:1], sp["corners"][1] + sp["corners"][1][:1]):
            poly.Add(x * 1000, y * 1000, 0)
        if poly.ToNurbsCurve().Contains(rg.Point3d(cx, cy, 0), rg.Plane.WorldXY, 0.1) == rg.PointContainment.Inside:
            space = sp
    zones.append(dict(name=zname, rect=zs["rect"], loc=loc, Em=Em, U0=U0, short=short, h_m=z_mount - zs["sensor_height"], space=space))

# reflectance per space: floor, ceiling = plan area; walls = the rest of the job's surface
for z in zones:
    sp = z["space"]
    A_floor = sp["volume"] / sp["height"]
    S = sp["surface"]
    z["rho"] = (refl_floor * A_floor + refl_ceiling * A_floor + refl_walls * (S - 2 * A_floor)) / S
    z["S"] = S
    z["A_space"] = A_floor


def indirect(n_lights, rho, S):
    return n_lights * lumens * rho / (S * (1 - rho))


def nudge(lx, ly, rect):
    """Moves every light that is closer than min_gap_mm to a sprinkler / detector / air outlet radially out to the gap.
    Returns None when a moved light leaves its zone."""
    lx, ly = lx.copy(), ly.copy()
    for k in range(len(lx)):
        for ox_, oy_ in other:
            d = math.hypot(lx[k] - ox_, ly[k] - oy_)
            if d < min_gap_mm:
                if d < 1e-6:
                    lx[k] += min_gap_mm
                else:
                    lx[k] = ox_ + (lx[k] - ox_) * (min_gap_mm + 1) / d
                    ly[k] = oy_ + (ly[k] - oy_) * (min_gap_mm + 1) / d
        if not (rect[0] <= lx[k] <= rect[2] and rect[1] <= ly[k] <= rect[3]):
            return None, None
    return lx, ly


# task area: sensors at least border_mm from the walls of their space (EN 12464-1 border band)
for z in zones:
    xs_ = [x * 1000 for x in z["space"]["corners"][0]]; ys_ = [y * 1000 for y in z["space"]["corners"][1]]
    edges = list(zip(list(zip(xs_, ys_)), list(zip(xs_[1:] + xs_[:1], ys_[1:] + ys_[:1]))))

    def wall_dist(x, y):
        best_ = 1e12
        for (ax_, ay_), (bx_, by_) in edges:
            vx, vy = bx_ - ax_, by_ - ay_
            t = max(0.0, min(1.0, ((x - ax_) * vx + (y - ay_) * vy) / (vx * vx + vy * vy)))
            best_ = min(best_, math.hypot(x - (ax_ + t * vx), y - (ay_ + t * vy)))
        return best_
    mask = np.array([wall_dist(x, y) >= border_mm for x, y in z["loc"]])
    z["task"] = mask if mask.any() else np.ones(len(z["loc"]), dtype=bool)


# ===== Layout search per zone =====
def search(z, bg, S_use):
    """Fewest lights meeting the zone's target with background illuminance bg (lux per sensor, already x mf)."""
    x0, y0, x1, y1 = z["rect"]
    Lx, Ly = x1 - x0, y1 - y0
    s_max = shr * z["h_m"]
    sx_, sy_ = z["loc"][:, 0], z["loc"][:, 1]
    combos = sorted(((nc, nr) for nc in range(1, int(Lx // 300) + 2) for nr in range(1, int(Ly // 300) + 2)
                     if Lx / nc <= s_max and Ly / nr <= s_max), key=lambda c: (c[0] * c[1], abs(Lx / c[0] - Ly / c[1])))
    best = None
    for nc, nr in combos:
        if best and nc * nr > best[0]:
            break
        sxs, sys_ = Lx / nc, Ly / nr
        for ox in (-0.25, 0.0, 0.25):
            for oy in (-0.25, 0.0, 0.25):
                lx = np.array([x0 + (i + 0.5 + ox) * sxs for i in range(nc) for j in range(nr)], dtype=float)
                ly = np.array([y0 + (j + 0.5 + oy) * sys_ for i in range(nc) for j in range(nr)], dtype=float)
                lx, ly = nudge(lx, ly, z["rect"])
                if lx is None:
                    continue
                E = (bg + mf * (e_direct(sx_, sy_, lx, ly, z["h_m"]) + indirect(len(lx), z["rho"], S_use)))[z["task"]]
                mean = E.mean()
                if mean < z["Em"] or E.min() / mean < z["U0"]:
                    continue
                nearest = np.argmin((sx_[:, None] - lx[None, :]) ** 2 + (sy_[:, None] - ly[None, :]) ** 2, axis=0)
                score = z["short"][nearest].sum()
                if best is None or (len(lx), -score) < (best[0], -best[1]):
                    best = (len(lx), score, lx, ly)
    return best


def background(z):
    """Light at z's sensors from the other zones of its space (direct + their interreflection), x mf."""
    others_ = [w for w in zones if w["space"] is z["space"] and w is not z]
    if not others_:
        return np.zeros(len(z["loc"]))
    lx = np.concatenate([w["lx"] for w in others_]); ly = np.concatenate([w["ly"] for w in others_])
    if len(lx) == 0:
        return np.zeros(len(z["loc"]))
    return mf * (e_direct(z["loc"][:, 0], z["loc"][:, 1], lx, ly, z["h_m"]) + indirect(len(lx), z["rho"], z["S"]))


def zone_ok(z):
    same = [w for w in zones if w["space"] is z["space"]]
    lx = np.concatenate([w["lx"] for w in same]); ly = np.concatenate([w["ly"] for w in same])
    E = mf * (e_direct(z["loc"][:, 0], z["loc"][:, 1], lx, ly, z["h_m"]) + indirect(len(lx), z["rho"], z["S"]))
    Et = E[z["task"]]
    return Et.mean() >= z["Em"] and Et.min() / Et.mean() >= z["U0"]


# pass 1 (conservative): every zone on its own lights only
for z in zones:
    best = search(z, np.zeros(len(z["loc"])), z["S"])
    if best is None:
        warnings.append(f"{z['name']}: no layout meets {z['Em']:.0f} lx / U0 {z['U0']:.2f} within the spacing and gap rules")
        z["lx"], z["ly"] = np.zeros(0), np.zeros(0)
    else:
        z["lx"], z["ly"] = best[2], best[3]
n_pass1 = sum(len(z["lx"]) for z in zones)
# pass 2 (refine, twice round): each zone again with its neighbours' lights counted; kept only if the space still passes
for _round in range(2):
    for z in zones:
        if len(z["lx"]) == 0:
            continue
        best = search(z, background(z), z["S"])
        if best is None or best[0] >= len(z["lx"]):
            continue
        keep = (z["lx"], z["ly"])
        z["lx"], z["ly"] = best[2], best[3]
        if not all(zone_ok(w) for w in zones if w["space"] is z["space"]):
            z["lx"], z["ly"] = keep

# ===== Final check per zone with every light of its space =====
lines = [f"task areas exclude {border_mm:.0f} mm along the walls | luminaire {lumens:.0f} lm, beam {beam_deg:.0f} deg (I0 {I0:.0f} cd, n {n_exp:.2f}), mounted {z_mount:.0f} mm above the floor, "
         f"mf {mf:.2f}, spacing <= {shr:.2f} x mounting height, gap to other fixtures >= {min_gap_mm:.0f} mm"]
light_points, lights, e_night, shortfall = [], [], [], []
total = 0
for z in zones:
    same = [w for w in zones if w["space"] is z["space"]]
    lx = np.concatenate([w["lx"] for w in same]); ly = np.concatenate([w["ly"] for w in same])
    E = mf * (e_direct(z["loc"][:, 0], z["loc"][:, 1], lx, ly, z["h_m"]) + indirect(len(lx), z["rho"], z["S"]))
    z["E"] = E
    Et = E[z["task"]]
    ok = Et.mean() >= z["Em"] and Et.min() / Et.mean() >= z["U0"]
    da = 100 * (1 - z["short"].mean())
    hours = float(z["short"].mean() * occ.sum())
    lines.append(f"{z['name']:12s} {len(z['lx']):3d} lights | task area ({int(z['task'].sum())} of {len(E)} sensors) night mean {Et.mean():5.0f} lx, min {Et.min():5.0f}, U0 {Et.min() / Et.mean():.2f} "
                 f"(target {z['Em']:.0f} lx / {z['U0']:.2f}) {'ok' if ok else 'FAILS'} | daylight meets {z['Em']:.0f} lx {da:4.1f} % of occupied hours "
                 f"-> about {hours:.0f} full-load hours a year")
    for x, y in zip(z["lx"], z["ly"]):
        light_points.append(f"{x:.0f},{y:.0f}")
        p = rg.Point3d(float(x), float(y), z0 + z_mount); p.Transform(to_world); lights.append(p)
    e_night.append([float(v) for v in E]); shortfall.append([float(v) for v in z["short"]])
    total += len(z["lx"])
lines.insert(1, f"{total} lights in {len(zones)} zones (conservative first pass {n_pass1}, refined with neighbouring zones counted)")
lines += [f"WARNING: {w}" for w in warnings]
report = "\n".join(lines)
e_night, shortfall = th.list_to_tree(e_night), th.list_to_tree(shortfall)
ghenv.Component.Message = f"{total} lights"
