"""Fast flat-sand swept-assembly lower envelope for up to four selected stamps.

This is a geometric cavity, not a granular material or fracture simulation.
The actual tool shape, complete approach/contact/retract path and nominal
depths are retained. A higher-resolution mesh reduces grid-edge artifacts.
"""
import math,time
import sand_box

SAND_RGB=(202,181,153)
# NumPy poses contain coordinates only, rather than a separate Rhino mesh per
# sample. The old 2,000-mesh cap is therefore replaced by explicit work/memory
# budgets that support the full 300-site controller at ordinary preview settings.
MAX_PATH_POSES=100000
MAX_NEAR_SURFACE_POSES=10000
MAX_POSE_VERTEX_BYTES=128*1024*1024

def _raster_triangle(height,coverage,xvalues,yvalues,triangle,level,stats):
    """Minimise the heightfield against one triangle using barycentric Z.

    Works with either triangle winding. Vertical projected triangles have
    zero area and are represented by their adjacent nonvertical faces.
    """
    import numpy as np
    minimum=triangle.min(axis=0);maximum=triangle.max(axis=0)
    if minimum[2]>=level-1e-12:return
    nx=len(xvalues);ny=len(yvalues)
    i0=max(0,int(np.searchsorted(xvalues,minimum[0]-1e-8,side='left')))
    i1=min(nx,int(np.searchsorted(xvalues,maximum[0]+1e-8,side='right')))
    j0=max(0,int(np.searchsorted(yvalues,minimum[1]-1e-8,side='left')))
    j1=min(ny,int(np.searchsorted(yvalues,maximum[1]+1e-8,side='right')))
    if i0>=i1 or j0>=j1:return
    a,b,c=triangle
    den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    edge=max(float(np.max(np.abs(a[:2]-b[:2]))),float(np.max(np.abs(a[:2]-c[:2]))),1.0)
    if abs(den)<=1e-13*edge*edge:return
    x=xvalues[i0:i1][None,:];y=yvalues[j0:j1][:,None]
    u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
    v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
    w=1.0-u-v
    inside=(u>=-1e-9)&(v>=-1e-9)&(w>=-1e-9)
    if not bool(np.any(inside)):return
    z=u*a[2]+v*b[2]+w*c[2]
    target=height[j0:j1,i0:i1]
    np.minimum(target,np.where(inside,z,np.inf),out=target)
    coverage[j0:j1,i0:i1]|=inside&(z<level-1e-9)
    stats['raster_triangles']+=1;stats['triangle_grid_tests']+=(i1-i0)*(j1-j0)

