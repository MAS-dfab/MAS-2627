# r: compas
# venv: mas-2627
"""OVAL PANEL: ribs cut with the sickle + stamps + leveling. Inputs come from RIB DESIGN and MOUND GRID.

Inputs (Item Access unless said):
    mouths_x, ends_x                     List Access, Point3d   x ribs (long blade)
    mouths_y_plus, ends_y_plus           List Access, Point3d   y ribs, +y side
    mouths_y_minus, ends_y_minus         List Access, Point3d   y ribs, -y side
    rib_speed, safe_height, rib_blend    float
    stamp_points, stamp_normals, stamp_tangents   List Access, from MOUND GRID
    stamp_rings                          List Access, int, from MOUND GRID 'rings' (optional: zigzag over the rings)
    press_depth, approach                float  mound stamps
    stamp_speed, travel_speed            float  mm/s (press / moves in the air)
    max_hop, travel_z                    float  long hop -> lift to travel_z (box z)
    reverse                              bool   run the mound stamps backwards
    offset_along, offset_side, offset_z  float  mouth stamps: offset along the rib (+ = inward), across it, up
    foot_angle                           float  mouth stamps: 0 = long side along the rib, 90 = along the oval
    mouth_tilt                           float  mouth stamps: degrees, top of the tool leans away from the mound
    mouth_press, mouth_approach          float  mouth stamps
    oval_centre                          Point3d  RIB DESIGN centre (only x, y used)
    oval_length, oval_width              float  the mouth oval (400, 250)
    level_z                              float  box z the leveler presses down to
    level_offset                         float  keep-out distance from the mouth oval
    level_step                           float  grid spacing (< 80 -> presses overlap)
    level_speed                          float  mm/s
    whole_foot                           bool   True: the whole 80x80 foot must be outside level_offset
                                                False: only the centre of the foot
    stage                                str    Value List: level / stamp / mouth_stamp / rib_x_a / rib_x_b / rib_x /
                                                            rib_y_plus / rib_y_minus
Outputs:
    out_sequence, frames, planes, rib_ok, rib_problem, hubs, stage_used, mouth_feet, level_preview, info
"""
import os
import sys
import math

import Rhino.Geometry as rg
from compas.geometry import Frame, Point, Vector
from compas_rhino import unload_modules
from compas_rhino.conversions import frame_to_rhino_plane, point_to_rhino

# ===== FILES LOCATION =====
group_dir = os.path.dirname(ghenv.Component.OnPingDocument().FilePath)
src_dir = os.path.abspath(os.path.join(group_dir, "..", "src"))
if src_dir not in sys.path:
    sys.path.append(src_dir)

unload_modules("G6_sand_operation")
unload_modules("G6_mound")
from G6_sand_operation import Sequence, RibArc, RibArcLong, SurfaceStamp, Level, Vent, load_tcps
from G6_mound import oval_distance

load_tcps(os.path.join(group_dir, "..", "G6_config.json"))
info = []


def as_point(p):
    """Rhino Point3d -> compas Point."""
    return Point(p.X, p.Y, p.Z)


def as_stage_name(value, names):
    """GH may send 'rib_y', ['rib_y'], ['r','i','b','_','y'], a .NET string... -> 'rib_y'."""
    if value is None:
        return names[-1]
    try:
        text = "".join(str(v) for v in value)     # list of words or of letters -> one text
    except TypeError:
        text = str(value)                          # not iterable: just convert it
    text = text.lower()
    for name in sorted(names, key=len, reverse=True):   # 'mouth_stamp' before 'stamp', 'rib_x_a' before 'rib_x'
        if name in text:
            return name
    return text


# ===== RIBS =====
ribs_x = Sequence()                      # long blade, deep ribs: cut first
for mouth, end in zip(mouths_x or [], ends_x or []):
    ribs_x.add_operation(RibArcLong.from_points(as_point(mouth), as_point(end), speed=rib_speed, safe_height=safe_height, blend=rib_blend))

