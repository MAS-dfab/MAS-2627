"""One-colour sand display block with an unchanged height-field top.

The common rectangular case uses only a perimeter fan for its bottom instead
of duplicating every top cell. Separate wall/cap vertices keep the exterior
block edges sharp. No stamp pose, depth, export or Rhino document is changed.
"""
import math

SAND_RGB = (202, 181, 153)


def _unwrap(value):
    return value.Value if hasattr(value, 'Value') else value


def _number(value, name):
    value = float(_unwrap(value))
    if not math.isfinite(value):
        raise ValueError(name + ' must be finite')
    return value


def _boundary_loops(boundary):
    """Ordered directed boundaries. Refuse ambiguous/non-manifold junctions."""
    outgoing = {}
    incoming = {}
    for a, b in boundary:
        if a in outgoing or b in incoming:
            raise ValueError('Imprint boundary branches; the top must be manifold.')
        outgoing[a] = b
        incoming[b] = a
    if set(outgoing) != set(incoming):
        raise ValueError('Imprint boundary has an open chain.')
    remaining = set(outgoing)
    loops = []
    while remaining:
        start = min(remaining)
        loop = []
        current = start
        while True:
            if current not in remaining:
                if current != start:
                    raise ValueError('Imprint boundary crosses itself topologically.')
                break
            remaining.remove(current)
            loop.append(current)
            current = outgoing[current]
        if len(loop) < 3:
            raise ValueError('Imprint boundary needs at least three vertices.')
        loops.append(loop)
    return loops


def _is_convex_loop(points, loop):
    span = max(max(p[0] for p in points) - min(p[0] for p in points),
               max(p[1] for p in points) - min(p[1] for p in points), 1.0)
    tolerance = 1e-11 * span * span
    has_turn = False
    for i, b in enumerate(loop):
        a = loop[i - 1]
        c = loop[(i + 1) % len(loop)]
        abx, aby = points[b][0] - points[a][0], points[b][1] - points[a][1]
        bcx, bcy = points[c][0] - points[b][0], points[c][1] - points[b][1]
        cross = abx * bcy - aby * bcx
        if cross < -tolerance:
            return False
        if cross > tolerance:
            has_turn = True
    return has_turn


def _topology(points, source_faces):
    """Use upward top winding and collect the boundary in one pass."""
    faces = []
    edges = {}
    changed = []
    for face_index, face in enumerate(source_faces):
        ids = list(face)
        area = sum(points[a][0] * points[b][1] - points[b][0] * points[a][1]
                   for a, b in zip(ids, ids[1:] + ids[:1]))
        if abs(area) < 1e-9:
            raise ValueError('Imprint contains a vertical or degenerate projected face.')
        if area < 0.0:
            # Keep vertex A fixed so a non-planar quad retains its A-C diagonal.
            ids = [ids[0]] + list(reversed(ids[1:]))
            changed.append(face_index)
        faces.append(ids)
        for a, b in zip(ids, ids[1:] + ids[:1]):
            key = (min(a, b), max(a, b))
            entry = edges.get(key)
            if entry is None:
                edges[key] = [a, b, 1]
            else:
                entry[2] += 1
                if entry[2] > 2:
                    raise ValueError('Imprint has non-manifold edges.')
                if entry[0] != b or entry[1] != a:
                    raise ValueError('Imprint has overlapping/inconsistent projected faces.')
    boundary = [(a, b) for a, b, count in edges.values() if count == 1]
    if not boundary:
        raise ValueError('Expected an open height-field top, not an already closed mesh.')
    loops = _boundary_loops(boundary)
    fan = len(loops) == 1 and _is_convex_loop(points, loops[0])
    return faces, changed, boundary, loops, fan