def rasterize_poses(poses,triangles,level,resolution,max_samples=60000,world_bounds=None):
    """Pure NumPy heightfield; each pose is (operation index, world vertices).

    triangles can be the legacy single array, or an operation-index dictionary.
    Distinct operations retain separate coverage counts even at identical poses.
    """
    import numpy as np
    if not poses:return None
    if world_bounds is None:
        lower=np.min(np.asarray([v.min(axis=0) for _,v in poses]),axis=0)
        upper=np.max(np.asarray([v.max(axis=0) for _,v in poses]),axis=0)
    else:
        # A streaming iterable is consumed once; its exact bounds were measured
        # while retaining only small rigid transforms instead of full meshes.
        lower,upper=world_bounds
    margin=2.0*resolution
    xmin=max(0.0,math.floor((lower[0]-margin)/resolution)*resolution)
    xmax=min(sand_box.INSIDE_X,math.ceil((upper[0]+margin)/resolution)*resolution)
    ymin=max(0.0,math.floor((lower[1]-margin)/resolution)*resolution)
    ymax=min(sand_box.INSIDE_Y,math.ceil((upper[1]+margin)/resolution)*resolution)
    if xmax<=xmin or ymax<=ymin:raise ValueError('No nonzero imprint area remains inside the sandbox.')
    nx=int(math.ceil((xmax-xmin)/resolution))+1;ny=int(math.ceil((ymax-ymin)/resolution))+1
    if nx*ny>int(max_samples):
        raise ValueError('Imprint grid needs %d samples (limit %d). Increase resolution mm; no samples were silently removed.'%(nx*ny,max_samples))
    xs=np.linspace(xmin,xmax,nx);ys=np.linspace(ymin,ymax,ny)
    heights=np.full((ny,nx),float(level),dtype=np.float64)
    coverage=np.zeros((ny,nx),dtype=np.bool_);stamp_counts=np.zeros((ny,nx),dtype=np.uint16)
    stats={'raster_triangles':0,'triangle_grid_tests':0}
    current=None
    for op_index,vertices in poses:
        if current is not None and current!=op_index:
            stamp_counts+=coverage;coverage.fill(False)
        current=op_index
        # Cull above-sand and zero-area faces together in NumPy. Most tool faces
        # are irrelevant to a shallow imprint; avoid a Python call per face.
        indices=triangles[op_index] if isinstance(triangles,dict) else triangles
        candidate_triangles=vertices[indices]
        a=candidate_triangles[:,0,:];b=candidate_triangles[:,1,:];c=candidate_triangles[:,2,:]
        areas=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
        edges=np.maximum(1.0,np.maximum(np.max(np.abs(a[:,:2]-b[:,:2]),axis=1),np.max(np.abs(a[:,:2]-c[:,:2]),axis=1)))
        visible=(candidate_triangles[:,:,2].min(axis=1)<level-1e-12)&(np.abs(areas)>1e-13*edges*edges)
        for triangle in candidate_triangles[visible]:
            _raster_triangle(heights,coverage,xs,ys,triangle,level,stats)
    stamp_counts+=coverage
    stats.update(grid_dimensions=[nx,ny],grid_samples=nx*ny,
                 stamped_grid_samples=int(np.count_nonzero(stamp_counts)),
                 overlapping_stamp_grid_samples=int(np.count_nonzero(stamp_counts>1)),
                 maximum_stamps_per_grid_sample=int(stamp_counts.max()),
                 maximum_imprint_depth_mm=float(np.max(level-heights)),
                 bounds_xy=[xmin,xmax,ymin,ymax])
    return xs,ys,heights,stats

def _sample_transforms(operation,motion_step,radius,field_top=None,local_vertices=None,cull_stats=None):
    """Same spatial/angular subdivisions as the old swept-tool preview.

    Constant orientations use numerical translation directly, avoiding many
    temporary COMPAS Frames; rotating segments still use interpolate_frame.
    Optional culling removes only entire segments proven above field_top.
    """
    import numpy as np
    raw=getattr(operation,'_gh_frames',None)
    if raw is None:raw=operation.get_frames()
    if not raw:return
    def arrays(frame):
        return np.asarray(list(frame.point),dtype=np.float64),np.asarray([list(frame.xaxis),list(frame.yaxis),list(frame.zaxis)],dtype=np.float64)
    if cull_stats is not None:cull_stats['potential_path_poses']+=1
    yield arrays(raw[0])
    for a,b in zip(raw,raw[1:]):
        distance=a.point.distance_to_point(b.point)
        dot=abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
        angle=2*math.acos(max(-1.0,min(1.0,dot)))
        count=max(1,int(math.ceil(distance/motion_step-1e-9)),
                  int(math.ceil(math.degrees(angle)/2.0-1e-9)),
                  int(math.ceil(radius*angle/motion_step-1e-9)))
        pa,aa=arrays(a);pb,ab=arrays(b)
        same_axes=bool(np.max(np.abs(aa-ab))<1e-12)
        if cull_stats is not None:cull_stats['potential_path_poses']+=count
        if field_top is not None:
            # The existing sampler uses aa exactly for its <1e-12 constant-axis
            # branch. Its vertex-height bound is therefore exact for every
            # sampled translation. Rotation uses a sphere containing the full
            # assembly, valid for every intermediate orientation, not merely
            # the endpoint orientations. Origin interpolation is linear.
            offset_z=(float(np.min(local_vertices.dot(aa[:,2])))
                      if same_axes and local_vertices is not None else -float(radius))
            if min(float(pa[2]),float(pb[2]))+offset_z>float(field_top)+1e-7:
                if cull_stats is not None:
                    cull_stats['proven_air_culled_segments']+=1
                    cull_stats['proven_air_culled_poses']+=count
                continue
        if count>5000:raise ValueError('One imprint path segment needs over 5000 samples; reduce tool size or motion extent.')
        for i in range(1,count+1):
            if same_axes:yield pa+(pb-pa)*(i/float(count)),aa
            else:yield arrays(a.interpolate_frame(b,i/float(count)))

