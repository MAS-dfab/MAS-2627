"""Two stamp contacts on one physical assembly, with explicit reference planes.

File geometry is never independently centred. Source file axes are retained,
units are converted to mm, and one scale is applied about the mounting plane.
Both contact frames must be supplied in the assembly file's coordinates/units.
Their +Z is the forward pressing direction. No axis is guessed or flipped.
Model contact transforms are not calibrated robot flange TCPs.
"""
import os,math

_MODEL_CACHE={}
_MESH_CACHE={}

def _file_key(path):
    stat=os.stat(path)
    return (os.path.normcase(os.path.realpath(path)),stat.st_mtime_ns,stat.st_size)

def _read_3dm(path):
    import Rhino
    key=_file_key(path)
    if key not in _MODEL_CACHE:
        model=Rhino.FileIO.File3dm.Read(path)
        if model is None:raise ValueError('Could not read assembly file: '+path)
        if len(_MODEL_CACHE)>=12:_MODEL_CACHE.clear()
        _MODEL_CACHE[key]=model
    return _MODEL_CACHE[key]

class ToolAssemblySpec:
    def __init__(self,payload):self.payload=dict(payload)
    def __repr__(self):return 'Stamp assembly / '+self.payload.get('mode','unknown')

def unwrap(value):
    value=value.Value if hasattr(value,'Value') else value
    return value.payload if hasattr(value,'payload') else value

def _finite(value,name):
    value=float(unwrap(value))
    if not math.isfinite(value):raise ValueError(name+' must be finite.')
    return value

def _path_text(value):
    value=unwrap(value)
    if value is None:return ''
    if isinstance(value,(list,tuple)):
        if len(value)==0:return ''
        if len(value)!=1:raise ValueError('Each assembly path needs exactly one file.')
        value=unwrap(value[0])
    return str(value).strip().strip('"').strip()

def resolve_tool_path(folder,value):
    """Relative names resolve inside project/tools; tools/foo also stays valid."""
    text=_path_text(value)
    if not text:return ''
    text=text.replace('/',os.sep).replace('\\',os.sep)
    project=os.path.realpath(os.path.abspath(folder))
    if os.path.isabs(text):return os.path.normpath(text)
    if text.split(os.sep)[0].lower()=='tools':return os.path.normpath(os.path.join(project,text))
    return os.path.normpath(os.path.join(project,'tools',text))

def _plane(value,name):
    import Rhino.Geometry as rg
    value=unwrap(value)
    if not isinstance(value,rg.Plane) or not value.IsValid:
        raise ValueError(name+' needs an explicit valid Plane in assembly-file coordinates.')
    p=rg.Plane(value)
    values=[p.Origin.X,p.Origin.Y,p.Origin.Z]
    axes=(p.XAxis,p.YAxis,p.ZAxis)
    values.extend(v for a in axes for v in (a.X,a.Y,a.Z))
    if not all(math.isfinite(float(v)) for v in values):raise ValueError(name+' contains a non-finite coordinate.')
    def dot(a,b):return a.X*b.X+a.Y*b.Y+a.Z*b.Z
    if any(abs(a.Length-1.0)>1e-6 for a in axes) or any(abs(dot(a,b))>1e-6 for a,b in ((axes[0],axes[1]),(axes[0],axes[2]),(axes[1],axes[2]))):
        raise ValueError(name+' must have unit, perpendicular axes.')
    if dot(rg.Vector3d.CrossProduct(p.XAxis,p.YAxis),p.ZAxis)<1-1e-6:
        raise ValueError(name+' must be a right-handed plane.')
    return p

def _mesh_copy(mesh,name):
    import Rhino.Geometry as rg
    mesh=unwrap(mesh)
    if not isinstance(mesh,rg.Mesh) or not mesh.IsValid or mesh.Faces.Count==0:
        raise ValueError(name+' must contain a valid nonempty Mesh.')
    result=mesh.DuplicateMesh()
    if not all(math.isfinite(float(v)) for p in result.Vertices for v in (p.X,p.Y,p.Z)):
        raise ValueError(name+' contains a non-finite vertex.')
    return result

def _bounds(mesh):
    b=mesh.GetBoundingBox(True)
    return [[b.Min.X,b.Min.Y,b.Min.Z],[b.Max.X,b.Max.Y,b.Max.Z]]