# the two x ribs cut in opposite directions -> opposite blade axis -> separate files, joint move between them
ribs_x_a, ribs_x_b = Sequence(), Sequence()
for k, rib in enumerate(ribs_x.operations):
    (ribs_x_a if k % 2 == 0 else ribs_x_b).add_operation(rib)

ribs_y_plus = Sequence()
for mouth, end in zip(mouths_y_plus or [], ends_y_plus or []):
    ribs_y_plus.add_operation(RibArc.from_points(as_point(mouth), as_point(end), speed=rib_speed, safe_height=safe_height, blend=rib_blend))
ribs_y_minus = Sequence()
for mouth, end in zip(mouths_y_minus or [], ends_y_minus or []):
    ribs_y_minus.add_operation(RibArc.from_points(as_point(mouth), as_point(end), speed=rib_speed, safe_height=safe_height, blend=rib_blend))

all_ribs = ribs_x.operations + ribs_y_plus.operations + ribs_y_minus.operations
rib_ok = [rib.ok for rib in all_ribs]
rib_problem = [rib.problem for rib in all_ribs]
hubs = [point_to_rhino(rib.hub_point()) for rib in all_ribs if rib.ok]

# ===== STAMPS (domed oval foot), FROM MOUND GRID =====
chain = list(zip(stamp_points or [], stamp_normals or [], stamp_tangents or []))
rings_in = list(stamp_rings or [])
if rings_in and len(rings_in) == len(chain) and (skip_outer or 0) > 0:
    last_kept = max(int(r) for r in rings_in) - int(skip_outer)        # rings above this number are skipped
    pairs_kept = [(item, r) for item, r in zip(chain, rings_in) if int(r) <= last_kept]
    chain = [item for item, _ in pairs_kept]
    rings_in = [r for _, r in pairs_kept]
    info.append("stamps: outer {} ring(s) skipped, {} stamps left".format(int(skip_outer), len(chain)))

def ring_from_seam(ring_items, backwards):
        """Rotate the closed ring so it starts at the seam (min or max x), then walk it forwards or backwards."""
        xs = [item[0].X for item in ring_items]
        seam = xs.index(min(xs)) if start_min_x else xs.index(max(xs))
        ordered_ring = ring_items[seam:] + ring_items[:seam]
        return [ordered_ring[0]] + ordered_ring[1:][::-1] if backwards else ordered_ring

if len(rings_in) == len(chain) and chain:            # zigzag: every other ring backwards, so joint 6 turns back
    groups = {}
    for item, ring in zip(chain, rings_in):
        groups.setdefault(int(ring), []).append(item)
    chain = []
    for k, ring in enumerate(sorted(groups)):
        backwards = (k % 2 == 1) != bool(flip_direction)
        chain += ring_from_seam(groups[ring], backwards)
else:
    info.append("stamp_rings not connected: stamps in MOUND GRID order (no zigzag)")
if reverse:                                          # run the stamps from the last to the first
    chain = chain[::-1]

stamps = Sequence()
previous_tangent = None
for i, (p, n, t) in enumerate(chain):
    tx, ty, tz = t.X, t.Y, t.Z
    if previous_tangent and tx * previous_tangent[0] + ty * previous_tangent[1] < 0:
        tx, ty, tz = -tx, -ty, -tz                   # same oval turned 180°: take the one closest to the last stamp
    previous_tangent = (tx, ty)
    far_from_prev = i == 0 or p.DistanceTo(chain[i - 1][0]) > max_hop          # first stamp, or a long hop to get here
    far_to_next = i == len(chain) - 1 or p.DistanceTo(chain[i + 1][0]) > max_hop  # last stamp, or a long hop after
    stamps.add_operation(SurfaceStamp.from_point_normal_tangent(
        (p.X, p.Y, p.Z), (n.X, n.Y, n.Z), (tx, ty, tz),
        press_depth=press_depth, approach=approach, speed=stamp_speed,
        lift_before=travel_z if far_from_prev else None,
        lift_after=travel_z if far_to_next else None,
        travel_speed=travel_speed))


