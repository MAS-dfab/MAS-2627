"""Shared GH planning functions and explicit, staged robot execution.

No robot modules are imported, and no connection is made, when GH imports this
file. GH buttons start a hidden worker; opening either file never moves a robot.
Units: mm, N, seconds.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time
import uuid
import threading
import subprocess
import tempfile
import traceback
import io
from datetime import datetime, timezone

from compas.geometry import Frame, Point, Vector, Transformation, Rotation
from compas.datastructures import Mesh

SCHEMA = 'group03-flatten-en-v3'
HERE = Path(__file__).resolve().parent
PROBE_CODE = 70
MODEL_CACHE = {}
ENVELOPE_CACHE = {}
PLAN_CACHE = {}
RUN_HANDLES = {}
MOVE_CODE = 71
PATH_CAPACITY = 512
SESSION_CACHE = {}
IO_WARNINGS = {}


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(value):
    def stable(v):
        if isinstance(v,float):return round(v,6)
        if isinstance(v,dict):return {k:stable(x) for k,x in v.items()}
        if isinstance(v,(tuple,list)):return [stable(x) for x in v]
        return v
    return hashlib.sha256(json.dumps(stable(value), sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def equivalent(a,b):
    # GH Python 3.9 and the runner's Python 3.12 may differ in the last bits
    # of normalized geometry. One millionth of a millimeter is immaterial.
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-6)
    if isinstance(a,dict) and isinstance(b,dict):
        return set(a)==set(b) and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    return a==b


def retry_file_access(operation, timeout=1.):
    """Bounded retry for Windows sharing violations (including antivirus scans)."""
    deadline=time.monotonic()+timeout
    while True:
        try:return operation()
        except OSError as error:
            transient=isinstance(error,PermissionError) or getattr(error,'winerror',None) in (5,32,33)
            if not transient or time.monotonic()>=deadline:raise
            time.sleep(.015)


def json_reader(path):
    # Hold the Windows file handle only for the byte read. Parse the immutable
    # snapshot after closing it, so JSON processing cannot delay replacement.
    with open(str(path),'rb') as stream:payload=stream.read()
    return io.StringIO(payload.decode('utf-8-sig'))


def read_json(path):
    def read():
        with json_reader(path) as stream:return json.load(stream)
    return retry_file_access(read)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('w', encoding='utf-8', newline='\n') as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write('\n')
        retry_file_access(lambda:os.replace(str(temporary),str(path)))
    finally:
        if temporary.exists():
            retry_file_access(temporary.unlink)


def vector3(value):
    if hasattr(value, 'Value'):
        value = value.Value
    if hasattr(value, 'X'):
        value = [value.X, value.Y, value.Z]
    if isinstance(value, str):
        import re
        value = re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', value)
    values = [float(v) for v in value]
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError('A point needs three finite numbers.')
    return values


def frame_data(frame):
    return [list(frame.point), list(frame.xaxis), list(frame.yaxis)]


def as_frame(value):
    if len(value) != 3:
        raise ValueError('A frame needs point, X axis and Y axis.')
    point, xaxis, yaxis = [vector3(v) for v in value]
    x, y = Vector(*xaxis), Vector(*yaxis)
    if abs(x.length - 1) > 1e-5 or abs(y.length - 1) > 1e-5 or abs(x.dot(y)) > 1e-5:
        raise ValueError('Frame axes must be orthonormal.')
    return Frame(point, xaxis, yaxis)


def defaults():
    return dict(robot_ip='192.168.10.10', origin=[502.50, -771.91, 76.26],
                xpoint=[501.88, -372.19, 78.97], xypoint=[-96.94, -772.59, 78.43],
                tcp=[[-.06, -2.06, 79.19], [1, 0, 0], [0, 1, 0]],
                divider=283., divider_thickness=20., side=1, box_depth=73.,
                nx=3, ny=3, yaw=0., mount_yaw=90., edge_clearance=8.,
                start_z=10., min_z=-60., contact_force=5., probe_speed=4.,
                probe_timeout=35., probe_force_cap=15., sweep_force_cap=25.,
                spacing=20., axis=0, sweep_speed=20., entry_speed=3., redistribute_extra=1., level_offset=0.,
                max_cut=3., clearance=30., approach_speed=25., accel=50.,
                tolerance=2., verify_extra=1,plan_mode=0,finish_mode=0,preview_source=0,report_box_z=1)


def validated_settings(settings):
    s = defaults()
    unknown = set(settings) - set(s)
    if unknown:
        raise ValueError('Unknown settings: ' + ', '.join(sorted(unknown)))
    s.update(copy.deepcopy(settings))
    for key in ('origin', 'xpoint', 'xypoint'):
        s[key] = vector3(s[key])
    s['tcp'] = frame_data(as_frame(s['tcp']))
    integers = ('nx', 'ny', 'side', 'axis', 'verify_extra','plan_mode','finish_mode','preview_source','report_box_z')
    for key in s:
        if key in ('origin', 'xpoint', 'xypoint', 'tcp', 'robot_ip'):
            continue
        value = float(s[key])
        if not math.isfinite(value):
            raise ValueError(key + ' must be finite.')
        if key in integers:
            if int(value) != value:
                raise ValueError(key + ' must be an integer.')
            s[key] = int(value)
        else:
            s[key] = value
    if not (2 <= s['nx'] <= 15 and 2 <= s['ny'] <= 15):
        raise ValueError('Use 2..15 survey points in each direction; start with 3 x 3.')
    if s['side'] not in (0, 1) or s['axis'] not in (0, 1):
        raise ValueError('Compartment and sweep axis must be 0 or 1.')
    if any(s[k] not in (0,1) for k in ('plan_mode','finish_mode','preview_source','report_box_z')):
        raise ValueError('Plan, finish, preview and report selectors must be 0 or 1.')
    positive = ('box_depth', 'divider_thickness', 'edge_clearance', 'probe_speed', 'probe_timeout',
                'contact_force', 'probe_force_cap', 'sweep_force_cap', 'spacing', 'sweep_speed', 'entry_speed',
                'max_cut', 'clearance', 'approach_speed', 'accel', 'tolerance')
    if any(s[key] <= 0 for key in positive):
        raise ValueError('Speeds, spacing, clearances and force limits must be positive.')
    if not (0 < s['contact_force'] < s['probe_force_cap'] <= 30):
        raise ValueError('Require 0 < contact force < probe force cap <= 30 N.')
    if not (1 <= s['probe_speed'] <= 5 and 1 <= s['entry_speed'] <= 5 and 1 <= s['sweep_speed'] <= 30 and s['approach_speed'] <= 30):
        raise ValueError('Probe and entry speeds must be 1..5 mm/s; sweep and approach at most 30 mm/s.')
    if not (5 <= s['start_z'] <= 150 and -s['box_depth'] + 8 <= s['min_z'] < s['start_z']):
        raise ValueError('Probe lower limit must stay at least 8 mm above the box floor.')
    if s['probe_timeout'] > 120 or s['accel'] > 150 or s['verify_extra'] not in (0,1):
        raise ValueError('Timeout <= 120 s, acceleration <= 150 mm/s2, extra checks on/off.')
    if s['clearance'] < 10 or abs(s['level_offset']) > 15 or s['sweep_force_cap'] > 50:
        raise ValueError('Clearance >= 10 mm, level offset within +/-15 mm, force cap <= 50 N.')
    if not 0 <= s['redistribute_extra'] <= 3:
        raise ValueError('Redistribute extra bite must be 0..3 mm.')
    import ipaddress
    ipaddress.ip_address(str(s['robot_ip']))
    return s


def work_geometry(s):
    origin = Point(*s['origin'])
    vx, vy = Point(*s['xpoint']) - origin, Point(*s['xypoint']) - origin
    if vx.length < 100 or vy.length < 100 or vx.cross(vy).length < 1:
        raise ValueError('Invalid work-object calibration.')
    work = Frame(origin, vx, vy)
    length, width = vx.length, vy.dot(work.yaxis)
    if not 0 < s['divider'] < width - s['divider_thickness']:
        raise ValueError('Divider must lie inside the calibrated box.')
    y0, y1 = (0., s['divider']) if s['side'] == 0 else (s['divider'] + s['divider_thickness'], width)
    return work, [0., length, y0, y1], [length, width]


def local_to_world(work, point):
    return work.point + work.xaxis * point[0] + work.yaxis * point[1] + work.zaxis * point[2]


def world_to_local(work, point):
    delta = Point(*point) - work.point
    return [delta.dot(work.xaxis), delta.dot(work.yaxis), delta.dot(work.zaxis)]


def target_frame(work, xyz, yaw):
    angle = math.radians(yaw)
    x = work.xaxis * math.cos(angle) + work.yaxis * math.sin(angle)
    y = work.xaxis * math.sin(angle) - work.yaxis * math.cos(angle)
    return Frame(local_to_world(work, xyz), x, y)


def convex_hull(points):
    points = sorted(set((round(p[0], 8), round(p[1], 8)) for p in points))
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower, upper = [], []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def resolve_model(value, directory):
    if value:
        path = Path(str(value).strip().strip('"')).expanduser()
        path = path if path.is_absolute() else Path(directory) / path
        path = Path(os.path.abspath(str(path)))
        if not path.is_file():
            raise ValueError('Selected OBJ does not exist: ' + str(path))
        return path.resolve()
    for folder in ('end effector', ''):
        path = Path(directory) / folder / 'end_effector_tap_sweep_refined.obj'
        if path.is_file():
            return path.resolve()
    raise ValueError('Select the printed end_effector_tap_sweep_refined.obj in Tool model.')


def model_info(path):
    path = Path(path).resolve()
    stat = path.stat()
    key = (str(path), stat.st_size, stat.st_mtime_ns)
    if key not in MODEL_CACHE:
        mesh = Mesh.from_obj(path)
        if not mesh.is_valid() or not mesh.is_closed() or not mesh.is_manifold():
            raise ValueError('Tool OBJ must be a closed manifold mesh.')
        MODEL_CACHE.clear()
        MODEL_CACHE[key] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               vertices=[mesh.vertex_coordinates(k) for k in mesh.vertices()])
    return MODEL_CACHE[key]


def tool_envelope(model, tcp, yaw, mount_yaw=0.):
    cache_key=digest([model['sha256'],tcp,yaw,mount_yaw])
    if cache_key in ENVELOPE_CACHE:
        return copy.deepcopy(ENVELOPE_CACHE[cache_key])
    inverse = Transformation.from_frame(as_frame(tcp)).inverse()
    local = [Point(*p).transformed(inverse) for p in model['vertices']]
    # target_frame has a downward Z axis. A positive TCP-local mounting
    # rotation therefore subtracts from the work-plane yaw in this projection.
    a = math.radians(yaw-mount_yaw)
    projected = [[math.cos(a)*p.x + math.sin(a)*p.y, math.sin(a)*p.x - math.cos(a)*p.y, -p.z] for p in local]
    lowest = min(p[2] for p in projected)
    if abs(lowest) > .5:
        raise ValueError('OBJ contact face and TCP differ by {:.2f} mm. Select the matching tool/TCP.'.format(lowest))
    contact = [p for p in projected if abs(p[2] - lowest) < 1e-5]
    hull = convex_hull(contact)
    if len(hull) < 3:
        raise ValueError('A planar contact face is required for this workflow.')
    radius = float('inf')
    for p, q in zip(hull, hull[1:] + hull[:1]):
        cross = p[0]*q[1] - p[1]*q[0]
        if cross <= 0:
            raise ValueError('TCP must lie inside the planar contact face.')
        radius = min(radius, cross / math.hypot(q[0]-p[0], q[1]-p[1]))
    answer=dict(bounds=[min(p[0] for p in projected), max(p[0] for p in projected),
                        min(p[1] for p in projected), max(p[1] for p in projected)],
                contact_bounds=[min(p[0] for p in contact), max(p[0] for p in contact),
                                min(p[1] for p in contact), max(p[1] for p in contact)],
                contact_radius=radius)
    if len(ENVELOPE_CACHE)>20:ENVELOPE_CACHE.clear()
    ENVELOPE_CACHE[cache_key]=answer
    return copy.deepcopy(answer)


def spaced(a, b, count):
    return [a + (b-a)*i/(count-1) for i in range(count)]


def result_token(results):
    return digest({key: results.get(key) for key in ('id', 'survey_key', 'status', 'points', 'simulated')})


def measurement_stats(results, survey_key):
    if not results:
        return None, 'No full survey yet. Run Start check, then Survey.'
    if results.get('survey_key') != survey_key:
        return None, 'Measurements do not match the current tool/calibration/probe settings. Measure again.'
    if results.get('status') != 'complete' or any(p.get('status') != 'ok' for p in results.get('points', [])):
        return None, 'Measurements are incomplete. Read the failed point labels and measure again.'
    heights = [float(p['local_xyz'][2]) for p in results['points']]
    if not heights or not all(math.isfinite(h) for h in heights):
        return None, 'Invalid measurement heights.'
    stats = dict(median=statistics.median(heights), minimum=min(heights), maximum=max(heights),
                 spread=max(heights)-min(heights), count=len(heights),mean=statistics.mean(heights),
                 std=statistics.pstdev(heights))
    return stats, 'Measured ' + str(len(heights)) + ' points.'


def survey_layout(s,model):
    work, box, dimensions = work_geometry(s)
    envelope = tool_envelope(model, s['tcp'], s['yaw'],s['mount_yaw'])
    e = envelope['bounds']; margin = s['edge_clearance']
    allowed = [box[0]+margin-e[0], box[1]-margin-e[1], box[2]+margin-e[2], box[3]-margin-e[3]]
    if allowed[1]-allowed[0] < 10 or allowed[3]-allowed[2] < 10:
        raise ValueError('Tool envelope and wall clearance leave no working area.')
    probe = []
    for row, y in enumerate(spaced(allowed[2], allowed[3], s['ny'])):
        xs = spaced(allowed[0], allowed[1], s['nx'])
        if row % 2:
            xs.reverse()
        for x in xs:
            start = [x, y, s['start_z']]
            probe.append(dict(index=len(probe)+1, local_start=start,
                              frame=frame_data(target_frame(work, start, s['yaw']))))
    return work,box,dimensions,envelope,allowed,probe


def area_mean(points,nx,ny):
    """Integral mean of the bilinear grid surface (trapezoidal area weights)."""
    if len(points)!=nx*ny:raise ValueError('Area mean requires a complete rectangular survey.')
    total=weight_sum=0.
    for point in points:
        row,col=divmod(point['index']-1,nx)
        weight=(1 if row in (0,ny-1) else 2)*(1 if col in (0,nx-1) else 2)
        total+=weight*point['local_xyz'][2];weight_sum+=weight
    return total/weight_sum


def serpentine_path(allowed,axis,level,spacing,reverse=False):
    # Rounded in-plane U-turns. Their complete convex hull stays inside the
    # tool-envelope inset, including the half-pitch bulge at each end.
    lo,hi=(allowed[0],allowed[1]) if axis==0 else (allowed[2],allowed[3])
    bottom,top=(allowed[2],allowed[3]) if axis==0 else (allowed[0],allowed[1])
    count=max(2,int(math.ceil((top-bottom)/spacing))+1)
    pitch=(top-bottom)/(count-1);radius=min(pitch/2,(hi-lo)/6)
    if radius<.5:raise ValueError('The selected area is too narrow for connected turns.')
    left,right=lo+radius,hi-radius;path=[]
    def point(x,y):return [x,y,level] if axis==0 else [y,x,level]
    for row,y in enumerate(spaced(bottom,top,count)):
        direction=1 if row%2==0 else -1
        if row==0:path.append(point(left,y))
        end=right if direction==1 else left
        path.append(point(end,y))
        if row<count-1:
            # A half-ellipse handles a pitch larger than the available turn width.
            for k in range(1,7):
                angle=-math.pi/2+math.pi*k/6
                path.append(point(end+direction*radius*math.cos(angle),y+pitch/2+(pitch/2)*math.sin(angle)))
    if reverse:
        for p in path:p[axis]=lo+hi-p[axis]
    return path,pitch


def redistribution_ramp(points,entry_z,cut_z):
    """Enter while translating along the existing safe route, not by a plunge.

    Both heights are inferred from the original Survey; this is an open-loop
    toolpath. A force cap still aborts if changed sand resists the planned path.
    """
    lengths=[math.dist(a[:2],b[:2]) for a,b in zip(points,points[1:])]
    total=sum(lengths)
    if total<5:raise ValueError('Redistribution route is too short for a ramp.')
    ramp=min(total*.65,max(30.,4.*max(0,entry_z-cut_z)))
    result=[points[0][:2]+[entry_z]];distance=0.;end_index=None
    for a,b,length in zip(points,points[1:],lengths):
        if length<1e-7:continue
        if distance < ramp <= distance+length:
            t=(ramp-distance)/length
            result.append([a[k]+(b[k]-a[k])*t for k in range(2)]+[cut_z]);end_index=len(result)-1
        distance+=length
        z=entry_z+(cut_z-entry_z)*min(1.,distance/ramp)
        point=b[:2]+[z]
        if math.dist(result[-1],point)>1e-7:result.append(point)
    if end_index is None:raise ValueError('Cannot construct redistribution ramp.')
    return result,end_index,ramp


def perimeter_parameter(point,bounds):
    x0,x1,y0,y1=bounds;w=x1-x0;h=y1-y0;x,y=point
    edge=min(range(4),key=lambda k:(abs(y-y0),abs(x-x1),abs(y-y1),abs(x-x0))[k])
    return (x-x0,w+y-y0,w+h+x1-x,2*w+h+y1-y)[edge]


def perimeter_point(t,bounds):
    x0,x1,y0,y1=bounds;w=x1-x0;h=y1-y0;t=t%(2*(w+h))
    if t<=w:return [x0+t,y0]
    if t<=w+h:return [x1,y0+t-w]
    if t<=2*w+h:return [x1-(t-w-h),y1]
    return [x0,y1-(t-2*w-h)]


def edge_arc(point,bounds,distance):
    x0,x1,y0,y1=bounds;w=x1-x0;h=y1-y0;period=2*(w+h)
    if min(w,h)<1:return [point[:2]]
    start=perimeter_parameter(point,bounds);distance=min(distance,period*.25);end=start+distance
    knots=[start]+sorted(t for lap in (0,1) for corner in (0,w,w+h,2*w+h,period)
                         for t in (lap*period+corner,) if start+1e-6<t<end-1e-6)+[end]
    answer=[]
    for t in knots:
        p=perimeter_point(t,bounds)
        if not answer or math.dist(p,answer[-1])>1e-6:answer.append(p)
    return answer


def feed_for_profile(points,speed,vertical_speed):
    for a,b in zip(points,points[1:]):
        drop=abs(b[2]-a[2])
        if drop>1e-8:speed=min(speed,vertical_speed*math.dist(a,b)/drop)
    return speed


def plan_flatten_phases(s,work,allowed,probe,results,target,pitch,clearance):
    phases=[];samples={p['index']:p for p in results['points']};planned={p['index']:p['local_start'][:2] for p in probe}
    xs=sorted(set(round(p[0],6) for p in planned.values()));ys=sorted(set(round(p[1],6) for p in planned.values()))
    center=[(allowed[0]+allowed[1])/2,(allowed[2]+allowed[3])/2]
    def radius(p):return max(abs((p[0]-center[0])/(allowed[1]-allowed[0])*2),abs((p[1]-center[1])/(allowed[3]-allowed[2])*2))
    def ring(p):
        row,col=divmod(p['index']-1,s['nx'])
        return min(row,col,s['ny']-1-row,s['nx']-1-col)
    def ring_bounds(k):return [xs[k],xs[-k-1],ys[k],ys[-k-1]]
    def add(kind,level,points,**details):
        if len(points)>PATH_CAPACITY:raise ValueError('Path exceeds 512 waypoints. Increase Lane spacing.')
        if any(not (allowed[0]-1e-5<=p[0]<=allowed[1]+1e-5 and allowed[2]-1e-5<=p[1]<=allowed[3]+1e-5) for p in points):
            raise ValueError('A path lies outside the allowed TCP-center area.')
        blends=[0.]*len(points)
        for i in range(1,len(points)-1):blends[i]=min(3.,math.dist(points[i-1],points[i])/4,math.dist(points[i],points[i+1])/4)
        phases.append(dict(kind=kind,level=level,local=points,frames=[frame_data(target_frame(work,p,s['yaw'])) for p in points],
            blends=blends,entry=frame_data(target_frame(work,points[0][:2]+[clearance],s['yaw'])),
            exit=frame_data(target_frame(work,points[-1][:2]+[clearance],s['yaw'])),
            length_mm=sum(math.dist(a,b) for a,b in zip(points,points[1:])),**details))
    # Ring priority and clockwise traversal prevent alternating unrelated sides.
    # Each source finishes all its layers before the next source is visited.
    highs=[p for p in samples.values() if p['local_xyz'][2]>target+.25]
    lows=[p for p in samples.values() if p['local_xyz'][2]<target-.25]
    ordered=[]
    for k in sorted({ring(p) for p in highs}):
        band=[p for p in highs if ring(p)==k];b=ring_bounds(k);period=2*((b[1]-b[0])+(b[3]-b[2]))
        first=max(band,key=lambda p:p['local_xyz'][2]);origin=perimeter_parameter(planned[first['index']],b)
        ordered.extend(sorted(band,key=lambda p:(perimeter_parameter(planned[p['index']],b)-origin)%max(period,1e-6)))
    for source in ordered:
        xy=planned[source['index']];k=ring(source);b=ring_bounds(k);height=source['local_xyz'][2]
        inward=[p for p in lows if radius(planned[p['index']])<radius(xy)-1e-5]
        if inward:
            sink=min(inward,key=lambda p:math.dist(xy,planned[p['index']])/max(.25,target-p['local_xyz'][2]))
            destination=planned[sink['index']];destination_height=sink['local_xyz'][2];sink_index=sink['index']
        else:
            destination=center[:];sink_index=None
            # A weighted estimate at the center uses existing data only.
            weights=[(1/max(1.,math.dist(center,planned[p['index']]))**2,p) for p in samples.values()]
            destination_height=sum(w*p['local_xyz'][2] for w,p in weights)/sum(w for w,p in weights)
            if math.dist(xy,destination)<1:
                if not lows:continue
                sink=min(lows,key=lambda p:math.dist(xy,planned[p['index']]))
                destination=planned[sink['index']];destination_height=sink['local_xyz'][2];sink_index=sink['index']
        steps=max(1,int(math.ceil((height-target)/s['max_cut'])))
        if steps>20:raise ValueError('More than 20 depth steps at one source. Review Target offset and Pass depth.')
        previous=None
        for layer in range(1,steps+1):
            nominal=height+(target-height)*layer/steps;cut=max(target,nominal-s['redistribute_extra'])
            if previous is not None and abs(cut-previous)<1e-6:continue
            previous=cut;entry_z=height+2.
            edge=edge_arc(xy,b,max(30.,4*(entry_z-cut)))
            if len(edge)<2:
                length=math.dist(xy,destination)
                if length<5:continue
                edge=[xy[:],[(xy[i]+destination[i])/2 for i in range(2)]]
            distances=[0.]
            for a,c in zip(edge,edge[1:]):distances.append(distances[-1]+math.dist(a,c))
            length=distances[-1]
            points=[p[:]+[entry_z+(cut-entry_z)*d/length] for p,d in zip(edge,distances)]
            split=len(points)-1
            end_z=max(target,min(cut,destination_height))
            if math.dist(points[-1][:2],destination)<1e-6:continue
            points.append(destination[:]+[end_z])
            add('redistribute',cut,points,source_index=source['index'],source_indices=[source['index']],sink_index=sink_index,
                ring=k,source_order=next(i+1 for i,p in enumerate(ordered) if p['index']==source['index']),
                source_step=layer,source_steps=steps,nominal_level=nominal,extra_bite=s['redistribute_extra'],
                survey_entry_height=height,entry_height=entry_z,destination_survey_z=destination_height,destination_level=end_z,
                ramp_end_index=split,ramp_length_mm=length,
                ramp_speed=feed_for_profile(points[:split+1],s['sweep_speed'],s['entry_speed']),
                transport_speed=feed_for_profile(points[split:],s['sweep_speed'],s['entry_speed']))
            if len(phases)>128:raise ValueError('More than 128 source routes. Increase Pass depth or reduce grid density.')
    axis=s['axis'];mid=(allowed[axis*2]+allowed[axis*2+1])/2
    near=[p['local_xyz'][2] for p in samples.values() if planned[p['index']][axis]<=mid]
    far=[p['local_xyz'][2] for p in samples.values() if planned[p['index']][axis]>mid]
    reverse=bool(near and far and statistics.mean(far)>statistics.mean(near))
    for number,finish_axis in enumerate((axis,1-axis) if s['finish_mode']==0 else (axis,)):
        path,actual_pitch=serpentine_path(allowed,finish_axis,target,pitch,reverse if number==0 else not reverse)
        add('finish_X' if finish_axis==0 else 'finish_Y',target,path,axis=finish_axis,pitch=actual_pitch)
    return phases


def tool_preview_transform(frame,tcp,mount_yaw):
    return Transformation.from_frame(frame)*Rotation.from_axis_and_angle([0,0,1],math.radians(mount_yaw))*Transformation.from_frame(as_frame(tcp)).inverse()


def continuation_key(settings):
    # Speed, display and preview choices do not alter the target geometry.
    fields=('level_offset','max_cut','redistribute_extra','axis','spacing','finish_mode')
    return digest({k:settings[k] for k in fields})


def redistribution_complete(results,settings):
    report=(results or {}).get('redistribution') or {}
    return bool(report.get('status')=='complete' and report.get('id')==results.get('used_for_sweep')
                and report.get('source_token')==result_token(results)
                and report.get('continuation_key')==continuation_key(settings))


def action_phases(job,action):
    if action not in ('redistribute','flatten'):raise ValueError('Unknown material action.')
    return [p for p in (job.get('sweep') or {}).get('phases',[])
            if (p['kind']=='redistribute')==(action=='redistribute')]


def check_material_action(action,job,results):
    sweep=job.get('sweep')
    if not sweep or not results or results.get('simulated') or job.get('preview_only'):
        raise ValueError('A complete physical Survey is required.')
    if sweep['source_id']!=results.get('id') or sweep['source_token']!=result_token(results):
        raise ValueError('The action refers to a different Survey. Reload the current measurements.')
    if results.get('status')!='complete' or results.get('survey_key')!=job['survey_key']:
        raise ValueError('A matching complete physical Survey is required.')
    if not action_phases(job,action):
        raise ValueError('No redistribution routes are needed at this target. Use Flatten, then Verify separately directly.')


def make_job(settings, model, results=None,plan_sweep=True):
    s = validated_settings(settings)
    work,box,dimensions,envelope,allowed,probe=survey_layout(s,model)
    survey_fields = ('robot_ip','origin', 'xpoint', 'xypoint', 'tcp', 'divider', 'divider_thickness', 'side', 'box_depth',
                     'nx', 'ny', 'yaw','mount_yaw', 'edge_clearance', 'start_z', 'min_z', 'contact_force', 'probe_speed',
                     'probe_timeout', 'probe_force_cap')
    survey_key = digest(dict(schema=SCHEMA, settings={k:s[k] for k in survey_fields}, model=model['sha256']))
    job = dict(schema=SCHEMA, settings=s, work=frame_data(work), dimensions=dimensions, compartment=box,
               model=dict(path=model['path'], sha256=model['sha256']), envelope=envelope,
               allowed=allowed, probe=probe, survey_key=survey_key, sweep=None)
    stats, message = measurement_stats(results, survey_key)
    if stats:
        if len(results['points']) != len(probe) or {p['index'] for p in results['points']} != set(range(1,len(probe)+1)):
            raise ValueError('Measurement point indices do not match the survey.')
        for point in results['points']:
            local = vector3(point['local_xyz'])
            measured = world_to_local(work,vector3(point['world_xyz']))
            planned = probe[point['index']-1]['local_start']
            if math.dist(local,measured) > .01 or math.dist(local[:2],planned[:2]) > 1.:
                raise ValueError('A measured point is inconsistent with the calibrated survey.')
            if not s['min_z']-.5 <= local[2] <= s['start_z']+.5:
                raise ValueError('A measured height is outside the probing range.')
            force = float(point['normal_force'])
            if not math.isfinite(force) or not s['contact_force'] <= force <= s['probe_force_cap']:
                raise ValueError('A measured contact force is outside the configured range.')
        stats['area_mean']=area_mean(results['points'],s['nx'],s['ny'])
    job['status_message'] = message
    job['statistics'] = stats
    if stats and len(results['points']) != len(probe):
        raise ValueError('Measurement count does not match the survey grid.')
    if plan_sweep and stats and not results.get('simulated'):
        requested = stats['area_mean'] + s['level_offset']
        level = requested
        if not s['min_z'] <= level < s['start_z']-2:
            raise ValueError('Sweep target is outside the measured probing range.')
        clearance = max(s['start_z'], s['clearance'], stats['maximum'] + s['clearance'])
        pitch = min(s['spacing'], 1.6*envelope['contact_radius'])
        if requested>stats['maximum']+.05:
            raise ValueError('Target is above all sampled contact levels. Reduce Target offset.')
        phases=plan_flatten_phases(s,work,allowed,probe,results,level,pitch,clearance)
        duration=sum(p['length_mm']/s['sweep_speed']+abs(clearance-p['level'])/s['entry_speed']+abs(clearance-p['level'])/s['approach_speed']+2*s['sweep_speed']/s['accel'] for p in phases)
        duration+=sum(math.dist(a['exit'][0],b['entry'][0])/s['approach_speed'] for a,b in zip(phases,phases[1:]))
        duration*=1.2  # Allowance for acceleration and rounded-corner deceleration.
        job['sweep'] = dict(source_id=results['id'], source_token=result_token(results), requested_level=requested,
                            level=level,clearance=clearance,pitch=pitch,phases=phases,
                            estimated_seconds=duration,layer_levels=sorted(set(p['level'] for p in phases),reverse=True))
        job['status_message'] = ('SAVED SURVEY REFERENCE: reuse is enabled; heights have not been updated after material work.' if results.get('used_for_sweep') else 'Survey ready. Choose Redistribute or go directly to Flatten. Verify is separate.')
    elif stats and results.get('used_for_sweep'):
        job['status_message'] = 'Survey already used, interrupted, or target geometry changed after redistribution. Run Survey again.'
    elif stats and results.get('simulated'):
        job['status_message'] = 'Simulated measurements: real Sweep is disabled.'
    job['plan_key'] = digest(dict(schema=SCHEMA,settings=s,survey_key=survey_key,
                                 source=result_token(results) if job['sweep'] else None))
    if results and results.get('survey_key')==survey_key and results.get('verification_status')=='incomplete':
        job['status_message']+=' Final verification is incomplete; run Verify or resume its missing contacts.'
    return job


def cached_job(settings,model,results=None,plan_sweep=True):
    key=digest([settings,model['sha256'],results,plan_sweep])
    if key not in PLAN_CACHE:
        if len(PLAN_CACHE)>8:PLAN_CACHE.clear()
        PLAN_CACHE[key]=make_job(settings,model,results,plan_sweep=plan_sweep)
    return copy.deepcopy(PLAN_CACHE[key])


def build_work_object(origin,xpoint,xypoint,divider,side,depth):
    s=defaults();s.update(origin=vector3(origin),xpoint=vector3(xpoint),xypoint=vector3(xypoint),
                          divider=float(divider),side=int(side),box_depth=float(depth))
    frame,bounds,dimensions=work_geometry(s)
    if not math.isfinite(s['box_depth']) or s['box_depth']<=0:raise ValueError('Box depth must be positive.')
    keys=('origin','xpoint','xypoint','divider','side','box_depth','divider_thickness')
    return dict(settings={k:s[k] for k in keys},frame=frame_data(frame),bounds=bounds,dimensions=dimensions)


def build_tool_setup(directory,work,model_path,tcp,yaw,ip,mount_yaw=90.):
    s=defaults();s.update(work['settings']);s.update(tcp=frame_data(as_frame(tcp)),yaw=float(yaw),mount_yaw=float(mount_yaw),robot_ip=str(ip).strip())
    if not all(math.isfinite(s[k]) for k in ('yaw','mount_yaw')):raise ValueError('Tool yaw and Model mount angle must be finite.')
    model=model_info(resolve_model(model_path,directory))
    tool_envelope(model,s['tcp'],s['yaw'],s['mount_yaw'])
    return dict(directory=str(Path(directory).resolve()),settings=s,work=work,model=model)


def build_sand_grid(setup,nx,ny,margin):
    s=copy.deepcopy(setup['settings']);s.update(nx=int(nx),ny=int(ny),edge_clearance=float(margin))
    if not (2<=s['nx']<=15 and 2<=s['ny']<=15 and math.isfinite(s['edge_clearance']) and s['edge_clearance']>0):
        raise ValueError('Use 2..15 points per grid direction and a positive wall margin.')
    work,box,dimensions,envelope,allowed,probe=survey_layout(s,setup['model'])
    return dict(settings={k:s[k] for k in ('nx','ny','edge_clearance')},allowed=allowed,
                points=[p['local_start'][:2]+[0.] for p in probe])


def transform_grid(grid,work,start_z,yaw):
    frame=as_frame(work['frame'])
    return [frame_data(target_frame(frame,[p[0],p[1],float(start_z)],float(yaw))) for p in grid['points']]


def build_probe_operations(setup,grid,transformed,probe_settings,validation):
    s=copy.deepcopy(setup['settings']);s.update(grid['settings']);s.update(probe_settings);s.update(validation)
    job=cached_job(s,setup['model'])
    if not equivalent(transformed,[p['frame'] for p in job['probe']]):
        raise ValueError('Work Object transform does not match the planned probe frames.')
    return dict(setup=setup,job=job)


def analyze_feedback(plan,records):
    job=plan['job'];results=records.get('measurements')
    matching=results if results and results.get('survey_key')==job['survey_key'] else None
    analyzed=cached_job(job['settings'],plan['setup']['model'],matching,plan_sweep=False)
    differences=[]
    if matching:
        before={p['index']:p for p in matching.get('before_points',[])}
        for p in matching['points']:
            old=before.get(p['index'])
            if old and old['status']=='ok' and p['status']=='ok':
                differences.append(dict(index=p['index'],delta=p['local_xyz'][2]-old['local_xyz'][2]))
    message=analyzed['status_message'];final=matching_final(job,records)
    if final:
        message='Final five-point check: '+final.get('status','unknown')+'. The stored full survey is from before Flatten.'
    return dict(results=matching,statistics=analyzed['statistics'],differences=differences,records=records,job=job,message=message)


def build_sweep_operations(plan,analysis,sweep_settings,options=None):
    s=copy.deepcopy(plan['job']['settings']);s.update(sweep_settings);s.update(options or {})
    return cached_job(s,plan['setup']['model'],analysis.get('results'))


def feedback_text(analysis,tolerance):
    stats=analysis.get('statistics');result=analysis.get('results')
    text='HEIGHT FEEDBACK\n\n'+analysis['message']
    if stats:
        if result.get('used_for_sweep'):text+='\nPRE-FLATTEN survey: {} samples'.format(stats['count'])
        text+='\n\nMedian {:.2f} mm\nSample mean {:.2f} mm\nMin / max {:.2f} / {:.2f} mm\nSpread {:.2f} mm\nStandard deviation {:.2f} mm'.format(stats['median'],stats['mean'],stats['minimum'],stats['maximum'],stats['spread'],stats['std'])
        if 'area_mean' in stats:text+='\nArea-weighted reference {:.2f} mm'.format(stats['area_mean'])
        text+='\nLevels are measured at the selected contact force.'
        if result.get('before_statistics'):text+='\n\nBefore / after spread {:.2f} / {:.2f} mm'.format(result['before_statistics']['spread'],stats['spread'])
        spread=result.get('verified_spread',stats['spread'])
        if result.get('phase')=='after':
            passes=spread<=tolerance and result.get('verification_status','complete')=='complete'
            text+='\nChecked spread {:.2f} mm | tolerance {:.2f} mm\n'.format(spread,tolerance)+('PASS at sampled points' if passes else 'Review another flatten pass')
        if analysis['differences']:text+='\n\nPoint changes\n'+'\n'.join('{}: {:+.2f} mm'.format(p['index'],p['delta']) for p in analysis['differences'])
    final=matching_final(analysis.get('job'),analysis.get('records',{}))
    if final:
        text+='\n\nFINAL FIVE: '+final.get('status','unknown')
        if final.get('status')=='complete':
            text+='\nBox-normal spread {:.2f} mm | tolerance {:.2f} mm'.format(final['statistics']['spread'],tolerance)
            text+='\n'+('PASS at the five checked points' if final['statistics']['spread']<=tolerance else 'Further correction may be needed')
        text+='\nRobot-base contact Z is shown in FINAL ROBOT Z.'
    return text


def matching_final(job,records):
    final=records.get('final');survey=records.get('measurements')
    if not job or not final or not survey:return None
    if final.get('survey_key')!=job['survey_key'] or final.get('source_survey_id')!=survey.get('id'):return None
    if final.get('source_sweep_id')!=survey.get('used_for_sweep') or final.get('simulated'):return None
    return final


def final_samples(job):
    a=job['allowed'];s=job['settings'];work=as_frame(job['work'])
    xy=[(a[0],a[2]),(a[1],a[2]),(a[1],a[3]),(a[0],a[3]),((a[0]+a[1])/2,(a[2]+a[3])/2)]
    return [dict(index=i+1,label=('C'+str(i+1)) if i<4 else 'Center',local_start=[x,y,s['start_z']],
                 frame=frame_data(target_frame(work,[x,y,s['start_z']],s['yaw']))) for i,(x,y) in enumerate(xy)]


def final_report_text(plan,records):
    job=plan['job'] if plan else None;final=matching_final(job,records)
    text='FINAL ROBOT Z [mm]\nRobot-base TCP contact coordinates\nC1..C4: safe-area corners; Center: safe-area center\n'
    if not final:return text+'\nNo final five-point check for the current survey yet.'
    rows={p['index']:p for p in final.get('points',[])};show_box=bool(job['settings']['report_box_z'])
    text+='\nState: '+final['status']+'\nLast executed target: {:.2f} mm (box Z)'.format(final['target_level'])
    text+='\n\nPoint     Robot Z'+('     Box Z' if show_box else '')+'     Force N\n'
    for i,label in enumerate(('C1','C2','C3','C4','Center'),1):
        p=rows.get(i)
        if not p:text+='{:<7}  -- pending\n'.format(label);continue
        if p['status']!='ok':text+='{:<7}  -- {}\n'.format(label,p['status']);continue
        text+='{:<7} {:9.2f}'.format(label,p['world_xyz'][2])
        if show_box:text+=' {:9.2f}'.format(p['local_xyz'][2])
        text+=' {:9.2f}\n'.format(p['normal_force'])
    text+='\nMeasured before retract, at the selected contact force.\nRobot Z may vary across a tilted work plane.'
    if final.get('status')=='complete':text+='\nBox-normal spread: {:.2f} mm'.format(final['statistics']['spread'])
    return text


def run_final_verification(client,urc,job,path,progress=None,resume=False):
    original=read_json(result_path(path));check_job=copy.deepcopy(job);check_job['probe']=final_samples(job)
    meta=verification_metadata(job,original)
    report=run_measurement(client,urc,check_job,path,progress=progress,phase='final_five',metadata=meta,resume=resume)
    for p in report['points']:
        if p['status']=='ok':
            expected=local_to_world(as_frame(job['work']),p['local_xyz'][:2]+[job['sweep']['level']])
            p['target_robot_z_mm']=expected[2];p['robot_z_error_mm']=p['world_xyz'][2]-expected[2]
    report['robot_base_z_mm']={p['label']:p['world_xyz'][2] if p['status']=='ok' else None for p in report['points']}
    report['meets_tolerance']=report['status']=='complete' and report['statistics']['spread']<=job['settings']['tolerance']
    atomic_json(path,report);return report


def example_results(job):
    a=job['allowed'];s=job['settings'];work=as_frame(job['work']);rows=[]
    for p in job['probe']:
        x,y=p['local_start'][:2];u=(x-a[0])/(a[1]-a[0]);v=(y-a[2])/(a[3]-a[2])
        z=-43+6*u-10*math.exp(-((u-.5)**2+(v-.5)**2)/.13)
        z=min(s['start_z']-5,max(s['min_z']+1,z));xyz=[x,y,z]
        rows.append(dict(index=p['index'],status='ok',local_xyz=xyz,world_xyz=list(local_to_world(work,xyz)),normal_force=s['contact_force']))
    return dict(id='EXAMPLE-'+job['survey_key'][:12],survey_key=job['survey_key'],schema=SCHEMA,status='complete',points=rows,simulated=True)


def build_preview_data(plan,analysis,job,source):
    active,snapshot=active_job(plan['setup']['directory'])
    if active:
        actual_plan=dict(setup=plan['setup'],job=active)
        return dict(plan=actual_plan,job=active,analysis=analysis,example=False,status='LIVE ROBOT: actual execution plan; example preview is suspended.')
    if int(source)==1:
        settings=copy.deepcopy((job or plan['job'])['settings']);settings['preview_source']=1
        base=cached_job(settings,plan['setup']['model']);result=example_results(base)
        planning_copy=copy.deepcopy(result);planning_copy['simulated']=False
        demo=cached_job(settings,plan['setup']['model'],planning_copy)
        demo['preview_only']=True;demo['preview_source']='example'
        demo_plan=dict(setup=plan['setup'],job=base)
        data=dict(results=result,statistics=demo['statistics'],records={},differences=[],message='EXAMPLE data, not measured.',job=base,example=True)
        return dict(plan=demo_plan,job=demo,analysis=data,example=True,
                    status='EXAMPLE - PREVIEW ONLY\nSynthetic center hollow / high side.\nOffsets and path options affect this preview.\nSelect Measured and review a real survey before Flatten.')
    message='MEASURED PREVIEW'
    if not job or not job.get('sweep'):message+='\nNo real flatten path. Run a complete Survey or choose Example preview.'
    return dict(plan=plan,job=job or plan['job'],analysis=analysis,example=False,status=message)


def write_job(path, job):
    value = copy.deepcopy(job)
    value['created_at'] = stamp()
    value['model']['path'] = os.path.relpath(value['model']['path'], str(Path(path).parent))
    atomic_json(path, value)


def result_path(job_path):
    return Path(job_path).with_name('height_measurements.json')


def load_valid_job(job_path, require_sweep=False):
    path = Path(job_path)
    job = read_json(path)
    if job.get('schema') != SCHEMA:
        raise ValueError('Incompatible job. Use Group03_flatten_EN.gh and measure again.')
    model = model_info(resolve_model(job['model']['path'], path.parent))
    if model['sha256'] != job['model']['sha256']:
        raise ValueError('The selected tool model changed. Re-export and measure again.')
    results_file = result_path(path)
    results = read_json(results_file) if results_file.exists() else None
    rebuilt = make_job(job['settings'], model, results if require_sweep else None)
    geometry_fields = ('survey_key','probe','allowed','work','dimensions','compartment','envelope')
    if any(not equivalent(rebuilt[k],job[k]) for k in geometry_fields):
        raise ValueError('Job geometry is inconsistent. Re-export it from GH.')
    if require_sweep:
        if rebuilt['sweep'] is None:
            raise ValueError(rebuilt['status_message'])
        if rebuilt['plan_key'] != job['plan_key'] or not equivalent(rebuilt['sweep'],job.get('sweep')):
            raise ValueError('Measurements or Sweep settings changed. Reload and export from GH again.')
    return job, results


def controller_probe_branch(s):
    """A bounded instruction executed entirely on the controller, including retract.

    Parameters 0..5: up-facing task frame pose (m/rad); 6: contact N;
    7: push N; 8: speed m/s; 9: maximum descent m.
    Result: [status, contact X/Y/Z in m, normal N, descent m].
    """
    template = '''      elif c == 70:
        task = pose_at(i)
        up_pose = pose_trans(task, p[0,0,1,0,0,0])
        ux = up_pose[0] - task[0]
        uy = up_pose[1] - task[1]
        uz = up_pose[2] - task[2]
        probe_origin = get_actual_tcp_pose()
        contact_pose = probe_origin
        base_force = get_tcp_force()
        baseline = base_force[0]*ux + base_force[1]*uy + base_force[2]*uz
        elapsed = 0.0
        stable = 0
        status = 0.0
        normal_force = 0.0
        descent = 0.0
        force_mode(task, [0,0,1,0,0,0], [0,0,-b7[i],0,0,0], 2, [0.001,0.001,b8[i],0.03,0.03,0.03])
        while status == 0.0:
          contact_pose = get_actual_tcp_pose()
          measured_force = get_tcp_force()
          normal_force = measured_force[0]*ux + measured_force[1]*uy + measured_force[2]*uz - baseline
          dx = contact_pose[0] - probe_origin[0]
          dy = contact_pose[1] - probe_origin[1]
          dz = contact_pose[2] - probe_origin[2]
          descent = -(dx*ux + dy*uy + dz*uz)
          lateral2 = dx*dx + dy*dy + dz*dz - descent*descent
          if norm([measured_force[0],measured_force[1],measured_force[2]]) > __FORCE_CAP__:
            status = -3.0
          elif lateral2 > 0.000001:
            status = -4.0
          elif descent >= b9[i]:
            status = -1.0
          elif elapsed >= __TIMEOUT__:
            status = -2.0
          else:
            if normal_force >= b6[i]:
              stable = stable + 1
            else:
              stable = 0
            end
            if stable >= 3:
              status = 1.0
            end
          end
          if status == 0.0:
            sync()
            elapsed = elapsed + get_steptime()
          end
        end
        end_force_mode()
        stopl(0.5)
        if status != -3.0 and status != -4.0:
          movel(probe_origin, a=0.05, v=0.01, r=0.0)
        end
        write_result([status,contact_pose[0],contact_pose[1],contact_pose[2],normal_force,descent])
        expect_blend = False
'''
    return template.replace('__FORCE_CAP__', repr(float(s['probe_force_cap']))).replace('__TIMEOUT__', repr(float(s['probe_timeout'])))


def patch_driver(script, settings):
    marker = '      elif c == 99:'
    if script.count(marker) != 1 or 'def compas_urc_driver():' not in script or 'def write_result(values):' not in script:
        raise ValueError('Unsupported compas_urc driver layout. No custom driver was uploaded.')
    thread_marker='  receiver_thrd = run receiver()'
    if script.count(thread_marker)!=1:
        raise ValueError('Unsupported driver thread layout.')
    helpers='''  global g3_line_target = p[0,0,0,0,0,0]
  global g3_line_speed = 0.01
  global g3_line_accel = 0.05
  global g3_line_done = False
  thread g3_line_motion():
    movel(g3_line_target, a=g3_line_accel, v=g3_line_speed, r=0.0)
    global g3_line_done = True
  end

'''
    script=script.replace(thread_marker,helpers+controller_path_helpers()+thread_marker)
    return script.replace(marker,controller_probe_branch(settings)+'\n'+controller_sweep_branch()+'\n'+controller_path_branches()+'\n'+marker)


def controller_path_helpers():
    zeros='['+', '.join(['0.0']*PATH_CAPACITY)+']'
    arrays='\n'.join('  global g3_p{} = {}'.format(i,zeros) for i in range(6))
    return arrays+'\n  global g3_blends = '+zeros+'''
  global g3_path_count = 0
  global g3_path_overflow = False
  global g3_path_done = False
  global g3_path_speed = 0.02
  global g3_path_accel = 0.05
  thread g3_path_motion():
    k = 0
    while k < g3_path_count:
      target = p[g3_p0[k],g3_p1[k],g3_p2[k],g3_p3[k],g3_p4[k],g3_p5[k]]
      movel(target, a=g3_path_accel, v=g3_path_speed, r=g3_blends[k])
      k = k + 1
    end
    global g3_path_done = True
  end

'''


def controller_path_branches():
    append='\n'.join('          g3_p{}[g3_path_count] = b{}[i]'.format(j,j) for j in range(6))
    return '''      elif c == 72:
        global g3_path_count = 0
        global g3_path_overflow = False
        expect_blend = False
      elif c == 73:
        if g3_path_count < '''+str(PATH_CAPACITY)+''':
'''+append+'''
          g3_blends[g3_path_count] = b6[i]
          global g3_path_count = g3_path_count + 1
        else:
          global g3_path_overflow = True
        end
        expect_blend = False
      elif c == 74:
        path_status = 1.0
        path_elapsed = 0.0
        if g3_path_overflow or g3_path_count < 1:
          path_status = -5.0
        else:
          global g3_path_speed = b0[i]
          global g3_path_accel = b1[i]
          global g3_path_done = False
          path_handle = run g3_path_motion()
          while not g3_path_done:
            if path_elapsed >= b3[i]:
              path_status = -2.0
              break
            end
            sync()
            path_elapsed = path_elapsed + get_steptime()
          end
          if path_status != 1.0:
            kill path_handle
            stopl(0.5)
          else:
            join path_handle
          end
        end
        write_result([path_status,0.0,0.0,0.0,path_elapsed,0.0])
        expect_blend = False
'''


def guarded_path(client,urc,phase,s):
    frames=phase['frames'][1:];blends=phase['blends'][1:]
    if not frames or len(frames)>PATH_CAPACITY:raise ValueError('Invalid continuous-path size.')
    def command(code,params):
        request=urc.WaitTime(0.)
        request.code=code;request.params=list(params)+[0.]*(10-len(params));return request
    client.send_and_wait(command(72,[]),timeout=5.)
    for value,blend in zip(frames,blends):
        frame=as_frame(value)
        last=client.send(command(73,[v/1000 for v in frame.point]+list(frame.axis_angle_vector)+[blend/1000]))
    last.result(timeout=15.)
    deadline=max(30.,phase['length_mm']/phase.get('speed_mm_s',s['sweep_speed'])*2+20.)
    request=urc.GetFrame();request.code=74
    request.params=[phase.get('speed_mm_s',s['sweep_speed'])/1000,s['accel']/1000,0.,deadline]+[0.]*6
    request.parse_result=lambda values:list(values)
    values=client.send_and_wait(request,timeout=deadline+5.)
    if len(values)!=6 or not all(math.isfinite(float(v)) for v in values):raise RuntimeError('Invalid continuous-path response.')
    if int(values[0])!=1:raise RuntimeError('Continuous path stopped or timed out.')


def controller_sweep_branch():
    return """      elif c == 71:
        global g3_line_target = pose_at(i)
        global g3_line_speed = b6[i]
        global g3_line_accel = b7[i]
        global g3_line_done = False
        g3_handle = run g3_line_motion()
        line_status = 1.0
        line_elapsed = 0.0
        while not g3_line_done:
          if line_elapsed >= b9[i]:
            line_status = -2.0
            break
          end
          sync()
          line_elapsed = line_elapsed + get_steptime()
        end
        if line_status != 1.0:
          kill g3_handle
          stopl(0.5)
        else:
          join g3_handle
        end
        write_result([line_status,0.0,0.0,0.0,line_elapsed,0.0])
        expect_blend = False
