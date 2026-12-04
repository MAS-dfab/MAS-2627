"""Stamp-only surface reference and measured height correction. No robot I/O."""
import math
import sand_box

def number(value, name):
    value=float(value)
    if not math.isfinite(value):raise ValueError(name+' must be finite')
    return value


def unwrap(value):
    value=value.Value if hasattr(value,'Value') else value
    return value.payload if hasattr(value,'payload') else value


class SurfaceSettings:
    """Non-iterable GH payload; dictionaries otherwise expand into their keys."""
    def __init__(self,payload):
        self.payload=dict(payload)

    def __repr__(self):
        return 'Stamp Surface Settings'


class _HeightSurface:
    def __init__(self,geometry,level):
        import Rhino.Geometry as rg
        self.rg=rg;self.level=level;self.brep=None;self.face=None
        geometry=unwrap(geometry)
        if geometry is not None:
            if isinstance(geometry,rg.BrepFace):self.brep=geometry.DuplicateFace(False)
            elif isinstance(geometry,rg.Surface):self.brep=geometry.ToBrep()
            elif isinstance(geometry,rg.Brep):self.brep=geometry
            else:raise ValueError('Surface input needs one Rhino Surface or single-face Brep; Mesh is not supported.')
            if not self.brep.IsValid or self.brep.Faces.Count!=1:
                raise ValueError('Surface input needs one valid face without overhangs.')
            self.face=self.brep.Faces[0];self.bbox=self.brep.GetBoundingBox(True)
            self.top=self.bbox.Max.Z
        else:self.top=level;self.bbox=None

    def at(self,x,y):
        rg=self.rg
        if self.brep is None:return rg.Point3d(x,y,self.level),rg.Vector3d.ZAxis
        hits=rg.Intersect.Intersection.ProjectPointsToBreps([self.brep],
            [rg.Point3d(x,y,self.top+100)],rg.Vector3d(0,0,-1),1e-5)
        # Some seams produce coincident projection results; count distinct heights.
        unique=[]
        for p in (hits or []):
            if not any(p.DistanceTo(q)<1e-4 for q in unique):unique.append(p)
        if len(unique)!=1:
            b=self.bbox
            raise ValueError('Surface projection at XY (%.3f, %.3f) found %d distinct intersections. '
                'Surface XY bounds: X %.3f..%.3f, Y %.3f..%.3f. Move/extend the surface or guide '
                'so the guide AND shifted stamp points are inside it; remove overhangs. No point was clamped.'
                %(x,y,len(unique),b.Min.X,b.Max.X,b.Min.Y,b.Max.Y))
        p=unique[0];ok,u,v=self.face.ClosestPoint(p)
        if not ok:raise ValueError('Could not evaluate surface normal at XY (%.3f, %.3f).'%(x,y))
        n=self.face.NormalAt(u,v)
        if self.face.OrientationIsReversed:n.Reverse()
        if n.Z<0:n.Reverse()
        if not n.Unitize() or n.Z<0.5:raise ValueError('Stamp surface must face up, with slope below 60 degrees.')
        return p,n


def _solve3(a,b):
    m=[list(row)+[v] for row,v in zip(a,b)]
    for i in range(3):
        pivot=max(range(i,3),key=lambda j:abs(m[j][i]))
        if abs(m[pivot][i])<1e-10:raise ValueError('Probe points must include at least three non-collinear XY locations.')
        m[i],m[pivot]=m[pivot],m[i];d=m[i][i]
        m[i]=[v/d for v in m[i]]
        for j in range(3):
            if j!=i:
                q=m[j][i];m[j]=[x-q*y for x,y in zip(m[j],m[i])]
    return [row[3] for row in m]


def _hull(points):
    points=sorted(set(points))
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    lo=[]
    for p in points:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
        lo.append(p)
    hi=[]
    for p in reversed(points):
        while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
        hi.append(p)
    return lo[:-1]+hi[:-1]