# ===== MOUTH STAMPS: one stamp at each rib mouth (+ offset along the rib), foot rotated and tilted =====
def foot_direction(dx, dy, angle_deg):
    """Rib direction (mouth -> end) turned by angle_deg; flipped to +x so joint 6 never winds up (oval = same at 180°)."""
    a = math.atan2(dy, dx) + math.radians(angle_deg)
    tx, ty = math.cos(a), math.sin(a)
    if tx < 0 or (abs(tx) < 1e-9 and ty < 0):
        tx, ty = -tx, -ty
    return tx, ty


pairs = (list(zip(mouths_x or [], ends_x or [])) + list(zip(mouths_y_plus or [], ends_y_plus or []))
         + list(zip(mouths_y_minus or [], ends_y_minus or [])))
if pairs:                                                  # go round the oval in order: short hops
    cx = sum(m.X for m, _ in pairs) / len(pairs)
    cy = sum(m.Y for m, _ in pairs) / len(pairs)
    pairs.sort(key=lambda pair: math.atan2(pair[0].Y - cy, pair[0].X - cx))

mouth_stamps = Sequence()
mouth_points = []
tilt = math.radians(mouth_tilt or 0.0)
for i, (mouth, end) in enumerate(pairs):
    along_x, along_y = end.X - mouth.X, end.Y - mouth.Y         # rib direction in plan (mouth -> end)
    length = math.hypot(along_x, along_y) or 1.0
    along_x, along_y = along_x / length, along_y / length
    side_x, side_y = -along_y, along_x                          # 90° to the left of the rib
    x = mouth.X + along_x * offset_along + side_x * offset_side
    y = mouth.Y + along_y * offset_along + side_y * offset_side
    z = mouth.Z + offset_z
    tx, ty = foot_direction(along_x, along_y, foot_angle)
    normal = (-along_x * math.sin(tilt), -along_y * math.sin(tilt), math.cos(tilt))   # leans outward, away from the mound
    mouth_points.append((x, y, z))
    previous = mouth_points[i - 1] if i > 0 else None
    mouth_stamps.add_operation(SurfaceStamp.from_point_normal_tangent(
        (x, y, z), normal, (tx, ty, 0),
        press_depth=mouth_press, approach=mouth_approach, speed=stamp_speed, travel_speed=travel_speed, 
        rock=mouth_rock or 0.0, rock_axis=[side_x, side_y, 0.0],
        lift_before=travel_z if previous is None or math.dist(previous, (x, y, z)) > max_hop else None,
        lift_after=None))
if mouth_stamps.operations:
    mouth_stamps.operations[-1].lift_after = travel_z      # leave upward at the end
mouth_feet = [rg.Ellipse(frame_to_rhino_plane(operation.frame), 25.0, 17.5).ToNurbsCurve()
              for operation in mouth_stamps.operations]     # the 50 x 35 foot outline, x = long axis

# ===== LEVEL: 80 x 80 presses on a grid, only outside the offset oval =====
BOX_LENGTH, BOX_WIDTH = 600.0, 400.0          # box corner = wobj origin (0, 0)
FOOT_HALF = 40.0                              # leveler foot 80 x 80
half_length, half_width = oval_length / 2.0, oval_width / 2.0
centre_x, centre_y = oval_centre.X, oval_centre.Y


def clearance(x, y):
    """Distance from the mouth oval in plan (negative = inside it)."""
    dx, dy = x - centre_x, y - centre_y
    if (dx / half_length) ** 2 + (dy / half_width) ** 2 <= 1.0:
        return -1.0
    return oval_distance(dx, dy, half_length, half_width)


def foot_is_clear(x, y):
    """whole_foot: corners + edge middles + centre of the 80 x 80 foot; else only its centre."""
    reach = (-1, 0, 1) if whole_foot else (0,)
    return all(clearance(x + sx * FOOT_HALF, y + sy * FOOT_HALF) >= level_offset for sx in reach for sy in reach)


