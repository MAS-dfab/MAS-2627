"""One genuine stamp plus its entire support; model references, not robot TCPs.

Assembly objects must be explicitly tagged SUPPORT/* or STAMP/1/*.
External stamp1 replaces the declared head; no inactive or phantom heads exist.
"""
import os,sys,math,json,hashlib,importlib.util
_ASSEMBLY_CACHE={}
HELPERS=('stamp_assembly_single','stamp_assembly_v13','stamp_assembly_v15','stamp_tool_v11')

def _local(name):
    folder=os.path.dirname(os.path.realpath(__file__));path=os.path.join(folder,name+'.py')
    if not os.path.isfile(path):raise ValueError('Required local helper missing: '+path)
    while folder in sys.path:sys.path.remove(folder)
    sys.path.insert(0,folder)
    source=open(path,'rb').read();digest=hashlib.sha256(source).hexdigest()
    old=sys.modules.get(name)
    if (old is not None and os.path.normcase(os.path.realpath(getattr(old,'__file__','')))==os.path.normcase(path)
            and getattr(old,'_single_helper_digest',None)==digest):return old
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    try:exec(compile(source,path,'exec'),module.__dict__);module._single_helper_digest=digest
    except Exception:
        if sys.modules.get(name) is module:del sys.modules[name]
        raise
    return module

def _join(meshes):
    import Rhino.Geometry as rg
    result=rg.Mesh()
    for mesh in meshes:result.Append(mesh)
    result.Normals.ComputeNormals();result.Compact()
    if not result.IsValid or result.Faces.Count==0:raise ValueError('Single assembly mesh is empty/invalid')
    return result

def _stored_plane(model,name,base):
    import Rhino.Geometry as rg
    values=[]
    for obj in model.Objects:
        raw=obj.Attributes.GetUserString(name)
        if raw and raw not in values:values.append(raw)
    if len(values)!=1:raise ValueError(name+' input missing; assembly has no unique stored reference')
    data=json.loads(values[0])
    if len(data)!=3 or any(len(row)!=3 for row in data):raise ValueError('Invalid stored '+name)
    return base._plane(rg.Plane(rg.Point3d(*data[0]),rg.Vector3d(*data[1]),rg.Vector3d(*data[2])),name)

def _support_from_file(path,base):
    if not path.lower().endswith('.3dm'):raise ValueError('Single assembly requires a tagged .3dm file')
    model=base._read_3dm(path);objects,counts=base._tool_file_objects(model,path)
    supports=[];head_count=0
    for obj in objects:
        name=(obj.Attributes.Name or '').upper()
        if name.startswith('SUPPORT/'):supports.append(obj.Geometry)
        elif name=='STAMP/1' or name.startswith('STAMP/1/'):head_count+=1
        else:raise ValueError('Every assembly object must be SUPPORT/* or STAMP/1/*; unexpected: '+name)
    if not supports or not head_count:raise ValueError('Single assembly must contain support and exactly one declared head ID (STAMP/1)')
    return _local('stamp_tool_v11')._mesh_geometries(supports),model,counts

