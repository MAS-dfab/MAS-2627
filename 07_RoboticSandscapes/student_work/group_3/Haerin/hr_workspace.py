"""Group 3 workspace layout, in local work-object millimetres."""
import math

def bounds(workspace, material):
    width=float(workspace['x_mm']);length=float(workspace['y_mm'])
    divider=float(workspace['divider_mm'])
    if not 0<=divider<length:raise ValueError('Invalid divider thickness')
    split=float(workspace.get('split_y_mm',length/2))
    if material=='LS':return (0.,width,0.,split-divider/2)
    if material=='OS':return (0.,width,split+divider/2,length)
    raise ValueError('Choose LS or OS')

def grid(workspace,material,x_count,y_count,margin,level):
    x0,x1,y0,y1=bounds(workspace,material)
    nx,ny=int(x_count),int(y_count);m=float(margin);z=float(level)
    if nx<1 or ny<1 or m<0:raise ValueError('Counts must be positive and margin nonnegative')
    if 2*m>=min(x1-x0,y1-y0):raise ValueError('Margin leaves no room in selected compartment')
    def values(lo,hi,n):return [(lo+hi)/2] if n==1 else [lo+i*(hi-lo)/(n-1) for i in range(n)]
    return [[x,y,z] for y in values(y0+m,y1-m,ny) for x in values(x0+m,x1-m,nx)]

def check_frames(sequence,workspace,material):
    """TCP-centre checks only; not a collision/reachability model."""
    x0,x1,y0,y1=bounds(workspace,material)
    floor=-float(workspace.get('depth_mm',73.))
    for i,operation in enumerate(sequence.operations):
        for frame in operation.get_frames():
            p=frame.point
            if not (x0<=p.x<=x1 and y0<=p.y<=y1):
                raise ValueError('Point %d path leaves %s or crosses divider'%(i,material))
            if p.z<floor:raise ValueError('Point %d TCP is below box floor'%i)
