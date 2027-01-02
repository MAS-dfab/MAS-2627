# Archived from design_ladybug_v2.gh on 2027-01-02, component 'services_layout' (1fd93a0b-ec49-4cbe-b728-ddbf7e9ae1d9)
"""
SERVICES LAYOUT (Stage 7). Positions of sprinklers, smoke detectors, air outlets, ducts and glare views, computed from
the plan, so they follow when zones or partitions move. services_auto OFF: the positions in the plan file are used.
Even spread, per enclosed space (views: per desk zone): a grid with at most spacing_mm between points starts it; every
point then moves to the centre of the floor nearest to it until all serve equal areas (a rectangle keeps its grid, an
L-shape relaxes). A point is added while any floor is farther than spacing / sqrt(2) from one. Every space gets one.
Order: sprinklers, air outlets, detectors. A later one closer than service_gap_mm to an earlier one steps aside
(as far as the room allows). All keep wall_clear_mm from walls that reach the ceiling.
Ducts: one trunk along the plan direction that needs the least branch length, at the middle of the outlets, clear of the
window band, starting at the wall farthest from the windows (riser side, an assumption); a branch to every outlet.
Views: eye at view_height_mm, facing the nearest window wall, at least view_gap_mm from partitions taller than the eye.
Spacings are design sliders, not code values: the sprinkler, fire and ventilation designers decide the real ones.
Keep the outputs: services (text for ceiling_landscape and lighting_layout), view_pts, view_dirs, view_names, points,
ducts, report.
"""

import os
import json
import math
import numpy as np
import Rhino.Geometry as rg

# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
with open(job_file, encoding="utf-8") as f:
    job = json.load(f)
L, Dp, z0 = spec["room"]["length"], spec["room"]["depth"], spec["room"]["floor_level"]
to_world = rg.Transform.Rotation(math.radians(orientation_deg or 0.0), rg.Vector3d.ZAxis, rg.Point3d.Origin)
room_walls = {
    "front": ((0, 0), (L, 0)),
    "back": ((0, Dp), (L, Dp)),
    "left": ((0, 0), (0, Dp)),
    "right": ((L, 0), (L, Dp)),
}
facing = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}
window_walls = [w["wall"] for w in spec["windows"]]
lines, warnings = [], []


def seg_dist(P, a, b):
    """Distance of the points P (n x 2) to the segment a-b."""
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1)


def to_nearest(P, Q):
    """Distance of every point P to its nearest Q, and which one."""
    d = np.linalg.norm(P[:, None] - Q[None], axis=2)
    return d.min(axis=1), d.argmin(axis=1)


