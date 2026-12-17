"""Four contacts on one rigid assembly, in common source coordinates.

Automatic origins use each stamp's oriented bounding-box pressing bottom.
Contact axes and Mount are explicit model references, not robot calibration.
"""
import os, sys, math, hashlib, importlib.util

_ASSEMBLY_CACHE={}


def _local(name):
    folder=os.path.dirname(os.path.realpath(__file__))
    path=os.path.join(folder,name+'.py')
    if not os.path.isfile(path):raise ValueError('Required local helper missing: '+path)
    while folder in sys.path:sys.path.remove(folder)
    sys.path.insert(0,folder)
    source=open(path,'rb').read();digest=hashlib.sha256(source).hexdigest()
    previous=sys.modules.get(name)
    if (previous is not None and os.path.normcase(os.path.realpath(getattr(previous,'__file__','')))==os.path.normcase(path)
            and getattr(previous,'_v16_digest',None)==digest):return previous
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    try:exec(compile(source,path,'exec'),module.__dict__);module._v16_digest=digest
    except Exception:
        if sys.modules.get(name) is module:del sys.modules[name]
        raise
    return module


def _join(meshes):
    import Rhino.Geometry as rg
    result=rg.Mesh()
    for mesh in meshes:result.Append(mesh)
    result.Normals.ComputeNormals();result.Compact()
    return result


