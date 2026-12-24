# Archived from design_ladybug_v2.gh on 2026-12-24, component 'room_spec' (b3aa6565-8ce5-4e6c-b366-f5a72ee2c003)
"""
ROOM SPEC (Stage 2). Reads data/room_spec.json and builds the office for the daylight model.
Wired sliders override the file (orientation, context_on, window heights and share, soffit, clear height,
wall thickness, glazing and reflectances). Length, depth, partitions, zones, views and services come from the file.
Keep the outputs: room, windows, the shade groups, context, zones, views, services and the values.
All lengths in mm. Orientation 0 = front wall faces south (Ladybug north = +Y), 90 = east, -90 = west.
"""
import os
import json
import math
import Rhino.Geometry as rg

# ===== Read the spec (a file name is looked up in the data folder next to the .gh) =====
folder = os.path.dirname(ghenv.Component.OnPingDocument().FilePath)
path = spec_file if os.path.isabs(spec_file) else os.path.join(folder, "data", spec_file)
with open(path, encoding="utf-8") as f:
    spec = json.load(f)


def pick(slider, value):
    """A wired slider wins; otherwise the value from the file."""
    return value if slider is None else slider


room, ctx = spec["room"], spec["context"]
own = ctx["own_building"]
L, D = room["length"], room["depth"]
z0 = room["floor_level"]
soffit = pick(soffit_mm, room["soffit"])
clear_min = pick(clear_min_mm, room["clear_min"])
wall_t = pick(wall_thickness_mm, own["wall_thickness"])
angle = pick(orientation_deg, 0.0)
use_context = pick(context_on, True)
xf = rg.Transform.Rotation(math.radians(angle), rg.Vector3d.ZAxis, rg.Point3d.Origin)
warnings = []


def turn(geo):
    """Turn a local-plan geometry to the chosen orientation (around the origin, counter-clockwise)."""
    if isinstance(geo, (rg.Point3d, rg.Vector3d)):
        return xf * geo
    geo = geo.Duplicate()
    geo.Transform(xf)
    return geo


def box(x0, y0, z_0, x1, y1, z_1):
    return rg.Box(rg.Plane.WorldXY, rg.Interval(x0, x1), rg.Interval(y0, y1), rg.Interval(z_0, z_1)).ToBrep()


def rect_srf(origin, u, v, w, h):
    """Planar surface from a corner, two unit directions and sizes; its normal is u x v."""
    return rg.PlaneSurface(rg.Plane(origin, u, v), rg.Interval(0, w), rg.Interval(0, h)).ToBrep()


def inside(x, y):
    return -1e-6 <= x <= L + 1e-6 and -1e-6 <= y <= D + 1e-6


# ===== Room: one closed box, floor to soffit =====
room_brep = box(0, 0, z0, L, D, z0 + soffit)

# ===== Walls: start corner, direction along the wall (normal = along x Z points outward), length =====
walls = {
    "front": (rg.Point3d(0, 0, z0), rg.Vector3d(1, 0, 0), L),
    "right": (rg.Point3d(L, 0, z0), rg.Vector3d(0, 1, 0), D),
    "back": (rg.Point3d(L, D, z0), rg.Vector3d(-1, 0, 0), L),
    "left": (rg.Point3d(0, D, z0), rg.Vector3d(0, -1, 0), D),
}
up = rg.Vector3d.ZAxis

# ===== Windows: bays along the wall, glass centred in each bay; reveals = the wall depth outside the glass =====
windows, reveals, glass_area, wall_glass = [], [], 0.0, {}
bay_edges = {}
for w in spec["windows"]:
    o, u, length = walls[w["wall"]]
    out = rg.Vector3d.CrossProduct(u, up)
    sill = pick(sill_mm, w["sill"])
    head = min(pick(head_mm, w["head"]), soffit)
    share = pick(glass_share, w["glass_share"])
    n = max(1, round(length / w["bay"])) if w.get("bay") else 1
    bay = length / n
    bay_edges[w["wall"]] = [i * bay for i in range(n + 1)]
    for i in range(n):
        start = o + u * (i * bay + bay * (1 - share) / 2) + up * sill
        width, height = bay * share, head - sill
        windows.append(rect_srf(start, u, up, width, height))
        corners = [start, start + u * width, start + u * width + up * height, start + up * height]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            reveals.append(rg.Surface.CreateExtrusion(rg.LineCurve(a, b), out * wall_t).ToBrep())
        glass_area += width * height
        wall_glass[w["wall"]] = wall_glass.get(w["wall"], 0.0) + width * height

# ===== Exterior shades on the facade: overhangs (full wall length) and fins (at bay edges) =====
exterior = []
for oh in ctx.get("overhangs", []):
    o, u, length = walls[oh["wall"]]
    out = rg.Vector3d.CrossProduct(u, up)
    w = next(x for x in spec["windows"] if x["wall"] == oh["wall"])
    z = pick(head_mm, w["head"]) + oh.get("height_above_head", 0)
    exterior.append(rect_srf(o + up * z + out * wall_t, u, out, length, oh["depth"]))