def floor_points(corners, step=150):
    """Floor of a polygon as points on an even raster, with their distance to its edges."""
    lo, hi = np.min(corners, axis=0), np.max(corners, axis=0)
    n = np.ceil((hi - lo) / step).astype(int)
    x, y = [lo[k] + (np.arange(n[k]) + 0.5) * (hi[k] - lo[k]) / n[k] for k in (0, 1)]
    P = np.array(np.meshgrid(x, y, indexing="ij")).reshape(2, -1).T
    odd, edge = np.zeros(len(P), bool), np.full(len(P), 1e12)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        if a[1] != b[1]:
            odd ^= ((a[1] > P[:, 1]) != (b[1] > P[:, 1])) & (
                P[:, 0] < a[0] + (P[:, 1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            )
        edge = np.minimum(edge, seg_dist(P, a, b))
    return P[odd], edge[odd]


def even_spread(F, spacing):
    """Evenly spread points over the floor points F."""
    lo, hi = F.min(axis=0), F.max(axis=0)
    n = np.maximum(1, np.ceil((hi - lo) / spacing - 0.01)).astype(int)
    grid = [lo + (np.array([i, j]) + 0.5) * (hi - lo) / n for i in range(n[0]) for j in range(n[1])]
    Q = np.array([q for q in grid if to_nearest(q[None], F)[0][0] < 150])
    if not len(Q):
        Q = F.mean(axis=0)[None]
    while True:
        for _ in range(60):
            near = to_nearest(F, Q)[1]
            Q = np.array([F[near == k].mean(axis=0) for k in np.unique(near)])
        out = to_nearest(Q, F)
        Q = np.where((out[0] < 150)[:, None], Q, F[out[1]])  # a centre outside an L-shape goes to its nearest floor
        far = to_nearest(F, Q)[0]
        if far.max() <= spacing / math.sqrt(2) * 1.05:
            return Q
        Q = np.vstack([Q, F[far.argmax()]])


def step_aside(Q, F, distance, gap):
    """Moves every point with distance(point, points placed before it) < gap to the nearest floor point that keeps the
    gap, or to the one farthest away where the room is too small for it."""
    done = []
    for q in Q:
        if (
            distance(q[None], done)[0] < gap or to_nearest(q[None], F)[0][0] > 110
        ):  # too close, or outside the allowed floor
            d = distance(F, done)
            ok = F[d >= gap]
            q = ok[np.linalg.norm(ok - q, axis=1).argmin()] if len(ok) else F[d.argmax()]
        done.append(q)
    return np.array(done)


# ===== Services =====
if services_auto:
    items, outlets = [], []
    to_ceiling = [p for p in spec["partitions"] if p["height"] >= soffit_mm]
    for sp in job["spaces"]:
        F, edge = floor_points([(x * 1000, y * 1000) for x, y in zip(*sp["corners"])])
        for p in to_ceiling:
            edge = np.minimum(edge, seg_dist(F, p["from"], p["to"]))
        inner = F[edge >= min(wall_clear_mm, edge.max() * 0.7)]  # room for an opening beside the walls
        taken, text = [], []
        for kind, spacing in (
            ("sprinkler", sprinkler_spacing_mm),
            ("diffuser", outlet_spacing_mm),
            ("smoke_detector", detector_spacing_mm),
        ):
            Q = step_aside(
                even_spread(F, spacing),
                inner,
                lambda P, done: to_nearest(P, np.array(taken + done))[0] if taken + done else np.full(len(P), 1e9),
                service_gap_mm,
            )
            taken += list(Q)
            items += [{"type": kind, "shape": "point", "at": q.round(1).tolist()} for q in Q]
            text.append(f"{len(Q)} {kind} (farthest floor {to_nearest(F, Q)[0].max() / 1000:.1f} m)")
            if kind == "diffuser":
                outlets += list(Q)
        T = np.array(taken)
        gap = min(np.linalg.norm(T[i] - T[j]) for i in range(len(T)) for j in range(i))
        lines.append(f"{sp['name']}: " + ", ".join(text) + f", closest pair {gap:.0f} mm")
        if gap < 500:
            warnings.append(f"{sp['name']}: services only {gap:.0f} mm apart, their openings may touch")
    # trunk: k = the axis it runs along; its position across is the middle outlet
    O, options = np.array(outlets), []
    for k in (0, 1):
        size, low, high = (L, Dp)[1 - k], ("front", "left")[k], ("back", "right")[k]
        across = float(
            np.clip(
                np.median(O[:, 1 - k]),
                window_band_mm if low in window_walls else 0,
                size - (window_band_mm if high in window_walls else 0),
            )
        )
        options.append((np.abs(O[:, 1 - k] - across).sum(), k, across))
    branch_length, k, across = min(options)
    ends = [O[:, k].min(), O[:, k].max()]
    if (("left", "front")[k] in window_walls) or (("right", "back")[k] not in window_walls):
        ends = [(L, Dp)[k], ends[0]]
    else:
        ends = [0.0, ends[1]]
    on_plan = lambda along, side: [round(float(v), 1) for v in ((along, side) if k == 0 else (side, along))]
    runs = [{
        "type": "duct",
        "from": on_plan(ends[0], across),
        "to": on_plan(ends[1], across),
        "width": duct_width_mm,
        "height": duct_height_mm,
    }]
    runs += [
        {
            "type": "branch",
            "from": on_plan(o[k], across),
            "to": on_plan(o[k], o[1 - k]),
            "width": branch_width_mm,
            "height": branch_height_mm,
        }
        for o in O
        if abs(o[1 - k] - across) > duct_width_mm / 2
    ]
    sv = {"items": items, "grids": [], "runs": runs}
    lines.append(
        f"ducts: trunk {abs(ends[1] - ends[0]) / 1000:.1f} m along {'xy'[k]}, {len(runs) - 1} branches,"
        f" {branch_length / 1000:.1f} m"
    )
    # views
    views = []
    tall = [p for p in spec["partitions"] if p["height"] > view_height_mm]
    for z in spec["zones"] if window_walls else []:
        if "desk" in z["name"]:
            a, b, c, d = z["rect"]
            F, edge = floor_points([(a, b), (c, b), (c, d), (a, d)])
            Q = step_aside(
                even_spread(F, view_spacing_mm),
                F,
                lambda P, done: (
                    np.min([seg_dist(P, p["from"], p["to"]) for p in tall], axis=0) if tall else np.full(len(P), 1e9)
                ),
                view_gap_mm,
            )
            for i, q in enumerate(Q):
                wall = min(window_walls, key=lambda w: seg_dist(q[None], *room_walls[w])[0])
                views.append(
                    {"name": f"{z['name']}_{i + 1}", "at": q.tolist(), "height": view_height_mm, "dir": facing[wall]}
                )
else:
    sv, views = spec.get("ceiling_services", {}), spec["views"]
    lines.append("positions from the plan file")
    for v in views:
        for p in spec["partitions"]:
            if p["height"] > v["height"] and seg_dist(np.array([v["at"]], float), p["from"], p["to"])[0] < 300:
                warnings.append(f"view {v['name']} is under 300 mm from partition {p['name']}: move it")
lines.append("views: " + ", ".join(f"{v['name']} ({v['at'][0]:.0f}, {v['at'][1]:.0f})" for v in views))

# ===== Outputs =====
services = json.dumps(sv)
view_pts = [to_world * rg.Point3d(v["at"][0], v["at"][1], z0 + v["height"]) for v in views]
view_dirs = [to_world * (rg.Vector3d(*v["dir"], 0) / math.hypot(*v["dir"])) for v in views]
view_names = [v["name"] for v in views]
points = [to_world * rg.Point3d(*it["at"], z0 + soffit_mm) for it in sv.get("items", []) if "at" in it]
ducts = []
for r in sv.get("runs", []):
    a, b = [rg.Point3d(*r[e], z0 + soffit_mm - r["height"]) for e in ("from", "to")]
    pl = rg.Plane(a, b - a, rg.Vector3d.CrossProduct(rg.Vector3d.ZAxis, b - a))
    box = rg.Box(
        pl, rg.Interval(0, a.DistanceTo(b)), rg.Interval(-r["width"] / 2, r["width"] / 2), rg.Interval(0, r["height"])
    ).ToBrep()
    box.Transform(to_world)
    ducts.append(box)
report = "\n".join(lines + [f"WARNING: {w}" for w in warnings])
ghenv.Component.Message = ("auto" if services_auto else "from the plan file") + f" | {len(points)} fixtures"