def build_assembly(assembly_mesh,stamp_meshes,mount_plane,contact_planes,scale=1.0,
                   unit_scales=None,sources=None,unit_notes=None,auto_centres=True,
                   support_mesh=None,support_coverage=False):
    """Create a four-tool payload without mutating inputs or recentering parts.

    support_mesh, when supplied, uses assembly-file source units. Its coverage
    flag describes declared tagged support parts, not physical verification.
    """
    import Rhino.Geometry as rg
    base=_local('stamp_assembly_v13');auto=_local('stamp_assembly_v15')
    if len(stamp_meshes)!=4 or len(contact_planes)!=4:raise ValueError('Exactly four stamp meshes/contact planes are required')
    scale=auto._finite(base.unwrap(scale),'scale')
    if not 0<scale<=1000:raise ValueError('Assembly scale must be >0 and <=1000')
    enabled=base.unwrap(auto_centres)
    if not isinstance(enabled,bool):raise ValueError('auto_centres must be Boolean')
    factors=[auto._finite(v,'file unit scale') for v in ([1.0]*5 if unit_scales is None else unit_scales)]
    if len(factors)!=5 or any(v<=0 for v in factors):raise ValueError('Provide five positive file-to-mm scales')
    paths=list(['assembly geometry']+['stamp %d geometry'%i for i in range(1,5)] if sources is None else sources)
    notes=list(['explicit unit scale']*5 if unit_notes is None else unit_notes)
    if len(paths)!=5 or len(notes)!=5:raise ValueError('Source metadata must describe all five files')
    mount_raw=base._plane(mount_plane,'mount_plane')
    input_contacts=[base._plane(p,'contact%d_plane'%(i+1)) for i,p in enumerate(contact_planes)]
    contacts_raw=[];automatic=[]
    meshes=[base._mesh_copy(m,n) for m,n in zip([assembly_mesh]+list(stamp_meshes),['assembly']+['stamp %d'%i for i in range(1,5)])]
    for index,(mesh,p) in enumerate(zip(meshes[1:],input_contacts)):
        if enabled:
            vertices=auto.vertices_in_assembly_units(mesh.Vertices,factors[index+1],factors[0])
            centre,bounds=auto.compute_bottom_center(vertices,p.XAxis,p.YAxis)
            contact=rg.Plane(rg.Point3d(*centre),p.XAxis,p.YAxis)
            automatic.append(dict(tool_id=index+1,source_input_plane=base._plane_data(p),
                resolved_source_plane=base._plane_data(contact),bbox_bounds_source_units=bounds))
        else:contact=rg.Plane(p)
        contacts_raw.append(contact)
    for i,p in enumerate(contacts_raw):
        for q in contacts_raw[:i]:
            if p.Origin.DistanceTo(q.Origin)*factors[0]*scale<1e-6:
                raise ValueError('Four stamp contact centres must be distinct')
    mount=base._source_plane_mm(mount_raw,factors[0])
    contacts=[base._source_plane_mm(p,factors[0]) for p in contacts_raw]
    scale_at_mount=rg.Transform.Scale(mount.Origin,scale)
    for index,mesh in enumerate(meshes):
        base._transform_mesh(mesh,rg.Transform.Scale(rg.Point3d.Origin,factors[index]),'file unit conversion')
        base._transform_mesh(mesh,scale_at_mount,'uniform assembly scale')
    contacts=[base._transform_plane(p,scale_at_mount,'scaled contact') for p in contacts]
    support=None
    if support_mesh is not None:
        support=base._mesh_copy(support_mesh,'support mesh')
        base._transform_mesh(support,rg.Transform.Scale(rg.Point3d.Origin,factors[0]),'support units')
        base._transform_mesh(support,scale_at_mount,'support scale')
    bbox=meshes[0].GetBoundingBox(True);tol=max(.01,bbox.Diagonal.Length*1e-6)
    for mesh in meshes[1:]+([support] if support is not None else []):
        b=mesh.GetBoundingBox(True)
        if any(getattr(b.Min,k)<getattr(bbox.Min,k)-tol or getattr(b.Max,k)>getattr(bbox.Max,k)+tol for k in ('X','Y','Z')):
            raise ValueError('A part lies outside assembly bounds. Export all files in the same assembly coordinates.')
    mount_transform=rg.Transform.PlaneToPlane(mount,rg.Plane.WorldXY)
    mount_mesh=base._transform_mesh(meshes[0].DuplicateMesh(),mount_transform,'mount mesh')
    radius=base._radius(mount_mesh);tools={};warnings=[]
    for index,contact in enumerate(contacts):
        tool_id=index+1;transform=rg.Transform.PlaneToPlane(contact,rg.Plane.WorldXY)
        full=base._transform_mesh(meshes[0].DuplicateMesh(),transform,'full contact mesh')
        active=base._transform_mesh(meshes[tool_id].DuplicateMesh(),transform,'active mesh')
        inactive=base._transform_mesh(_join([m for j,m in enumerate(meshes[1:]) if j!=index]),transform,'three inactive heads')
        body=None if support is None else base._transform_mesh(support.DuplicateMesh(),transform,'support contact mesh')
        noncontact=_join([inactive]+([body] if body is not None else []))
        tcp=base._plane_data(base._transform_plane(rg.Plane(contact),mount_transform,'contact in Mount'))
        active_bounds=active.GetBoundingBox(True);inactive_bounds=inactive.GetBoundingBox(True)
        if active_bounds.Max.Z>1e-4:warnings.append('Stamp %d extends ahead of its contact plane; verify its normal.'%tool_id)
        if inactive_bounds.Max.Z>1e-4:warnings.append('Stamp %d has another head ahead of its contact plane.'%tool_id)
        tools[tool_id]=dict(mesh=full,active_mesh=active,inactive_mesh=inactive,support_mesh=body,noncontact_mesh=noncontact,
            noncontact_coverage_complete=bool(support is not None and support_coverage),
            noncontact_coverage_verified=bool(support is not None and support_coverage),
            source=paths[0]+' / Stamp '+str(tool_id),active_source=paths[tool_id],
            inactive_source=[paths[j] for j in range(1,5) if j!=tool_id],placeholder=False,
            closed=bool(full.IsClosed),scale=scale,unit_scale=factors[0],tool_id=tool_id,
            tcp_model=tcp,tcp_offset_radius_mm=math.sqrt(sum(v*v for v in tcp[0])),full_radius_mm=base._radius(full),
            calibrated=False,robot_tcp_calibrated=False,
            contact_reference=dict(mode='auto_bbox_bottom_existing_axes' if enabled else 'explicit_assembly_contact',
                tool_id=tool_id,source_plane=base._plane_data(contacts_raw[index]),source_input_plane=base._plane_data(input_contacts[index]),
                mount_coordinates_mm=tcp,normalized_bounds_mm=base._bounds(full),active_bounds_mm=base._bounds(active),
                inactive_bounds_mm=base._bounds(inactive),robot_tcp_calibrated=False),
            report='Stamp %d / complete rigid four-branch assembly; model contact, not calibrated TCP'%tool_id)
    if not (support is not None and support_coverage):
        warnings.append('Support-body classification missing: whole assembly walls are checked; noncontact sand coverage is incomplete.')
    metadata=dict(mode='multi_assembly',files=paths,file_to_mm_scales=factors,file_unit_notes=notes,
        scale_about_mount=scale,mount_plane_source=base._plane_data(mount_raw),
        contact_planes_source=[base._plane_data(p) for p in contacts_raw],
        contact_frames_mount_mm={i:tools[i]['tcp_model'] for i in range(1,5)},mount_radius_mm=radius,
        registration_check='bounding_boxes_only',registration_verified=False,calibrated=False,
        support_classification='declared 3dm SUPPORT/ objects' if support_coverage else 'missing or incomplete',
        noncontact_coverage_complete=bool(support is not None and support_coverage),
        auto_contact_centres=dict(enabled=enabled,method='oriented_bbox_bottom_center',
            bottom='X/Y midpoints, MAX contact-Z; +Z is pressing direction',contacts=automatic,
            contact_axes='unchanged explicit directions',mount='unchanged explicit reference',robot_tcp_calibrated=False))
    report=('FOUR STAMPS / 스탬프 4개\nFive files retain common assembly coordinates. / 다섯 파일은 공통 조립 좌표를 유지합니다.\n'
        'Auto centre = bbox bottom along explicit pressing axis. / 접촉 방향 기준 바운딩박스 바닥 중심 자동 계산.\n'
        'Contact directions and Mount remain explicit; no hardware TCP calibration. / 접촉 방향·결합면은 입력값이며 로봇 TCP 보정이 아닙니다.\n'
        'Whole assembly plus all three unused heads are supplied for collision checks. / 전체 조립체와 나머지 세 스탬프를 검사합니다.\n'
        'Scale %.4g; mount radius %.3f mm.'%(scale,radius))
    report+='\n'+'\n'.join('%s: %s'%(os.path.basename(path),note) for path,note in zip(paths,notes))
    if warnings:report+='\n'+'\n'.join(warnings)
    return base.ToolAssemblySpec(dict(mode='multi_assembly',tools=tools,available_tool_ids=[1,2,3,4],
        mesh=tools[1]['mesh'],mount_mesh=mount_mesh,mount_radius_mm=radius,source=paths[0],scale=scale,
        placeholder=False,closed=bool(meshes[0].IsClosed),calibrated=False,robot_tcp_calibrated=False,
        report=report,warnings=warnings,review_metadata=metadata,
        auto_contacts_source_planes=[base._plane_data(p) for p in contacts_raw]))