def build_assembly(assembly_mesh,stamp1_mesh,support_mesh,mount_plane,contact1_plane,
                   scale=1.,unit_scales=(1.,1.),sources=None,unit_notes=None,auto_centres=True):
    import Rhino.Geometry as rg
    base=_local('stamp_assembly_v13');auto=_local('stamp_assembly_v15')
    scale=auto._finite(base.unwrap(scale),'scale')
    if not 0<scale<=1000:raise ValueError('Assembly scale must be >0 and <=1000')
    enabled=base.unwrap(auto_centres)
    if not isinstance(enabled,bool):raise ValueError('auto_centres must be Boolean')
    factors=[auto._finite(v,'file-to-mm scale') for v in unit_scales]
    if len(factors)!=2 or any(v<=0 for v in factors):raise ValueError('Two positive file unit scales are required')
    paths=list(sources or ['assembly geometry','stamp 1 geometry']);notes=list(unit_notes or ['explicit unit scale']*2)
    if len(paths)!=2 or len(notes)!=2:raise ValueError('Single assembly metadata needs exactly two files')
    mount_raw=base._plane(mount_plane,'mount_plane');input_contact=base._plane(contact1_plane,'contact1_plane')
    full=base._mesh_copy(assembly_mesh,'full assembly');active=base._mesh_copy(stamp1_mesh,'active stamp')
    support=base._mesh_copy(support_mesh,'complete tagged support')
    automatic=[]
    if enabled:
        vertices=auto.vertices_in_assembly_units(active.Vertices,factors[1],factors[0])
        centre,bounds=auto.compute_bottom_center(vertices,input_contact.XAxis,input_contact.YAxis)
        contact_raw=rg.Plane(rg.Point3d(*centre),input_contact.XAxis,input_contact.YAxis)
        automatic=[dict(tool_id=1,source_input_plane=base._plane_data(input_contact),
            resolved_source_plane=base._plane_data(contact_raw),bbox_bounds_source_units=bounds)]
    else:contact_raw=rg.Plane(input_contact)
    mount=base._source_plane_mm(mount_raw,factors[0]);contact=base._source_plane_mm(contact_raw,factors[0])
    scaling=rg.Transform.Scale(mount.Origin,scale)
    for mesh,factor in ((full,factors[0]),(active,factors[1]),(support,factors[0])):
        base._transform_mesh(mesh,rg.Transform.Scale(rg.Point3d.Origin,factor),'file units')
        base._transform_mesh(mesh,scaling,'uniform mount scale')
    contact=base._transform_plane(contact,scaling,'scaled contact')
    mount_transform=rg.Transform.PlaneToPlane(mount,rg.Plane.WorldXY)
    contact_transform=rg.Transform.PlaneToPlane(contact,rg.Plane.WorldXY)
    mount_mesh=base._transform_mesh(full.DuplicateMesh(),mount_transform,'mount mesh')
    for mesh in (full,active,support):base._transform_mesh(mesh,contact_transform,'contact geometry')
    tcp=base._plane_data(base._transform_plane(rg.Plane(contact),mount_transform,'contact in model mount'))
    radius=base._radius(mount_mesh);warnings=[]
    if active.GetBoundingBox(True).Max.Z>1e-4:warnings.append('Stamp extends ahead of contact reference; check its explicit pressing axes.')
    if not all(mesh.IsClosed for mesh in (full,active,support)):
        warnings.append('One or more meshes are open; inspect imported geometry before relying on imprint preview.')
    reference=dict(mode='auto_bbox_bottom_existing_axes' if enabled else 'explicit_assembly_contact',tool_id=1,
        source_plane=base._plane_data(contact_raw),source_input_plane=base._plane_data(input_contact),
        mount_coordinates_mm=tcp,normalized_bounds_mm=base._bounds(full),active_bounds_mm=base._bounds(active),
        inactive_bounds_mm=None,support_bounds_mm=base._bounds(support),robot_tcp_calibrated=False)
    tool=dict(mesh=full,active_mesh=active,inactive_mesh=None,support_mesh=support,noncontact_mesh=support,
        noncontact_coverage_complete=True,noncontact_coverage_verified=True,
        source=paths[0]+' / Stamp 1',active_source=paths[1],inactive_source=[],placeholder=False,
        closed=bool(full.IsClosed),scale=scale,unit_scale=factors[0],tool_id=1,tcp_model=tcp,
        tcp_offset_radius_mm=math.sqrt(sum(v*v for v in tcp[0])),full_radius_mm=base._radius(full),
        calibrated=False,robot_tcp_calibrated=False,contact_reference=reference,
        report='One physical stamp + complete tagged support; model reference only')
    metadata=dict(mode='single_assembly',files=paths,file_to_mm_scales=factors,file_unit_notes=notes,
        scale_about_mount=scale,mount_plane_source=base._plane_data(mount_raw),
        contact_planes_source=[base._plane_data(contact_raw)],contact_frames_mount_mm={1:tcp},mount_radius_mm=radius,
        registration_check='tagged support rebuilt with current external stamp in common source coordinates',
        registration_verified=False,calibrated=False,support_classification='complete declared SUPPORT/* parts; only STAMP/1 allowed',
        noncontact_coverage_complete=True,assembly_head_update='verified tagged support + current external stamp 1',
        auto_contact_centres=dict(enabled=enabled,method='oriented_bbox_bottom_center',
            bottom='X/Y midpoints, MAX contact-Z; +Z is pressing direction',contacts=automatic,
            contact_axes='unchanged explicit directions',mount='unchanged explicit reference',robot_tcp_calibrated=False))
    report=('SINGLE STAMP / 단일 스탬프\nOne real head and complete support; no other branches. / 실제 헤드 1개와 지지부 전체.\n'
        'Contact origin = pressing-bottom bbox centre; axes stay explicit. / 바닥 바운딩박스 중심, 입력 방향 유지.\n'
        'Approximate test support/connector, not fabrication geometry or calibrated robot TCP. / 임시 지지·결합부, 제작·실측 보정 아님.\n'
        'Scale %.4g; model mount radius %.3f mm.'%(scale,radius))
    if warnings:report+='\n'+'\n'.join(warnings)
    return base.ToolAssemblySpec(dict(mode='single_assembly',tools={1:tool},available_tool_ids=[1],
        mesh=full,mount_mesh=mount_mesh,mount_radius_mm=radius,source=paths[0],scale=scale,
        placeholder=False,closed=bool(full.IsClosed),calibrated=False,robot_tcp_calibrated=False,
        report=report,warnings=warnings,review_metadata=metadata,auto_contacts_source_planes=[base._plane_data(contact_raw)]))

