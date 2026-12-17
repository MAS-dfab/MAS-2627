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

def _surface_sample_transforms(operation,profile,motion_step,level,stats):
    """Sample every potentially contacting part to a geometric travel bound.

    A rotating vertex stays within r*(1-cos(angle/2)) of its endpoint chord.
    That bound plus linear contact translation proves which original triangles
    cannot reach the flat sand on a complete segment. Only those triangles can
    be ignored when choosing a sampling radius; the rasterizer still receives
    the entire original assembly. Each remaining vertex travels <=motion_step
    between samples, and orientation steps never exceed two degrees.

    Pure vertical translation with unchanged orientation has exactly the same
    lower envelope as its deepest endpoint. This preview-only dominance rule
    does not remove any movement or robot target.
    """
    import numpy as np
    raw=getattr(operation,'_gh_frames',None)
    if raw is None:raw=operation.get_frames()
    if not raw:return
    vertices=profile['vertices'];triangles=profile['triangles'];radius=profile['radius']
    radii=profile.get('_vertex_radii')
    if radii is None:
        radii=np.linalg.norm(vertices,axis=1);profile['_vertex_radii']=radii
    def arrays(frame):
        return np.asarray(list(frame.point),dtype=np.float64),np.asarray([list(frame.xaxis),list(frame.yaxis),list(frame.zaxis)],dtype=np.float64)
    stats['potential_path_poses']+=1
    yield arrays(raw[0])
    for a,b in zip(raw,raw[1:]):
        pa,aa=arrays(a);pb,ab=arrays(b)
        distance=float(np.linalg.norm(pb-pa))
        dot=abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
        angle=2*math.acos(max(-1.0,min(1.0,dot)))
        old_count=max(1,int(math.ceil(distance/motion_step-1e-9)),
            int(math.ceil(math.degrees(angle)/2.0-1e-9)),
            int(math.ceil(radius*angle/motion_step-1e-9)))
        stats['potential_path_poses']+=old_count
        same_axes=bool(np.max(np.abs(aa-ab))<1e-12)
        za=vertices.dot(aa[:,2])+pa[2];zb=vertices.dot(ab[:,2])+pb[2]
        lower=np.minimum(za,zb)-radii*(1.0-math.cos(angle*.5))
        possible_faces=np.any(lower[triangles]<=float(level)+1e-7,axis=1)
        if not bool(np.any(possible_faces)):
            stats['proven_air_culled_segments']+=1
            stats['proven_air_culled_poses']+=old_count
            continue
        if same_axes and bool(np.max(np.abs(pa[:2]-pb[:2]))<1e-12):
            stats['vertical_dominance_segments']+=1
            stats['vertical_dominance_poses']+=max(0,old_count-1)
            yield (pa,aa) if pa[2]<pb[2] else (pb,ab)
            continue
        contact_radius=float(radii[triangles[possible_faces]].max())
        stats['maximum_contact_sampling_radius_mm']=max(stats['maximum_contact_sampling_radius_mm'],contact_radius)
        # Sum translation and rotation arc length, rather than bounding each
        # separately: every potentially contacting vertex moves <=motion_step.
        count=max(1,int(math.ceil((distance+contact_radius*angle)/motion_step-1e-9)),
            int(math.ceil(math.degrees(angle)/2.0-1e-9)))
        if count>5000:
            raise ValueError('One imprint segment needs over 5000 tolerance-bounded samples; increase preview resolution or reduce motion extent.')
        stats['surface_sampled_segments']+=1
        stats['contact_radius_sample_savings']+=max(0,old_count-count)
        for i in range(1,count+1):
            if same_axes:yield pa+(pb-pa)*(i/float(count)),aa
            else:yield arrays(b if i==count else a.interpolate_frame(b,i/float(count)))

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

    Contact-aware sampling bounds all potentially contacting original faces;
    exact vertical-envelope dominance removes redundant approach samples.
    A second transform pass streams one whole assembly to the rasterizer.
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
            vertical_dominance_segments=0,vertical_dominance_poses=0,
            surface_sampled_segments=0,contact_radius_sample_savings=0,
            maximum_contact_sampling_radius_mm=0.0,
            equivalent_materialized_pose_vertex_bytes=0))
        stat['operations']+=1;seen=set()
        for origin,axes in _surface_sample_transforms(operation,profile,motion_step,field_top,stat):
            pose_count+=1;stat['sampled_path_poses']+=1
            if pose_count>MAX_PATH_POSES:
                raise ValueError('Imprint exceeds %d evaluated path poses; increase preview resolution. No potentially contacting pose was skipped.'%MAX_PATH_POSES)
            key=tuple(round(float(v),7) for v in np.concatenate((origin,axes[0],axes[1])))
            if key in seen:stat['duplicate_poses_within_operation']+=1;continue
            seen.add(key);unique_count+=1;stat['unique_path_poses']+=1
            vertices=local_vertices.dot(axes)+origin
            low=vertices.min(axis=0);high=vertices.max(axis=0)
            if low[2]>field_top+1e-7 or high[0]<0 or low[0]>sand_box.INSIDE_X or high[1]<0 or low[1]>sand_box.INSIDE_Y:continue
            # Compact records cost 96 bytes each, unlike the legacy per-pose
            # mesh arrays. The old 10,000-pose cap was not a memory/work bound.
            # Keep all records under the explicit path and live-memory budgets.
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
        proven_air_culled_poses=sum(s['proven_air_culled_poses'] for s in per_tool.values()),
        vertical_dominance_segments=sum(s['vertical_dominance_segments'] for s in per_tool.values()),
        vertical_dominance_poses=sum(s['vertical_dominance_poses'] for s in per_tool.values()),
        contact_radius_sample_savings=sum(s['contact_radius_sample_savings'] for s in per_tool.values()))
    return records,pose_count,report,(lower,upper)