margin = level_margin or 0.0
low_x, high_x = FOOT_HALF + margin, BOX_LENGTH - FOOT_HALF - margin     # where the foot CENTRE may go
low_y, high_y = FOOT_HALF + margin, BOX_WIDTH - FOOT_HALF - margin

level_points = []
count_x = max(1, int(math.ceil((high_x - low_x) / level_step)) + 1)
count_y = max(1, int(math.ceil((high_y - low_y) / level_step)) + 1)
for i in range(count_x):
    for j in range(count_y):
        x = low_x + (high_x - low_x) * i / (count_x - 1) if count_x > 1 else (low_x + high_x) / 2
        y = low_y + (high_y - low_y) * j / (count_y - 1) if count_y > 1 else (low_y + high_y) / 2
        if foot_is_clear(x, y):
            level_points.append((x, y))

# order: ring by ring around the oval (band = distance from it), every other band backwards -> hops go around, not across
bands = {}
for point in level_points:
    bands.setdefault(int(clearance(*point) // level_step), []).append(point)
ordered = []
for k, band in enumerate(sorted(bands)):
    ring = sorted(bands[band], key=lambda p: math.atan2(p[1] - centre_y, p[0] - centre_x))
    ordered += ring[::-1] if k % 2 else ring

levels = Sequence()
for x, y in ordered:
    frame = Frame(Point(x, y, level_z), Vector(1, 0, 0), Vector(0, -1, 0))   # z down into the sand, foot square to the box
    levels.add_operation(Level(frame, speed=level_speed, safe_height=safe_height))
level_preview = [rg.Point3d(x, y, level_z) for x, y in ordered]
info.append("level: {} presses ({} x {} grid, whole_foot={})".format(len(ordered), count_x, count_y, bool(whole_foot)))

# ===== VENTS: the needle goes straight down from above the mound into the end of every tunnel =====
vent_ends = []
for p in list(ends_y_plus or []) + list(ends_y_minus or []):
    if all(p.DistanceTo(q) > 1.0 for q in vent_ends):          # several ribs end at the same point: one vent each
        vent_ends.append(p)
vent_ends.sort(key=lambda p: (p.X, p.Y))                        # along the spine: short hops

vents = Sequence()
for p in vent_ends:
    frame = Frame(Point(p.X, p.Y, vent_top_z), Vector(1, 0, 0), Vector(0, -1, 0))   # z down
    depth = vent_top_z - p.Z + (vent_extra or 0.0)                                   # from the start height to the end (+ extra)
    vents.add_operation(Vent(frame, depth=depth, speed=vent_speed, safe_height=safe_height))
vent_preview = [rg.Line(rg.Point3d(p.X, p.Y, vent_top_z), rg.Point3d(p.X, p.Y, p.Z - (vent_extra or 0.0))) for p in vent_ends]
info.append("vent: {} vents, deepest needle travel {:.0f} mm".format(
    len(vents), max((op.depth for op in vents.operations), default=0)))

# ===== STAGE =====
stages = {"level": levels, "stamp": stamps, "mouth_stamp": mouth_stamps,
          "rib_x": ribs_x, "rib_x_a": ribs_x_a, "rib_x_b": ribs_x_b,
          "rib_y_plus": ribs_y_plus, "rib_y_minus": ribs_y_minus,
          "vent": vents}
stage_used = as_stage_name(stage, list(stages))
if stage_used not in stages:
    raise ValueError("stage {!r} ({}) unknown, use one of {}".format(stage, type(stage), list(stages)))
out_sequence = stages[stage_used]
info.append("{}: {} operations".format(stage_used, len(out_sequence)))

# ===== FRAMES IN ORDER + PREVIEW =====
frames = [frame for operation in out_sequence.operations for frame in operation.get_frames()]
planes = [frame_to_rhino_plane(frame) for frame in frames]