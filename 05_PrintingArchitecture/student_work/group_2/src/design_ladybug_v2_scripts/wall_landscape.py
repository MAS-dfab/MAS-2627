# Archived from design_ladybug_v2.gh on 2027-01-02, component 'wall_landscape' (65a73591-29ff-440e-8f5b-73cff3d1095d)
"""
WALL LANDSCAPE (Stage 7f). The shape of every wall face, in the same language as the ceiling; landscape_merge turns it
into one solid with the ceiling. Walls: partitions marked design = true and, with line_full_walls ON, the full (plaster)
walls; with line_room_walls ON also the room's own walls without windows, on their room side. Plaster walls stay: they
close the rooms and carry the trays, so they keep a core of plaster_core_mm. Glass walls stay glass. Heights come from plan_editor. Wall coordinates: s along the wall from its "from" point,
t height above the floor. Each face stands off the wall's centre by core / 2 + O(s, t) + folds
(core: core_mm for printed walls, plaster_core_mm for plaster, 0 on a room wall, whose surface is the room's edge;
joint_gap_mm more on every side of plaster, for the tongues and nuts behind the trays):
  O  absorption: bulge_mm where the face looks at a desk zone (1 m in front of it), back_share of that elsewhere, over
     desk_fade_mm in between; 0 over edge_fall_mm at a free end and a free top edge
  folds: ridges run up the wall and meet the ceiling's background folds (same bg_pitch_mm and bg_axis_deg at the same
     plan point), with ridges_per_fold ridges to each fold; walls parallel to those folds count along s instead. They
     bend around the bulge (O / contour_mm). Depth wall_fold_mm at eye height (eye_low_mm..eye_high_mm, privacy) and
     near windows (gone at light_range_mm from them), half of it elsewhere.
Fine ribs are too small for the merged surface; they belong in slicing (Stage 11).
Tray cavity = min(wall_base_cavity_mm, O) + folds, at most wall_max_cavity_mm.
Keep the outputs: field (one per wall, for landscape_merge), report.
"""

import os
import sys
import json
import math
import numpy as np
from Grasshopper.Kernel.Types import GH_ObjectWrapper

scripts = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "src", "design_ladybug_v2_scripts")
if scripts not in sys.path:
    sys.path.append(scripts)
from surface_tools import smooth, cosfall

# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
L, Dp = spec["room"]["length"], spec["room"]["depth"]
to_window = {"front": lambda x, y: y, "back": lambda x, y: Dp - y, "left": lambda x, y: x, "right": lambda x, y: L - x}
desks = [z["rect"] for z in spec["zones"] if "desk" in z["name"]]
fold_axis = math.radians(bg_axis_deg)


def profile(fr):
    return (1 - blend) * (1 - np.abs(1 - 2 * fr)) + blend * 0.5 * (1 - np.cos(2 * math.pi * fr))


def at_desks(x, y):
    """1 in a desk zone, fading to 0 at desk_fade_mm from it."""
    if not desks:
        return np.zeros(np.shape(x))
    away = [
        np.hypot(np.maximum(0, np.maximum(r[0] - x, x - r[2])), np.maximum(0, np.maximum(r[1] - y, y - r[3])))
        for r in desks
    ]
    return 1 - smooth(np.min(away, axis=0) / desk_fade_mm)


# ===== Walls =====
field, lines = [], []
todo = [w for w in spec["partitions"] if w.get("design") or (line_full_walls and w["type"] == "full")]
if line_room_walls:
    # one piece per room: cut where a partition meets the wall
    ends_at = [p[k] for p in spec["partitions"] if p["height"] >= soffit_mm for k in ("from", "to")]
    for name, a, b in (
        ("front", (0, 0), (L, 0)),
        ("right", (L, 0), (L, Dp)),
        ("back", (L, Dp), (0, Dp)),
        ("left", (0, Dp), (0, 0)),
    ):
        if name in [w["wall"] for w in spec["windows"]]:
            continue
        k = 0 if a[1] == b[1] else 1
        cuts = sorted({a[k], b[k]} | {e[k] for e in ends_at if abs(e[1 - k] - a[1 - k]) < 50}, reverse=a[k] > b[k])
        for p, q in zip(cuts, cuts[1:]):
            todo.append({
                "name": "room_" + name,
                "from": [p, a[1]] if k == 0 else [a[0], p],
                "to": [q, a[1]] if k == 0 else [a[0], q],
                "height": soffit_mm,
                "type": "room",
            })