def iter_compact_world_poses(records,tool_profiles):
    """Recreate every retained pose exactly; never decimate tool geometry."""
    for op_index,tool_id,origin,axes in records:
        yield op_index,tool_profiles[tool_id]['vertices'].dot(axes)+origin

def simulate(sequence,tool,surface_field=None,resolution=2.0,max_samples=60000):
    if getattr(sequence,'_gh_carving',False):
        return simulate_carving(sequence,tool,surface_field or {},resolution,max_samples)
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
    # The flat field has an exact height; SurfaceField.top includes a generic
    # correction allowance, which unnecessarily kept five millimetres of air.
    poses,pose_count,pose_report,world_bounds=compact_world_poses_multi(operations,profiles,motion_step,level)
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
        path_pose_budget=MAX_PATH_POSES,near_surface_pose_budget=MAX_PATH_POSES,
        path_pose_budget_scope='Evaluated samples after proven-above-sand whole-segment culling',
        potential_path_poses=pose_report['potential_path_poses'],
        proven_air_culled_segments=pose_report['proven_air_culled_segments'],
        proven_air_culled_poses=pose_report['proven_air_culled_poses'],
        vertical_dominance_segments=pose_report['vertical_dominance_segments'],
        vertical_dominance_poses=pose_report['vertical_dominance_poses'],
        contact_radius_sample_savings=pose_report['contact_radius_sample_savings'],
        pose_vertex_memory_budget_bytes=MAX_POSE_VERTEX_BYTES,
        stored_pose_vertex_bytes=pose_report['stored_pose_vertex_bytes'],
        compact_pose_transform_bytes=pose_report['compact_pose_transform_bytes'],
        peak_pose_working_bytes=pose_report['peak_pose_working_bytes'],
        equivalent_materialized_pose_vertex_bytes=pose_report['equivalent_materialized_pose_vertex_bytes'],
        memory_strategy=pose_report['memory_strategy'],
        unique_path_poses=pose_report['unique_path_poses'],
        deduplication='Within each operation only; different operations/tools always retain separate overlap counts.',
        maximum_translation_sample_mm=motion_step,maximum_rotation_sample_deg=2.0,
        maximum_contact_vertex_travel_mm=motion_step,
        sampling_strategy='Original triangles proven unable to reach flat sand do not set sampling density; potentially contacting vertices move <= motion_step; pure vertical envelopes use their deepest endpoint',
        stamps=len(operations),flat_sand_z=level,uniform_color_rgb=list(SAND_RGB),
        pose_seconds=pose_done-started,raster_seconds=raster_done-pose_done,
        mesh_seconds=time.perf_counter()-raster_done,total_seconds=time.perf_counter()-started,
        assumptions='Ideal cavity only. No pile-up, rebound, plastic flow, fracture, force, density or tool deflection.',
        note='Whole assembly about each selected contact frame is retained. Segments proven above sand and redundant pure-vertical lower envelopes avoid unnecessary raster work; movement/robot frames are unchanged. '
             'No depth reduction or synthetic cracks. '
             'Tilted edges can penetrate deeper than nominal contact-reference depth; nearby stamps can overlap. '
             'Grid and motion sampling still limit small-feature accuracy. This is not a collision or force check.')
    report.update(stats)
    return result,depths,report