def load_assembly(folder,assembly_path=None,stamp1_path=None,mount_plane=None,contact1_plane=None,scale=1.,auto_centres=True):
    import Rhino.Geometry as rg
    base=_local('stamp_assembly_v13');_local('stamp_tool_v11')
    paths=[base._path_text(v) for v in (assembly_path,stamp1_path)]
    if not all(paths):raise ValueError('Both assembly_path and stamp1_path are required')
    fullpaths=[base.resolve_tool_path(folder,p) for p in paths]
    support,model,counts=_support_from_file(fullpaths[0],base)
    planes=[base.unwrap(mount_plane),base.unwrap(contact1_plane)]
    planes=[base._plane(p,n) if p is not None else _stored_plane(model,key,base)
            for p,n,key in zip(planes,('mount_plane','contact1_plane'),('SingleStampMount','SingleStampContact1'))]
    enabled=base.unwrap(auto_centres)
    if not isinstance(enabled,bool):raise ValueError('auto_centres must be Boolean')
    source_keys=[base._file_key(p) for p in fullpaths]
    helper_keys=[['src/ref_python/'+name+'.py',base._file_key(os.path.join(os.path.dirname(__file__),name+'.py'))] for name in HELPERS]
    plane_rows=tuple(tuple(tuple(row) for row in base._plane_data(p)) for p in planes)
    cache_key=(tuple(source_keys),plane_rows,float(base.unwrap(scale)),enabled,tuple((name,key) for name,key in helper_keys))
    if cache_key in _ASSEMBLY_CACHE:return _ASSEMBLY_CACHE[cache_key]
    loaded=[base._read_mesh_file(p) for p in fullpaths]
    replacement=loaded[1][0].DuplicateMesh()
    base._transform_mesh(replacement,rg.Transform.Scale(rg.Point3d.Origin,loaded[1][1]/loaded[0][1]),'stamp to assembly units')
    # The external stamp REPLACES the assembly's STAMP/1 mesh. This guarantees
    # every current geometric part is active or support, without stale heads.
    full=_join([support,replacement])
    result=build_assembly(full,loaded[1][0],support,planes[0],planes[1],scale=scale,
        unit_scales=[v[1] for v in loaded],sources=fullpaths,unit_notes=[v[2] for v in loaded],auto_centres=enabled)
    result.payload.update(export_source_file_keys=source_keys,export_helper_file_keys=helper_keys,
        geometry_signature=hashlib.sha256(repr(cache_key).encode('utf8')).hexdigest())
    if len(_ASSEMBLY_CACHE)>=4:_ASSEMBLY_CACHE.clear()
    _ASSEMBLY_CACHE[cache_key]=result
    return result
