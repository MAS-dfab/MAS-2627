# Archived from design_ladybug_v2.gh on 2026-12-24, component 'placeholder_rooms' (9739402c-0b9c-42fa-bd6d-ab1c2abd146b) - removed from the canvas (superseded / original placeholder)
"""
PLACEHOLDER rooms for the Honeybee model (Stage 4). Replace with your own rooms, but keep the outputs:
rooms (closed Breps), openings (flat Breps lying on a room face), skin (Brep(s) of the PETG skin).
Rooms sit gap_mm behind the skin, so the PETG never touches an opening (the folds need this space later).
roof: one floor of rooms under the surface | facade: one room per bay and floor behind it
ceiling: one room, the skin hangs inside it under a skylight
"""
import Rhino.Geometry as rg

# ===== Surface frame: plane normal = surface normal (sky / outside / into the room) =====
face = srf.Faces[0]
u, v = face.Domain(0), face.Domain(1)
p00, p10, p01 = face.PointAt(u.Min, v.Min), face.PointAt(u.Max, v.Min), face.PointAt(u.Min, v.Max)
plane = rg.Plane(p00, p10 - p00, p01 - p00)
w, h = p00.DistanceTo(p10), p00.DistanceTo(p01)
if rg.Vector3d.Multiply(plane.ZAxis, face.NormalAt(u.Mid, v.Mid)) < 0:
    plane = rg.Plane(p00, p01 - p00, p10 - p00)
    w, h = h, w
n = plane.ZAxis

def splits(length, step):
    count = max(1, round(length / step))
    return [rg.Interval(length * i / count, length * (i + 1) / count) for i in range(count)]

# ===== Room cells along the surface and their depth along the normal =====
if mode == 2:    # ceiling: one room from the skylight (gap above the skin) down to the floor
    cells = [(rg.Interval(0, w), rg.Interval(0, h))]
    depth = rg.Interval(-gap_mm, floor_mm)
elif mode == 1:  # facade: bays along the width, floors up the height
    cells = [(cu, cv) for cu in splits(w, bay_mm) for cv in splits(h, floor_mm)]
    depth = rg.Interval(-gap_mm - depth_mm, -gap_mm)
else:            # roof: bays both ways, one floor under the roof
    cells = [(cu, cv) for cu in splits(w, bay_mm) for cv in splits(h, bay_mm)]
    depth = rg.Interval(-gap_mm - floor_mm, -gap_mm)

rooms = [rg.Box(plane, cu, cv, depth).ToBrep() for cu, cv in cells]

# ===== One opening per room, on the face nearest the skin, scaled about its centre =====
op_plane = rg.Plane(plane)
op_plane.Translate(n * -gap_mm)
openings = []
for cu, cv in cells:
    du, dv = cu.Length * (1 - opening_scale) / 2, cv.Length * (1 - opening_scale) / 2
    op = rg.PlaneSurface(op_plane, rg.Interval(cu.Min + du, cu.Max - du), rg.Interval(cv.Min + dv, cv.Max - dv)).ToBrep()
    if mode == 2:
        op.Flip()  # skylight normal points up, out of the room
    openings.append(op)

# ===== Skin: the flat surface for now; Stage 6 replaces it with the folded facets =====
skin = srf

ghenv.Component.Message = f"{len(rooms)} rooms, opening {opening_scale ** 2:.0%} of face"