# CARVING PREVIEW ADDITION: isolated names; ordinary stamp rasterization above is unchanged.
import numpy as _carving_np

CARVING_MAX_GRID_NODES = 65000  # A 600 x 400 mm preview at 2 mm has 60,501 nodes; the real box (settings.json) is smaller.
CARVING_MAX_INPUT_POSES = 20000
CARVING_MAX_SWEPT_POSES = 40000


def _carving_finite(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(name + ' must be finite')
    return value


def _carving_pose(frame):
    if hasattr(frame, 'point'):
        values = [list(frame.point), list(frame.xaxis), list(frame.yaxis)]
    else:
        values = frame
    a = _carving_np.asarray(values, dtype=float)
    if a.shape != (3, 3) or not _carving_np.isfinite(a).all():
        raise ValueError('Every contact frame needs finite point, X and Y vectors')
    x = a[1].copy()
    y = a[2].copy()
    if _carving_np.linalg.norm(x) < 1e-9 or _carving_np.linalg.norm(y) < 1e-9:
        raise ValueError('Contact frame axes cannot be zero')
    x /= _carving_np.linalg.norm(x)
    y -= _carving_np.dot(x, y) * x
    if _carving_np.linalg.norm(y) < 1e-9:
        raise ValueError('Contact frame axes cannot be parallel')
    y /= _carving_np.linalg.norm(y)
    z = _carving_np.cross(x, y)
    if z[2] > -math.cos(math.radians(80.0))+1e-9:
        raise ValueError('Carving preview contact tilt must be within 0..80 degrees')
    return a[0].copy(), _carving_np.column_stack((x, y, z))


def _carving_quaternion(matrix):
    """Stable rotation-matrix conversion, scalar component first."""
    m = matrix
    trace = float(_carving_np.trace(m))
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        q = [0.25*s, (m[2, 1]-m[1, 2])/s,
             (m[0, 2]-m[2, 0])/s, (m[1, 0]-m[0, 1])/s]
    else:
        i = int(_carving_np.argmax(_carving_np.diag(m)))
        if i == 0:
            s = math.sqrt(max(0.0, 1.0+m[0, 0]-m[1, 1]-m[2, 2]))*2.0
            q = [(m[2, 1]-m[1, 2])/s, 0.25*s,
                 (m[0, 1]+m[1, 0])/s, (m[0, 2]+m[2, 0])/s]
        elif i == 1:
            s = math.sqrt(max(0.0, 1.0+m[1, 1]-m[0, 0]-m[2, 2]))*2.0
            q = [(m[0, 2]-m[2, 0])/s, (m[0, 1]+m[1, 0])/s,
                 0.25*s, (m[1, 2]+m[2, 1])/s]
        else:
            s = math.sqrt(max(0.0, 1.0+m[2, 2]-m[0, 0]-m[1, 1]))*2.0
            q = [(m[1, 0]-m[0, 1])/s, (m[0, 2]+m[2, 0])/s,
                 (m[1, 2]+m[2, 1])/s, 0.25*s]
    q = _carving_np.asarray(q, dtype=float)
    return q / _carving_np.linalg.norm(q)


def _carving_rotation(q):
    w, x, y, z = q
    return _carving_np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)],
    ])