def operation_tool_id(operation):
    value=getattr(operation,'tool_id',1)
    if hasattr(value,'Value'):value=value.Value
    if isinstance(value,bool):raise ValueError('Stamp tool_id must be 1..4, not Boolean')
    value=float(value)
    if not math.isfinite(value) or value not in (1.0,2.0,3.0,4.0):
        raise ValueError('Stamp tool_id must be 1..4')
    return int(value)

def selected_tool_data(data,tool_id):
    """Resolve normalized WHOLE assembly about the selected contact frame."""
    def unwrap(value):
        if hasattr(value,'Value'):value=value.Value
        return value.payload if hasattr(value,'payload') else value
    data=unwrap(data)
    if not isinstance(data,dict):raise ValueError('Connect the tool assembly/Tool Loader output.')
    if 'tools' in data:
        tools=unwrap(data['tools'])
        if not isinstance(tools,dict):raise ValueError('Assembly tools must map stamp IDs 1..4 to normalized meshes.')
        selected=unwrap(tools.get(tool_id,tools.get(str(tool_id))))
    else:
        selected=data if tool_id==1 else None
    if not isinstance(selected,dict) or selected.get('mesh') is None:
        raise ValueError('Stamp %d is assigned but its normalized whole-assembly tool mesh is missing.'%tool_id)
    return selected