segments = [
    (np.array(p["from"], float), np.array(p["to"], float)) for p in spec["partitions"] if p["height"] >= soffit_mm
]


def joined(P, own):
    """A wall end that meets the room's edge or another full-height wall."""
    if min(P[0], P[1], L - P[0], Dp - P[1]) < 50:
        return True
    for k, (a, b) in enumerate(segments):
        t = np.clip(np.dot(P - a, b - a) / np.dot(b - a, b - a), 0, 1)
        if not (np.allclose(a, own[0]) and np.allclose(b, own[1])) and np.linalg.norm(P - a - t * (b - a)) < 50:
            return True
    return False


for wall in todo:
    core = (
        2 * joint_gap_mm
        if wall["type"] == "room"
        else plaster_core_mm + 2 * joint_gap_mm if wall["type"] == "full" else max(core_mm, 2 * joint_gap_mm)
    )
    A, B = np.array(wall["from"], float), np.array(wall["to"], float)
    Lw, Hw = float(np.hypot(*(B - A))), min(wall["height"], soffit_mm)
    u = (B - A) / Lw
    n = np.array([-u[1], u[0]])
    ns, nt = int(math.ceil(Lw / 20)), int(math.ceil(Hw / 50))
    s, t = np.meshgrid(np.linspace(0, Lw, ns + 1), np.linspace(0, Hw, nt + 1), indexing="ij")
    x, y = A[0] + u[0] * s, A[1] + u[1] * s
    window = (
        np.min([to_window[w["wall"]](x, y) for w in spec["windows"]], axis=0)
        if spec["windows"]
        else np.full(s.shape, 1e9)
    )
    light = 1 - smooth(window / light_range_mm)
    eye = (eye_low_mm + eye_high_mm) / 2
    private = cosfall(np.abs(t - eye), (eye_high_mm - eye_low_mm) / 2, (eye_high_mm - eye_low_mm) / 2 + 400)
    meets, ends_joined = Hw >= soffit_mm, (joined(A, (A, B)), joined(B, (A, B)))
    free = np.minimum(
        np.minimum(1e9 if ends_joined[0] else s, 1e9 if ends_joined[1] else Lw - s), 1e9 if meets else Hw - t
    )
    ends = smooth(free / edge_fall_mm)
    # ridges: the ceiling's background folds at this plan point, unless the wall runs along them
    across = abs(u[1] * math.cos(fold_axis) - u[0] * math.sin(fold_axis))
    ridge = (y * math.cos(fold_axis) - x * math.sin(fold_axis)) if across > 0.5 else s
    offset, cavity, desk_side = [], [], []
    for side in (1, -1):
        looks = at_desks(x + side * n[0] * 1000, y + side * n[1] * 1000)
        O = bulge_mm * ends * (back_share + (1 - back_share) * looks)
        phase = ridges_per_fold * ridge / max(bg_pitch_mm, 100) + O / max(contour_mm, 1e-6)
        folds = wall_fold_mm * ends * (0.5 + 0.5 * np.maximum(private, light)) * profile(phase - np.floor(phase))
        offset.append(core / 2 + O + folds)
        cavity.append(np.minimum(wall_max_cavity_mm, np.minimum(wall_base_cavity_mm, O) + folds))
        desk_side.append(float(looks.mean()))
    field.append(
        dict(
            name=wall["name"],
            A=A,
            u=u,
            n=n,
            length=Lw,
            height=Hw,
            meets=meets,
            joined=ends_joined,
            offset=offset,
            cavity=cavity,
            plain=(
                "walls"
                if wall["type"] == "room"
                else "partitions_full" if wall["type"] == "full" and meets else "screens"
            ),
        )
    )
    lines.append(
        f"{wall['name']}: {Lw / 1000:.2f} x {Hw / 1000:.2f} m, {'meets the ceiling' if meets else 'free top'},"
        f" thickness {offset[0].min() + offset[1].min():.0f}..{(offset[0] + offset[1]).max():.0f} mm | left face looks"
        f" at desks {desk_side[0]:.0%}, right face {desk_side[1]:.0%}"
    )
field = [GH_ObjectWrapper(f) for f in field]
report = "\n".join(lines or ["no walls to shape in the plan file"])
ghenv.Component.Message = f"{len(lines)} walls"
