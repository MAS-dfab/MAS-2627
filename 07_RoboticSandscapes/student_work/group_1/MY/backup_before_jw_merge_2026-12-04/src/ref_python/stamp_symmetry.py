"""Conservative axial-roll symmetry of a closed convex stamp head.

This is geometric equivalence about the explicitly supplied local contact Z
axis, within a stated model tolerance. It is not collision or TCP calibration.
Unknown, open or nonconvex heads retain only zero automatic roll.
"""
import math
import numpy as np


def _arrays(mesh):
    mesh=mesh.Value if hasattr(mesh,'Value') else mesh
    if isinstance(mesh,dict):vertices=mesh['vertices'];faces=mesh['faces']
    else:
        vertices=[[p.X,p.Y,p.Z] for p in mesh.Vertices]
        faces=[[f.A,f.B,f.C] if f.IsTriangle else [f.A,f.B,f.C,f.D] for f in mesh.Faces]
    v=np.asarray(vertices,dtype=float);triangles=[]
    if v.ndim!=2 or v.shape[1]!=3 or len(v)<4 or not np.isfinite(v).all():
        raise ValueError('Finite 3D stamp vertices required')
    for face in faces:
        if len(face) not in (3,4):raise ValueError('Only triangular or quad faces supported')
        triangles.append([int(i) for i in face[:3]])
        if len(face)==4:triangles.append([int(face[0]),int(face[2]),int(face[3])])
    t=np.asarray(triangles,dtype=int)
    if not len(t) or t.min()<0 or t.max()>=len(v):raise ValueError('Invalid stamp face indices')
    return v,t


