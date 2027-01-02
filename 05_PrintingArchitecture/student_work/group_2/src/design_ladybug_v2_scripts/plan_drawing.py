# Archived from design_ladybug_v2.gh on 2027-01-02, component 'plan_drawing' (dd9c4104-026b-453c-abf9-0982b92abd70)
"""
PLAN DRAWING. A labelled plan of the layout as it is now, drawn beside the model (plan_offset_mm to the right; 0 = in
place on the floor). It follows the plan file, the height sliders and the computed fixtures.
Rooms: name and area. Walls: name and height (glass walls are drawn as two thin lines). Colours come
from the swatches wired to the previews. Symbols: circle = light, cross = sprinkler,
square = air outlet, triangle = smoke detector, arrow = glare view, long double line = duct.
Keep the outputs: walls, windows, zones, fixtures, labels (curves), report.
"""

import os
import json
import math
import Rhino.Geometry as rg

folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
sv = json.loads(services)
L, D, z0 = spec["room"]["length"], spec["room"]["depth"], spec["room"]["floor_level"]
to_world = rg.Transform.Rotation(math.radians(orientation_deg or 0.0), rg.Vector3d.ZAxis, rg.Point3d.Origin)
place = to_world * rg.Transform.Translation(L + plan_offset_mm if plan_offset_mm else 0, 0, z0 + 10)


def line(*pts):
    crv = rg.PolylineCurve([rg.Point3d(x, y, 0) for x, y in pts])
    crv.Transform(place)
    return crv


def strip(a, b, w):
    """Outline of a straight strip of width w."""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    ox, oy = -(b[1] - a[1]) / n * w / 2, (b[0] - a[0]) / n * w / 2
    return line(
        (a[0] + ox, a[1] + oy),
        (b[0] + ox, b[1] + oy),
        (b[0] - ox, b[1] - oy),
        (a[0] - ox, a[1] - oy),
        (a[0] + ox, a[1] + oy),
    )


def write(text, x, y, size, upright=False):
    """Text as curves, centred on (x, y)."""
    plane = rg.Plane(
        rg.Point3d(x, y, 0),
        rg.Vector3d.YAxis if upright else rg.Vector3d.XAxis,
        -rg.Vector3d.XAxis if upright else rg.Vector3d.YAxis,
    )
    t = rg.TextEntity()
    t.Plane, t.PlainText, t.TextHeight = plane, text, size
    t.Justification = rg.TextJustification.MiddleCenter
    crvs = list(t.CreateCurves(t.DimensionStyle, False))
    for crv in crvs:
        crv.Transform(place)
    return crvs


# ===== Room, windows, partitions =====
walls = [
    line((0, 0), (L, 0), (L, D), (0, D), (0, 0)),
    line((-200, -200), (L + 200, -200), (L + 200, D + 200), (-200, D + 200), (-200, -200)),
]
sides = {
    "front": ((0, -100), (L, -100)),
    "back": ((0, D + 100), (L, D + 100)),
    "left": ((-100, 0), (-100, D)),
    "right": ((L + 100, 0), (L + 100, D)),
}
windows = [strip(*sides[w["wall"]], 100) for w in spec["windows"]]
labels = (
    write(spec.get("status", ""), L / 2, D + 900, text_mm * 1.3)
    + write("front", L / 2, -700, text_mm)
    + write("left", -700, D / 2, text_mm, True)
)
for p in spec["partitions"]:
    a, b = p["from"], p["to"]
    walls += [strip(a, b, 40), strip(a, b, 120)] if p["type"] == "glass" else [strip(a, b, 100)]
    upright = abs(b[1] - a[1]) > abs(b[0] - a[0])
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    size = min(text_mm * 0.6, 0.9 * math.hypot(b[0] - a[0], b[1] - a[1]) / len(p["name"] + " 3.4 m"))
    labels += write(
        f"{p['name']} {p['height'] / 1000:.1f} m",
        mx - (0.8 * size + 60 if upright else 0),
        my + (0 if upright else 0.8 * size + 60),
        size,
        upright,
    )

# ===== Zones: outline 60 mm inside, name and area =====
zones = []
for z in spec["zones"]:
    x0, y0, x1, y1 = z["rect"]
    zones.append(
        line((x0 + 60, y0 + 60), (x1 - 60, y0 + 60), (x1 - 60, y1 - 60), (x0 + 60, y1 - 60), (x0 + 60, y0 + 60))
    )
    size = min(text_mm, (x1 - x0) / 9)
    labels += write(z["name"], (x0 + x1) / 2, y1 - 60 - size, size) + write(
        f"{(x1 - x0) * (y1 - y0) / 1e6:.0f} m2", (x0 + x1) / 2, y1 - 60 - 2.6 * size, size
    )

# ===== Fixtures, ducts, glare views =====
fixtures = []
for s in light_points or []:
    x, y = [float(v) for v in str(s).split(",")[:2]]
    fixtures.append(
        line(*[(x + 100 * math.cos(k * math.pi / 8), y + 100 * math.sin(k * math.pi / 8)) for k in range(17)])
    )
at = [(it["type"], *it["at"]) for it in sv.get("items", []) if "at" in it]
for g in sv.get("grids", []):
    at += [
        (g["type"], g["start"][0] + i * g["spacing"][0], g["start"][1] + j * g["spacing"][1])
        for i in range(int((L - g["start"][0]) // g["spacing"][0]) + 1)
        for j in range(int((D - g["start"][1]) // g["spacing"][1]) + 1)
    ]
for kind, x, y in at:
    if kind == "sprinkler":
        fixtures += [line((x - 80, y), (x + 80, y)), line((x, y - 80), (x, y + 80))]
    elif kind == "smoke_detector":
        fixtures.append(line((x - 110, y - 80), (x + 110, y - 80), (x, y + 120), (x - 110, y - 80)))
    else:
        fixtures.append(
            line((x - 200, y - 200), (x + 200, y - 200), (x + 200, y + 200), (x - 200, y + 200), (x - 200, y - 200))
        )
fixtures += [strip(r["from"], r["to"], r["width"]) for r in sv.get("runs", [])]
back = rg.Transform.Rotation(-math.radians(orientation_deg or 0.0), rg.Vector3d.ZAxis, rg.Point3d.Origin)
for p, d, name in zip(view_pts, view_dirs, view_names):
    p, d = back * p, back * d
    tip = (p.X + d.X * 700, p.Y + d.Y * 700)
    fixtures += [
        line((p.X, p.Y), tip),
        line(
            (tip[0] - d.X * 200 - d.Y * 120, tip[1] - d.Y * 200 + d.X * 120),
            tip,
            (tip[0] - d.X * 200 + d.Y * 120, tip[1] - d.Y * 200 - d.X * 120),
        ),
    ]
    labels += write(f"view {name}", p.X - d.X * 250, p.Y - d.Y * 250, text_mm * 0.45)
report = (
    f"{len(spec['zones'])} zones, {len(spec['partitions'])} walls, {len(light_points or [])} lights, {len(at)}"
    f" services, {len(view_names)} views"
)
ghenv.Component.Message = report.split(",")[0]
