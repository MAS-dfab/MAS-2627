# Archived from design_ladybug_v2.gh on 2026-12-24, component 'sensor_prep' (555c3c49-db35-49bd-816c-a7051f9290b4)
"""
SENSOR GRIDS (Stage 3). One branch per grid, in the same order in every output:
- dl_<zone>: one grid per zone, cell centres of about grid_mm, pointing up (daylight metrics);
- gl_<view>: one sensor per view, pointing along the view (imageless glare);
- chk_sky: one sensor high above everything, pointing up (compare with EXPECTED READINGS).
The meshes (one quad per sensor, same order as the points) are for the heatmaps; glare and check grids have none.
"""
import Rhino.Geometry as rg
from ghpythonlib import treehelpers as th

names, points, vectors, meshes = [], [], [], []

# ===== Zone grids: nu x nv cells over the zone surface, points at the cell centres =====
for zone, zone_name in zip(zones, zone_names):
    face = zone.Faces[0]
    du, dv = face.Domain(0), face.Domain(1)
    nu = max(1, round(du.Length / grid_mm))
    nv = max(1, round(dv.Length / grid_mm))
    up = face.NormalAt(du.Mid, dv.Mid)
    mesh = rg.Mesh()
    for i in range(nu + 1):
        for j in range(nv + 1):
            mesh.Vertices.Add(face.PointAt(du.Min + du.Length * i / nu, dv.Min + dv.Length * j / nv))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            mesh.Faces.AddFace(a, a + nv + 1, a + nv + 2, a + 1)
    mesh.Normals.ComputeNormals()
    centres = [face.PointAt(du.Min + du.Length * (i + 0.5) / nu, dv.Min + dv.Length * (j + 0.5) / nv)
               for i in range(nu) for j in range(nv)]
    names.append(f"dl_{zone_name}")
    points.append(centres)
    vectors.append([up] * len(centres))
    meshes.append(mesh)

# ===== Glare sensors: one per view =====
for p, d, view_name in zip(view_pts, view_dirs, view_names):
    names.append(f"gl_{view_name}")
    points.append([p])
    vectors.append([d])
    meshes.append(None)

# ===== Sky check: above the middle of the room, higher than any context =====
centre = room_brep.GetBoundingBox(True).Center
names.append("chk_sky")
points.append([rg.Point3d(centre.X, centre.Y, check_height_mm)])
vectors.append([rg.Vector3d.ZAxis])
meshes.append(None)

grid_names = th.list_to_tree([[n] for n in names])
positions = th.list_to_tree(points)
directions = th.list_to_tree(vectors)
grid_meshes = th.list_to_tree([[m] for m in meshes])
counts = [len(p) for p in points]
report = "\n".join(f"{n}: {c} sensors" for n, c in zip(names, counts)) + f"\ntotal {sum(counts)}"
ghenv.Component.Message = f"{len(zones)} zones | {sum(counts[:len(zones)])} daylight sensors"