def _carving_swept(curve, spacing):
    if not curve:
        return
    previous = curve[0]
    yield previous
    for current in curve[1:]:
        qa, qb = _carving_quaternion(previous[1]), _carving_quaternion(current[1])
        cosine = float(_carving_np.dot(qa, qb))
        if cosine < 0.0:
            qb = -qb
            cosine = -cosine
        angle = 2.0 * math.acos(max(-1.0, min(1.0, cosine)))
        count = max(1, int(math.ceil(_carving_np.linalg.norm(current[0]-previous[0])/spacing)),
                    int(math.ceil(angle/math.radians(5.0))))
        for j in range(1, count+1):
            t = float(j)/count
            if cosine > 0.9995:
                q = qa*(1.0-t)+qb*t
                q /= _carving_np.linalg.norm(q)
            else:
                theta = angle*0.5
                q = (math.sin((1.0-t)*theta)*qa+math.sin(t*theta)*qb)/math.sin(theta)
            yield (previous[0]*(1.0-t)+current[0]*t, _carving_rotation(q))
        previous = current


def _carving_sections(blade_sections, blade_width, blade_thickness):
    if blade_sections is None:
        # Explicit generic fallback, a rectangular vertical blade.
        return _carving_np.array([[0.0, blade_width, blade_thickness],
                         [100.0, blade_width, blade_thickness]], dtype=float), False
    rows = []
    for row in blade_sections:
        if isinstance(row, dict):
            row = [row['depth'], row['width'], row['thickness']]
        rows.append(row)
    a = _carving_np.asarray(rows, dtype=float)
    if (a.ndim != 2 or a.shape[1] != 3 or len(a) < 2 or
            not _carving_np.isfinite(a).all() or (a < 0.0).any()):
        raise ValueError('blade_sections needs at least two finite nonnegative depth/width/thickness rows')
    if abs(a[0, 0]) > 1e-9 or (_carving_np.diff(a[:, 0]) <= 0.0).any():
        raise ValueError('Blade section depths must start at zero and increase strictly')
    if max(a[:, 1]) <= 0.0 or max(a[:, 2]) <= 0.0:
        raise ValueError('Blade sections must describe a nonzero tool')
    return a, True


def _carving_section_shell(sections, measured, pad):
    """Polygonal section shell for high-tilt rasterization, in contact coordinates."""
    count = 32 if measured else 4
    directions = ([(math.cos(2*math.pi*i/count), math.sin(2*math.pi*i/count))
                   for i in range(count)] if measured else [(-1,-1),(1,-1),(1,1),(-1,1)])
    vertices, exact, triangles = [], [], []
    for depth, width, thickness in sections:
        for x, y in directions:
            vertices.append([x*(width*.5+pad), y*(thickness*.5+pad), -depth])
            exact.append([x*width*.5, y*thickness*.5, -depth])
    for layer in range(len(sections)-1):
        for i in range(count):
            a=layer*count+i;b=layer*count+(i+1)%count
            triangles.extend(((a,b,b+count),(a,b+count,a+count)))
    for layer in (0,len(sections)-1):
        centre=len(vertices)
        vertices.append([0,0,-sections[layer,0]]);exact.append(vertices[-1][:])
        for i in range(count):triangles.append((centre,layer*count+i,layer*count+(i+1)%count))
    return (_carving_np.asarray(vertices), _carving_np.asarray(exact),
            _carving_np.asarray(triangles,dtype=int))