"""


def guarded_line(client,urc,frame,s,speed=None,label='Vertical entry'):
    speed=s['entry_speed'] if speed is None else float(speed)
    if not math.isfinite(speed) or not 0 < speed <= 30:raise ValueError('Invalid guarded movement speed.')
    request=urc.GetFrame()
    request.code=MOVE_CODE
    # Return transport is shared with the teacher's GetFrame instruction.
    current=client.send(urc.GetFrame(immediate=True)).result(timeout=1.)
    deadline=max(15.,math.dist(current.point,frame.point)/speed+15.)
    request.params=[v/1000 for v in frame.point]+list(frame.axis_angle_vector)+[
        speed/1000,s['accel']/1000,0.,deadline]
    request.parse_result=lambda values:list(values)
    values=client.send_and_wait(request,timeout=deadline+5.)
    if len(values)!=6 or not all(math.isfinite(float(v)) for v in values):
        raise RuntimeError('Invalid guarded Sweep response.')
    if int(values[0])!=1:raise RuntimeError('Sweep movement timed out on the controller.')


def install_probe_driver(client, settings):
    original_upload = client.upload_script
    def upload(script):
        if 'def compas_urc_driver():' in script:
            script = patch_driver(script, settings)
        elif 'def compas_urc_abort():' in script:
            script = script.replace('  stopl(1.0)', '  end_force_mode()\n  stopl(1.0)')
        return original_upload(script)
    client.upload_script = upload


def probe_instruction(urc, frame, s):
    # Reuse the library's read-result transport, replacing only instruction code
    # and parser. No SandOperation subclasses or installed-library edits needed.
    instruction = urc.GetFrame()
    instruction.code = PROBE_CODE
    instruction.params = [v/1000 for v in frame.point] + list(frame.axis_angle_vector) + [
        s['contact_force'], min((s['probe_force_cap']+s['contact_force'])/2,s['contact_force']*1.5),
        s['probe_speed']/1000, (s['start_z']-s['min_z'])/1000]
    instruction.parse_result = lambda values: list(values)
    return instruction


def live_force(client, urc):
    values = client.send(urc.GetForce(immediate=True)).result(timeout=1.)
    if len(values) != 6 or not all(math.isfinite(float(v)) for v in values):
        raise RuntimeError('Invalid live force data.')
    return [float(v) for v in values]


def monitored_move(client, urc, frame, speed, s, force_cap=None):
    future = client.send(urc.MoveToFrame(frame, speed, s['accel'], 0., urc.Motion.LINEAR))
    deadline = time.monotonic()+120
    while True:
        try:
            future.result(timeout=.05)
            if force_cap is not None and math.sqrt(sum(f*f for f in live_force(client,urc)[:3])) > force_cap:
                raise RuntimeError('Sweep force limit reached.')
            return
        except urc.TimeoutException:
            if time.monotonic() > deadline:
                raise RuntimeError('Movement timed out.')
            if force_cap is not None and math.sqrt(sum(f*f for f in live_force(client,urc)[:3])) > force_cap:
                raise RuntimeError('Sweep force limit reached.')


def enter_clearance(client, urc, job, clearance):
    s, work = job['settings'], as_frame(job['work'])
    current = client.send(urc.GetFrame(immediate=True)).result(timeout=1.)
    local = world_to_local(work, current.point)
    if local[2] < 5:
        raise RuntimeError('Place the TCP above the box rim, with at least 5 mm clearance, before running.')
    if current.zaxis.dot(-work.zaxis) < math.cos(math.radians(10)):
        raise RuntimeError('Align the tool approximately downwards before running (within 10 degrees).')
    if local[2] < clearance:
        raised = current.copy()
        raised.point = local_to_world(work, [local[0],local[1],clearance])
        monitored_move(client,urc,raised,s['approach_speed'],s)


def archive_result(path, value, label):
    if value:
        archive = Path(path).parent/'history'/('{}-{}.json'.format(label, value.get('id',uuid.uuid4().hex)))
        atomic_json(archive,value)


def run_measurement(client, urc, job, path, one=False, remeasure=False,progress=None,phase=None,metadata=None,resume=False):
    s, work = job['settings'], as_frame(job['work'])
    old = read_json(path) if Path(path).exists() else None
    if remeasure and (not old or old.get('survey_key') != job['survey_key'] or not old.get('used_for_sweep')):
        raise ValueError('Remeasure requires a completed Sweep from the same survey. Use --measure for a new survey.')
    if one:
        a=job['allowed'];local=[(a[0]+a[1])/2,(a[2]+a[3])/2,s['start_z']]
        selected=[dict(index=1,local_start=local,frame=frame_data(target_frame(work,local,s['yaw'])))]
    else:selected=job['probe']
    retained=resume_selection(job,old,selected,metadata) if resume else []
    if not one and not resume:
        archive_result(path,old,'survey')
    output = dict(schema=SCHEMA,id=uuid.uuid4().hex,created_at=stamp(),survey_key=job['survey_key'],
                  status='in_progress',phase=phase or ('contact_test' if one else ('after' if remeasure else 'before')),
                  points=[],simulated=False)
    output.update(metadata or {})
    if resume:
        output=copy.deepcopy(old);output.update(status='in_progress',points=retained,simulated=False,
            restarted_at=stamp(),restart_count=old.get('restart_count',0)+1)
        for key in ('error','finished_at','statistics','robot_base_z_mm','meets_tolerance'):output.pop(key,None)
        output.update(metadata or {})
    if remeasure:
        output['before_statistics'] = old.get('statistics')
        output['before_points']=copy.deepcopy(old.get('points',[]))
    atomic_json(path,output)
    try:
        enter_clearance(client,urc,job,s['start_z'])
        completed={p['index'] for p in output['points']}
        for sample in selected:
            if sample['index'] in completed:continue
            if progress:progress('Start check: center contact' if one else 'Contact survey {} / {}'.format(sample['index'],len(job['probe'])),
                                 point=sample['index'],total=1 if one else len(job['probe']))
            print('MEASURE point {} / {} at local XY {}'.format(sample['index'],len(job['probe']),sample['local_start'][:2]),flush=True)
            monitored_move(client,urc,as_frame(sample['frame']),s['approach_speed'],s)
            client.send_and_wait(urc.WaitTime(.25),timeout=2.)
            client.send_and_wait(urc.ZeroForceSensor(),timeout=2.)
            client.send_and_wait(urc.WaitTime(.2),timeout=2.)
            baseline=[]
            for _ in range(8):
                values=live_force(client,urc)
                baseline.append(Vector(*values[:3]).dot(work.zaxis))
                time.sleep(.02)
            if statistics.pstdev(baseline)*3 >= s['contact_force']:
                raise RuntimeError('Airborne force readings are too noisy for the selected contact threshold.')
            task=Frame(as_frame(sample['frame']).point,work.xaxis,work.yaxis)
            request=probe_instruction(urc,task,s)
            timeout=s['probe_timeout']+(s['start_z']-s['min_z'])/10+15
            before=time.monotonic()
            values=client.send_and_wait(request,timeout=timeout)
            if len(values)!=6 or not all(math.isfinite(float(v)) for v in values):
                raise RuntimeError('Invalid controller probe result.')
            code=int(values[0]);point=[float(v)*1000 for v in values[1:4]]
            local=world_to_local(work,point)
            status={1:'ok',-1:'no_contact',-2:'timeout',-3:'force_limit',-4:'lateral_drift'}.get(code,'invalid')
            if status=='ok' and (not s['min_z']-.5<=local[2]<=s['start_z']+.5 or
                math.dist(local[:2],sample['local_start'][:2])>1.):
                raise RuntimeError('Controller contact result is outside the bounded survey range.')
            row=dict(index=sample['index'],status=status,world_xyz=point,local_xyz=local,
                     normal_force=float(values[4]),travel_mm=float(values[5])*1000,
                     elapsed_s=time.monotonic()-before,baseline_noise=statistics.pstdev(baseline))
            if sample.get('label'):row['label']=sample['label']
            row['robot_z_mm']=point[2] if status=='ok' else None
            output['points'].append(row);output['points'].sort(key=lambda p:p['index']);atomic_json(path,output)
            print('  {}: local Z {:.2f} mm, normal force {:.2f} N'.format(status,local[2],row['normal_force']),flush=True)
            if status in ('force_limit','lateral_drift','invalid'):
                raise RuntimeError('Probe stopped: '+status)
        output['status']='test_complete' if one else ('complete' if len(output['points'])==len(selected) and all(p['status']=='ok' for p in output['points']) else 'incomplete')
        if output['status']=='complete':
            output['statistics']=measurement_stats(output,job['survey_key'])[0]
        output['finished_at']=stamp();atomic_json(path,output)
        if one:
            output['start_key']=stage_keys(job)['start']
            atomic_json(path,output)
        return output
    except BaseException as error:
        output['status']='aborted';output['error']=str(error) or type(error).__name__
        atomic_json(path,output)
        raise


def guarded_redistribution(client,urc,phase,s):
    split=phase['ramp_end_index']
    for first,last,speed in ((0,split,phase['ramp_speed']),(split,len(phase['frames'])-1,phase.get('transport_speed',s['sweep_speed']))):
        if first==last:continue
        piece=copy.deepcopy(phase)
        piece['frames']=phase['frames'][first:last+1]
        piece['blends']=phase['blends'][first:last+1];piece['blends'][0]=piece['blends'][-1]=0.
        piece['length_mm']=sum(math.dist(a[0],b[0]) for a,b in zip(piece['frames'],piece['frames'][1:]))
        piece['speed_mm_s']=speed
        guarded_path(client,urc,piece,s)


def run_sweep(client,urc,job,results,path,progress=None,action='flatten'):
    s=job['settings'];sweep=job['sweep']
    check_material_action(action,job,results)
    phases=action_phases(job,action)
    report=dict(id=uuid.uuid4().hex,action=action,created_at=stamp(),source_id=results['id'],
                source_token=result_token(results),continuation_key=continuation_key(s),
                survey_key=job['survey_key'],status='in_progress',phases_done=0,total_phases=len(phases),
                requested_level=sweep['requested_level'],applied_level=sweep['level'],
                layer_levels=sorted(set(p['level'] for p in phases),reverse=True))
    report_path=Path(path).with_name('redistribution_report.json' if action=='redistribute' else 'sweep_report.json')
    atomic_json(report_path,report)
    try:
        enter_clearance(client,urc,job,sweep['clearance'])
        first=as_frame(phases[0]['entry']);monitored_move(client,urc,first,s['approach_speed'],s)
        # Consume before first contact. Any interrupted material operation needs
        # a new Survey; only a completed redistribution unlocks one finish.
        results=copy.deepcopy(results);results['used_for_sweep']=report['id']
        if action=='redistribute':results['redistribution']=copy.deepcopy(report)
        atomic_json(path,results)
        for index,phase in enumerate(phases):
            message='{} {}/{} | stage Z {:.2f} | final Z {:.2f} mm'.format(phase['kind'],index+1,len(phases),phase['level'],sweep['level'])
            if progress:progress(message,phase=phase['kind'],stage=index+1,total=len(phases),stage_level=phase['level'],final_level=sweep['level'])
            print(message,flush=True)
            monitored_move(client,urc,as_frame(phase['entry']),s['approach_speed'],s)
            if progress:progress('Slow vertical entry | {:.1f} mm/s'.format(s['entry_speed']),movement='vertical_entry')
            guarded_line(client,urc,as_frame(phase['frames'][0]),s,speed=s['entry_speed'],label='Vertical entry')
            if progress:progress(message+' | sweep {:.1f} mm/s'.format(s['sweep_speed']),movement='horizontal_sweep')
            if phase['kind']=='redistribute':
                if progress:progress('Survey-based moving entry ramp; no probing',movement='moving_entry_ramp')
                guarded_redistribution(client,urc,phase,s)
            else:
                guarded_path(client,urc,phase,s)
            if progress:progress('Retracting to clearance',movement='retract')
            guarded_line(client,urc,as_frame(phase['exit']),s,speed=s['approach_speed'],label='Retract')
            report['phases_done']=index+1;atomic_json(report_path,report)
        report.update(status='complete',finished_at=stamp());atomic_json(report_path,report)
        if action=='redistribute':
            results['redistribution']=copy.deepcopy(report);atomic_json(path,results)
        return report
    except BaseException as error:
        report.update(status='aborted',error=str(error) or type(error).__name__);atomic_json(report_path,report)
        # A failure to save completion must never authorize the next action.
        raise


def print_check(job,results):
    s=job['settings']
    print('PYTHON:',sys.executable)
    print('ROBOT:',s['robot_ip'],' TCP:',s['tcp'][0])
    print('SURVEY:',s['nx'],'x',s['ny'],'points; contact',s['contact_force'],'N; speed',s['probe_speed'],'mm/s')
    print('LOWER LIMIT:',s['min_z'],'mm; timeout',s['probe_timeout'],'s; force cap',s['probe_force_cap'],'N')
    print('TOOL CENTER AREA:',job['allowed'])
    if job.get('statistics'):
        print('MEASUREMENTS:',job['statistics'])
    if job.get('sweep'):
        sweep=job['sweep']
        print('SWEEP requested / applied Z:',sweep['requested_level'],sweep['level'],'mm; phases',len(sweep['phases']))
    else:
        print('SWEEP:',job.get('status_message','Export a valid job from GH.'))
    print('CHECK ONLY: no robot connection. Reachability and physical clearance are not tested here.')


def stage_keys(job):
    names=('robot_ip','origin','xpoint','xypoint','tcp','side','divider','divider_thickness','box_depth','yaw','mount_yaw',
           'start_z','min_z','contact_force','probe_speed','probe_timeout','probe_force_cap')
    return dict(start=digest(dict(schema=SCHEMA,settings={k:job['settings'][k] for k in names},model=job['model']['sha256'])))


def data_directory(directory):
    return Path(directory)/'data'/'flatten_en_v3'


def active_job(directory):
    state=poll_session(directory)
    if state and state.get('status') in ('starting','running','stopping') and state.get('job_file'):
        path=Path(state['job_file'])
        if path.is_file():return read_json(path),path
    return None,None


def held_value(directory,name,value):
    job,path=active_job(directory)
    return copy.deepcopy(job['settings'][name]) if job else value


def safe_read(path):
    return read_json(path) if Path(path).is_file() else None


def read_records(directory):
    folder=data_directory(directory)
    return dict(start=safe_read(folder/'start_test.json'),measurements=safe_read(folder/'height_measurements.json'),
                final=safe_read(folder/'final_verification.json'),sweep=safe_read(folder/'sweep_report.json'),
                session=poll_session(directory))


def readiness(job,records):
    report=records.get('start') or {}
    valid=report.get('status')=='prepared' or (report.get('status')=='test_complete' and
        len(report.get('points',[]))==1 and report['points'][0]['status']=='ok')
    return dict(start=bool(report.get('start_key')==stage_keys(job)['start'] and valid))


def run_start_check(client,urc,job,path):
    current=client.send(urc.GetFrame(immediate=True)).result(timeout=1.)
    report=dict(schema=SCHEMA,id=uuid.uuid4().hex,status='prepared',created_at=stamp(),
                start_key=stage_keys(job)['start'],current_frame=frame_data(current),points=[],
                message='Connection and TCP configured. No contact measurement or force sample.')
    atomic_json(path,report);return report


def verification_job(job,records):
    survey=records.get('measurements') or {};report=records.get('sweep') or {}
    if survey.get('survey_key')!=job['survey_key'] or survey.get('simulated'):
        raise ValueError('Verify requires the same physical Survey and calibration.')
    if not (report.get('action')=='flatten' and report.get('status')=='complete'
            and report.get('source_id')==survey.get('id') and report.get('id')==survey.get('used_for_sweep')):
        raise ValueError('Complete Flatten before running the final five-point Verify.')
    result=copy.deepcopy(job)
    result['sweep']=dict(level=report['applied_level'],source_id=survey['id'],source_token=result_token(survey))
    return result


def resume_selection(job,old,selected,metadata=None):
    if not old or old.get('schema')!=SCHEMA or old.get('survey_key')!=job['survey_key']:
        raise ValueError('Restart requires unchanged TCP, calibration, grid and probe settings. Use Survey to start afresh.')
    if old.get('simulated') or old.get('used_for_sweep'):
        raise ValueError('Cannot restart measurements already used for material work. Run a new Survey.')
    if old.get('status') in ('complete','test_complete'):
        raise ValueError('These measurements are already complete; no points remain.')
    if metadata:
        for key in ('kind','source_survey_id','source_sweep_id','target_level'):
            if old.get(key)!=metadata.get(key):raise ValueError('Final-check source changed. Run Verify afresh.')
    planned={p['index']:p for p in selected};seen=set();kept=[];work=as_frame(job['work']);s=job['settings']
    for point in old.get('points',[]):
        i=point.get('index')
        if i not in planned or i in seen:raise ValueError('Saved measurement indices are inconsistent. Run a fresh measurement.')
        seen.add(i)
        if point.get('status')!='ok':continue
        local=vector3(point['local_xyz']);world=vector3(point['world_xyz']);force=float(point['normal_force'])
        if not (math.dist(local,world_to_local(work,world))<=.01 and math.dist(local[:2],planned[i]['local_start'][:2])<=1.
                and s['min_z']-.5<=local[2]<=s['start_z']+.5 and math.isfinite(force)
                and s['contact_force']<=force<=s['probe_force_cap']):
            raise ValueError('A saved contact is inconsistent with the measurement settings.')
        if planned[i].get('label') and point.get('label')!=planned[i]['label']:
            raise ValueError('Final-check corner labels changed.')
        kept.append(copy.deepcopy(point))
    if len(kept)==len(selected):raise ValueError('All contacts have already been saved; no points remain.')
    return sorted(kept,key=lambda p:p['index'])


def verification_metadata(job,original):
    return dict(kind='final_five',source_survey_id=original['id'],source_sweep_id=original.get('used_for_sweep'),
                target_level=job['sweep']['level'],robot_coordinate_system='robot_base',units='mm')


def restart_action(job,records,state):
    action=state.get('action')
    if action=='survey':
        resume_selection(job,records.get('measurements'),job['probe'])
    elif action=='verify':
        chosen=verification_job(job,records)
        resume_selection(chosen,records.get('final'),final_samples(chosen),verification_metadata(chosen,records['measurements']))
    else:
        raise ValueError('Restart continues incomplete Survey or Verify points. To repeat material work, use Redistribute or Flatten with the saved Survey.')
    return action


def require_action(action,job,records):
    if job.get('preview_only'):raise ValueError('EXAMPLE PREVIEW ONLY: this job cannot control the robot.')
    if action=='start':return
    if action not in ('survey','redistribute','flatten','verify'):raise ValueError('Unknown action.')
    if not readiness(job,records)['start']:raise ValueError('Run Start check with the current tool and probe settings first.')
    if action in ('redistribute','flatten') and job['settings']['preview_source']==1:
        raise ValueError('Example preview is selected. Select Measured preview and review the real path before Redistribute or Flatten.')
    if action in ('redistribute','flatten'):
        check_material_action(action,job,records.get('measurements'))
    if action=='verify':verification_job(job,records)


def process_alive(pid):
    if not pid:return False
    if os.name=='nt':
        import ctypes
        k=ctypes.windll.kernel32
        k.OpenProcess.restype=ctypes.c_void_p
        k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
        k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
        k.CloseHandle.argtypes=[ctypes.c_void_p]
        handle=k.OpenProcess(0x1000,False,int(pid))
        if not handle:return False
        code=ctypes.c_ulong()
        try:return bool(k.GetExitCodeProcess(handle,ctypes.byref(code)) and code.value==259)
        finally:k.CloseHandle(handle)
    try:os.kill(int(pid),0);return True
    except OSError:return False


def poll_session(directory):
    folder=data_directory(directory);path=folder/'session.json'
    cache_key=str(Path(directory).resolve())
    warning=IO_WARNINGS.get(cache_key,'')
    try:
        state=safe_read(path) or dict(status='idle',message='Begin with Start check.')
        SESSION_CACHE[cache_key]=copy.deepcopy(state)
    except PermissionError:
        state=copy.deepcopy(SESSION_CACHE.get(cache_key) or dict(status='unavailable',message='Cannot read the status file.'))
        warning='Status file temporarily locked; showing the last state and retrying.'
    if state.get('status') in ('starting','running','stopping'):
        handle=RUN_HANDLES.get(state.get('id'))
        dead=handle is not None and handle.poll() is not None
        if state.get('pid'):dead=dead or not process_alive(state['pid'])
        if not state.get('pid') and time.time()-state.get('started_epoch',0)>15:dead=True
        if dead:
            log=Path(state.get('log',''))
            try:tail=retry_file_access(lambda:log.read_text(encoding='utf-8',errors='replace'))[-1800:] if log.is_file() else ''
            except OSError:tail='Execution log is temporarily unavailable.'
            state.update(status='error',message='The worker exited. Review the error below.',error=tail)
            # GH derives the display state only. The worker owns session.json.
            # Writing from both processes caused unnecessary replacement races.
    if warning:
        state['io_warning']=warning;state['message']=state.get('message','')+'\n'+warning
    return state


def heartbeat(directory,run_id):
    key=str(Path(directory).resolve())
    try:
        atomic_json(data_directory(directory)/'heartbeat.json',dict(id=run_id,time=time.time()))
        IO_WARNINGS.pop(key,None);return True
    except PermissionError:
        IO_WARNINGS[key]='GH heartbeat delayed. Motion will stop if communication does not recover.'
        return False


class RobotMutex:
    """Process-wide lock per robot, shared by GH documents and hidden workers."""
    def __init__(self,ip):self.ip=ip;self.handle=None
    def __enter__(self):
        if os.name!='nt':return self
        import ctypes
        k=ctypes.windll.kernel32
        k.CreateMutexW.restype=ctypes.c_void_p
        k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
        k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
        self.handle=k.CreateMutexW(None,False,'Local\\RoboticSandscapes_'+self.ip.replace('.','_'))
        if not self.handle or k.WaitForSingleObject(self.handle,0) not in (0,0x80):
            if self.handle:k.CloseHandle(ctypes.c_void_p(self.handle));self.handle=None
            raise RuntimeError('Another job on this PC is using the same robot.')
        return self
    def __exit__(self,*args):
        if self.handle:
            import ctypes
            ctypes.windll.kernel32.ReleaseMutex(ctypes.c_void_p(self.handle))
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.handle));self.handle=None


def python_executable(directory):
    preferred=Path.home()/'miniconda3/envs/mas26_t1/python.exe'
    if preferred.is_file():return str(preferred)
    raise ValueError('Robot Python environment mas26_t1 was not found.')


def launch_action(directory,job,action,popen=None):
    directory=Path(directory).resolve();folder=data_directory(directory)
    popen=popen or subprocess.Popen
    with RobotMutex(job['settings']['robot_ip']):
        state=poll_session(directory)
        if state.get('status')=='unavailable':raise ValueError('Wait for status-file access to recover before starting.')
        if state.get('status') in ('starting','running','stopping'):
            raise ValueError('A job is running. Finish or stop it before starting another.')
        records=read_records(directory);resume=action=='restart'
        if resume:action=restart_action(job,records,state)
        require_action(action,job,records)
        run_id=uuid.uuid4().hex;folder.mkdir(parents=True,exist_ok=True)
        job_path=folder/('job_'+run_id+'.json');write_job(job_path,job)
        log_path=folder/('run_'+run_id+'.log')
        heartbeat(directory,run_id)
        state=dict(id=run_id,status='starting',action=action,message='Preparing job',pid=0,
                   started_epoch=time.time(),created_at=stamp(),log=str(log_path),progress={},
                   robot_ip=job['settings']['robot_ip'],job_file=str(job_path),plan_key=job['plan_key'],resume=resume)
        atomic_json(folder/'session.json',state)
        command=[python_executable(directory),str(directory/'flatten_robot.py'),'--gui-worker',action,
                 '--job',str(job_path),'--workspace',str(directory),'--run-id',run_id]
        if resume:command.append('--resume')
        try:
            with log_path.open('w',encoding='utf-8') as log:
                handle=popen(command,cwd=str(directory),stdout=log,stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                             env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1'))
            RUN_HANDLES[run_id]=handle
        except BaseException as error:
            state.update(status='error',message=str(error));atomic_json(folder/'session.json',state)
            raise
        return state


def request_stop(directory,ip,popen=None):
    directory=Path(directory);folder=data_directory(directory);state=poll_session(directory)
    if state.get('status')=='unavailable':
        raise RuntimeError('Status file unavailable. Confirm stop on the teach pendant.')
    if state.get('status') not in ('starting','running','stopping'):return 'No job is running.'
    atomic_json(folder/'stop.json',dict(id=state['id'],time=time.time()))
    # The worker also watches stop.json. A second, tiny process can send the
    # stop program even if the original worker crashed or is blocked.
    popen=popen or subprocess.Popen
    command=[python_executable(directory),str(directory/'flatten_robot.py'),'--gui-stop',ip]
    log_path=folder/'stop.log'
    with log_path.open('a',encoding='utf-8') as log:
        popen(command,cwd=str(directory),stdout=log,stderr=subprocess.STDOUT,
              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
              env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1'))
    return 'Stop requested.'


def send_stop_program(ip):
    import socket
    program='def group03_stop():\n  end_force_mode()\n  stopl(0.5)\nend\ngroup03_stop()\n'
    with socket.create_connection((ip,30002),timeout=3.) as connection:
        connection.sendall(program.encode('utf-8'))
        connection.shutdown(socket.SHUT_WR)
        connection.settimeout(.2)
        try:
            while connection.recv(4096):pass
        except socket.timeout:pass


def verification_samples(job):
    s=job['settings'];a=job['allowed']
    xs=spaced(a[0],a[1],s['nx']);ys=spaced(a[2],a[3],s['ny']);work=as_frame(job['work'])
    values=[]
    for y0,y1 in zip(ys,ys[1:]):
        for x0,x1 in zip(xs,xs[1:]):
            local=[(x0+x1)/2,(y0+y1)/2,s['start_z']]
            values.append(dict(index=len(values)+1,local_start=local,frame=frame_data(target_frame(work,local,s['yaw']))))
    if len(values)>16:
        values=[values[round(i*(len(values)-1)/15)] for i in range(16)]
    return values


def add_verification(client,urc,job,path,progress=None):
    samples=verification_samples(job)
    answer=read_json(path);copy_job=copy.deepcopy(job);copy_job['probe']=samples
    # The same bounded probe and force settings are used on cell-center checks.
    temp_path=Path(path).with_name('verification_pending.json')
    try:
        checked=run_measurement(client,urc,copy_job,temp_path,progress=progress)
        answer['check_points']=checked['points']
        if checked['status']!='complete':
            answer['verification_status']='incomplete';answer['status']='incomplete'
        else:answer['verification_status']='complete'
    except BaseException as error:
        answer['verification_status']='incomplete';answer['status']='incomplete';answer['verification_error']=str(error)
        atomic_json(path,answer)
        raise
    finally:
        if temp_path.exists():temp_path.unlink()
    values=[p['local_xyz'][2] for p in answer['points']+answer.get('check_points',[]) if p['status']=='ok']
    answer['verified_spread']=max(values)-min(values)
    answer['meets_tolerance']=answer.get('verification_status')=='complete' and answer['verified_spread']<=job['settings']['tolerance']
    atomic_json(path,answer);return answer


def worker_main(argv):
    parser=argparse.ArgumentParser()
    parser.add_argument('--gui-worker',required=True,choices=['start','survey','redistribute','flatten','verify'])
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--job',required=True);parser.add_argument('--workspace',required=True);parser.add_argument('--run-id',required=True)
    args=parser.parse_args(argv);directory=Path(args.workspace);folder=data_directory(directory)
    state_path=folder/'session.json';stop_event=threading.Event();finish_watch=threading.Event();state_lock=threading.RLock()
    state=dict(safe_read(state_path) or {})
    for key in ('live_force','live_frame','error'):state.pop(key,None)
    state.update(id=args.run_id,status='running',action=args.gui_worker,pid=os.getpid(),started_epoch=time.time(),
                 created_at=stamp(),message='Preparing',progress={})
    def report(message=None,**details):
        with state_lock:
            if message is not None:state['message']=message
            if details:state['progress'].update(details)
            state['updated_at']=stamp();atomic_json(state_path,state)
    report('Checking job settings')
    client=None;connected=False;watcher=None;stopped=[False]
    try:
        job,results=load_valid_job(args.job,require_sweep=args.gui_worker in ('redistribute','flatten'))
        with RobotMutex(job['settings']['robot_ip']):
            records=read_records(directory);require_action(args.gui_worker,job,records)
            if args.gui_worker=='verify':job=verification_job(job,records)
            if args.resume:restart_action(job,records,dict(action=args.gui_worker))
            def watch():
                last_heartbeat=time.time()
                while not finish_watch.wait(.15):
                    try:
                        requested=False
                        try:
                            stop=safe_read(folder/'stop.json');beat=safe_read(folder/'heartbeat.json')
                            requested=bool(stop and stop.get('id')==args.run_id)
                            if beat and beat.get('id')==args.run_id:last_heartbeat=beat.get('time',0)
                        except (OSError,ValueError):pass
                        lost=time.time()-last_heartbeat>10
                        if requested or lost:
                            stop_event.set();stopped[0]=True
                            try:report('Processing Stop request' if requested else 'GH heartbeat lost. Stopping the robot.')
                            except OSError:pass
                            if client is not None and connected:
                                try:client.abort()
                                except Exception:pass
                            return
                        if client is not None and connected:
                            try:
                                live=client.send(urc.GetFrame(immediate=True)).result(timeout=.5)
                                force=live_force(client,urc) if args.gui_worker in ('survey','verify') else None
                                with state_lock:
                                    state['live_frame']=frame_data(live)
                                    if force is not None:state['live_force']=force
                                    else:state.pop('live_force',None)
                                    atomic_json(state_path,state)
                            except Exception:pass
                    except Exception:pass
            watcher=threading.Thread(target=watch,daemon=True);watcher.start()
            import compas_urc as urc
            client=urc.URClient(job['settings']['robot_ip'],frequency=125)
            install_probe_driver(client,job['settings'])
            if stop_event.is_set():raise RuntimeError('Stopped')
            client.connect();connected=True
            if client.controller_version[0]<5:raise RuntimeError('An e-Series/UR force-sensor controller is required.')
            if stop_event.is_set():raise RuntimeError('Stopped')
            client.send_and_wait(urc.SetTool(urc.Tool(as_frame(job['settings']['tcp']),name='Group03_workflow')),timeout=5.)
            path=folder/'height_measurements.json'
            if args.gui_worker=='start':
                run_start_check(client,urc,job,folder/'start_test.json')
            elif args.gui_worker=='survey':
                answer=run_measurement(client,urc,job,path,progress=report,resume=args.resume)
                if answer['status']!='complete':raise RuntimeError('Some points are incomplete. Review the cause, then press Restart to retry missing contacts.')
            elif args.gui_worker=='verify':
                report('Checking four safe-area corners and the center.',phase='final_five')
                after=run_final_verification(client,urc,job,folder/'final_verification.json',progress=report,resume=args.resume)
                if after['status']!='complete':raise RuntimeError('Final verification is incomplete. Press Restart to retry missing points.')
            else:
                run_sweep(client,urc,job,results,path,progress=report,action=args.gui_worker)
                report('Flatten complete. Press Verify for the final five-point measurement.' if args.gui_worker=='flatten'
                       else 'Redistribution complete. Review the finishing preview, then press Flatten.')
            finish_watch.set();watcher.join(timeout=1.)
            client.close(timeout=5.);connected=False
            state['status']='complete';report('Complete. Results refresh automatically.')
    except BaseException as error:
        if client is not None and connected:
            try:client.abort()
            except Exception:pass
        state['status']='stopped' if stop_event.is_set() else 'error'
        state['error']=str(error) or type(error).__name__
        report('Job stopped.' if stop_event.is_set() else state['error'])
        traceback.print_exc()
        return 1
    finally:
        finish_watch.set()
        if watcher:watcher.join(timeout=1.)
    return 0


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if '--gui-worker' in argv:return worker_main(argv)
    if '--gui-stop' in argv:
        index=argv.index('--gui-stop');send_stop_program(argv[index+1]);return 0
    if not argv:
        print('Use the buttons in Group03_flatten_EN.gh. Opening either file does not move the robot.')
        return 0
    if any(flag in argv for flag in ('--measure','--measure-one','--sweep','--remeasure')):
        raise ValueError('Use the GH buttons for robot actions: Start check, Survey and Flatten.')
    return debug_cli(argv)


def debug_cli(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--job',required=True);parser.add_argument('--check',action='store_true')
    args=parser.parse_args(argv);job,results=load_valid_job(args.job)
    print_check(job,results);return 0


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('Aborted.',file=sys.stderr)
        raise SystemExit(130)
    except Exception as error:
        print('ERROR:',error,file=sys.stderr)
        raise SystemExit(1)