for fin in ctx.get("fins", []):
    o, u, length = walls[fin["wall"]]
    out = rg.Vector3d.CrossProduct(u, up)
    w = next(x for x in spec["windows"] if x["wall"] == fin["wall"])
    sill, head = pick(sill_mm, w["sill"]), pick(head_mm, w["head"])
    for s in bay_edges[fin["wall"]][::fin.get("every_n_bays", 1)]:
        exterior.append(rect_srf(o + u * s + up * sill + out * wall_t, out, up, fin["depth"], head - sill))

# ===== Partitions: vertical surfaces; design = True ones are kept apart for the wall generator (Stage 6) =====
part_opaque, part_glass, part_design, part_names = [], [], [], []
for p in spec["partitions"]:
    if not (inside(*p["from"]) and inside(*p["to"])):
        warnings.append(f"partition {p['name']} is outside the room")
        continue
    a = rg.Point3d(p["from"][0], p["from"][1], z0)
    b = rg.Point3d(p["to"][0], p["to"][1], z0)
    srf = rect_srf(a, b - a, up, a.DistanceTo(b), min(p["height"], soffit))
    if p.get("design"):
        part_design.append(srf)
        part_names.append(p["name"])
    elif p["type"] == "glass":
        part_glass.append(srf)
    else:
        part_opaque.append(srf)

# ===== Zones (sensor planes, normal up) and glare views =====
zones, zone_names, zone_area = [], [], 0.0
for z in spec["zones"]:
    x_0, y_0, x_1, y_1 = z["rect"]
    if not (inside(x_0, y_0) and inside(x_1, y_1)):
        warnings.append(f"zone {z['name']} is outside the room")
    zones.append(rect_srf(rg.Point3d(x_0, y_0, z0 + z["sensor_height"]), rg.Vector3d.XAxis, rg.Vector3d.YAxis, x_1 - x_0, y_1 - y_0))
    zone_names.append(z["name"])
    zone_area += (x_1 - x_0) * (y_1 - y_0)
view_pts, view_dirs, view_names = [], [], []
for v in spec["views"]:
    view_pts.append(rg.Point3d(v["at"][0], v["at"][1], z0 + v["height"]))
    d = rg.Vector3d(v["dir"][0], v["dir"][1], 0)
    d.Unitize()
    view_dirs.append(d)
    view_names.append(v["name"])

# ===== Ceiling services: keep-clear outlines on the lowest ceiling plane, runs as boxes under the soffit =====
zc = z0 + clear_min
services, keep_clear, service_types, runs = [], [], [], []
sv = spec.get("ceiling_services", {})
for it in sv.get("items", []):
    k = it.get("keep_clear", 0)
    if it["shape"] == "point":
        c = rg.Point3d(it["at"][0], it["at"][1], zc)
        services.append(c)
        keep_clear.append(rg.Circle(c, max(k, 1)).ToNurbsCurve())
    elif it["shape"] == "rect":
        (cx, cy), (w, d) = it["at"], it["size"]
        services.append(rg.Rectangle3d(rg.Plane(rg.Point3d(cx, cy, zc), up), rg.Interval(-w / 2, w / 2), rg.Interval(-d / 2, d / 2)).ToNurbsCurve())
        keep_clear.append(rg.Rectangle3d(rg.Plane(rg.Point3d(cx, cy, zc), up), rg.Interval(-w / 2 - k, w / 2 + k), rg.Interval(-d / 2 - k, d / 2 + k)).ToNurbsCurve())
    else:  # line: a strip of width + 2 x keep_clear along the line
        a = rg.Point3d(it["from"][0], it["from"][1], zc)
        b = rg.Point3d(it["to"][0], it["to"][1], zc)
        services.append(rg.LineCurve(a, b))
        half = it["width"] / 2 + k
        keep_clear.append(rg.Rectangle3d(rg.Plane(a, b - a, rg.Vector3d.CrossProduct(up, b - a)), rg.Interval(0, a.DistanceTo(b)), rg.Interval(-half, half)).ToNurbsCurve())
    service_types.append(it["type"])
    if not all(inside(*p) for p in ([it["at"]] if "at" in it else [it["from"], it["to"]])):
        warnings.append(f"service {it['type']} is outside the room")