def _radius(mesh):
    return max(math.sqrt(float(p.X)**2+float(p.Y)**2+float(p.Z)**2) for p in mesh.Vertices)

def _plane_data(plane):
    return [[plane.Origin.X,plane.Origin.Y,plane.Origin.Z],
            [plane.XAxis.X,plane.XAxis.Y,plane.XAxis.Z],
            [plane.YAxis.X,plane.YAxis.Y,plane.YAxis.Z]]

def _source_plane_mm(plane,unit_scale):
    import Rhino.Geometry as rg
    result=rg.Plane(rg.Point3d(plane.Origin.X*unit_scale,plane.Origin.Y*unit_scale,plane.Origin.Z*unit_scale),plane.XAxis,plane.YAxis)
    return _plane(result,'unit-converted reference plane')

def _transform_mesh(mesh,transform,name):
    """Fail explicitly if units or placement make Rhino's mesh invalid."""
    if not mesh.Transform(transform) or not mesh.IsValid:
        raise ValueError(name+' could not be transformed into valid assembly coordinates; check units and scale.')
    if not all(math.isfinite(float(v)) for p in mesh.Vertices for v in (p.X,p.Y,p.Z)):
        raise ValueError(name+' transformed to a non-finite coordinate; check units and scale.')
    return mesh

def _transform_plane(plane,transform,name):
    if not plane.Transform(transform):raise ValueError(name+' reference transform failed; check units and scale.')
    return _plane(plane,name)

def _tool_file_objects(model,path):
    """Visible physical geometry only; preserve each object's source coordinates.

    Saved Rhino design files may contain hidden alternatives and construction
    curves. Layer visibility includes every ancestor, not only the child layer.
    Unsupported visible 3D types fail explicitly instead of disappearing.
    """
    import Rhino.Geometry as rg
    layers={str(layer.Id):layer for layer in model.Layers}
    by_index={layer.Index:layer for layer in model.Layers}
    solids=(rg.Mesh,rg.Brep,rg.Surface,rg.Extrusion)
    guides=(rg.Curve,rg.Point,rg.PointCloud,rg.AnnotationBase,rg.TextDot,rg.ClippingPlaneSurface)
    accepted=[];hidden=0;construction=0
    for obj in model.Objects:
        layer=by_index.get(obj.Attributes.LayerIndex)
        visible=str(obj.Attributes.Mode) not in ('Hidden','InstanceDefinitionObject')
        seen=set()
        while layer is not None:
            key=str(layer.Id)
            if key in seen:raise ValueError('Cyclic layer hierarchy in '+path)
            seen.add(key)
            if not layer.IsVisible:visible=False
            layer=layers.get(str(layer.ParentLayerId))
        if not visible:
            hidden+=1;continue
        geometry=obj.Geometry
        # Clipping planes are Surface subclasses but are display helpers.
        if isinstance(geometry,guides):construction+=1;continue
        if isinstance(geometry,solids):accepted.append(obj);continue
        raise ValueError('Unsupported visible tool object %s in %s (object %s). Convert it to Mesh/Brep; expand blocks before export.'%(geometry.GetType().Name,os.path.basename(path),obj.Id))
    if not accepted:
        raise ValueError('No visible Mesh/Brep/Surface/Extrusion tool geometry in %s; %d hidden and %d construction objects excluded.'%(os.path.basename(path),hidden,construction))
    return accepted,{'physical':len(accepted),'hidden':hidden,'construction':construction}