def _carving_high_tilt_lower(shell, point, axes, xs, ys):
    """Rasterize the section shell without dividing by the tool Z component."""
    padded, exact, triangles = shell
    world = padded.dot(axes.T)+point
    exact_world = exact.dot(axes.T)+point
    lower = _carving_np.full((len(ys),len(xs)),_carving_np.inf)
    coverage = _carving_np.zeros_like(lower,dtype=bool)
    stats={'raster_triangles':0,'triangle_grid_tests':0}
    for ids in triangles:
        _raster_triangle(lower,coverage,xs,ys,world[ids],float('inf'),stats)
    # XY footprint widening must never deepen the tool's true lowest point.
    _carving_np.maximum(lower,float(exact_world[:,2].min()),out=lower)
    return lower


def simulate_carving_terrain(curve_frames, sand_z=-40.0, bounds=(0.0, sand_box.INSIDE_X, 0.0, sand_box.INSIDE_Y),
                     resolution=8.0, blade_width=62.0, blade_thickness=4.0,
                     floor_z=sand_box.FLOOR_Z, blade_sections=None):
    """Return a reference mesh and conservation diagnostics, never robot poses.

    Sampling is deterministic. Mesh-node areas use triangle integration weights,
    so reported volume is the mesh's piecewise-linear volume relative to a flat
    base when each quad is split along its first-to-third diagonal. Sand cannot escape
    the preview boundary: truncated deposition kernels are renormalized.
    """
    sand_z = _carving_finite(sand_z, 'sand_z')
    floor_z = _carving_finite(floor_z, 'floor_z')
    resolution = _carving_finite(resolution, 'resolution')
    blade_width = _carving_finite(blade_width, 'blade_width')
    blade_thickness = _carving_finite(blade_thickness, 'blade_thickness')
    if floor_z >= sand_z:
        raise ValueError('floor_z must be below the initial sand surface')
    if not 2.0 <= resolution <= 50.0:
        raise ValueError('Preview resolution must be 2..50 mm')
    if blade_width <= 0.0 or blade_thickness <= 0.0:
        raise ValueError('Blade dimensions must be positive')
    b = _carving_np.asarray(bounds, dtype=float)
    if b.shape != (4,) or not _carving_np.isfinite(b).all() or b[1] <= b[0] or b[3] <= b[2]:
        raise ValueError('bounds must be finite xmin,xmax,ymin,ymax with positive area')
    sections, measured = _carving_sections(blade_sections, blade_width, blade_thickness)
    nx = max(1, int(math.ceil((b[1]-b[0])/resolution)))
    ny = max(1, int(math.ceil((b[3]-b[2])/resolution)))
    if (nx+1)*(ny+1) > CARVING_MAX_GRID_NODES:
        raise ValueError('Preview exceeds %d nodes; increase resolution' % CARVING_MAX_GRID_NODES)
    xs, ys = _carving_np.linspace(b[0], b[1], nx+1), _carving_np.linspace(b[2], b[3], ny+1)
    dx, dy = float(xs[1]-xs[0]), float(ys[1]-ys[0])
    grid_x, grid_y = _carving_np.meshgrid(xs, ys)
    heights = _carving_np.full((ny+1, nx+1), sand_z, dtype=float)
    areas = _carving_np.full_like(heights, dx*dy)
    areas[:, [0, -1]] *= 0.5
    areas[[0, -1], :] *= 0.5
    areas[0, 0] = areas[-1, -1] = dx*dy/3.0
    areas[0, -1] = areas[-1, 0] = dx*dy/6.0
    curves = []
    input_count = 0
    for group in curve_frames:
        poses = [_carving_pose(frame) for frame in group]
        input_count += len(poses)
        if input_count > CARVING_MAX_INPUT_POSES:
            raise ValueError('Preview exceeds %d input contact poses' % CARVING_MAX_INPUT_POSES)
        curves.append(poses)
    max_half_width = float(max(sections[:, 1]))*0.5
    max_half_thickness = float(max(sections[:, 2]))*0.5
    max_section_depth = float(sections[-1, 0])
    raster_pad = 0.35*min(dx, dy)
    spacing = max(1.0, min(dx, dy)*0.5)
    section_step = max(0.5, min(dx, dy)*0.12)
    high_tilt_shell = _carving_section_shell(sections, measured, raster_pad)
    processed = cutting = 0
    high_tilt_poses = 0
    moved_volume = 0.0
    stage_volumes = []
    for curve in curves:
        previous_point = None
        for point, axes in _carving_swept(curve, spacing):
            processed += 1
            if processed > CARVING_MAX_SWEPT_POSES:
                raise ValueError('Preview exceeds %d swept poses; increase resolution or simplify curves' % CARVING_MAX_SWEPT_POSES)
            if axes[2, 2] > -math.cos(math.radians(80.0))+1e-9:
                raise ValueError('Interpolated carving tilt exceeds 80 degrees')
            tangent = axes[:2, 0].copy()
            if _carving_np.linalg.norm(tangent) < 1e-9:
                raise ValueError('Blade long direction must have a horizontal component')
            tangent /= _carving_np.linalg.norm(tangent)
            normal = _carving_np.array([-tangent[1], tangent[0]])
            # Bound every relevant rounded-tip section, including its roll offset.
            initial_depth = max(0.0, float(heights.max())-point[2])
            relevant_depth = min(max_section_depth, (initial_depth +
                max_half_width*abs(axes[2, 0])+max_half_thickness*abs(axes[2, 1])+2*resolution)/(-axes[2, 2]))
            radial = (max_half_width+max_half_thickness+
                      relevant_depth*_carving_np.linalg.norm(axes[:2, 2])+5*resolution)
            i0 = max(0, int(math.floor((point[0]-radial-b[0])/dx)))
            i1 = min(nx+1, int(math.ceil((point[0]+radial-b[0])/dx))+1)
            j0 = max(0, int(math.floor((point[1]-radial-b[2])/dy)))
            j1 = min(ny+1, int(math.ceil((point[1]+radial-b[2])/dy))+1)
            if i1 <= i0 or j1 <= j0:
                previous_point = point
                continue
            sl = _carving_np.s_[j0:j1, i0:i1]
            rx, ry = grid_x[sl]-point[0], grid_y[sl]-point[1]
            u = rx*tangent[0]+ry*tangent[1]
            v = rx*normal[0]+ry*normal[1]
            h = heights[sl]
            high_tilt = axes[2,2] > -0.25
            lower = (_carving_high_tilt_lower(high_tilt_shell,point,axes,xs[i0:i1],ys[j0:j1])
                     if high_tilt else _carving_np.full_like(h, _carving_np.inf))
            high_tilt_poses += int(high_tilt)
            layer_count = max(1, int(math.ceil(relevant_depth/section_step)))
            for depth in ([] if high_tilt else _carving_np.linspace(0.0, relevant_depth, layer_count+1)):
                true_half_x = float(_carving_np.interp(depth, sections[:, 0], sections[:, 1]))*0.5
                true_half_y = float(_carving_np.interp(depth, sections[:, 0], sections[:, 2]))*0.5
                half_x, half_y = true_half_x+raster_pad, true_half_y+raster_pad
                z = point[2]+(-depth-rx*axes[0, 2]-ry*axes[1, 2])/axes[2, 2]
                lx = rx*axes[0, 0]+ry*axes[1, 0]+(z-point[2])*axes[2, 0]
                ly = rx*axes[0, 1]+ry*axes[1, 1]+(z-point[2])*axes[2, 1]
                if measured:
                    occupied = (lx/half_x)**2+(ly/half_y)**2 <= 1.0
                else:
                    occupied = (_carving_np.abs(lx) <= half_x) & (_carving_np.abs(ly) <= half_y)
                # Raster widening must not invent a lower tip on a rolled tool.
                physical_min = (point[2]-depth*axes[2, 2]-
                    true_half_x*abs(axes[2, 0])-true_half_y*abs(axes[2, 1]))
                z = _carving_np.maximum(z, physical_min)
                lower = _carving_np.minimum(lower, _carving_np.where(occupied, z, _carving_np.inf))
            # Under-resolved cells are conservatively widened by raster_pad.
            target = _carving_np.maximum(lower, floor_z)
            removed = _carving_np.maximum(h-target, 0.0)
            volume = float(_carving_np.sum(removed*areas[sl]))
            if volume <= 1e-10:
                previous_point = point
                continue
            cutting += 1
            moved_volume += volume
            h -= removed
            cut_mask = removed > 1e-10
            weights_removed = removed*areas[sl]
            centre_v = float(_carving_np.sum(v*weights_removed)/volume)
            centre_u = float(_carving_np.sum(u*weights_removed)/volume)
            width_u = max(resolution, float(_carving_np.max(_carving_np.abs(u[cut_mask]-centre_u))))
            width_v = max(resolution*0.45, float(_carving_np.max(_carving_np.abs(v[cut_mask]-centre_v))))
            side_offset = width_v+1.7*resolution
            sigma = 0.85*resolution
            side_delta = 0.0 if previous_point is None else float(_carving_np.dot(point[:2]-previous_point[:2], normal))
            roll = float(_carving_np.dot(-axes[:2, 2], normal))
            bias = float(_carving_np.clip(0.5*math.tanh(side_delta/max(spacing, 1.0))+0.5*roll, -0.8, 0.8))
            ridge = ((1.0+bias)*_carving_np.exp(-0.5*((v-centre_v-side_offset)/sigma)**2) +
                     (1.0-bias)*_carving_np.exp(-0.5*((v-centre_v+side_offset)/sigma)**2))
            ridge *= _carving_np.exp(-0.5*((u-centre_u)/(width_u+resolution))**4)
            # Deposit beside material currently occupied by the blade.
            ridge[_carving_np.isfinite(lower) & (lower <= _carving_np.maximum(h, sand_z)+1e-8)] = 0.0
            denominator = float(_carving_np.sum(ridge*areas[sl]))
            if denominator <= 1e-12:
                raise ValueError('No space beside the blade to redistribute displaced sand inside preview bounds')
            h += volume*ridge/denominator
            previous_point = point
        stage_volumes.append(float(_carving_np.sum((heights-sand_z)*areas)))
    if not _carving_np.isfinite(heights).all() or float(heights.min()) < floor_z-1e-8:
        raise ValueError('Terrain preview produced invalid heights')
    net_volume = float(_carving_np.sum((heights-sand_z)*areas))
    tolerance = max(1e-6, moved_volume*1e-10)
    if abs(net_volume) > tolerance:
        raise ValueError('Terrain preview volume-conservation check failed')
    vertices = _carving_np.column_stack((grid_x.ravel(), grid_y.ravel(), heights.ravel())).tolist()
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j*(nx+1)+i
            faces.append([a, a+1, a+nx+2, a+nx+1])
    return dict(vertices=vertices, faces=faces, heights=heights.tolist(), metadata=dict(
        kind='sequential_displacement_approximation', measured_surface=False,
        suitable_for_robot_height_control=False, input_contact_groups=len(curves),
        input_curves=len(curves),  # Compatibility alias; groups may be station strokes.
        input_contact_poses=input_count, evaluated_swept_poses=processed,
        cutting_poses=cutting, resolution_requested_mm=resolution,
        high_tilt_triangle_poses=high_tilt_poses,maximum_rotation_sample_deg=5.0,
        motion_target_count_unchanged=True,
        grid_spacing_mm=[dx, dy], grid_shape=[ny+1, nx+1],
        initial_sand_z=sand_z, floor_z=floor_z,
        min_z=float(heights.min()), max_z=float(heights.max()),
        cumulative_moved_volume_mm3=moved_volume,
        net_volume_change_mm3=net_volume, per_curve_net_volume_mm3=stage_volumes,
        rounded_tip_sections=measured,
        caveats=['Empirical cut-and-side-deposit preview; no granular physics, compaction, or measured material calibration.',
                 'Later strokes act on the evolving heightfield; execution order can change the result.',
                 'Separate contact groups are never swept across their intervening air transfers.',
                 'Boundary deposition is renormalized to keep displaced volume inside the preview box.',
                 'Grid rasterization widens tool sections by 0.35 grid spacings.',
                 'Preview geometry must not automatically become robot stamping heights.']))


