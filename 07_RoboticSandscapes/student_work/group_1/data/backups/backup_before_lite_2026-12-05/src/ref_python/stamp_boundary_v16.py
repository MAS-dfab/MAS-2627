"""Conservative finite-height sandbox checks for rigid multi-stamp tools.

Actual GH sandbox: size from data/settings.json (box), via sand_box.py,
wall top Z=0. Triangle swept AABBs deliberately permit false positives.
This checks the supplied model path, not IK or an ABB interpolation program.
"""
import math
import numpy as np
import sand_box

BOX_XY=(0.0,sand_box.INSIDE_X, 0.0, sand_box.INSIDE_Y)
FLOOR_Z=sand_box.FLOOR_Z
WALL_TOP=0.0
WALL_THICKNESS=sand_box.WALL


def unwrap(value):
    value=value.Value if hasattr(value,'Value') else value
    return value.payload if hasattr(value,'payload') else value


def finite(value,name):
    value=float(unwrap(value))
    if not math.isfinite(value):raise ValueError(name+' must be finite')
    return value


def prepare_mesh(mesh):
    """Read Rhino mesh or a pure {vertices,faces} fixture once per solve."""
    mesh=unwrap(mesh)
    if isinstance(mesh,dict):
        vertices=mesh['vertices'];faces=mesh['faces']
    else:
        vertices=[[v.X,v.Y,v.Z] for v in mesh.Vertices]
        faces=[]
        for f in mesh.Faces:
            faces.append([f.A,f.B,f.C] if f.IsTriangle else [f.A,f.B,f.C,f.D])
    vertices=np.asarray(vertices,dtype=float)
    if vertices.ndim!=2 or vertices.shape[1]!=3 or not len(vertices) or not np.isfinite(vertices).all():
        raise ValueError('Tool mesh needs finite XYZ vertices')
    triangles=[]
    for f in faces:
        if len(f) not in (3,4):raise ValueError('Tool mesh faces must be triangles or quads')
        triangles.append([int(f[0]),int(f[1]),int(f[2])])
        if len(f)==4:triangles.append([int(f[0]),int(f[2]),int(f[3])])
    triangles=np.asarray(triangles,dtype=int)
    if not len(triangles) or triangles.min()<0 or triangles.max()>=len(vertices):
        raise ValueError('Tool mesh needs valid indexed faces for swept collision checks')
    extent_vertices=vertices
    # A linear coordinate reaches its extrema on the convex hull. Use those
    # vertices for broad bounds/floor/air-gap checks; retain every original
    # triangle for finite-wall narrow checks. No mesh decimation is involved.
    if len(vertices)>64:
        from scipy.spatial import ConvexHull,QhullError
        try:extent_vertices=vertices[ConvexHull(vertices).vertices]
        except QhullError:pass
    # Spatial leaves only select which ORIGINAL triangles need testing.
    centroids=vertices[triangles].mean(axis=1);leaves=[];centres=[];halves=[]
    def split(ids):
        if len(ids)>256:
            p=centroids[ids];axis=int(np.ptp(p,axis=0).argmax())
            order=ids[np.argsort(p[:,axis],kind='stable')];middle=len(order)//2
            split(order[:middle]);split(order[middle:]);return
        points=vertices[np.unique(triangles[ids])];a=points.min(axis=0);b=points.max(axis=0)
        leaves.append(ids);centres.append((a+b)*.5);halves.append((b-a)*.5)
    split(np.arange(len(triangles)))
    return dict(vertices=vertices,triangles=triangles,extent_vertices=extent_vertices,
                leaves=leaves,leaf_centres=np.asarray(centres),leaf_halves=np.asarray(halves),
                radius=float(np.linalg.norm(vertices,axis=1).max()))


def candidate_angles(enabled=True,maximum=180.0,step=15.0,previous=0.0):
    maximum=finite(maximum,'Maximum automatic rotation')
    step=finite(step,'Rotation search step')
    if not 0<=maximum<=180:raise ValueError('Maximum automatic rotation must be 0..180 degrees')
    if not 5<=step<=90:raise ValueError('Rotation search step must be 5..90 degrees')
    if not enabled or maximum<1e-9:return [0.0]
    values=[0.0];angle=step
    while angle<maximum-1e-9:
        values.extend((angle,-angle));angle+=step
    values.extend((maximum,-maximum))
    # Original orientation wins. Equal deviations prefer continuity with the
    # previously accepted axial offset; never override the selected tool ID.
    return sorted(set(values),key=lambda a:(abs(a),abs(a-previous),a<0))


def _world(prepared,frames,extra_arc_radius=0.0,bounds_only=False):
    if not frames:raise ValueError('No movement frames for collision check')
    origins=np.asarray([list(f.point) for f in frames],dtype=float)
    axes=np.asarray([[list(f.xaxis),list(f.yaxis),list(f.zaxis)] for f in frames],dtype=float)
    if not np.isfinite(origins).all() or not np.isfinite(axes).all():
        raise ValueError('Nonfinite movement frame')
    vertices=prepared.get('extent_vertices',prepared['vertices']) if bounds_only else prepared['vertices']
    world=np.einsum('vi,fij->fvj',vertices,axes)+origins[:,None,:]
    if len(frames)==1:
        padding=np.zeros(1);lower=world.copy();upper=world.copy()
    else:
        traces=np.einsum('fij,fij->f',axes[:-1],axes[1:])
        angles=np.arccos(np.clip((traces-1.0)*0.5,-1.0,1.0))
        # Extra radius bounds the contact-origin arc for model-mount transfers.
        # Near-sand contact interpolation needs no extra term, but keeping it
        # for every segment is a safe conservative envelope.
        padding=(prepared['radius']+finite(extra_arc_radius,'extra arc radius'))*(1.0-np.cos(angles*.5))
        lower=np.minimum(world[:-1],world[1:])-padding[:,None,None]
        upper=np.maximum(world[:-1],world[1:])+padding[:,None,None]
    return lower,upper,padding