def _read_mesh_file_uncached(path):
    import Rhino
    from stamp_tool_v11 import _mesh_geometries,_read_obj,_read_stl
    if not os.path.isfile(path):raise ValueError('Assembly file not found: '+path)
    ext=os.path.splitext(path)[1].lower()
    factor=1.0
    if ext=='.3dm':
        model=_read_3dm(path)
        if model is None:raise ValueError('Could not read assembly file: '+path)
        objects,counts=_tool_file_objects(model,path)
        mesh=_mesh_geometries([obj.Geometry for obj in objects])
        units=model.Settings.ModelUnitSystem
        if str(units) in ('None','None_','Unset'):
            note='3dm units unset: assumed millimetres; verify file units.'
        else:
            factor=float(Rhino.RhinoMath.UnitScale(units,Rhino.UnitSystem.Millimeters))
            note='3dm '+str(units)+' converted to millimetres.'
        note+=' Visible 3D: %(physical)d; excluded hidden: %(hidden)d; construction: %(construction)d.'%counts
    elif ext=='.obj':mesh=_read_obj(path);note='OBJ coordinates assumed millimetres.'
    elif ext=='.stl':mesh=_read_stl(path);note='STL coordinates assumed millimetres.'
    else:raise ValueError('Assembly files must be .3dm, .obj or .stl.')
    if not math.isfinite(factor) or factor<=0:raise ValueError('Could not establish a positive unit scale for '+path)
    return mesh,factor,note


def _read_mesh_file(path):
    """Mesh unchanged files once; callers copy before transforming geometry."""
    if not os.path.isfile(path):raise ValueError('Assembly file not found: '+path)
    key=_file_key(path)
    if key not in _MESH_CACHE:
        if len(_MESH_CACHE)>=12:_MESH_CACHE.clear()
        _MESH_CACHE[key]=_read_mesh_file_uncached(path)
    return _MESH_CACHE[key]

