"""Load stamp geometry around its source bounding-box bottom centre.

Automatic placement assumes the source model is Z-up. It defines only the
model contact reference; it never calibrates a robot flange/TCP transform.
The normalized payload remains compatible with stamp_tool.posed_mesh().
"""
import os,math,struct

class ToolSpec:
    def __init__(self,payload):self.payload=dict(payload)
    def __repr__(self):return 'Stamp Tool / '+self.payload.get('source','unknown')

def unwrap(value):
    value=value.Value if hasattr(value,'Value') else value
    return value.payload if hasattr(value,'payload') else value

def _finish(mesh):
    mesh.Vertices.CombineIdentical(True,True)
    mesh.UnifyNormals();mesh.Normals.ComputeNormals();mesh.Compact()
    if not mesh.IsValid or mesh.Faces.Count==0:raise ValueError('Tool mesh is empty or invalid.')
    return mesh

def demo_tool(radius=12.0,height=12.0):
    """Z-up source demo: bottom at Z=0, body at Z=0..height before normalization."""
    import Rhino.Geometry as rg
    mesh=rg.Mesh()
    for z in (0.,height):
        for i in range(6):
            a=math.pi*i/3;mesh.Vertices.Add(radius*math.cos(a),radius*math.sin(a),z)
    for i in range(6):
        j=(i+1)%6;mesh.Faces.AddFace(i,j,j+6,i+6)
    for i in range(1,5):
        mesh.Faces.AddFace(0,i+1,i);mesh.Faces.AddFace(6,6+i,6+i+1)
    return _finish(mesh)

def _mesh_geometries(items):
    import Rhino.Geometry as rg
    merged=rg.Mesh();accepted=0
    for geometry in items:
        geometry=unwrap(geometry)
        if geometry is None:continue
        if isinstance(geometry,rg.Mesh):pieces=[geometry.DuplicateMesh()]
        elif isinstance(geometry,rg.Extrusion):pieces=rg.Mesh.CreateFromBrep(geometry.ToBrep(),rg.MeshingParameters.Default)
        elif isinstance(geometry,rg.Brep):pieces=rg.Mesh.CreateFromBrep(geometry,rg.MeshingParameters.Default)
        elif isinstance(geometry,rg.Surface):pieces=rg.Mesh.CreateFromBrep(geometry.ToBrep(),rg.MeshingParameters.Default)
        else:raise ValueError('Tool geometry must contain only Mesh, Brep, Surface or Extrusion objects.')
        for mesh in (pieces or []):merged.Append(mesh)
        accepted+=1
    if not accepted:raise ValueError('No tool geometry found.')
    return _finish(merged)

def _read_obj(path):
    import Rhino.Geometry as rg
    mesh=rg.Mesh()
    with open(path,'r',encoding='utf-8-sig',errors='replace') as stream:
        for line in stream:
            parts=line.split()
            if not parts or parts[0].startswith('#'):continue
            if parts[0]=='v' and len(parts)>=4:mesh.Vertices.Add(*[float(x) for x in parts[1:4]])
            elif parts[0]=='f':
                ids=[]
                for token in parts[1:]:
                    index=int(token.split('/')[0]);index=index-1 if index>0 else mesh.Vertices.Count+index
                    if not 0<=index<mesh.Vertices.Count:raise ValueError('OBJ face references an invalid vertex.')
                    ids.append(index)
                if len(ids) not in (3,4):raise ValueError('OBJ tool polygons must be triangles or quads. Triangulate n-gons before export.')
                mesh.Faces.AddFace(*ids)
    return _finish(mesh)

def _read_stl(path):
    import Rhino.Geometry as rg
    data=open(path,'rb').read();mesh=rg.Mesh()
    count=struct.unpack_from('<I',data,80)[0] if len(data)>=84 else 0
    if len(data)>=84 and 84+count*50==len(data):
        for i in range(count):
            xyz=struct.unpack_from('<9f',data,84+i*50+12);ids=[]
            for j in range(0,9,3):ids.append(mesh.Vertices.Add(*xyz[j:j+3]))
            mesh.Faces.AddFace(*ids)
    else:
        triangle=[]
        for line in data.decode('ascii',errors='strict').splitlines():
            parts=line.split()
            if parts and parts[0].lower()=='vertex':
                if len(parts)!=4:raise ValueError('Malformed ASCII STL vertex.')
                triangle.append(mesh.Vertices.Add(*[float(v) for v in parts[1:]]))
                if len(triangle)==3:mesh.Faces.AddFace(*triangle);triangle=[]
        if triangle:raise ValueError('Incomplete STL triangle.')
    return _finish(mesh)

