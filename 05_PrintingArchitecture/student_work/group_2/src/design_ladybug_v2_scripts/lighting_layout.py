# Archived from design_ladybug_v2.gh on 2027-01-02, component 'lighting_layout' (a14426f8-3e3f-4a14-9f1d-bb1c38e8b3ba)
"""
LIGHTING LAYOUT (Stage 7b). Generic round downlights per zone, so the lighting target is met AT NIGHT (no daylight).
- Luminaire: lumens, beam_deg (full angle at half intensity) -> I(theta) = I0 cos^n theta, n = ln 0.5 / ln cos(beam/2),
  I0 = lumens (n + 1) / (2 pi) (all flux downwards). Mounted at the trough rim: soffit - ridge_gap - fixture_drop.
- Work plane = the zone's sensor height. Direct: E = I0 cos^(n+1) theta / d^2. Indirect (uniform): N lumens rho /
  (S (1 - rho)), S = the space's surfaces, rho = area-weighted reflectance. Both x maintenance factor mf.
- Targets per zone (sliders, EN 12464-1, check): desks / drawing / meeting / booths / model / kitchen -> Em, U0.
  A layout qualifies if mean E >= Em and Emin / mean >= U0 on the zone's task area (sensors at least border_mm from
  the walls of the space; EN 12464-1 border band). Lights closer than min_gap_mm to another fixture are nudged out.
- Candidates: rows x columns over the zone (spacing <= shr x mounting height above the work plane), shifted by a quarter.
- The zones of a space are solved together: all start with their fewest lights; the zone farthest from its targets gets
  the next larger grid until every zone passes with all lights of its space on. At equal quality the lights go where
  daylight falls short most (share of occupied hours below Em, from the annual results).
- Report per zone: lights, night mean / min / U0 (all lights of the space), daylight autonomy at Em, estimated yearly
  full-load hours of the zone's lights (daylight-linked dimming).
- glow_lumens: an extra light in the same troughs, out of the side of the lamp into the cavity, so the PETG glows from
  behind. It comes on top and is not counted in the targets: the downlights meet them alone. 0 = off.
Keep the outputs: light_points ("x,y" local plan mm, for ceiling_landscape), lights, report.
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
z_mount = soffit_mm - ridge_gap_mm - fixture_drop_mm  # above the floor
half = math.radians(beam_deg / 2)
n_exp = math.log(0.5) / math.log(math.cos(half))
I0 = lumens * (n_exp + 1) / (2 * math.pi)  # cd
targets = {
    "desks": (Em_desks_lx, U0_work),
    "drawing": (Em_drawing_lx, U0_drawing),
    "meeting": (Em_meeting_lx, U0_work),
    "booths": (Em_booths_lx, U0_work),
    "model": (Em_model_lx, U0_work),
    "kitchen": (Em_kitchen_lx, U0_kitchen),
}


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
sv = json.loads(services)  # from services_layout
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
        q = rg.Point3d(p)
        q.Transform(to_local)
        loc.append((q.X, q.Y))
    loc = np.array(loc)
    Em, U0 = target_for(zname)
    npy = os.path.join(results_folder, "__static_apertures__", "default", "total", g_name + ".npy")
    sim_pts = os.path.join(results_folder, "..", "model", "grid", g_name + ".pts")  # the sensors the results belong to
    if os.path.isfile(npy) and os.path.isfile(sim_pts):
        ill = np.load(npy)
        sim = np.loadtxt(sim_pts, ndmin=2)[:, :3]
        now = np.array([(p.X, p.Y, p.Z) for p in pts])
        if sim.shape != now.shape or np.abs(sim - now).max() > 1:
            warnings.append(f"{zname}: the zone moved since the annual daylight run, shortfall taken as 1: re-run it")
            short = np.ones(len(loc))
        else:
            full = np.zeros((ill.shape[0], 8760))
            full[:, sun_up] = ill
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
    zones.append(
        dict(
            name=zname,
            rect=zs["rect"],
            loc=loc,
            Em=Em,
            U0=U0,
            short=short,
            h_m=z_mount - zs["sensor_height"],
            space=space,
        )
    )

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


to_ceiling = [
    (np.array(p["from"], float), np.array(p["to"], float)) for p in spec["partitions"] if p["height"] >= soffit_mm
]


def wall_near(x, y):
    """Distance to the nearest wall that reaches the ceiling."""
    P, best = np.array([x, y]), 1e9
    for a, b in to_ceiling:
        t = min(1.0, max(0.0, (P - a).dot(b - a) / (b - a).dot(b - a)))
        best = min(best, float(np.hypot(*(P - a - t * (b - a)))))
    return best


def nudge(lx, ly, rect):
    """Moves every light that is closer than min_gap_mm to a sprinkler / detector / air outlet or
    than wall_clear_mm to a wall that reaches the ceiling, the shortest way out.
    Where that leaves the zone or meets another fixture, the nearest free place around the light is taken."""
    lx, ly = lx.copy(), ly.copy()
    for k in range(len(lx)):

        def free(x, y):
            return (
                rect[0] <= x <= rect[2]
                and rect[1] <= y <= rect[3]
                and wall_near(x, y) >= wall_clear_mm
                and (not len(other) or np.hypot(other[:, 0] - x, other[:, 1] - y).min() >= min_gap_mm)
            )

        if free(lx[k], ly[k]):
            continue
        tries = [
            (lx[k] + r * math.cos(a), ly[k] + r * math.sin(a))
            for r in range(50, int(2 * min_gap_mm) + 1, 50)
            for a in np.arange(24) * math.pi / 12
        ]
        spot = next((p for p in tries if free(*p)), None)
        if spot is None:
            return None, None
        lx[k], ly[k] = spot
    return lx, ly


# task area: sensors at least border_mm from the walls of their space (EN 12464-1 border band)
for z in zones:
    xs_ = [x * 1000 for x in z["space"]["corners"][0]]
    ys_ = [y * 1000 for y in z["space"]["corners"][1]]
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


# ===== Layout search: all zones of a space together, from lean to denser =====
def grids(z):
    """Light counts of the zone's grids within the spacing rule, each with its grids (columns, rows), squarest first."""
    x0, y0, x1, y1 = z["rect"]
    out = {}
    for nc in range(math.ceil((x1 - x0) / (shr * z["h_m"])), int((x1 - x0) // 300) + 2):
        for nr in range(math.ceil((y1 - y0) / (shr * z["h_m"])), int((y1 - y0) // 300) + 2):
            out.setdefault(nc * nr, []).append((nc, nr))
    return sorted(out.items())


def options(z):
    """Layouts at the zone's present light count: grids shifted by a quarter, nudged off the services (cached)."""
    count, shapes = z["grids"][z["step"]]
    if count not in z["cache"]:
        x0, y0, x1, y1 = z["rect"]
        sx_, sy_ = z["loc"][:, 0], z["loc"][:, 1]
        z["cache"][count] = []
        for nc, nr in shapes:
            for ox in (-0.25, 0.0, 0.25):
                for oy in (-0.25, 0.0, 0.25):
                    lx, ly = nudge(
                        np.array([x0 + (i + 0.5 + ox) * (x1 - x0) / nc for i in range(nc) for j in range(nr)]),
                        np.array([y0 + (j + 0.5 + oy) * (y1 - y0) / nr for i in range(nc) for j in range(nr)]),
                        z["rect"],
                    )
                    if lx is not None:
                        near = np.argmin((sx_[:, None] - lx) ** 2 + (sy_[:, None] - ly) ** 2, axis=0)
                        z["cache"][count].append((lx, ly, e_direct(sx_, sy_, lx, ly, z["h_m"]), z["short"][near].sum()))
    return z["cache"][count]


def night(z, direct, n_own):
    """Maintained illuminance at z's sensors: its own lights (direct, count) + the other zones of its space."""
    for w in zones:
        if w["space"] is z["space"] and w is not z and len(w["lx"]):
            direct, n_own = direct + e_direct(z["loc"][:, 0], z["loc"][:, 1], w["lx"], w["ly"], z["h_m"]), n_own + len(
                w["lx"]
            )
    return mf * (direct + indirect(n_own, z["rho"], z["S"]))


def reached(z, E):
    """Share of the zone's targets reached on the task area (1 = both mean and uniformity met)."""
    Et = E[z["task"]]
    return min(1.0, Et.mean() / z["Em"], Et.min() / Et.mean() / z["U0"])


def settle(z):
    """Best layout at the present count: closest to the targets, then where daylight falls short most."""
    found = [(reached(z, night(z, o[2], len(o[0]))), o[3], i) for i, o in enumerate(options(z))]
    if found:
        z["lx"], z["ly"] = options(z)[max(found)[2]][:2]


for z in zones:
    z.update(grids=grids(z), step=0, cache={}, lx=np.zeros(0), ly=np.zeros(0))
for _round in range(200):
    for z in zones:
        settle(z)
    for z in zones:
        z["reached"] = (
            reached(z, night(z, e_direct(z["loc"][:, 0], z["loc"][:, 1], z["lx"], z["ly"], z["h_m"]), len(z["lx"])))
            if len(z["lx"])
            else 0.0
        )
    # the zone farthest from its targets gets the next larger grid
    short_of = [z for z in zones if z["reached"] < 1 and z["step"] + 1 < len(z["grids"])]
    if not short_of:
        break
    min(short_of, key=lambda z: z["reached"])["step"] += 1

# ===== Final check per zone with every light of its space =====
lines = [
    f"task areas exclude {border_mm:.0f} mm along the walls | luminaire {lumens:.0f} lm, beam {beam_deg:.0f} deg (I0"
    f" {I0:.0f} cd, n {n_exp:.2f}), mounted {z_mount:.0f} mm above the floor, mf {mf:.2f}, spacing <= {shr:.2f} x"
    f" mounting height, gap to other fixtures >= {min_gap_mm:.0f} mm"
]
light_points, lights = [], []
total = 0
for z in zones:
    E = night(z, e_direct(z["loc"][:, 0], z["loc"][:, 1], z["lx"], z["ly"], z["h_m"]), len(z["lx"]))
    z["E"] = E
    Et = E[z["task"]]
    ok = Et.mean() >= z["Em"] and Et.min() / Et.mean() >= z["U0"]
    da = 100 * (1 - z["short"].mean())
    hours = float(z["short"].mean() * occ.sum())
    lines.append(
        f"{z['name']:12s} {len(z['lx']):3d} lights | task area ({int(z['task'].sum())} of {len(E)} sensors) night mean"
        f" {Et.mean():5.0f} lx, min {Et.min():5.0f}, U0 {Et.min() / Et.mean():.2f} (target {z['Em']:.0f} lx /"
        f" {z['U0']:.2f}) {'ok' if ok else 'FAILS'} | daylight meets {z['Em']:.0f} lx {da:4.1f} % of occupied hours ->"
        f" about {hours:.0f} full-load hours a year"
    )
    for x, y in zip(z["lx"], z["ly"]):
        light_points.append(f"{x:.0f},{y:.0f}")
        p = rg.Point3d(float(x), float(y), z0 + z_mount)
        p.Transform(to_world)
        lights.append(p)
    total += len(z["lx"])
lines.insert(1, f"{total} lights in {len(zones)} zones; the zones of a space are solved together")
if glow_lumens:
    lines.append(
        f"glow: {glow_lumens:.0f} lm extra in each of the {total} troughs, {total * glow_lumens / 1000:.0f} klm,"
        " sideways into the cavity; not counted in the targets"
    )
lines += [f"WARNING: {w}" for w in warnings]
report = "\n".join(lines)
ghenv.Component.Message = f"{total} lights"
