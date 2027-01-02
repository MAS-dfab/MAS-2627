# Archived from design_ladybug_v2.gh on 2027-01-02, component 'daylight_readings' (325fee41-9dc5-442e-9d41-dbe99cd90069)
"""
DAYLIGHT READINGS. Turns the Honeybee results into the readings of the brief (section 6), per zone.
Results are cached per case (bare room / PETG, from send_elements in daylight_elements): a recipe with its _run toggle off sends nothing, so the last results are used,
marked with their time. If model_key is not the one stored with a result, the result is marked STALE.
Grids come in sensor_prep order: dl_* (zones), gl_* (views). A run's tree has the grid as its last
path index; several runs sharing one path (Point-In-Time) are split by the sensor count.
Keep the outputs: report, heat_values / heat_meshes / heat_range / heat_title (for LB Spatial Heatmap).
"""

import time
import statistics as stats
import scriptcontext as sc
import Rhino.Geometry as rg
from ghpythonlib import treehelpers as th

mkey = "|".join(str(k) for k in model_key.AllData())  # tree input: several reports on different paths
case = "PETG ceiling and walls" if "elements ON" in mkey else "bare room"
store = sc.sticky.setdefault(f"readings_{ghenv.Component.InstanceGuid}_{case}", {})
names = [str(n) for n in grid_names]
size = dict(zip(names, [int(c) for c in counts]))
dl = [n for n in names if n.startswith("dl_")]
gl = [n for n in names if n.startswith("gl_")]


def branches(tree):
    """[(path indices, [floats])] for every non-empty branch of a tree."""
    if tree is None:
        return []
    out = []
    for i in range(tree.BranchCount):
        vals = [float(v) for v in tree.Branch(i) if v is not None]
        if vals:
            out.append((tuple(tree.Path(i).Indices), vals))
    return out


def cached(name, tree):
    """Live results when there are any, otherwise the last stored ones. Returns (branches, note).
    A cache stored for other sensor grids (zones added or removed) is not used: run again."""
    live = branches(tree)
    if live:
        store[name] = (live, time.strftime("%d %b %H:%M"), mkey, list(names))
        return live, "live"
    if name in store:
        data, stamp, key, grids_then = store[name]
        if grids_then != names:
            return [], f"cached {stamp} belongs to other sensor grids: run again"
        return data, f"cached {stamp}" + ("" if key == mkey else " | STALE: the model changed since")
    return [], "no results yet"