def normalize_tool_mesh(mesh,tool_frame=None,unit_scale=1.0,scale=1.0):
    """Return a new mesh centred on the selected contact reference.

    Auto frame: origin=(bbox centre X, centre Y, min Z), X=+X, Y=-Y,
    Z=-Z. Mapping this plane to WorldXY puts the body in local -Z.
    The original mesh is never mutated. Scaling occurs around the new origin.
    A supplied frame overrides both the origin and orientation explicitly.
    """
    import Rhino.Geometry as rg
    unit_scale=float(unit_scale);scale=float(unwrap(scale))
    if not math.isfinite(unit_scale) or unit_scale<=0:raise ValueError('Unit scale must be positive and finite.')
    if not math.isfinite(scale) or not 0<scale<=1000:raise ValueError('Tool scale must be finite, positive and <=1000.')
    if not isinstance(mesh,rg.Mesh) or not mesh.IsValid or mesh.Faces.Count==0:
        raise ValueError('Tool mesh is empty or invalid.')
    source_bounds=mesh.GetBoundingBox(True)
    plane=unwrap(tool_frame)
    automatic=plane is None
    if automatic:
        centre=rg.Point3d((source_bounds.Min.X+source_bounds.Max.X)*0.5,
                          (source_bounds.Min.Y+source_bounds.Max.Y)*0.5,source_bounds.Min.Z)
        plane=rg.Plane(centre,rg.Vector3d.XAxis,-rg.Vector3d.YAxis)
    if not isinstance(plane,rg.Plane) or not plane.IsValid:
        raise ValueError('tool_frame must be a valid contact-reference Plane in source model coordinates.')
    normalized=mesh.DuplicateMesh()
    normalized.Transform(rg.Transform.PlaneToPlane(plane,rg.Plane.WorldXY))
    normalized.Transform(rg.Transform.Scale(rg.Point3d.Origin,unit_scale*scale))
    _finish(normalized)
    bounds=normalized.GetBoundingBox(True)
    if max(bounds.Diagonal.X,bounds.Diagonal.Y,bounds.Diagonal.Z)>1000:
        raise ValueError('Tool exceeds 1000 mm after units/scale. Check model units and scale.')
    reference=dict(mode='bbox_bottom_center' if automatic else 'explicit_tool_frame',
                   source_origin=[plane.Origin.X,plane.Origin.Y,plane.Origin.Z],
                   source_xaxis=[plane.XAxis.X,plane.XAxis.Y,plane.XAxis.Z],
                   source_yaxis=[plane.YAxis.X,plane.YAxis.Y,plane.YAxis.Z],
                   source_zaxis=[plane.ZAxis.X,plane.ZAxis.Y,plane.ZAxis.Z],
                   source_bounds=[[source_bounds.Min.X,source_bounds.Min.Y,source_bounds.Min.Z],
                                  [source_bounds.Max.X,source_bounds.Max.Y,source_bounds.Max.Z]],
                   normalized_bounds_mm=[[bounds.Min.X,bounds.Min.Y,bounds.Min.Z],
                                         [bounds.Max.X,bounds.Max.Y,bounds.Max.Z]],
                   positive_z_geometry=bool(bounds.Max.Z>1e-6),robot_tcp_calibrated=False)
    return normalized,reference

