# Archived from design_ladybug_v2.gh on 2026-12-24, component 'base_surface' (9dce2ef9-2b08-463f-9466-408d2a526898) - removed from the canvas (superseded / original placeholder)
"""
PLACEHOLDER base surface for the solar studies (Stage 1). Replace with your own script,
but keep the two outputs: srf (one Brep, mm) and normal_ln (check line).
Flat rectangle; its normal points to the sky (roof), outside (facade) or down into the room (ceiling).
Ladybug only analyses the side the normal points to.
"""
import math
import Rhino.Geometry as rg

mode_names = ["roof", "facade", "ceiling"]

# ===== Base plane per mode: x along the width, y along the height, normal = x cross y =====
# roof: normal +Z (sky), facade: normal -Y (south, Ladybug north = +Y), ceiling: normal -Z (room below)
y_dirs = [rg.Vector3d.YAxis, rg.Vector3d.ZAxis, -rg.Vector3d.YAxis]
plane = rg.Plane(rg.Point3d(0, 0, elevation), rg.Vector3d.XAxis, y_dirs[mode])

# ===== Turn around Z (deg, counter-clockwise from above): facade 0 = south, 90 = east, -90 = west =====
plane.Rotate(math.radians(rotation), rg.Vector3d.ZAxis, rg.Point3d.Origin)

srf = rg.PlaneSurface(plane, rg.Interval(0, width), rg.Interval(0, height)).ToBrep()

# ===== Normal at the centre, to check the direction by eye =====
centre = plane.PointAt(width / 2, height / 2)
normal_ln = rg.Line(centre, plane.ZAxis * 0.25 * min(width, height))

ghenv.Component.Message = f"{mode_names[mode]} {width / 1000:.1f} x {height / 1000:.1f} m"