def make_block(imprint, depth_values, thickness=35.0, depth_gain=1.0,
               display_scale=1.0, offset_x=650.0, offset_y=60.0, offset_z=0.0):
    import Rhino.Geometry as rg
    from System.Drawing import Color
    imprint = _unwrap(imprint)
    if getattr(imprint, 'GetUserString', lambda key: None)('CarvingPreview') == '1':
        return make_carving_block(imprint, depth_values, thickness=thickness, depth_gain=depth_gain,
                                  display_scale=display_scale, offset_x=offset_x, offset_y=offset_y, offset_z=offset_z)
    if imprint is None:
        return None, dict(status='No imprint: update the imprint preview first', display_only=True)
    if not isinstance(imprint, rg.Mesh) or not imprint.IsValid or imprint.Faces.Count == 0:
        raise ValueError('Connect a valid imprint height-field mesh.')
    thickness = _number(thickness, 'thickness')
    gain = _number(depth_gain, 'depth_gain')
    scale = _number(display_scale, 'display_scale')
    ox, oy, oz = [_number(v, n) for v, n in ((offset_x, 'offset_x'), (offset_y, 'offset_y'), (offset_z, 'offset_z'))]
    if not 1 <= thickness <= 300:
        raise ValueError('Block thickness must be 1..300 model mm.')
    if not 0.1 <= gain <= 10:
        raise ValueError('Display depth gain must be 0.1..10.')
    if not 0.1 <= scale <= 10:
        raise ValueError('Display scale must be 0.1..10.')
    depths = [_number(v, 'depth_values') for v in (depth_values or [])]
    count = imprint.Vertices.Count
    if len(depths) != count:
        raise ValueError('depth_values needs exactly one value per imprint vertex; connect List access.')
    if any(v < -1e-7 for v in depths):
        raise ValueError('Imprint depths must be nonnegative.')
    depths = [max(0.0, v) for v in depths]
    points = [(float(p.X), float(p.Y), float(p.Z)) for p in imprint.Vertices]
    source_faces = [[f.A, f.B, f.C] + ([f.D] if f.IsQuad else []) for f in imprint.Faces]
    faces, changed, boundary, loops, fan = _topology(points, source_faces)
    xmin = min(p[0] for p in points)
    ymin = min(p[1] for p in points)
    baseline_top = max(p[2] + d for p, d in zip(points, depths))
    topz = [p[2] - (gain - 1.0) * d for p, d in zip(points, depths)]
    bottom = min(topz) - thickness
    displayed_bottom = baseline_top + (bottom - baseline_top) * scale + oz

    # Native duplication retains the source top mesh without rebuilding all its
    # cells. The normal 1:1 setting transforms all its vertices in one native call.
    mesh = imprint.DuplicateMesh()
    mesh.TextureCoordinates.Clear()
    mesh.VertexColors.Clear()
    mesh.Normals.Clear()
    mesh.FaceNormals.Clear()
    for i in changed:
        mesh.Faces.SetFace(i, rg.MeshFace(*faces[i]))
    if gain != 1.0:
        for i, (p, z) in enumerate(zip(points, topz)):
            mesh.Vertices.SetVertex(i, p[0], p[1], z)
    transform = rg.Transform.Identity
    transform.M00 = scale
    transform.M11 = scale
    transform.M22 = scale
    transform.M03 = ox - xmin * scale
    transform.M13 = oy - ymin * scale
    transform.M23 = baseline_top * (1.0 - scale) + oz
    if not mesh.Transform(transform):
        raise ValueError('Could not transform the sand display mesh.')

    # Each wall segment has its own vertices. Its shading cannot round off the
    # top edge or the block corners; these duplicates share geometric topology.
    wall_vertex_ranges = []
    for a, b in boundary:
        pa, pb = rg.Point3d(mesh.Vertices[a]), rg.Point3d(mesh.Vertices[b])
        i = mesh.Vertices.Count
        mesh.Vertices.Add(pa)
        mesh.Vertices.Add(pa.X, pa.Y, displayed_bottom)
        mesh.Vertices.Add(pb.X, pb.Y, displayed_bottom)
        mesh.Vertices.Add(pb)
        mesh.Faces.AddFace(i, i + 1, i + 2, i + 3)
        normal = rg.Vector3d(pb.Y - pa.Y, pa.X - pb.X, 0.0)
        if not normal.Unitize():
            raise ValueError('Imprint has a zero-length boundary segment.')
        wall_vertex_ranges.append((i, normal))

    cap_first = mesh.Vertices.Count
    if fan:
        loop = loops[0]
        cap_points = [rg.Point3d(mesh.Vertices[i]) for i in loop]
        centre = mesh.Vertices.Add(sum(p.X for p in cap_points) / len(cap_points),
                                   sum(p.Y for p in cap_points) / len(cap_points), displayed_bottom)
        ring_first = mesh.Vertices.Count
        for p in cap_points:
            mesh.Vertices.Add(p.X, p.Y, displayed_bottom)
        for i in range(len(loop)):
            mesh.Faces.AddFace(centre, ring_first + (i + 1) % len(loop), ring_first + i)
        cap_faces = len(loop)
        cap_mode = 'convex perimeter fan'
    else:
        # A safe compatibility fallback for concave outlines or holes. It uses
        # the original footprint tessellation, rather than filling across holes.
        for i in range(count):
            p = mesh.Vertices[i]
            mesh.Vertices.Add(p.X, p.Y, displayed_bottom)
        for ids in faces:
            mesh.Faces.AddFace(*[cap_first + i for i in reversed(ids)])
        cap_faces = len(faces)
        cap_mode = 'original footprint tessellation'

    mesh.Normals.ComputeNormals()
    for i, normal in wall_vertex_ranges:
        for j in range(i, i + 4):
            mesh.Normals.SetNormal(j, normal)
    for i in range(cap_first, mesh.Vertices.Count):
        mesh.Normals.SetNormal(i, rg.Vector3d(0.0, 0.0, -1.0))
    # GH treats vertex colours as an unlit false-colour display. Leave them
    # empty; one explicit Custom Preview material supplies the sand colour
    # while Rhino lighting reveals the real cavity depth.
    mesh.VertexColors.Clear()
    mesh.Compact()
    if not mesh.IsValid or not mesh.IsClosed:
        raise ValueError('Could not close the block. The imprint top must share vertices at adjoining cells.')
    volume = rg.VolumeMassProperties.Compute(mesh)
    if volume is None or not math.isfinite(volume.Volume) or volume.Volume <= 1e-6:
        raise ValueError('The display block must have a positive finite enclosed volume.')
    bounds = mesh.GetBoundingBox(True)
    maximum = max(depths) if depths else 0.0
    return mesh, dict(status='Closed 3D sand block / one colour', display_only=True,
        closed=True, vertices=mesh.Vertices.Count, faces=mesh.Faces.Count,
        top_vertices=count, top_faces=len(faces), boundary_wall_faces=len(boundary),
        bottom_cap_faces=cap_faces, bottom_cap_mode=cap_mode, uniform_rgb=list(SAND_RGB),
        sharp_outer_edges=True, volume_mm3=volume.Volume, depth_gain=gain, display_scale=scale,
        minimum_base_thickness_model_mm=thickness,
        minimum_base_thickness_display_mm=thickness * scale,
        original_maximum_imprint_depth_mm=maximum,
        display_maximum_imprint_depth_mm=maximum * gain * scale,
        displayed_min_xy=[bounds.Min.X, bounds.Min.Y], offset_z=oz,
        bounds=[[bounds.Min.X, bounds.Min.Y, bounds.Min.Z], [bounds.Max.X, bounds.Max.Y, bounds.Max.Z]],
        note='One sand colour; lighting still gives natural shading. No smoothing, depth clipping or '
             'invented top geometry. With gain=scale=1, only display translation changes the top. '
             'This geometry is not a material or force simulation.')