# Existing stamp component adapter. No new GH component or port is required.
def carving_contact_groups(sequence):
    """Extract actual contact runs; never join across a lifted transfer."""
    if not getattr(sequence, '_gh_carving', False):
        raise ValueError('Carving preview requires a carving sequence')
    if getattr(sequence, '_gh_inputs_stale', False):
        raise ValueError('Update paths before the carving preview')
    groups = []
    for operation in sequence.operations:
        if not getattr(operation, 'is_carving', False):
            raise ValueError('Mixed stamp/carving preview sequences are unsupported')
        data = operation.get_motion_data()
        frames = data['frames']
        for indices in data['contact_groups']:
            if not indices:
                continue
            checked = []
            for value in indices:
                index = int(value)
                if isinstance(value, bool) or index != value or not 0 <= index < len(frames):
                    raise ValueError('Invalid carving contact frame index')
                if checked and index <= checked[-1]:
                    raise ValueError('Carving contact indices must preserve frame order')
                checked.append(index)
            groups.append([frames[i] for i in checked])
    return groups


def simulate_carving_data(sequence, surface_spec, resolution):
    """Pure numeric entry point used by tests and the existing imprint component."""
    settings = dict(getattr(sequence, '_gh_carving_preview', {}) or {})
    level = float(settings.get('sand_z', surface_spec.get('initial_level', -40.0)))
    if abs(level - float(surface_spec.get('initial_level', level))) > 1e-6:
        raise ValueError('Carving preview and path sand height differ')
    options = dict(sand_z=level, bounds=settings.get('bounds', (0, sand_box.INSIDE_X, 0, sand_box.INSIDE_Y)),
                   resolution=float(resolution), floor_z=settings.get('floor_z', sand_box.FLOOR_Z),
                   blade_width=settings.get('blade_width', 62.0),
                   blade_thickness=settings.get('blade_thickness', 4.0),
                   blade_sections=settings.get('blade_sections'))
    result = simulate_carving_terrain(carving_contact_groups(sequence), **options)
    metadata = result['metadata']
    metadata.update(stamps=sum(len(op.get_motion_data()['press_entries']) for op in sequence.operations),
                    curves=len(sequence.operations), grid_samples=len(result['vertices']),
                    resolution_mm=float(resolution),
                    maximum_imprint_depth_mm=max(0.0, level - metadata['min_z']),
                    maximum_ridge_height_mm=max(0.0, metadata['max_z'] - level),
                    footprint_source=('CAD rounded-tip sections' if options['blade_sections'] else
                                      'Approximate rectangular blade envelope'))
    return result


def simulate_carving(sequence, tool, surface_spec, resolution, max_samples=250000):
    """Same signature as stamp_imprint_v16.simulate; tool motion stays unchanged."""
    import Rhino.Geometry as rg
    result = simulate_carving_data(sequence, surface_spec, resolution)
    if len(result['vertices']) > int(max_samples):
        raise ValueError('Carving preview exceeds max_samples; increase resolution')
    mesh = rg.Mesh()
    for point in result['vertices']:
        mesh.Vertices.Add(*point)
    for face in result['faces']:
        mesh.Faces.AddFace(*face)
    mesh.Normals.ComputeNormals()
    mesh.Compact()
    if not mesh.IsValid:
        raise ValueError('Carving preview mesh is invalid')
    level = result['metadata']['initial_sand_z']
    mesh.SetUserString('CarvingPreview', '1')
    mesh.SetUserString('CarvingSandZ', repr(level))
    # Signed relief is needed: negative values describe deposited ridges.
    depths = [level - point[2] for point in result['vertices']]
    return mesh, depths, result['metadata']