def _support_from_file(path,stamp_paths=None):
    """Read only explicitly tagged support objects, never guess a body region."""
    if os.path.splitext(path)[1].lower()!='.3dm':return None,False
    import Rhino
    from stamp_tool_v11 import _mesh_geometries
    base=_local('stamp_assembly_v13')
    model=base._read_3dm(path)
    if model is None:return None,False
    support=[];head_ids=set();unclassified=False
    objects,counts=base._tool_file_objects(model,path)
    for obj in objects:
        name=(obj.Attributes.Name or '').upper()
        if name.startswith('SUPPORT/'):support.append(obj.Geometry)
        elif name.startswith('STAMP/'):
            try:head_ids.add(int(name.split('/')[1]))
            except (ValueError,IndexError):unclassified=True
        else:unclassified=True
    if support and not unclassified and head_ids=={1,2,3,4}:
        return _mesh_geometries(support),True
    # Rhino Export Selected retains IDs. Identify all four heads only when
    # object IDs, exact geometry CRCs and units agree with the assembly.
    if stamp_paths and len(stamp_paths)==4 and all(p.lower().endswith('.3dm') for p in stamp_paths):
        assembly_by_id={str(obj.Id):obj for obj in objects};matched=set()
        for stamp_path in stamp_paths:
            stamp=base._read_3dm(stamp_path)
            if stamp.Settings.ModelUnitSystem!=model.Settings.ModelUnitSystem:break
            stamp_objects,_=base._tool_file_objects(stamp,stamp_path)
            valid=True
            for obj in stamp_objects:
                key=str(obj.Id);original=assembly_by_id.get(key)
                if key in matched or original is None or int(obj.Geometry.DataCRC(0))!=int(original.Geometry.DataCRC(0)):
                    valid=False;break
                matched.add(key)
            if not valid:break
        else:
            body=[obj.Geometry for obj in objects if str(obj.Id) not in matched]
            if body:return _mesh_geometries(body),True
    if not support:return None,False
    return _mesh_geometries(support),False