def by_grid(data, grids):
    """{grid: [values of run 1, values of run 2, ...]} for the grids a recipe was filtered to."""
    out = {g: [] for g in grids}
    total = sum(size[g] for g in grids)
    if len(data) == 1 and len(grids) > 1 and len(data[0][1]) % total == 0:
        # every run and every grid in one branch (a metrics component fed a list): run by run, grid by grid
        vals = data[0][1]
        for k in range(len(vals) // total):
            i = k * total
            for g in grids:
                out[g].append(vals[i : i + size[g]])
                i += size[g]
        return out
    for path, vals in data:
        if path[-1] >= len(grids):
            continue
        g = grids[path[-1]]
        n = size[g]
        out[g] += [vals[k * n : (k + 1) * n] for k in range(len(vals) // n)]
    return out


def share(vals, test):
    return 100.0 * sum(1 for v in vals if test(v)) / len(vals) if vals else 0.0


# ===== Distance of every daylight sensor to the nearest window (for the depth ratio) =====
pos = th.tree_to_list(positions)
depth = {}
for g, pts in zip(names, pos):
    if g in dl:
        depth[g] = [min(w.ClosestPoint(p).DistanceTo(p) for w in windows) for p in pts]


def depth_ratio(g, vals):
    """Mean of the third farthest from a window / mean of the nearest third."""
    d = depth[g]
    lo, hi = min(d), max(d)
    front = [v for v, x in zip(vals, d) if x <= lo + (hi - lo) / 3]
    back = [v for v, x in zip(vals, d) if x >= lo + 2 * (hi - lo) / 3]
    return stats.mean(back) / stats.mean(front) if front and back and stats.mean(front) > 0 else 0.0


# ===== Zones plus one combined desk zone (all dl_desks* grids) =====
desk = [g for g in dl if g.startswith("dl_desks")]
groups = [(g[3:], [g]) for g in dl] + ([("desks (all)", desk)] if len(desk) > 1 else [])


def joined(res, grids, run=0):
    return [v for g in grids for v in (res[g][run] if len(res.get(g, [])) > run else [])]


lines, heat = [f"CASE: {case}"], {}

# ===== Point-in-time design days: mean / min / uniformity / depth ratio; glare sensors =====
pit_data, note = cached("pit", pit)
lines.append(f"POINT-IN-TIME DESIGN DAYS ({note})")
if pit_data:
    res = by_grid(pit_data, names)
    labels = [str(s) for s in sky_labels]
    for k, label in enumerate(labels):
        lines.append(f"  {label}")
        for zone, grids in groups:
            v = joined(res, grids, k)
            if v:
                dr = stats.mean([depth_ratio(g, res[g][k]) for g in grids])
                lines.append(
                    f"    {zone:12s} mean {stats.mean(v):7.0f} | min {min(v):6.0f} | max {max(v):7.0f} | "
                    f"U0 {min(v) / stats.mean(v):.2f} | back/front {dr:.2f}"
                )
        ev = [(g[3:], res[g][k][0]) for g in gl if len(res[g]) > k]
        lines.append(
            "    glare views (vertical lux -> simplified DGP): "
            + ", ".join(f"{n} {e:,.0f} -> {6.22e-5 * e + 0.184:.2f}" for n, e in ev)
        )
    for k in range(len(labels)):
        heat[f"pit{k}"] = [res[g][k] for g in dl]

# ===== Daylight factor =====
df_data, note = cached("df", df)
lines.append(f"DAYLIGHT FACTOR ({note})")
if df_data:
    res = by_grid(df_data, dl)
    for zone, grids in groups:
        v = joined(res, grids)
        lines.append(
            f"    {zone:12s} mean DF {stats.mean(v):5.2f} % | area >= 2 %: {share(v, lambda x: x >= 2):5.1f} % | >= 1"
            f" %: {share(v, lambda x: x >= 1):5.1f} %"
        )
    heat["df"] = [res[g][0] for g in dl]

# ===== Annual daylight (occupied hours): sDA 300/50, DA, UDI =====
ann = {n: cached(n, t) for n, t in (("da", da), ("udi", udi), ("udi_low", udi_low), ("udi_up", udi_up))}
lines.append(f"ANNUAL DAYLIGHT, occupied hours ({ann['da'][1]})")
if ann["da"][0]:
    res = {n: by_grid(d, dl) for n, (d, _) in ann.items()}
    for zone, grids in groups:
        v = joined(res["da"], grids)
        u = [stats.mean(joined(res[m], grids)) for m in ("udi", "udi_low", "udi_up")]
        lines.append(
            f"    {zone:12s} sDA300/50 {share(v, lambda x: x >= 50):5.1f} % | mean DA {stats.mean(v):5.1f} % | "
            f"UDI {u[0]:5.1f} / too dark {u[1]:5.1f} / too bright {u[2]:5.1f} %"
        )
    for m in ("da", "udi", "udi_low", "udi_up"):
        heat[m] = [res[m][g][0] for g in dl]

# ===== ASE 1000 lx / 250 h (LM-83 schedule, 8-18 every day) =====
ase_data, note = cached("ase", ase_hours)
lines.append(f"ASE 1000 lx / 250 h ({note})")
if ase_data:
    res = by_grid(ase_data, dl)
    for zone, grids in groups:
        v = joined(res, grids)
        lines.append(
            f"    {zone:12s} ASE {share(v, lambda x: x > 250):5.1f} % of area | mean hours above {stats.mean(v):6.0f}"
        )
    heat["ase_hours"] = [res[g][0] for g in dl]

# ===== EN 17037 levels (daylight hours): share of area reaching each threshold for half the daylight hours =====
en_data, note = cached("en", en_da)
lines.append(f"EN 17037 ({note})")
if en_data:
    res = by_grid(en_data, dl)
    thr = [float(t) for t in en_thresholds]
    levels = [("minimum", 300, 100), ("medium", 500, 300), ("high", 750, 500)]
    for zone, grids in groups:
        reach = {t: share(joined(res, grids, k), lambda x: x >= 50) for k, t in enumerate(thr)}
        passed = [lv for lv, target, low in levels if reach.get(target, 0) >= 50 and reach.get(low, 0) >= 95]
        lines.append(
            f"    {zone:12s} "
            + " | ".join(f"{t:.0f} lx: {reach[t]:5.1f} %" for t in thr)
            + f" -> {passed[-1] if passed else 'below minimum'}"
        )

# ===== Annual glare per view: share of occupied hours above each DGP threshold =====
ga_data, note = cached("ga", ga)
lines.append(f"ANNUAL GLARE, occupied hours ({note})")
if ga_data:
    res = by_grid(ga_data, gl)
    thr = [float(t) for t in glare_thresholds]
    for g in gl:
        lines.append(
            f"    {g[3:]:12s} "
            + " | ".join(
                f"DGP > {t:.2f}: {100 - res[g][k][0]:5.1f} % of hours" for k, t in enumerate(thr) if len(res[g]) > k
            )
            + (" -> pass (< 5 % above 0.35)" if res[g] and 100 - res[g][0][0] < 5 else " -> fail")
        )

# ===== Heatmap of the chosen reading: all zones in one mesh, one fixed range per reading =====
metric = str(heat_metric) if heat_metric else "df"
titles = {
    "df": ("daylight factor (%)", 0, 10),
    "da": ("DA 300 lx, occupied hours (%)", 0, 100),
    "udi": ("UDI 100-3000 lx (%)", 0, 100),
    "udi_low": ("UDI too dark < 100 lx (%)", 0, 100),
    "udi_up": ("UDI too bright > 3000 lx (%)", 0, 100),
    "ase_hours": ("hours above 1000 lx direct (h)", 0, 1000),
}
for k, s in enumerate(sky_labels):
    titles[f"pit{k}"] = (f"illuminance {s} 12:00 (lux)", 0, 3000)
joined_mesh = rg.Mesh()
for m in th.tree_to_list(grid_meshes)[: len(dl)]:
    joined_mesh.Append(m[0] if isinstance(m, list) else m)
heat_meshes = joined_mesh
heat_values = [v for zone in heat.get(metric, []) for v in zone]
title, lo, hi = titles.get(metric, (metric, 0, 100))
heat_range = [lo, hi]
heat_title = f"{title} | " + ("no data yet" if metric not in heat else case)
report = "\n".join(lines)
ghenv.Component.Message = f"{case} | heatmap: {metric}"