def load_tool(folder,tool_path=None,tool_geometry=None,tool_frame=None,scale=1.0):
    import Rhino
    import Rhino.Geometry as rg
    scale=float(unwrap(scale))
    if not math.isfinite(scale) or not 0<scale<=1000:raise ValueError('Tool scale must be finite, positive and <=1000.')
    project=os.path.abspath(os.path.join(folder,'..','..'))
    raw=unwrap(tool_path)
    raw=str(raw).strip().strip('"') if raw is not None else ''
    path=os.path.normpath(raw if os.path.isabs(raw) else os.path.join(project,raw or 'tools/end_effector.3dm'))
    default_path=os.path.normpath(os.path.join(project,'tools','end_effector.3dm'))
    geometry=list(tool_geometry or [])
    geometry=[unwrap(g) for g in geometry if unwrap(g) is not None]
    unit_scale=1.0;unit_note='Mesh coordinates assumed millimeters';placeholder=False
    if geometry:
        mesh=_mesh_geometries(geometry);source='connected Rhino geometry'
        if Rhino.RhinoDoc.ActiveDoc is not None:
            units=Rhino.RhinoDoc.ActiveDoc.ModelUnitSystem
            unit_scale=Rhino.RhinoMath.UnitScale(units,Rhino.UnitSystem.Millimeters)
            unit_note='Connected geometry: '+str(units)+' converted to millimeters'
    elif os.path.isfile(path):
        extension=os.path.splitext(path)[1].lower();source=path
        if extension=='.3dm':
            model=Rhino.FileIO.File3dm.Read(path)
            if model is None:raise ValueError('Could not read tool 3dm: '+path)
            geometry=[obj.Geometry for obj in model.Objects]
            mesh=_mesh_geometries(geometry)
            units=model.Settings.ModelUnitSystem
            if str(units) in ('None','None_','Unset'):
                unit_note='3dm has no defined units; assumed millimeters'
            else:
                unit_scale=Rhino.RhinoMath.UnitScale(units,Rhino.UnitSystem.Millimeters)
                unit_note='3dm units: '+str(units)+' converted to millimeters'
        elif extension=='.obj':mesh=_read_obj(path)
        elif extension=='.stl':mesh=_read_stl(path)
        else:raise ValueError('Tool file must be .3dm, .obj or .stl. Convert STEP/IGES to 3dm in Rhino first.')
    elif os.path.normcase(path)==os.path.normcase(default_path):
        mesh=demo_tool();source='DEMO hexagonal stamp / replace tools/end_effector.3dm';placeholder=True
        unit_note='Demo Z-up millimeters; source bottom Z=0, source body Z=0..12'
    else:raise ValueError('Tool file not found: '+path)
    mesh,reference=normalize_tool_mesh(mesh,tool_frame,unit_scale,scale)
    origin=reference['source_origin']
    reference_note=('AUTO bottom centre / 자동 바닥 중심: bbox centre X/Y, minimum Z (Z-up source).'
                    if reference['mode']=='bbox_bottom_center' else
                    'MANUAL tool_frame / 수동 접촉 기준: supplied origin and axes override automatic centring.')
    report=('TOOL / '+source+'\n'+unit_note+'\n'
        +('Scale: %.4g; closed mesh: %s; faces: %d.\n'%(scale,mesh.IsClosed,mesh.Faces.Count))
        +reference_note+'\n'
        +('Source reference / 파일 기준점: (%.4g, %.4g, %.4g).\n'%tuple(origin))
        +
        'Local origin = contact reference; local +Z = pressing direction, body normally in -Z.\n'
        '선택된 도구 기준점이 스탬프 기준점에 놓이며, 회전·기울기도 이 기준점 중심입니다.\n'
        'File models are assumed Z-up. Use tool_frame to override another source orientation.\n'
        'Recompute after replacing the file. Model centring is NOT robot TCP calibration.')
    if reference['positive_z_geometry']:
        report+='\nCHECK: geometry extends into local +Z. Verify the supplied manual contact frame.\n확인: 도구가 기준점보다 침투 방향에 있습니다. 수동 tool_frame을 확인하세요.'
    return ToolSpec(dict(mesh=mesh,source=source,placeholder=placeholder,closed=bool(mesh.IsClosed),
                        scale=scale,unit_scale=unit_scale,contact_reference=reference,report=report))

def posed_mesh(tool,frame):
    import Rhino.Geometry as rg
    from compas_rhino.conversions import frame_to_rhino_plane
    data=unwrap(tool);mesh=data['mesh'].DuplicateMesh()
    plane=frame if isinstance(frame,rg.Plane) else frame_to_rhino_plane(frame)
    mesh.Transform(rg.Transform.PlaneToPlane(rg.Plane.WorldXY,plane))
    return mesh