def _closed_at_tolerance(vertices,triangles,tolerance):
    """Require one connected orientable closed skin; return coherent face signs.

    Welding is used only for topology. Geometry remains unchanged for the hull,
    area and volume checks. Unused vertices must not manufacture a larger hull.
    """
    from scipy.spatial import cKDTree
    if set(int(i) for tri in triangles for i in tri)!=set(range(len(vertices))):
        raise ValueError('Unused mesh vertices: automatic roll restricted to 0')
    parent=list(range(len(vertices)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in cKDTree(vertices).query_pairs(tolerance):
        ra,rb=root(a),root(b)
        if ra!=rb:parent[rb]=ra
    edges={};faces=set()
    for index,tri in enumerate(triangles):
        ids=[root(int(i)) for i in tri]
        if len(set(ids))!=3:raise ValueError('Degenerate welded triangle')
        key=tuple(sorted(ids))
        if key in faces:raise ValueError('Duplicate welded triangle')
        faces.add(key)
        for a,b in ((ids[0],ids[1]),(ids[1],ids[2]),(ids[2],ids[0])):
            key=tuple(sorted((a,b)))
            edges.setdefault(key,[]).append((index,1 if a<b else -1))
    if not edges or any(len(entries)!=2 for entries in edges.values()):
        raise ValueError('Open or nonmanifold head')
    neighbours=[[] for _ in triangles]
    for (a,da),(b,db) in edges.values():
        relation=-da*db
        neighbours[a].append((b,relation));neighbours[b].append((a,relation))
    signs={0:1};pending=[0]
    while pending:
        a=pending.pop()
        for b,relation in neighbours[a]:
            sign=signs[a]*relation
            if b in signs:
                if signs[b]!=sign:raise ValueError('Nonorientable head skin')
            else:signs[b]=sign;pending.append(b)
    if len(signs)!=len(triangles):raise ValueError('Disconnected head skins')
    return np.asarray([signs[i] for i in range(len(triangles))],dtype=float)


def _rotated(vertices,angle):
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    m=np.asarray([[c,-s,0],[s,c,0],[0,0,1]],dtype=float)
    return vertices.dot(m.T)


def inspect_mesh(mesh,tolerance_mm=0.01):
    """Return verified roll offsets and a serializable evidence report.

    Proves the mesh is a closed skin of its convex hull, then checks both
    rotations against every original hull supporting plane. No face or vertex
    is removed from the actual tool. Nonconvex engravings are never inferred
    symmetric from their outline alone.
    """
    tol=float(tolerance_mm)
    if not math.isfinite(tol) or not 0<tol<=0.05:raise ValueError('Symmetry tolerance must be in (0, 0.05] mm')
    result=dict(allowed_rolls=[0.0],symmetry_order=1,tolerance_mm=tol,verified_convex=False,
        method='closed convex skin; bidirectional supporting-plane containment about contact Z',
        reason='Unverified geometry: keep original orientation',tested_orders={},maximum_equivalence_error_mm=0.0)
    try:
        from scipy.spatial import ConvexHull,QhullError
        v,t=_arrays(mesh)
        face_signs=_closed_at_tolerance(v,t,max(1e-7,tol*.01))
        hull=ConvexHull(v)
        # A closed topology alone can still overlap or cover the hull more than
        # once. Compare both surface area and coherently oriented enclosed
        # volume. Numerical tolerance is independent of the roll tolerance.
        q=v[t]-v.mean(axis=0)
        cross=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        areas=np.linalg.norm(cross,axis=1)*.5
        if np.any(areas<=1e-12):raise ValueError('Zero-area triangle')
        area=float(areas.sum())
        volume=abs(float(np.sum(face_signs*np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])))/6.))
        result['skin_area_relative_error']=abs(area-hull.area)/hull.area
        result['skin_volume_relative_error']=abs(volume-hull.volume)/hull.volume
        if result['skin_area_relative_error']>1e-5 or result['skin_volume_relative_error']>1e-5:
            raise ValueError('Skin area/volume does not match convex hull')
        equations=hull.equations
        signed=v.dot(equations[:,:3].T)+equations[:,3]
        # A triangle must lie wholly on ONE supporting plane. Testing vertices
        # alone would miss an engraved/concave face crossing the hull interior.
        on_face=np.min(np.max(np.abs(signed[t]),axis=1),axis=1)
        result['maximum_skin_plane_error_mm']=float(on_face.max())
        if np.any(on_face>tol):
            result['reason']='Nonconvex or engraved head: automatic roll restricted to 0';return result
        result['verified_convex']=True
        extrema=v[hull.vertices]
        passing=[]
        # These are common polygonal stamps; unsupported orders remain locked.
        for order in (2,3,4,6,8,12):
            angle=360.0/order
            error=max(0.0,float(np.max(_rotated(extrema,angle).dot(equations[:,:3].T)+equations[:,3])),
                      float(np.max(_rotated(extrema,-angle).dot(equations[:,:3].T)+equations[:,3])))
            result['tested_orders'][str(order)]=error
            if error<=tol:passing.append(order)
        if passing:
            order=max(passing);step=360.0/order
            rolls={0.0}
            for i in range(1,order):
                angle=i*step
                if angle>180.0:angle-=360.0
                rolls.add(round(angle,10))
            if 180.0 in rolls:rolls.add(-180.0)
            # Test EVERY offered offset independently: tolerance must not grow
            # through repeated approximate symmetry steps.
            accepted=[];errors=[]
            for angle in rolls:
                error=max(0.0,float(np.max(_rotated(extrema,angle).dot(equations[:,:3].T)+equations[:,3])),
                          float(np.max(_rotated(extrema,-angle).dot(equations[:,:3].T)+equations[:,3])))
                if error<=tol:accepted.append(float(angle));errors.append(error)
            result['allowed_rolls']=sorted(accepted,key=lambda a:(abs(a),a<0))
            result['symmetry_order']=order
            result['maximum_equivalence_error_mm']=max(errors)
            result['reason']='Automatic roll restricted to geometrically equivalent head orientations'
        else:result['reason']='No tested nonzero symmetry about contact Z: keep original orientation'
    except (ValueError,TypeError,KeyError,QhullError) as error:
        result['reason']='Symmetry unverified: '+str(error)
    return result


def filter_rotation_angles(report,maximum=180.0,previous=0.0,enabled=True):
    """Original pose first, then equivalent offsets within the requested limit."""
    maximum=float(maximum);previous=float(previous)
    if not math.isfinite(maximum) or not 0<=maximum<=180:raise ValueError('Maximum rotation must be 0..180 degrees')
    if not math.isfinite(previous):raise ValueError('Previous rotation must be finite')
    if not enabled:return [0.0]
    values={float(v) for v in report.get('allowed_rolls',[0.0]) if abs(float(v))<=maximum+1e-9}
    values.add(0.0)
    return sorted(values,key=lambda a:(abs(a),abs(a-previous),a<0))


def allowed_angles(mesh,maximum=180.0,previous=0.0,enabled=True,tolerance_mm=0.01):
    report=inspect_mesh(mesh,tolerance_mm)
    return filter_rotation_angles(report,maximum,previous,enabled),report