def build_assembly(assembly_mesh,stamp1_mesh,stamp2_mesh,mount_plane,contact1_plane,contact2_plane,
                   scale=1.0,unit_scales=(1.0,1.0,1.0),sources=None,unit_notes=None):
    """Build a dual payload from raw meshes; also usable by native unit tests.

    unit_scales convert each mesh's own coordinates to the same physical mm
    space. Plane origins use unit_scales[0], i.e. assembly-file source units.
    The meshes must already occupy their physical relative positions.
    """
    import Rhino.Geometry as rg
    scale=_finite(scale,'scale')
    if not 0<scale<=1000:raise ValueError('Assembly scale must be >0 and <=1000.')
    factors=[_finite(v,'file unit scale') for v in unit_scales]
    if len(factors)!=3 or any(v<=0 for v in factors):raise ValueError('Provide three positive file-to-mm unit scales.')
    mount_raw=_plane(mount_plane,'mount_plane')
    contacts_raw=[_plane(contact1_plane,'contact1_plane'),_plane(contact2_plane,'contact2_plane')]
    mount=_source_plane_mm(mount_raw,factors[0])
    contacts=[_source_plane_mm(p,factors[0]) for p in contacts_raw]
    if contacts[0].Origin.DistanceTo(contacts[1].Origin)*scale<=1e-6:
        raise ValueError('Stamp 1 and Stamp 2 contact points must be distinct; do not reuse one contact plane.')
    names=('assembly','stamp 1','stamp 2')
    meshes=[_mesh_copy(m,n) for m,n in zip((assembly_mesh,stamp1_mesh,stamp2_mesh),names)]
    paths=list(sources or ('assembly geometry','stamp 1 geometry','stamp 2 geometry'))
    notes=list(unit_notes or ('mesh coordinates supplied with explicit unit scale',)*3)
    if len(paths)!=3 or len(notes)!=3:
        raise ValueError('Assembly source metadata must describe exactly three files.')
    # Convert complete source positions to mm before scaling about the mount.
    scale_about_mount=rg.Transform.Scale(mount.Origin,scale)
    for mesh,factor,name in zip(meshes,factors,names):
        _transform_mesh(mesh,rg.Transform.Scale(rg.Point3d.Origin,factor),name)
        _transform_mesh(mesh,scale_about_mount,name)
    contacts=[_transform_plane(p,scale_about_mount,'scaled contact plane') for p in contacts]
    assembly_bounds=meshes[0].GetBoundingBox(True)
    tolerance=max(0.01,assembly_bounds.Diagonal.Length*1e-6)
    for name,mesh in zip(names[1:],meshes[1:]):
        b=mesh.GetBoundingBox(True)
        if any(getattr(b.Min,k)<getattr(assembly_bounds.Min,k)-tolerance or getattr(b.Max,k)>getattr(assembly_bounds.Max,k)+tolerance for k in ('X','Y','Z')):
            raise ValueError(name+' lies outside the full assembly bounds. Export all files in the same assembly coordinates; do not centre each stamp separately.')
    mount_transform=rg.Transform.PlaneToPlane(mount,rg.Plane.WorldXY)
    mount_mesh=_transform_mesh(meshes[0].DuplicateMesh(),mount_transform,'mount geometry')
    radius_mount=_radius(mount_mesh)
    tools={};warnings=[]
    for index,contact in enumerate(contacts):
        tool_id=index+1
        transform=rg.Transform.PlaneToPlane(contact,rg.Plane.WorldXY)
        full=_transform_mesh(meshes[0].DuplicateMesh(),transform,'full contact geometry')
        active=_transform_mesh(meshes[tool_id].DuplicateMesh(),transform,'active stamp geometry')
        inactive=_transform_mesh(meshes[2 if tool_id==1 else 1].DuplicateMesh(),transform,'inactive stamp geometry')
        model_contact=_transform_plane(rg.Plane(contact),mount_transform,'contact in mount')
        tcp=_plane_data(model_contact)
        active_bounds=active.GetBoundingBox(True);inactive_bounds=inactive.GetBoundingBox(True)
        active_ahead=active_bounds.Max.Z>1e-5
        inactive_ahead=inactive_bounds.Max.Z>1e-5
        active_contains_origin=all(getattr(active_bounds.Min,k)<=1e-5 and getattr(active_bounds.Max,k)>=-1e-5 for k in ('X','Y','Z'))
        if active_ahead:warnings.append('Stamp %d active geometry extends in front of its contact plane (+Z); verify its reference/normal.'%tool_id)
        if not active_contains_origin:warnings.append('Stamp %d contact origin is outside its active geometry bounds; verify registration.'%tool_id)
        if inactive_ahead:warnings.append('Stamp %d selected: the inactive stamp extends ahead of the active contact plane; collision review is required.'%tool_id)
        contact_report=('STAMP %d / explicit assembly contact\nWhole assembly stays in its physical relative position.\n'
                        'Contact +Z = pressing direction. Model mount transform is NOT calibrated robot TCP.'%tool_id)
        tools[tool_id]=dict(mesh=full,active_mesh=active,inactive_mesh=inactive,
            source=paths[0]+' / Stamp '+str(tool_id),active_source=paths[tool_id],
            inactive_source=paths[2 if tool_id==1 else 1],placeholder=False,
            closed=bool(full.IsClosed),scale=scale,unit_scale=factors[0],tool_id=tool_id,
            tcp_model=tcp,tcp_offset_radius_mm=math.sqrt(sum(v*v for v in tcp[0])),
            full_radius_mm=_radius(full),calibrated=False,robot_tcp_calibrated=False,
            contact_reference=dict(mode='explicit_assembly_contact',tool_id=tool_id,
                source_plane=_plane_data(contacts_raw[index]),mount_coordinates_mm=tcp,
                normalized_bounds_mm=_bounds(full),active_bounds_mm=_bounds(active),inactive_bounds_mm=_bounds(inactive),
                active_extends_into_positive_z=bool(active_ahead),inactive_extends_into_positive_z=bool(inactive_ahead),
                active_origin_within_bounds=bool(active_contains_origin),robot_tcp_calibrated=False),
            report=contact_report)
    metadata=dict(mode='dual_assembly',files=paths,file_to_mm_scales=factors,file_unit_notes=notes,
                  scale_about_mount=scale,mount_plane_source=_plane_data(mount_raw),
                  contact_planes_source=[_plane_data(p) for p in contacts_raw],
                  contact_frames_mount_mm={i:tools[i]['tcp_model'] for i in (1,2)},
                  mount_radius_mm=radius_mount,registration_check='bounding_boxes_only',
                  registration_verified=False,calibrated=False)
    report=('DUAL STAMP ASSEMBLY / 두 스탬프 어셈블리\n'
            'Stamp 1 and Stamp 2 available / 스탬프 1·2 사용 가능\n'
            'Three files keep their original relative positions; no independent bottom centring.\n'
            '세 파일의 실제 상대 위치 유지 / 각 스탬프를 따로 중앙 정렬하지 않습니다.\n'
            'Scale %.4g about mount; mount radius %.3f mm.\n'
            'Contact planes use assembly-file coordinates and units; +Z points into the press.\n'
            '접촉 plane은 어셈블리 파일 좌표·단위 기준이며 +Z가 누르는 방향입니다.\n'
            'Part registration check uses bounding boxes only; inspect all three exports together.\n'
            '부품 위치 검사는 경계 상자만 확인하므로 세 파일이 실제로 일치하는지 확인하세요.\n'
            'Model placement only: actual robot flange/TCP calibration is still required.'%(scale,radius_mount))
    if warnings:report+='\n'+'\n'.join(warnings)
    return ToolAssemblySpec(dict(tools=tools,available_tool_ids=[1,2],mode='dual_assembly',
        mesh=tools[1]['mesh'],mount_mesh=mount_mesh,mount_radius_mm=radius_mount,
        source=paths[0],placeholder=False,closed=bool(meshes[0].IsClosed),scale=scale,
        calibrated=False,robot_tcp_calibrated=False,report=report,warnings=warnings,review_metadata=metadata))