def minimum_z(prepared,frames,extra_arc_radius=0.0):
    lower,upper,padding=_world(prepared,frames,extra_arc_radius,True)
    return float(lower[:,:,2].min())


def _leaf_bounds(prepared,frames,padding):
    axes=np.asarray([[list(f.xaxis),list(f.yaxis),list(f.zaxis)] for f in frames],dtype=float)
    origins=np.asarray([list(f.point) for f in frames],dtype=float)
    centres=np.einsum('vi,fij->fvj',prepared['leaf_centres'],axes)+origins[:,None,:]
    radii=np.einsum('vi,fij->fvj',prepared['leaf_halves'],np.abs(axes))
    lo=centres-radii;hi=centres+radii
    if len(frames)>1:
        lo=np.minimum(lo[:-1],lo[1:])-padding[:,None,None]
        hi=np.maximum(hi[:-1],hi[1:])+padding[:,None,None]
    return lo,hi,axes,origins


def _exact_wall_hit(prepared,frames,padding,leaf_data,a,b):
    lo,hi,axes,origins=leaf_data
    candidates=np.all(hi>=a-1e-7,axis=2)&np.all(lo<=b+1e-7,axis=2)
    for segment in np.flatnonzero(candidates.any(axis=1)):
        ids=np.concatenate([prepared['leaves'][i] for i in np.flatnonzero(candidates[segment])])
        points=prepared['vertices'][prepared['triangles'][ids]]
        first=np.einsum('tvi,ij->tvj',points,axes[segment])+origins[segment]
        if len(frames)>1:
            last=np.einsum('tvi,ij->tvj',points,axes[segment+1])+origins[segment+1]
            tl=np.minimum(first,last).min(axis=1)-padding[segment]
            th=np.maximum(first,last).max(axis=1)+padding[segment]
        else:tl=first.min(axis=1);th=first.max(axis=1)
        if np.any(np.all(th>=a-1e-7,axis=1)&np.all(tl<=b+1e-7,axis=1)):return True
    return False


def check_path(prepared,frames,wall_clearance=5.0,wall_top=0.0,
               floor_z=FLOOR_Z,extra_arc_radius=0.0,operation_index=None):
    """Endpoint triangle bounds plus rotational sagitta enclose each segment.

    Finite wall boxes are expanded in XYZ by wall_clearance. Above the expanded
    wall top the assembly may overhang the box. The floor halfspace is stricter
    than the finite floor panel and intentionally remains conservative.
    """
    margin=finite(wall_clearance,'Wall clearance');top=finite(wall_top,'Wall top')
    floor=finite(floor_z,'Floor Z')
    if not 0<=margin<=100:raise ValueError('Wall clearance must be 0..100 mm')
    if top<=floor:raise ValueError('Wall top must be above the sandbox floor')
    lower,upper,padding=_world(prepared,frames,extra_arc_radius,True)
    lo=lower.min(axis=(0,1));hi=upper.max(axis=(0,1))
    report=dict(ok=True,violations=[],operation_index=operation_index,
        bounds=[lo.tolist(),hi.tolist()],wall_top_mm=top,floor_z_mm=floor,
        wall_clearance_mm=margin,frame_count=len(frames),triangle_count=len(prepared['triangles']),
        maximum_rotation_padding_mm=float(padding.max()),robot_collision_checked=False,
        method='Swept triangle AABB + rotation arc padding; finite-height wall panels; conservative floor halfspace')
    if lo[2]<floor-1e-7:
        report['violations'].append('sandbox floor')
    # Most interior paths need no triangle-level query.
    interior=(lo[0]>=margin and hi[0]<=BOX_XY[1]-margin and lo[1]>=margin and hi[1]<=BOX_XY[3]-margin)
    above=lo[2]>top+margin+1e-7
    if not interior and not above:
        leaf_data=_leaf_bounds(prepared,frames,padding)
        bottom=floor-sand_box.FLOOR
        x,y,t=BOX_XY[1],BOX_XY[3],WALL_THICKNESS
        boxes=[('left X wall',[-t,-t,bottom],[0,y+t,top]),
               ('right X wall',[x,-t,bottom],[x+t,y+t,top]),
               ('lower Y wall',[0,-t,bottom],[x,0,top]),
               ('upper Y wall',[0,y,bottom],[x,y+t,top])]
        triangles=prepared['triangles']
        for name,a,b in boxes:
            a=np.asarray(a)-margin;b=np.asarray(b)+margin
            if not np.all(hi>=a) or not np.all(lo<=b):continue
            hit=_exact_wall_hit(prepared,frames,padding,leaf_data,a,b)
            if hit:report['violations'].append(name)
    report['ok']=not report['violations']
    return report
