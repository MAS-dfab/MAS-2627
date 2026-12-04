"""Load interchangeable stamp geometry. Contact frame is explicit; no robot I/O."""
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
    """Closed six-sided stamp: contact face Z=0, body above it in local -Z."""
    import Rhino.Geometry as rg
    mesh=rg.Mesh()
    for z in (-height,0.):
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

def load_tool(folder,tool_path=None,tool_geometry=None,tool_frame=None,scale=1.0):
    import Rhino
    import Rhino.Geometry as rg
    scale=float(unwrap(scale))
    if not math.isfinite(scale) or not 0<scale<=1000:raise ValueError('Tool scale must be finite, positive and <=1000.')
    project=os.path.realpath(os.path.abspath(folder))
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
        unit_note='Demo millimeters; contact face at local Z=0, body local Z=-12..0'
    else:raise ValueError('Tool file not found: '+path)
    plane=unwrap(tool_frame)
    if plane is None:plane=rg.Plane.WorldXY
    if not isinstance(plane,rg.Plane) or not plane.IsValid:raise ValueError('tool_frame must be a valid contact/TCP plane in the original model coordinates.')
    # Express the model relative to the provided contact frame BEFORE converting units.
    mesh.Transform(rg.Transform.PlaneToPlane(plane,rg.Plane.WorldXY))
    mesh.Transform(rg.Transform.Scale(rg.Point3d.Origin,unit_scale*scale));_finish(mesh)
    bounds=mesh.GetBoundingBox(True)
    if max(bounds.Diagonal.X,bounds.Diagonal.Y,bounds.Diagonal.Z)>1000:
        raise ValueError('Tool exceeds 1000 mm after units/scale. Check model units and scale.')
    report=('TOOL / '+source+'\n'+unit_note+'\n'
        'Scale: %.4g; closed mesh: %s; faces: %d.\n'
        'tool_frame is the contact reference; default WorldXY means model origin. No automatic TCP guess.\n'
        'Local +Z = penetration direction; tool body normally lies in local -Z.\n'
        'Recompute after replacing the file. Preview geometry does not calibrate the robot TCP.'
        %(scale,mesh.IsClosed,mesh.Faces.Count))
    return ToolSpec(dict(mesh=mesh,source=source,placeholder=placeholder,closed=bool(mesh.IsClosed),
                        scale=scale,unit_scale=unit_scale,report=report))

def posed_mesh(tool,frame):
    import Rhino.Geometry as rg
    from compas_rhino.conversions import frame_to_rhino_plane
    data=unwrap(tool);mesh=data['mesh'].DuplicateMesh()
    plane=frame if isinstance(frame,rg.Plane) else frame_to_rhino_plane(frame)
    mesh.Transform(rg.Transform.PlaneToPlane(rg.Plane.WorldXY,plane))
    return mesh