for g in sv.get("grids", []):
    (sx, sy), (dx, dy) = g["spacing"], g["start"]
    xs = [dx + i * sx for i in range(int((L - dx) // sx) + 1)]
    ys = [dy + j * sy for j in range(int((D - dy) // sy) + 1)]
    for x in xs:
        for y in ys:
            c = rg.Point3d(x, y, zc)
            services.append(c)
            keep_clear.append(rg.Circle(c, max(g["keep_clear"], 1)).ToNurbsCurve())
            service_types.append(g["type"])
for r in sv.get("runs", []):
    a = rg.Point3d(r["from"][0], r["from"][1], z0 + soffit - r["height"])
    b = rg.Point3d(r["to"][0], r["to"][1], z0 + soffit - r["height"])
    pl = rg.Plane(a, b - a, rg.Vector3d.CrossProduct(up, b - a))
    runs.append(rg.Box(pl, rg.Interval(0, a.DistanceTo(b)), rg.Interval(-r["width"] / 2, r["width"] / 2), rg.Interval(0, r["height"])).ToBrep())
    if soffit - r["height"] < clear_min:
        warnings.append(f"{r['type']} run hangs below clear_min")

# ===== Context: neighbour blocks and the rest of the own building (both switched by context_on) =====
context, context_refl = [], []
if use_context:
    for b in ctx.get("blocks", []):
        x, y, z, l, d, h = b["box"]
        context.append(box(x, y, z, x + l, y + d, z + h))
        context_refl.append(b.get("reflectance", 0.2))
    e, f2f = own["extend"], own["floor_to_floor"]
    slab = f2f - room["soffit"]
    x_min, x_max = -e["left"] - wall_t, L + e["right"] + wall_t
    y_min, y_max = -e["front"] - wall_t, D + e["back"] + wall_t
    parts = []
    if own["floors_below"] > 0:
        parts.append((x_min, y_min, 0, x_max, y_max, z0 - slab))
    if own["floors_above"] > 0:
        parts.append((x_min, y_min, z0 + f2f, x_max, y_max, z0 + f2f * (1 + own["floors_above"])))
    band = (z0 - slab, z0 + f2f)
    if e["right"] > 0:
        parts.append((L + wall_t, y_min, band[0], x_max, y_max, band[1]))
    if e["left"] > 0:
        parts.append((x_min, y_min, band[0], -wall_t, y_max, band[1]))
    if e["back"] > 0:
        parts.append((-wall_t, D + wall_t, band[0], L + wall_t, y_max, band[1]))
    if e["front"] > 0:
        parts.append((-wall_t, y_min, band[0], L + wall_t, -wall_t, band[1]))
    for p in parts:
        context.append(box(*p))
        context_refl.append(own.get("reflectance", 0.35))

# ===== Checks =====
if abs(z0 - own["floors_below"] * own["floor_to_floor"]) > 1:
    warnings.append(f"floor_level {z0} differs from floors_below x floor_to_floor")
if any(own["extend"][w["wall"]] != 0 for w in spec["windows"]):
    warnings.append("a window wall has extend > 0")

# ===== Values for the modifiers (wired sliders win) =====
glazing = pick(glazing_vt, spec["glazing_vt"])
int_glazing = spec["interior_glazing_vt"]
ext_shade_refl = spec["exterior_shade_reflectance"]
refl = spec["reflectance"]
r_floor, r_walls, r_ceiling = pick(refl_floor, refl["floor"]), pick(refl_walls, refl["walls"]), pick(refl_ceiling, refl["ceiling"])
ground_ref = ctx.get("ground_reflectance", 0.2)

# ===== Turn everything to the orientation =====
room_brep = turn(room_brep)
windows, reveals, exterior = [turn(g) for g in windows], [turn(g) for g in reveals], [turn(g) for g in exterior]
part_opaque, part_glass, part_design = [turn(g) for g in part_opaque], [turn(g) for g in part_glass], [turn(g) for g in part_design]
zones, context, runs = [turn(g) for g in zones], [turn(g) for g in context], [turn(g) for g in runs]
services, keep_clear = [turn(g) for g in services], [turn(g) for g in keep_clear]
view_pts = [turn(g) for g in view_pts]
view_dirs = [turn(g) for g in view_dirs]

# ===== Report =====
floor_m2 = L * D / 1e6
lines = [
    f"{spec.get('status', os.path.basename(path))}",
    f"room {L / 1000:.1f} x {D / 1000:.1f} m = {floor_m2:.1f} m2 | soffit {soffit:.0f} | clear_min {clear_min:.0f} | volume {floor_m2 * soffit / 1000:.0f} m3",
    f"floor at {z0} mm | orientation {angle:.0f} deg | context {'on' if use_context else 'off'} ({len(context)} boxes)",
    f"windows {len(windows)} | glass {glass_area / 1e6:.1f} m2 = {glass_area / 1e4 / floor_m2:.1f} % of floor | vt {glazing}",
]
lines += [f"  {k}: glass {v / 1e6:.1f} m2 = {v / (walls[k][2] * soffit):.1%} of wall" for k, v in wall_glass.items()]
lines += [
    f"reveals {len(reveals)} (wall {wall_t:.0f} mm) | exterior shades {len(exterior)}",
    f"partitions: opaque {len(part_opaque)}, glass {len(part_glass)}, design {len(part_design)}",
    f"zones {len(zones)} ({zone_area / 1e6:.1f} m2) | views {len(view_pts)}",
    f"services {len(services)} | keep-clear {len(keep_clear)} | runs {len(runs)}",
    f"reflectance floor {r_floor} / walls {r_walls} / ceiling {r_ceiling} | ground {ground_ref}",
]
lines += [f"WARNING: {w}" for w in warnings] or ["checks: all passed"]
report = "\n".join(lines)
ghenv.Component.Message = f"{L / 1000:.1f} x {D / 1000:.1f} m | {angle:.0f} deg | {len(warnings)} warnings"