class SurfaceField:
    """Vertical height correction with normals recomputed from corrected slopes.

    A measured surface replaces the target at gain=1. Probe points fit an affine
    residual-height plane; one probe is a UNIFORM offset estimate. Three or more
    probes are only trusted inside their XY convex hull. No force sensing occurs.
    """
    def __init__(self,spec=None,level=-10):
        import Rhino.Geometry as rg
        self.rg=rg;spec=unwrap(spec)
        if not isinstance(spec,dict):spec={'target':spec}
        self.spec=spec
        self.level=number(spec.get('initial_level',level),'initial_level')
        self.base=_HeightSurface(spec.get('target'),self.level)
        self.dz=number(spec.get('dz',0),'dz')
        self.gain=number(spec.get('correction_gain',1),'correction_gain')
        self.limit=number(spec.get('max_correction',5),'max_correction')
        if not 0<=self.gain<=1 or not 0<self.limit<=30:
            raise ValueError('correction_gain must be 0..1 and max_correction must be >0..30 mm.')
        if abs(self.dz)>self.limit:raise ValueError('Absolute dz exceeds max_correction; no silent clamping.')
        measured=unwrap(spec.get('measured'))
        self.measured=_HeightSurface(measured,self.level) if measured is not None else None
        raw=spec.get('probe_points',spec.get('probes',[])) or []
        self.probes=[]
        for q in raw:
            q=unwrap(q)
            if hasattr(q,'X'):p=[q.X,q.Y,q.Z]
            else:p=list(q)
            if len(p)!=3:raise ValueError('Each probe needs an actual measured XYZ position.')
            self.probes.append([number(v,'probe coordinate') for v in p])
        if self.measured is not None and self.probes:
            raise ValueError('Choose either a measured surface or probe points, not both.')
        if len(self.probes)==2:raise ValueError('Use one probe for uniform height offset, or >=3 non-collinear probes for tilt correction.')
        self.fit=[0.,0.,0.];self.origin=[0.,0.];self.hull=None;self.fit_max_residual=0.
        if self.probes:
            values=[]
            for x,y,z in self.probes:
                p,n=self.base.at(x,y);residual=z-p.Z
                if abs(self.dz+self.gain*residual)>self.limit:
                    raise ValueError('Measured probe height correction exceeds max_correction.')
                values.append((x,y,residual))
            if len(values)==1:self.fit=[values[0][2],0.,0.]
            else:
                ox=sum(v[0] for v in values)/len(values);oy=sum(v[1] for v in values)/len(values)
                self.origin=[ox,oy];rows=[[1,x-ox,y-oy] for x,y,z in values]
                mat=[[sum(r[i]*r[j] for r in rows) for j in range(3)] for i in range(3)]
                rhs=[sum(r[i]*v[2] for r,v in zip(rows,values)) for i in range(3)]
                self.fit=_solve3(mat,rhs);self.hull=_hull([(x,y) for x,y,z in values])
                self.fit_max_residual=max(abs(sum(a*b for a,b in zip(r,self.fit))-v[2]) for r,v in zip(rows,values))
        self.top=max(self.base.top,self.measured.top if self.measured else self.base.top)+self.limit
        self.kind='measured surface' if self.measured else ('probe plane fit' if self.hull else ('single-probe uniform offset' if self.probes else 'target + manual dz'))

    def at(self,x,y):
        x=number(x,'x');y=number(y,'y');p,n=self.base.at(x,y)
        gx=-n.X/n.Z;gy=-n.Y/n.Z
        if self.hull is not None:
            for a,b in zip(self.hull,self.hull[1:]+self.hull[:1]):
                if (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) < -1e-7:
                    raise ValueError('Stamp XY (%.3f, %.3f) is outside measured-probe coverage. Add probes surrounding all stamp and shifted points.'%(x,y))
        if self.measured:
            q,m=self.measured.at(x,y);delta=q.Z-p.Z
            dx=-m.X/m.Z-gx;dy=-m.Y/m.Z-gy
        else:
            a,b,c=self.fit;delta=a+b*(x-self.origin[0])+c*(y-self.origin[1]);dx=b;dy=c
        shift=self.dz+self.gain*delta
        if abs(shift)>self.limit+1e-8:
            raise ValueError('Height correction %.3f mm at XY (%.3f, %.3f) exceeds max_correction %.3f mm.'%(shift,x,y,self.limit))
        normal=self.rg.Vector3d(-(gx+self.gain*dx),-(gy+self.gain*dy),1)
        normal.Unitize()
        if normal.Z<0.5:raise ValueError('Corrected surface slope exceeds the 60 degree design limit.')
        return self.rg.Point3d(x,y,p.Z+shift),normal

    def frame(self,p,n,heading,rotation=0):
        from compas.geometry import Frame
        rg=self.rg;x=rg.Vector3d(*heading);x=x-n*(x*n)
        if not x.Unitize():raise ValueError('Guide tangent is parallel to the corrected normal.')
        z=-n;y=rg.Vector3d.CrossProduct(z,x);a=math.radians(rotation)
        x2=x*math.cos(a)-y*math.sin(a);y2=rg.Vector3d.CrossProduct(z,x2)
        return Frame([p.X,p.Y,p.Z],[x2.X,x2.Y,x2.Z],[y2.X,y2.Y,y2.Z])

    def preview(self):
        """Approximate mesh display only; movement queries the exact height field."""
        rg=self.rg
        if self.hull:
            xs=[p[0] for p in self.hull];ys=[p[1] for p in self.hull]
            bounds=min(xs),max(xs),min(ys),max(ys)
        elif self.base.bbox:
            b=self.base.bbox;bounds=b.Min.X,b.Max.X,b.Min.Y,b.Max.Y
        else:bounds=0.,sand_box.INSIDE_X,0.,sand_box.INSIDE_Y
        mesh=rg.Mesh();index={};count=20
        for i in range(count+1):
            for j in range(count+1):
                x=bounds[0]+(bounds[1]-bounds[0])*i/count
                y=bounds[2]+(bounds[3]-bounds[2])*j/count
                try:p,n=self.at(x,y)
                except ValueError:continue
                index[i,j]=mesh.Vertices.Add(p)
        for i in range(count):
            for j in range(count):
                keys=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if all(k in index for k in keys):mesh.Faces.AddFace(*[index[k] for k in keys])
        mesh.Normals.ComputeNormals();mesh.Compact()
        return mesh if mesh.Faces.Count else None