def single_legacy(legacy_tool):
    """Keep the existing normalized/scaled tool exactly as supplied, only ID 1."""
    import Rhino.Geometry as rg
    legacy=unwrap(legacy_tool)
    if not isinstance(legacy,dict) or not isinstance(legacy.get('mesh'),rg.Mesh):
        raise ValueError('Connect the existing Tool Loader output for single-stamp mode.')
    if not legacy['mesh'].IsValid or legacy['mesh'].Faces.Count==0:raise ValueError('Legacy tool mesh is empty or invalid.')
    tool=dict(legacy)
    tool.update(tool_id=1,active_mesh=legacy['mesh'],inactive_mesh=None,tcp_model=None,
                tcp_offset_radius_mm=0.0,full_radius_mm=_radius(legacy['mesh']),
                calibrated=False,robot_tcp_calibrated=False)
    report=('SINGLE STAMP / 기존 단일 스탬프\nStamp 1 = existing tool, unchanged scale/reference.\n'
            '스탬프 1은 기존 도구와 동일하며 크기·기준점을 다시 바꾸지 않습니다.\n'
            'Stamp 2 UNAVAILABLE / 스탬프 2 미설정\n'
            'For two stamps provide all three files and Mount/Contact 1/Contact 2 planes.\n'
            '두 스탬프 사용 시 어셈블리·스탬프1·스탬프2 파일과 기준 plane 3개를 모두 연결하세요.')
    return ToolAssemblySpec(dict(tools={1:tool},available_tool_ids=[1],mode='single_legacy',
        mesh=legacy['mesh'],mount_mesh=None,mount_radius_mm=None,
        source=legacy.get('source','existing tool'),placeholder=legacy.get('placeholder',False),
        closed=bool(legacy['mesh'].IsClosed),scale=legacy.get('scale',1.0),
        calibrated=False,robot_tcp_calibrated=False,report=report,warnings=[],
        review_metadata=dict(mode='single_legacy',stamp_2='unavailable',calibrated=False)))

def load_assembly(folder,legacy_tool=None,assembly_path=None,stamp1_path=None,stamp2_path=None,
                  mount_plane=None,contact1_plane=None,contact2_plane=None,scale=1.0):
    paths=[_path_text(v) for v in (assembly_path,stamp1_path,stamp2_path)]
    planes=[unwrap(v) for v in (mount_plane,contact1_plane,contact2_plane)]
    if not any(paths) and not any(p is not None for p in planes):
        # The existing loader has already applied its scale. Never apply it twice.
        return single_legacy(legacy_tool)
    missing=[name for name,p in zip(('assembly_path','stamp1_path','stamp2_path'),paths) if not p]
    missing.extend(name for name,p in zip(('mount_plane','contact1_plane','contact2_plane'),planes) if p is None)
    if missing:raise ValueError('Incomplete dual-stamp setup. Missing: '+', '.join(missing)+'. No substitute Stamp 2 was created.')
    fullpaths=[resolve_tool_path(folder,p) for p in paths]
    loaded=[_read_mesh_file(path) for path in fullpaths]
    return build_assembly(loaded[0][0],loaded[1][0],loaded[2][0],*planes,
                          scale=scale,unit_scales=[v[1] for v in loaded],sources=fullpaths,unit_notes=[v[2] for v in loaded])