def load_assembly(folder,legacy_tool=None,assembly_path=None,stamp1_path=None,stamp2_path=None,
                  stamp3_path=None,stamp4_path=None,mount_plane=None,contact1_plane=None,contact2_plane=None,
                  contact3_plane=None,contact4_plane=None,scale=1.0,auto_centres=True):
    base=_local('stamp_assembly_v13')
    paths=[base._path_text(p) for p in (assembly_path,stamp1_path,stamp2_path,stamp3_path,stamp4_path)]
    planes=[base.unwrap(p) for p in (mount_plane,contact1_plane,contact2_plane,contact3_plane,contact4_plane)]
    missing=[name for name,p in zip(('assembly_path','stamp1_path','stamp2_path','stamp3_path','stamp4_path'),paths) if not p]
    missing.extend(name for name,p in zip(('mount_plane','contact1_plane','contact2_plane','contact3_plane','contact4_plane'),planes) if p is None)
    if missing:raise ValueError('Four-stamp assembly inputs missing: '+', '.join(missing))
    fullpaths=[base.resolve_tool_path(folder,p) for p in paths]
    if not isinstance(base.unwrap(auto_centres),bool):raise ValueError('auto_centres must be Boolean')
    cache_key=(tuple(base._file_key(p) for p in fullpaths),
        tuple(tuple(tuple(row) for row in base._plane_data(base._plane(p,'reference'))) for p in planes),
        float(base.unwrap(scale)),bool(base.unwrap(auto_centres)),
        tuple(base._file_key(os.path.join(os.path.dirname(__file__),n+'.py')) for n in ('stamp_assembly_v13','stamp_assembly_v15','stamp_tool_v11')))
    if cache_key in _ASSEMBLY_CACHE:return _ASSEMBLY_CACHE[cache_key]
    loaded=[base._read_mesh_file(p) for p in fullpaths]
    support,complete=_support_from_file(fullpaths[0],fullpaths[1:])
    full=loaded[0][0]
    if complete:
        # Tagged assemblies can replace their head geometry from the four path
        # inputs. Retain the declared support, and convert complete head source
        # coordinates into assembly units before rebuilding the full model.
        import Rhino.Geometry as rg
        parts=[support.DuplicateMesh()]
        for index,(mesh,factor,note) in enumerate(loaded[1:]):
            part=mesh.DuplicateMesh()
            base._transform_mesh(part,rg.Transform.Scale(rg.Point3d.Origin,factor/loaded[0][1]),'head to assembly units')
            parts.append(part)
        full=_join(parts)
    result=build_assembly(full,[v[0] for v in loaded[1:]],planes[0],planes[1:],scale=scale,
        unit_scales=[v[1] for v in loaded],sources=fullpaths,unit_notes=[v[2] for v in loaded],
        auto_centres=auto_centres,support_mesh=support,support_coverage=complete)
    result.payload['review_metadata']['assembly_head_update']='verified support + four current external heads' if complete else 'unaltered assembly file'
    if complete:
        result.payload['review_metadata']['support_classification']='explicit SUPPORT/STAMP tags or exact exported object-ID + geometry-CRC matches'
    result.payload['geometry_signature']=hashlib.sha256(repr(cache_key).encode('utf8')).hexdigest()
    if len(_ASSEMBLY_CACHE)>=4:_ASSEMBLY_CACHE.clear()
    _ASSEMBLY_CACHE[cache_key]=result
    return result