def sampled_world_poses_multi(operations,tool_profiles,motion_step,field_top):
    """Collect full-assembly near-surface poses with global work/memory budgets.

    Deduplication is local to one operation. A pose repeated by another stamp
    or operation is retained, both for its geometry and its overlap count.
    """
    import numpy as np
    poses=[];pose_count=0;unique_count=0;stored_bytes=0;per_tool={}
    for op_index,operation in enumerate(operations):
        tool_id=operation_tool_id(operation)
        if tool_id not in tool_profiles:
            raise ValueError('No imprint mesh prepared for assigned stamp %d.'%tool_id)
        profile=tool_profiles[tool_id]
        local_vertices=profile['vertices'];radius=profile['radius']
        stat=per_tool.setdefault(tool_id,dict(operations=0,sampled_path_poses=0,
            unique_path_poses=0,near_surface_poses=0,duplicate_poses_within_operation=0,
            stored_pose_vertex_bytes=0,potential_path_poses=0,
            proven_air_culled_segments=0,proven_air_culled_poses=0))
        stat['operations']+=1
        seen=set()
        for origin,axes in _sample_transforms(operation,motion_step,radius,field_top,local_vertices,stat):
            pose_count+=1;stat['sampled_path_poses']+=1
            if pose_count>MAX_PATH_POSES:
                raise ValueError('Imprint preview exceeds %d evaluated path poses across all stamps after proven-above-sand segment culling. Increase preview resolution mm or reduce motion extent; no potentially contacting poses were silently skipped.'%MAX_PATH_POSES)
            key=tuple(round(float(v),7) for v in np.concatenate((origin,axes[0],axes[1])))
            if key in seen:
                stat['duplicate_poses_within_operation']+=1
                continue
            seen.add(key);unique_count+=1;stat['unique_path_poses']+=1
            vertices=local_vertices.dot(axes)+origin
            low=vertices.min(axis=0);high=vertices.max(axis=0)
            if low[2]>field_top+1e-7 or high[0]<0 or low[0]>sand_box.INSIDE_X or high[1]<0 or low[1]>sand_box.INSIDE_Y:continue
            proposed=len(poses)+1
            if proposed>MAX_NEAR_SURFACE_POSES:
                raise ValueError('Imprint preview exceeds %d near-surface poses. Increase preview resolution mm or reduce motion extent; no poses were silently skipped.'%MAX_NEAR_SURFACE_POSES)
            if stored_bytes+vertices.nbytes>MAX_POSE_VERTEX_BYTES:
                raise ValueError('Imprint pose coordinates exceed the %d MiB memory budget. Simplify the tool mesh or increase preview resolution mm; no poses were silently skipped.'%(MAX_POSE_VERTEX_BYTES//(1024*1024)))
            poses.append((op_index,vertices))
            stored_bytes+=vertices.nbytes;stat['stored_pose_vertex_bytes']+=vertices.nbytes
            stat['near_surface_poses']+=1
    return poses,pose_count,dict(unique_path_poses=unique_count,stored_pose_vertex_bytes=stored_bytes,per_tool=per_tool,
        potential_path_poses=sum(s['potential_path_poses'] for s in per_tool.values()),
        proven_air_culled_segments=sum(s['proven_air_culled_segments'] for s in per_tool.values()),
        proven_air_culled_poses=sum(s['proven_air_culled_poses'] for s in per_tool.values()))

def sampled_world_poses(operations,local_vertices,triangles,radius,motion_step,field_top):
    """Backward-compatible single-tool helper; repeated operations stay distinct."""
    profiles={1:dict(vertices=local_vertices,triangles=triangles,radius=radius)}
    poses,count,report=sampled_world_poses_multi(operations,profiles,motion_step,field_top)
    return poses,count

def compact_world_poses_multi(operations,tool_profiles,motion_step,field_top):
    """Keep exact rigid transforms and bounds, not a vertex copy per pose.

    Same samples, culling, per-operation deduplication and ordering as the legacy
    collector. A second transform pass streams one assembly to the rasterizer.
    Memory is bounded by one full vertex array plus 12 doubles per kept pose.
    """
    import numpy as np
    records=[];pose_count=0;unique_count=0;equivalent_bytes=0;per_tool={}
    peak_vertices=0;transform_bytes=0
    lower=np.full(3,np.inf);upper=np.full(3,-np.inf)
    for op_index,operation in enumerate(operations):
        tool_id=operation_tool_id(operation)
        if tool_id not in tool_profiles:raise ValueError('No imprint mesh prepared for assigned stamp %d.'%tool_id)
        profile=tool_profiles[tool_id];local_vertices=profile['vertices'];radius=profile['radius']
        stat=per_tool.setdefault(tool_id,dict(operations=0,sampled_path_poses=0,
            unique_path_poses=0,near_surface_poses=0,duplicate_poses_within_operation=0,
            stored_pose_vertex_bytes=0,potential_path_poses=0,
            proven_air_culled_segments=0,proven_air_culled_poses=0,
            equivalent_materialized_pose_vertex_bytes=0))
        stat['operations']+=1;seen=set()
        for origin,axes in _sample_transforms(operation,motion_step,radius,field_top,local_vertices,stat):
            pose_count+=1;stat['sampled_path_poses']+=1
            if pose_count>MAX_PATH_POSES:
                raise ValueError('Imprint exceeds %d evaluated path poses; increase preview resolution. No potentially contacting pose was skipped.'%MAX_PATH_POSES)
            key=tuple(round(float(v),7) for v in np.concatenate((origin,axes[0],axes[1])))
            if key in seen:stat['duplicate_poses_within_operation']+=1;continue
            seen.add(key);unique_count+=1;stat['unique_path_poses']+=1
            vertices=local_vertices.dot(axes)+origin
            low=vertices.min(axis=0);high=vertices.max(axis=0)
            if low[2]>field_top+1e-7 or high[0]<0 or low[0]>sand_box.INSIDE_X or high[1]<0 or low[1]>sand_box.INSIDE_Y:continue
            if len(records)>=MAX_NEAR_SURFACE_POSES:
                raise ValueError('Imprint exceeds %d near-surface poses; increase preview resolution. No poses were silently skipped.'%MAX_NEAR_SURFACE_POSES)
            # Copy tiny arrays: interpolation may otherwise retain larger bases.
            origin=origin.copy();axes=axes.copy()
            transform_bytes+=origin.nbytes+axes.nbytes
            peak_vertices=max(peak_vertices,vertices.nbytes)
            # Previous yielded array + dot result + shifted result can coexist.
            # This budget covers pose-coordinate arrays, not the raster grid.
            if 3*peak_vertices+transform_bytes>MAX_POSE_VERTEX_BYTES:
                raise ValueError('One assembly plus compact pose transforms exceeds %d MiB; simplify the input mesh.'%(MAX_POSE_VERTEX_BYTES//(1024*1024)))
            records.append((op_index,tool_id,origin,axes))
            lower=np.minimum(lower,low);upper=np.maximum(upper,high)
            equivalent_bytes+=vertices.nbytes
            stat['stored_pose_vertex_bytes']=max(stat['stored_pose_vertex_bytes'],vertices.nbytes)
            stat['equivalent_materialized_pose_vertex_bytes']+=vertices.nbytes
            stat['near_surface_poses']+=1
    report=dict(unique_path_poses=unique_count,stored_pose_vertex_bytes=peak_vertices,
        compact_pose_transform_bytes=transform_bytes,
        peak_pose_working_bytes=3*peak_vertices+transform_bytes,
        equivalent_materialized_pose_vertex_bytes=equivalent_bytes,
        memory_strategy='Exact transform records; one full assembly pose streamed at a time',
        per_tool=per_tool,
        potential_path_poses=sum(s['potential_path_poses'] for s in per_tool.values()),
        proven_air_culled_segments=sum(s['proven_air_culled_segments'] for s in per_tool.values()),
        proven_air_culled_poses=sum(s['proven_air_culled_poses'] for s in per_tool.values()))
    return records,pose_count,report,(lower,upper)

def iter_compact_world_poses(records,tool_profiles):
    """Recreate every retained pose exactly; never decimate tool geometry."""
    for op_index,tool_id,origin,axes in records:
        yield op_index,tool_profiles[tool_id]['vertices'].dot(axes)+origin

def simulate(sequence,tool,surface_field=None,resolution=2.0,max_samples=60000):
    import numpy as np
    import Rhino.Geometry as rg
    from System.Drawing import Color
    from sand_surface_workflow import SurfaceField
    from stamp_tool import unwrap
    started=time.perf_counter()
    resolution=float(resolution)
    if not math.isfinite(resolution) or not .5<=resolution<=10:
        raise ValueError('Imprint resolution must be 0.5..10 mm; smaller values cost more time.')
    data=unwrap(tool)
    operations=list(sequence.operations) if sequence is not None else []
    if not operations:return None,[],dict(status='No stamp operations',model='geometric swept volume',tool_ids=[])
    if any(op.__class__.__name__ not in ('SurfaceStamp','AngledStamp','MultiToolStamp') for op in operations):
        raise ValueError('Imprint preview accepts stamp operations only.')
    field=SurfaceField(surface_field)
    if field.base.brep is not None or field.measured is not None or field.hull is not None or abs(field.fit[1])+abs(field.fit[2])>1e-12:
        raise ValueError('This lightweight preview is flat-sand only. Curved-surface preview is deferred; do not substitute a flat baseline silently.')
    level=float(field.at(0.0,0.0)[0].Z)
    tool_ids=sorted(set(operation_tool_id(op) for op in operations))
    profiles={};open_support_tools=[]
    for tool_id in tool_ids:
        selected=selected_tool_data(data,tool_id)
        original=selected['mesh']
        if not isinstance(original,rg.Mesh) or not original.IsValid:
            raise ValueError('Stamp %d imprint needs a valid whole-assembly mesh.'%tool_id)
        if not original.IsClosed:
            # Triangle lower-envelope rasterization does not use solid inside/outside
            # tests. Open support is acceptable only with identified, closed heads.
            # Keep every support triangle: do not cap, fill, or remove geometry.
            heads=[selected.get('active_mesh'),selected.get('inactive_mesh')]
            if not selected.get('noncontact_coverage_verified',False) or not all(
                    isinstance(m,rg.Mesh) and m.IsValid and m.IsClosed for m in heads):
                raise ValueError('Stamp %d imprint needs closed stamp heads and verified support classification when its assembly is open.'%tool_id)
            open_support_tools.append(tool_id)
        mesh=original.DuplicateMesh()
        mesh.Faces.ConvertQuadsToTriangles()
        if mesh.Faces.Count==0 or any(face.IsQuad for face in mesh.Faces):
            raise ValueError('Could not triangulate every face of stamp %d assembly.'%tool_id)
        vertices=np.asarray([[p.X,p.Y,p.Z] for p in mesh.Vertices],dtype=np.float64)
        triangles=np.asarray([[f.A,f.B,f.C] for f in mesh.Faces],dtype=np.int64)
        local_bounds=mesh.GetBoundingBox(True)
        radius=max(p.DistanceTo(rg.Point3d.Origin) for p in local_bounds.GetCorners())
        profiles[tool_id]=dict(vertices=vertices,triangles=triangles,radius=radius,
            source=selected.get('source','Stamp %d whole assembly'%tool_id),placeholder=selected.get('placeholder',False))
    motion_step=min(1.0,resolution/2.0)
    poses,pose_count,pose_report,world_bounds=compact_world_poses_multi(operations,profiles,motion_step,field.top)
    if not poses:return None,[],dict(status='Tool does not enter the surface range',model='geometric swept volume',
        tool_ids=tool_ids,per_tool_poses=pose_report['per_tool'],sampled_poses=pose_count,
        potential_path_poses=pose_report['potential_path_poses'],
        proven_air_culled_segments=pose_report['proven_air_culled_segments'],proven_air_culled_poses=pose_report['proven_air_culled_poses'])
    pose_done=time.perf_counter()
    operation_triangles={i:profiles[operation_tool_id(op)]['triangles'] for i,op in enumerate(operations)}
    xs,ys,heights,stats=rasterize_poses(iter_compact_world_poses(poses,profiles),operation_triangles,level,resolution,max_samples,world_bounds)
    raster_done=time.perf_counter()
    result=rg.Mesh();nx=len(xs);ny=len(ys)
    # Shared regular grid vertices allow the downstream display block to close.
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):result.Vertices.Add(float(x),float(y),float(heights[j,i]))
    for j in range(ny-1):
        for i in range(nx-1):
            a=i+j*nx;result.Faces.AddFace(a,a+1,a+1+nx,a+nx)
    depths=(level-heights).ravel().tolist()
    result.VertexColors.CreateMonotoneMesh(Color.FromArgb(255,*SAND_RGB))
    result.Normals.ComputeNormals();result.Compact()
    if not result.IsValid or result.Faces.Count==0:raise ValueError('Could not build a valid flat-sand imprint mesh.')
    report=dict(status='Geometric imprint preview',model='sampled swept-tool triangle lower envelope',
        tool=' | '.join('%d: %s'%(tool_id,profiles[tool_id]['source']) for tool_id in tool_ids),
        tool_ids=tool_ids,operation_tool_ids=[operation_tool_id(op) for op in operations],
        per_tool_poses=pose_report['per_tool'],whole_assembly=True,
        open_support_tool_ids=open_support_tools,
        demo_tool=any(profiles[k]['placeholder'] for k in tool_ids),resolution_mm=resolution,
        valid_samples=nx*ny,outside_surface_samples=0,sampled_poses=pose_count,
        contact_candidate_poses=len(poses),mesh_rays=0,
        path_pose_budget=MAX_PATH_POSES,near_surface_pose_budget=MAX_NEAR_SURFACE_POSES,
        path_pose_budget_scope='Evaluated samples after proven-above-sand whole-segment culling',
        potential_path_poses=pose_report['potential_path_poses'],
        proven_air_culled_segments=pose_report['proven_air_culled_segments'],
        proven_air_culled_poses=pose_report['proven_air_culled_poses'],
        pose_vertex_memory_budget_bytes=MAX_POSE_VERTEX_BYTES,
        stored_pose_vertex_bytes=pose_report['stored_pose_vertex_bytes'],
        compact_pose_transform_bytes=pose_report['compact_pose_transform_bytes'],
        peak_pose_working_bytes=pose_report['peak_pose_working_bytes'],
        equivalent_materialized_pose_vertex_bytes=pose_report['equivalent_materialized_pose_vertex_bytes'],
        memory_strategy=pose_report['memory_strategy'],
        unique_path_poses=pose_report['unique_path_poses'],
        deduplication='Within each operation only; different operations/tools always retain separate overlap counts.',
        maximum_translation_sample_mm=motion_step,maximum_rotation_sample_deg=2.0,
        stamps=len(operations),flat_sand_z=level,uniform_color_rgb=list(SAND_RGB),
        pose_seconds=pose_done-started,raster_seconds=raster_done-pose_done,
        mesh_seconds=time.perf_counter()-raster_done,total_seconds=time.perf_counter()-started,
        assumptions='Ideal cavity only. No pile-up, rebound, plastic flow, fracture, force, density or tool deflection.',
        note='Whole assembly about each selected contact frame is retained. Only complete path segments proven above sand are omitted from imprint calculation; movement/robot frames are unchanged. '
             'No depth reduction or synthetic cracks. '
             'Tilted edges can penetrate deeper than nominal contact-reference depth; nearby stamps can overlap. '
             'Grid and motion sampling still limit small-feature accuracy. This is not a collision or force check.')
    report.update(stats)
    return result,depths,report