# CARVING DISPLAY ADDITION: signed relief uses the existing side-block output.
import numpy as _carving_np

def carving_block_geometry(vertices, source_faces, baseline, thickness=35.0, depth_gain=1.0,
                   display_scale=1.0, offset_x=650.0, offset_y=60.0, offset_z=0.0):
    """Pure shared-index block. Signed relief preserves both grooves and ridges."""
    p = _carving_np.asarray(vertices, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or not _carving_np.isfinite(p).all():
        raise ValueError('Carving block requires finite vertices')
    level = _number(baseline, 'baseline')
    thickness, gain, scale = [_number(v, n) for v, n in
                             ((thickness, 'thickness'), (depth_gain, 'depth_gain'),
                              (display_scale, 'display_scale'))]
    ox, oy, oz = [_number(v, n) for v, n in
                  ((offset_x, 'offset_x'), (offset_y, 'offset_y'), (offset_z, 'offset_z'))]
    if not 1 <= thickness <= 300 or not 0.1 <= gain <= 10 or not 0.1 <= scale <= 10:
        raise ValueError('Block thickness 1..300, gain and scale 0.1..10 are required')
    faces, edges = [], {}
    for original in source_faces:
        ids = list(original)
        if len(ids) not in (3, 4) or any(isinstance(i, bool) or int(i) != i or i < 0 or i >= len(p) for i in ids):
            raise ValueError('Invalid carving top face')
        ids = [int(i) for i in ids]
        area = sum(p[a, 0]*p[b, 1] - p[b, 0]*p[a, 1]
                   for a, b in zip(ids, ids[1:]+ids[:1]))
        if abs(area) < 1e-9:
            raise ValueError('Carving top has a degenerate projected face')
        if area < 0:
            ids = [ids[0]] + list(reversed(ids[1:]))
        faces.append(ids)
        for a, b in zip(ids, ids[1:]+ids[:1]):
            key = (min(a, b), max(a, b))
            if key not in edges:
                edges[key] = [a, b, 1]
            else:
                old = edges[key]
                if old[2] != 1 or old[0] != b or old[1] != a:
                    raise ValueError('Carving top has non-manifold/inconsistent edges')
                old[2] += 1
    boundary = [(a, b) for a, b, n in edges.values() if n == 1]
    if not boundary:
        raise ValueError('Carving block requires an open heightfield top')
    top = p.copy()
    top[:, 0] = (p[:, 0]-float(p[:, 0].min()))*scale + ox
    top[:, 1] = (p[:, 1]-float(p[:, 1].min()))*scale + oy
    top[:, 2] = level + (p[:, 2]-level)*gain*scale + oz
    bottom = top.copy()
    bottom[:, 2] = float(top[:, 2].min()) - thickness*scale
    count = len(p)
    closed_faces = [face[:] for face in faces]
    closed_faces.extend([[i+count for i in reversed(face)] for face in faces])
    closed_faces.extend([[a, a+count, b+count, b] for a, b in boundary])
    report = dict(status='Closed carving sand block / grooves and ridges', display_only=True,
                  closed=True, top_vertices=count, top_faces=len(faces),
                  vertices=2*count, faces=len(closed_faces),
                  boundary_wall_faces=len(boundary), depth_gain=gain, display_scale=scale,
                  minimum_base_thickness_model_mm=thickness,
                  minimum_base_thickness_display_mm=thickness*scale,
                  original_maximum_imprint_depth_mm=max(0.0, level-float(p[:, 2].min())),
                  original_maximum_ridge_height_mm=max(0.0, float(p[:, 2].max())-level),
                  displayed_min_xy=[ox, oy], offset_z=oz,
                  measured_surface=False, suitable_for_robot_height_control=False)
    return _carving_np.vstack((top, bottom)).tolist(), closed_faces, report


def make_carving_block(imprint, depth_values, **settings):
    """Carving branch of the existing side-block component; source is untouched."""
    import Rhino.Geometry as rg
    if not isinstance(imprint, rg.Mesh) or not imprint.IsValid or imprint.GetUserString('CarvingPreview') != '1':
        raise ValueError('Expected a valid carving preview mesh')
    points = [[float(p.X), float(p.Y), float(p.Z)] for p in imprint.Vertices]
    faces = [[f.A, f.B, f.C] + ([f.D] if f.IsQuad else []) for f in imprint.Faces]
    depths = [_number(v.Value if hasattr(v, 'Value') else v, 'depth_values') for v in depth_values]
    if len(depths) != len(points):
        raise ValueError('depth_values requires one signed value per carving vertex')
    level = float(imprint.GetUserString('CarvingSandZ'))
    if any(abs(level-p[2]-d) > 1e-4 for p, d in zip(points, depths)):
        raise ValueError('Carving mesh and signed depth values disagree')
    vertices, closed_faces, report = carving_block_geometry(points, faces, level, **settings)
    mesh = rg.Mesh()
    for point in vertices:
        mesh.Vertices.Add(*point)
    for face in closed_faces:
        mesh.Faces.AddFace(*face)
    mesh.Normals.ComputeNormals()
    mesh.Compact()
    if not mesh.IsValid or not mesh.IsClosed:
        raise ValueError('Could not close carving preview block')
    volume = rg.VolumeMassProperties.Compute(mesh)
    if volume is None or not math.isfinite(volume.Volume) or volume.Volume <= 1e-6:
        raise ValueError('Carving block has invalid enclosed volume')
    report['volume_mm3'] = volume.Volume
    bounds = mesh.GetBoundingBox(True)
    report['bounds'] = [[bounds.Min.X, bounds.Min.Y, bounds.Min.Z],
                        [bounds.Max.X, bounds.Max.Y, bounds.Max.Z]]
    return mesh, report
