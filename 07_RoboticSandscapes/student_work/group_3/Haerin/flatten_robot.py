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

from compas.geometry import Frame, Point, Vector, Transformation
from compas.datastructures import Mesh

SCHEMA = 'group03-workflow-v2'
HERE = Path(__file__).resolve().parent
PROBE_CODE = 70
MODEL_CACHE = {}
ENVELOPE_CACHE = {}
PLAN_CACHE = {}
RUN_HANDLES = {}
MOVE_CODE = 71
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
                nx=3, ny=3, yaw=30., edge_clearance=8.,
                start_z=30., min_z=-60., contact_force=5., probe_speed=3.,
                probe_timeout=35., probe_force_cap=15., sweep_force_cap=25.,
                spacing=20., axis=0, sweep_speed=10., level_offset=0.,
                max_cut=3., clearance=30., approach_speed=15., accel=50.,
                tolerance=2., verify_extra=1)


def validated_settings(settings):
    s = defaults()
    unknown = set(settings) - set(s)
    if unknown:
        raise ValueError('Unknown settings: ' + ', '.join(sorted(unknown)))
    s.update(copy.deepcopy(settings))
    for key in ('origin', 'xpoint', 'xypoint'):
        s[key] = vector3(s[key])
    s['tcp'] = frame_data(as_frame(s['tcp']))
    integers = ('nx', 'ny', 'side', 'axis', 'verify_extra')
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
    positive = ('box_depth', 'divider_thickness', 'edge_clearance', 'probe_speed', 'probe_timeout',
                'contact_force', 'probe_force_cap', 'sweep_force_cap', 'spacing', 'sweep_speed',
                'max_cut', 'clearance', 'approach_speed', 'accel', 'tolerance')
    if any(s[key] <= 0 for key in positive):
        raise ValueError('Speeds, spacing, clearances and force limits must be positive.')
    if not (0 < s['contact_force'] < s['probe_force_cap'] <= 30):
        raise ValueError('Require 0 < contact force < probe force cap <= 30 N.')
    if not (1 <= s['probe_speed'] <= 5 and 1 <= s['sweep_speed'] <= 30 and s['approach_speed'] <= 30):
        raise ValueError('Probe speed must be 1..5 mm/s; sweep and approach at most 30 mm/s.')
    if not (5 <= s['start_z'] <= 150 and -s['box_depth'] + 8 <= s['min_z'] < s['start_z']):
        raise ValueError('Probe lower limit must stay at least 8 mm above the box floor.')
    if s['probe_timeout'] > 120 or s['accel'] > 150 or s['verify_extra'] not in (0,1):
        raise ValueError('Timeout <= 120 s, acceleration <= 150 mm/s2, extra checks on/off.')
    if s['clearance'] < 10 or abs(s['level_offset']) > 15 or s['sweep_force_cap'] > 50:
        raise ValueError('Clearance >= 10 mm, level offset within +/-15 mm, force cap <= 50 N.')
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


def tool_envelope(model, tcp, yaw):
    cache_key=digest([model['sha256'],tcp,yaw])
    if cache_key in ENVELOPE_CACHE:
        return copy.deepcopy(ENVELOPE_CACHE[cache_key])
    inverse = Transformation.from_frame(as_frame(tcp)).inverse()
    local = [Point(*p).transformed(inverse) for p in model['vertices']]
    a = math.radians(yaw)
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
        return None, '아직 전체 높이 측정이 없습니다. 준비 확인 → 접촉 시험 → 쓸기 시험 → 전체 측정 순서로 진행하세요.'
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
    envelope = tool_envelope(model, s['tcp'], s['yaw'])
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


def make_job(settings, model, results=None):
    s = validated_settings(settings)
    work,box,dimensions,envelope,allowed,probe=survey_layout(s,model)
    survey_fields = ('robot_ip','origin', 'xpoint', 'xypoint', 'tcp', 'divider', 'divider_thickness', 'side', 'box_depth',
                     'nx', 'ny', 'yaw', 'edge_clearance', 'start_z', 'min_z', 'contact_force', 'probe_speed',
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
    job['status_message'] = message
    job['statistics'] = stats
    if stats and len(results['points']) != len(probe):
        raise ValueError('Measurement count does not match the survey grid.')
    if stats and not results.get('used_for_sweep') and not results.get('simulated'):
        requested = stats['median'] + s['level_offset']
        level = max(requested, stats['maximum'] - s['max_cut'])
        if not s['min_z'] <= level < s['start_z']-2:
            raise ValueError('Sweep target is outside the measured probing range.')
        clearance = max(s['start_z'], s['clearance'], stats['maximum'] + s['clearance'])
        pitch = min(s['spacing'], 1.6*envelope['contact_radius'])
        a, b = (allowed[2], allowed[3]) if s['axis'] == 0 else (allowed[0], allowed[1])
        count = max(1, int(math.ceil((b-a)/pitch))) + 1
        if count > 300:
            raise ValueError('Too many sweep lines. Increase spacing.')
        lines = []
        for coordinate in spaced(a, b, count):
            if s['axis'] == 0:
                start, end = [allowed[0], coordinate, level], [allowed[1], coordinate, level]
            else:
                start, end = [coordinate, allowed[2], level], [coordinate, allowed[3], level]
            # One continuous movel per contact line, rather than stopping every 10 mm.
            middle = [start,end]
            # Same direction on every line. Lift before all lateral returns.
            local = [[start[0], start[1], clearance]] + middle + [[end[0], end[1], clearance]]
            lines.append(dict(local=local, frames=[frame_data(target_frame(work,p,s['yaw'])) for p in local]))
        job['sweep'] = dict(source_id=results['id'], source_token=result_token(results), requested_level=requested,
                            level=level, clearance=clearance, pitch=(b-a)/(count-1), lines=lines)
        job['status_message'] = 'Sweep 미리보기 준비됨. 높이와 경로를 확인한 뒤 [평탄화]를 누르세요.'
    elif stats and results.get('used_for_sweep'):
        job['status_message'] = 'Sweep 후 확인 측정이 필요합니다. 중단됐다면 [전체 측정]부터 다시 진행하세요.'
    elif stats and results.get('simulated'):
        job['status_message'] = 'Simulated measurements: real Sweep is disabled.'
    job['plan_key'] = digest(dict(schema=SCHEMA,settings=s,survey_key=survey_key,
                                 source=result_token(results) if job['sweep'] else None))
    if results and results.get('survey_key')==survey_key and results.get('verification_status')=='incomplete':
        job['sweep']=None;job['status_message']='추가 검증 측정이 미완료입니다. 전체 측정을 다시 실행하세요.'
    return job


def cached_job(settings,model,results=None):
    key=digest([settings,model['sha256'],results])
    if key not in PLAN_CACHE:
        if len(PLAN_CACHE)>8:PLAN_CACHE.clear()
        PLAN_CACHE[key]=make_job(settings,model,results)
    return copy.deepcopy(PLAN_CACHE[key])


def build_work_object(origin,xpoint,xypoint,divider,side,depth):
    s=defaults();s.update(origin=vector3(origin),xpoint=vector3(xpoint),xypoint=vector3(xypoint),
                          divider=float(divider),side=int(side),box_depth=float(depth))
    frame,bounds,dimensions=work_geometry(s)
    if not math.isfinite(s['box_depth']) or s['box_depth']<=0:raise ValueError('상자 깊이는 양수여야 합니다.')
    keys=('origin','xpoint','xypoint','divider','side','box_depth','divider_thickness')
    return dict(settings={k:s[k] for k in keys},frame=frame_data(frame),bounds=bounds,dimensions=dimensions)


def build_tool_setup(directory,work,model_path,tcp,yaw,ip):
    s=defaults();s.update(work['settings']);s.update(tcp=frame_data(as_frame(tcp)),yaw=float(yaw),robot_ip=str(ip).strip())
    if not math.isfinite(s['yaw']):raise ValueError('툴 방향은 유한한 숫자여야 합니다.')
    model=model_info(resolve_model(model_path,directory))
    tool_envelope(model,s['tcp'],s['yaw'])
    return dict(directory=str(Path(directory).resolve()),settings=s,work=work,model=model)


def build_sand_grid(setup,nx,ny,margin):
    s=copy.deepcopy(setup['settings']);s.update(nx=int(nx),ny=int(ny),edge_clearance=float(margin))
    if not (2<=s['nx']<=15 and 2<=s['ny']<=15 and math.isfinite(s['edge_clearance']) and s['edge_clearance']>0):
        raise ValueError('격자 수는 2~15, 벽 여유는 양수여야 합니다.')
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
        raise ValueError('Work Object 변환 결과와 측정 프레임이 일치하지 않습니다.')
    return dict(setup=setup,job=job)


def analyze_feedback(plan,records):
    job=plan['job'];results=records.get('measurements')
    matching=results if results and results.get('survey_key')==job['survey_key'] else None
    analyzed=cached_job(job['settings'],plan['setup']['model'],matching)
    differences=[]
    if matching:
        before={p['index']:p for p in matching.get('before_points',[])}
        for p in matching['points']:
            old=before.get(p['index'])
            if old and old['status']=='ok' and p['status']=='ok':
                differences.append(dict(index=p['index'],delta=p['local_xyz'][2]-old['local_xyz'][2]))
    return dict(results=matching,statistics=analyzed['statistics'],differences=differences,records=records,
                message=analyzed['status_message'])


def build_sweep_operations(plan,analysis,sweep_settings):
    s=copy.deepcopy(plan['job']['settings']);s.update(sweep_settings)
    return cached_job(s,plan['setup']['model'],analysis.get('results'))


def feedback_text(analysis,tolerance):
    stats=analysis.get('statistics');result=analysis.get('results')
    text='높이 피드백\n\n'+analysis['message']
    if stats:
        text+='\n\n중앙값 {:.2f} mm\n평균 {:.2f} mm\n최저 / 최고 {:.2f} / {:.2f} mm\n높이 편차 {:.2f} mm\n표준편차 {:.2f} mm'.format(
            stats['median'],stats['mean'],stats['minimum'],stats['maximum'],stats['spread'],stats['std'])
        if result.get('before_statistics'):
            text+='\n\n전 / 후 편차 {:.2f} / {:.2f} mm'.format(result['before_statistics']['spread'],stats['spread'])
        if 'verified_spread' in result:
            text+='\n추가 지점 포함 편차 {:.2f} mm\n허용 편차 {:.2f} mm'.format(result['verified_spread'],tolerance)
            passes=result.get('verification_status')=='complete' and result['verified_spread']<=tolerance
            text+='\n'+('검증 지점 기준 통과' if passes else '추가 평탄화 검토 필요')
        if analysis['differences']:
            text+='\n\n지점별 전후 변화\n'+'\n'.join('{}: {:+.2f} mm'.format(p['index'],p['delta']) for p in analysis['differences'])
    return text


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
        raise ValueError('작업 형식이 다릅니다. Group03_design_5_workflow.gh에서 다시 실행하세요.')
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
    script=script.replace(thread_marker,helpers+thread_marker)
    return script.replace(marker,controller_probe_branch(settings)+'\n'+controller_sweep_branch()+'\n'+marker)


def controller_sweep_branch():
    return '''      elif c == 71:
        global g3_line_target = pose_at(i)
        global g3_line_speed = b6[i]
        global g3_line_accel = b7[i]
        global g3_line_done = False
        g3_handle = run g3_line_motion()
        line_status = 1.0
        line_elapsed = 0.0
        line_force = get_tcp_force()
        while not g3_line_done:
          line_force = get_tcp_force()
          if norm([line_force[0],line_force[1],line_force[2]]) > b8[i]:
            line_status = -3.0
            break
          elif line_elapsed >= b9[i]:
            line_status = -2.0
            break
          end
          sync()
          line_elapsed = line_elapsed + get_steptime()
        end
        line_force = get_tcp_force()
        if line_status == 1.0 and norm([line_force[0],line_force[1],line_force[2]]) > b8[i]:
          line_status = -3.0
        end
        if line_status != 1.0:
          kill g3_handle
          stopl(0.5)
        else:
          join g3_handle
        end
        write_result([line_status,line_force[0],line_force[1],line_force[2],line_elapsed,0.0])
        expect_blend = False
'''


def guarded_line(client,urc,frame,s):
    request=urc.GetFrame()
    request.code=MOVE_CODE
    # Return transport is shared with the teacher's GetFrame instruction.
    current=client.send(urc.GetFrame(immediate=True)).result(timeout=1.)
    deadline=max(15.,math.dist(current.point,frame.point)/s['sweep_speed']+15.)
    request.params=[v/1000 for v in frame.point]+list(frame.axis_angle_vector)+[
        s['sweep_speed']/1000,s['accel']/1000,s['sweep_force_cap'],deadline]
    request.parse_result=lambda values:list(values)
    values=client.send_and_wait(request,timeout=deadline+5.)
    if len(values)!=6 or not all(math.isfinite(float(v)) for v in values):
        raise RuntimeError('Invalid guarded Sweep response.')
    if int(values[0])==-3:raise RuntimeError('Sweep force limit reached; motion stopped on the controller.')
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


def run_measurement(client, urc, job, path, one=False, remeasure=False,progress=None):
    s, work = job['settings'], as_frame(job['work'])
    old = read_json(path) if Path(path).exists() else None
    if remeasure and (not old or old.get('survey_key') != job['survey_key'] or not old.get('used_for_sweep')):
        raise ValueError('Remeasure requires a completed Sweep from the same survey. Use --measure for a new survey.')
    if one:
        a=job['allowed'];local=[(a[0]+a[1])/2,(a[2]+a[3])/2,s['start_z']]
        selected=[dict(index=1,local_start=local,frame=frame_data(target_frame(work,local,s['yaw'])))]
    else:selected=job['probe']
    if not one:
        archive_result(path,old,'survey')
    output = dict(schema=SCHEMA,id=uuid.uuid4().hex,created_at=stamp(),survey_key=job['survey_key'],
                  status='in_progress',phase='contact_test' if one else ('after' if remeasure else 'before'),
                  points=[],simulated=False)
    if remeasure:
        output['before_statistics'] = old.get('statistics')
        output['before_points']=copy.deepcopy(old.get('points',[]))
    atomic_json(path,output)
    try:
        enter_clearance(client,urc,job,s['start_z'])
        for sample in selected:
            if progress:progress('중앙 한 점 접촉 시험' if one else '접촉 측정 {} / {}'.format(sample['index'],len(job['probe'])),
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
            output['points'].append(row);atomic_json(path,output)
            print('  {}: local Z {:.2f} mm, normal force {:.2f} N'.format(status,local[2],row['normal_force']),flush=True)
            if status in ('force_limit','lateral_drift','invalid'):
                raise RuntimeError('Probe stopped: '+status)
        output['status']='test_complete' if one else ('complete' if all(p['status']=='ok' for p in output['points']) else 'incomplete')
        if output['status']=='complete':
            output['statistics']=measurement_stats(output,job['survey_key'])[0]
        output['finished_at']=stamp();atomic_json(path,output)
        if one:
            output['contact_key']=stage_keys(job)['contact']
            atomic_json(path,output)
        return output
    except BaseException as error:
        output['status']='aborted';output['error']=str(error) or type(error).__name__
        atomic_json(path,output)
        raise


def run_sweep(client,urc,job,results,path,progress=None):
    s=job['settings'];sweep=job['sweep']
    if not sweep or not results or results.get('used_for_sweep') or results.get('simulated'):
        raise ValueError('A fresh, complete physical survey is required.')
    if sweep['source_id']!=results['id'] or sweep['source_token']!=result_token(results):
        raise ValueError('Sweep refers to a different set of measurements.')
    report=dict(id=uuid.uuid4().hex,created_at=stamp(),source_id=results['id'],status='in_progress',lines_done=0,
                requested_level=sweep['requested_level'],applied_level=sweep['level'])
    report_path=Path(path).with_name('sweep_report.json')
    atomic_json(report_path,report)
    try:
        enter_clearance(client,urc,job,sweep['clearance'])
        first=as_frame(sweep['lines'][0]['frames'][0])
        monitored_move(client,urc,first,s['approach_speed'],s)
        client.send_and_wait(urc.WaitTime(.25),timeout=2.)
        client.send_and_wait(urc.ZeroForceSensor(),timeout=2.)
        client.send_and_wait(urc.WaitTime(.2),timeout=2.)
        # Once motion begins the old survey is no longer a fresh pre-Sweep map,
        # even if the run later fails. Preserve its values for comparison.
        results=copy.deepcopy(results);results['used_for_sweep']=report['id'];atomic_json(path,results)
        for index,line in enumerate(sweep['lines']):
            if progress:progress('연속 Sweep {} / {}'.format(index+1,len(sweep['lines'])),line=index+1,total=len(sweep['lines']))
            print('SWEEP line {} / {}'.format(index+1,len(sweep['lines'])),flush=True)
            for step,frame in enumerate(line['frames']):
                if step==0:monitored_move(client,urc,as_frame(frame),s['approach_speed'],s)
                else:guarded_line(client,urc,as_frame(frame),s)
            report['lines_done']=index+1;atomic_json(report_path,report)
        report['status']='complete';report['finished_at']=stamp();atomic_json(report_path,report)
        return report
    except BaseException as error:
        report['status']='aborted';report['error']=str(error) or type(error).__name__;atomic_json(report_path,report)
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
        print('SWEEP requested / applied Z:',sweep['requested_level'],sweep['level'],'mm; lines',len(sweep['lines']))
    else:
        print('SWEEP:',job.get('status_message','Export a valid job from GH.'))
    print('CHECK ONLY: no robot connection. Reachability and physical clearance are not tested here.')


def stage_keys(job):
    s=job['settings']
    setup={k:s[k] for k in ('robot_ip','origin','xpoint','xypoint','tcp','side','divider','divider_thickness','box_depth','yaw')}
    setup['model']=job['model']['sha256']
    contact=dict(setup,**{k:s[k] for k in ('start_z','min_z','contact_force','probe_speed','probe_timeout','probe_force_cap')})
    return dict(prepare=digest(setup),contact=digest(contact),
                line=digest(dict(contact,speed=s['sweep_speed'],force_cap=s['sweep_force_cap'],axis=s['axis'])))


def data_directory(directory):
    return Path(directory)/'data'/'flatten_v2'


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
    return dict(prepare=safe_read(folder/'prepare.json'),contact=safe_read(folder/'probe_test.json'),
                line=safe_read(folder/'line_test.json'),measurements=safe_read(folder/'height_measurements.json'),
                session=poll_session(directory))


def readiness(job,records):
    keys=stage_keys(job)
    prepared=bool(records.get('prepare') and records['prepare'].get('key')==keys['prepare'] and records['prepare'].get('status')=='complete')
    contact=bool(records.get('contact') and records['contact'].get('contact_key')==keys['contact'] and
                 records['contact'].get('status')=='test_complete' and all(p['status']=='ok' for p in records['contact']['points']))
    line=bool(records.get('line') and records['line'].get('line_key')==keys['line'] and records['line'].get('status')=='complete')
    return dict(prepare=prepared,contact=contact,line=line)


def require_action(action,job,records):
    ready=readiness(job,records)
    if action=='prepare':return
    if not ready['prepare']:raise ValueError('먼저 [준비 확인]을 실행해 주세요.')
    if action=='contact':return
    if not ready['contact']:raise ValueError('현재 설정으로 [한 점 접촉 시험]을 통과해야 합니다.')
    if action=='line':return
    if not ready['line']:raise ValueError('먼저 [짧은 쓸기 시험]을 통과해야 합니다.')
    if action=='survey':return
    if action!='flatten':raise ValueError('알 수 없는 작업입니다.')
    if not job.get('sweep'):raise ValueError('현재 설정의 전체 높이 측정이 필요합니다.')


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
        state=safe_read(path) or dict(status='idle',message='준비 확인부터 시작하세요.')
        SESSION_CACHE[cache_key]=copy.deepcopy(state)
    except PermissionError:
        state=copy.deepcopy(SESSION_CACHE.get(cache_key) or dict(status='unavailable',message='상태 파일을 읽을 수 없습니다.'))
        warning='상태 파일이 일시 잠겨 마지막 상태를 표시합니다. 자동으로 다시 읽습니다.'
    if state.get('status') in ('starting','running','stopping'):
        handle=RUN_HANDLES.get(state.get('id'))
        dead=handle is not None and handle.poll() is not None
        if state.get('pid'):dead=dead or not process_alive(state['pid'])
        if not state.get('pid') and time.time()-state.get('started_epoch',0)>15:dead=True
        if dead:
            log=Path(state.get('log',''))
            try:tail=retry_file_access(lambda:log.read_text(encoding='utf-8',errors='replace'))[-1800:] if log.is_file() else ''
            except OSError:tail='실행 로그에 일시 접근할 수 없습니다.'
            state.update(status='error',message='실행 프로그램이 종료됐습니다. 아래 오류를 확인하세요.',error=tail)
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
        IO_WARNINGS[key]='GH 응답 전달이 지연됩니다. 연결이 회복되지 않으면 작업이 자동 정지됩니다.'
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
            raise RuntimeError('이 PC의 다른 작업이 같은 로봇을 사용하고 있습니다.')
        return self
    def __exit__(self,*args):
        if self.handle:
            import ctypes
            ctypes.windll.kernel32.ReleaseMutex(ctypes.c_void_p(self.handle))
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(self.handle));self.handle=None


def python_executable(directory):
    preferred=Path.home()/'miniconda3/envs/mas26_t1/python.exe'
    if preferred.is_file():return str(preferred)
    raise ValueError('로봇용 mas26_t1 Python 환경을 찾지 못했습니다.')


def launch_action(directory,job,action,popen=None):
    directory=Path(directory).resolve();folder=data_directory(directory)
    popen=popen or subprocess.Popen
    with RobotMutex(job['settings']['robot_ip']):
        state=poll_session(directory)
        if state.get('status')=='unavailable':raise ValueError('상태 파일 접근이 회복된 뒤 실행해 주세요.')
        if state.get('status') in ('starting','running','stopping'):
            raise ValueError('현재 작업이 진행 중입니다. 완료하거나 중지한 뒤 실행하세요.')
        records=read_records(directory);require_action(action,job,records)
        run_id=uuid.uuid4().hex;folder.mkdir(parents=True,exist_ok=True)
        job_path=folder/('job_'+run_id+'.json');write_job(job_path,job)
        log_path=folder/('run_'+run_id+'.log')
        heartbeat(directory,run_id)
        state=dict(id=run_id,status='starting',action=action,message='작업 준비 중',pid=0,
                   started_epoch=time.time(),created_at=stamp(),log=str(log_path),progress={},
                   robot_ip=job['settings']['robot_ip'],job_file=str(job_path),plan_key=job['plan_key'])
        atomic_json(folder/'session.json',state)
        command=[python_executable(directory),str(directory/'flatten_robot.py'),'--gui-worker',action,
                 '--job',str(job_path),'--workspace',str(directory),'--run-id',run_id]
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
        raise RuntimeError('상태 파일을 읽을 수 없습니다. 티치펜던트에서 정지를 확인해 주세요.')
    if state.get('status') not in ('starting','running','stopping'):return '실행 중인 작업이 없습니다.'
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
    return '중지 요청을 보냈습니다.'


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


def run_line_test(client,urc,job,contact,path,progress=None):
    s=job['settings'];work=as_frame(job['work']);allowed=job['allowed']
    sample=contact['points'][0];z=sample['local_xyz'][2]
    center=sample['local_xyz'][:2];axis=s['axis']
    span=(allowed[1]-allowed[0]) if axis==0 else (allowed[3]-allowed[2])
    half=min(15.,span/6)
    if half<3:raise ValueError('짧은 시험 경로를 만들 공간이 부족합니다.')
    a=[center[0],center[1],z];b=a[:];a[axis]-=half;b[axis]+=half
    clearance=max(s['start_z'],z+s['clearance'],s['clearance'])
    points=[[a[0],a[1],clearance],a,b,[b[0],b[1],clearance]]
    enter_clearance(client,urc,job,clearance)
    monitored_move(client,urc,target_frame(work,points[0],s['yaw']),s['approach_speed'],s)
    client.send_and_wait(urc.WaitTime(.25),timeout=2.)
    client.send_and_wait(urc.ZeroForceSensor(),timeout=2.)
    client.send_and_wait(urc.WaitTime(.2),timeout=2.)
    if progress:progress('짧은 쓸기 시험: {:.0f} mm'.format(half*2),distance=half*2)
    for point in points[1:]:guarded_line(client,urc,target_frame(work,point,s['yaw']),s)
    answer=dict(id=uuid.uuid4().hex,status='complete',line_key=stage_keys(job)['line'],
                created_at=stamp(),local=points,length_mm=half*2)
    atomic_json(path,answer);return answer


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
    parser.add_argument('--gui-worker',required=True,choices=['prepare','contact','line','survey','flatten'])
    parser.add_argument('--job',required=True);parser.add_argument('--workspace',required=True);parser.add_argument('--run-id',required=True)
    args=parser.parse_args(argv);directory=Path(args.workspace);folder=data_directory(directory)
    state_path=folder/'session.json';stop_event=threading.Event();finish_watch=threading.Event();state_lock=threading.RLock()
    state=dict(safe_read(state_path) or {})
    state.update(id=args.run_id,status='running',action=args.gui_worker,pid=os.getpid(),started_epoch=time.time(),
                 created_at=stamp(),message='준비 중',progress={})
    def report(message=None,**details):
        with state_lock:
            if message is not None:state['message']=message
            if details:state['progress'].update(details)
            state['updated_at']=stamp();atomic_json(state_path,state)
    report('작업 설정 확인 중')
    client=None;connected=False;watcher=None;stopped=[False]
    try:
        job,results=load_valid_job(args.job,require_sweep=args.gui_worker=='flatten')
        with RobotMutex(job['settings']['robot_ip']):
            records=read_records(directory);require_action(args.gui_worker,job,records)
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
                            try:report('중지 요청 처리 중' if requested else 'GH 응답이 끊겨 작업을 중지합니다.')
                            except OSError:pass
                            if client is not None and connected:
                                try:client.abort()
                                except Exception:pass
                            return
                        if client is not None and connected:
                            try:
                                live=client.send(urc.GetFrame(immediate=True)).result(timeout=.5)
                                force=live_force(client,urc)
                                with state_lock:
                                    state['live_frame']=frame_data(live);state['live_force']=force
                                    atomic_json(state_path,state)
                            except Exception:pass
                    except Exception:pass
            watcher=threading.Thread(target=watch,daemon=True);watcher.start()
            if args.gui_worker=='prepare':
                report('로봇 통신 확인 중 — 이동 없음')
                import compas_urc
                from compas_urc.rtde import RTDEConnection
                from compas_urc import driver
                patch_driver(driver.generate_driver_script(24,2,200),job['settings'])
                connection=RTDEConnection(job['settings']['robot_ip'])
                try:version=list(connection.controller_version)
                finally:connection.close()
                if version[0]<5:raise ValueError('힘센서를 지원하는 e-Series/UR 로봇이 필요합니다.')
                if stop_event.is_set():raise RuntimeError('중지됨')
                atomic_json(folder/'prepare.json',dict(status='complete',key=stage_keys(job)['prepare'],
                            controller_version=version,created_at=stamp()))
            else:
                import compas_urc as urc
                client=urc.URClient(job['settings']['robot_ip'],frequency=125)
                install_probe_driver(client,job['settings'])
                if stop_event.is_set():raise RuntimeError('중지됨')
                client.connect();connected=True
                if stop_event.is_set():raise RuntimeError('중지됨')
                client.send_and_wait(urc.SetTool(urc.Tool(as_frame(job['settings']['tcp']),name='Group03_workflow')),timeout=5.)
                path=folder/'height_measurements.json'
                if args.gui_worker in ('contact','line') and path.is_file():
                    prior=read_json(path)
                    prior['used_for_sweep']='invalidated_by_'+args.gui_worker+'_test'
                    atomic_json(path,prior)
                if args.gui_worker=='contact':
                    answer=run_measurement(client,urc,job,folder/'probe_test.json',one=True,progress=report)
                    if not all(p['status']=='ok' for p in answer['points']):raise RuntimeError('접촉하지 못했습니다. 시작 높이와 하강 한계를 확인하세요.')
                elif args.gui_worker=='line':run_line_test(client,urc,job,records['contact'],folder/'line_test.json',report)
                elif args.gui_worker=='survey':
                    answer=run_measurement(client,urc,job,path,progress=report)
                    if answer['status']!='complete':raise RuntimeError('일부 지점에서 접촉하지 못했습니다. 빨간 측정점을 확인하세요.')
                else:
                    run_sweep(client,urc,job,results,path,progress=report)
                    report('Sweep 완료 — 같은 지점 확인 측정 중',phase='verification')
                    after=run_measurement(client,urc,job,path,remeasure=True,progress=report)
                    if after['status']!='complete':raise RuntimeError('확인 측정에서 접촉 실패가 발생했습니다.')
                    if job['settings']['verify_extra']:
                        after=add_verification(client,urc,job,path,report)
                        if after['status']!='complete':raise RuntimeError('추가 검증 지점의 측정이 미완료입니다.')
                finish_watch.set();watcher.join(timeout=1.)
                client.close(timeout=5.);connected=False
            state['status']='complete';report('완료 — 결과가 자동 갱신됩니다.')
    except BaseException as error:
        if client is not None and connected:
            try:client.abort()
            except Exception:pass
        state['status']='stopped' if stop_event.is_set() else 'error'
        state['error']=str(error) or type(error).__name__
        report('작업이 중지됐습니다.' if stop_event.is_set() else state['error'])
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
        print('Group03_design_5_workflow.gh의 버튼으로 실행하세요. 이 파일을 여는 것만으로 로봇은 움직이지 않습니다.')
        return 0
    if any(flag in argv for flag in ('--measure','--measure-one','--sweep','--remeasure')):
        raise ValueError('v2 로봇 작업은 GH 버튼에서 실행하세요. 준비·접촉·쓸기 시험을 확인합니다.')
    return debug_cli(argv)


def debug_cli(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job',default=str(HERE/'data/flatten_job.json'))
    actions=parser.add_mutually_exclusive_group()
    for flag in ('check','measure-one','measure','sweep','remeasure'):
        actions.add_argument('--'+flag,action='store_true')
    args=parser.parse_args(argv)
    action='sweep' if args.sweep else ('remeasure' if args.remeasure else ('measure' if args.measure else ('measure-one' if args.measure_one else 'check')))
    job,results=load_valid_job(args.job,require_sweep=action=='sweep')
    if action=='check':
        model=model_info(resolve_model(job['model']['path'],Path(args.job).parent))
        current=make_job(job['settings'],model,results)
        if current['plan_key']!=job['plan_key']:
            print('EXPORT NEEDED: reload measurements and export the current plan from GH.')
        print_check(current,results)
        return 0
    import compas_urc as urc
    for name in ('URClient','GetFrame','GetForce','ZeroForceSensor','ForceMode','EndForceMode'):
        if not hasattr(urc,name):
            raise RuntimeError('Update compas_urc in the mas26_t1 environment; missing '+name)
    if action=='remeasure' and (not results or results.get('survey_key')!=job['survey_key'] or not results.get('used_for_sweep')):
        raise ValueError('No preceding Sweep from the current survey. Run --measure instead.')
    # Validate the supported driver template before opening a connection.
    from compas_urc import driver
    patch_driver(driver.generate_driver_script(24,2,200),job['settings'])
    client=urc.URClient(job['settings']['robot_ip'],frequency=125)
    install_probe_driver(client,job['settings'])
    connected=False
    try:
        client.connect();connected=True
        if client.controller_version[0]<5:
            raise RuntimeError('This probing workflow requires an e-Series/UR controller with force sensor support.')
        client.send_and_wait(urc.SetTool(urc.Tool(as_frame(job['settings']['tcp']),name='Group03_flatten')),timeout=5.)
        path=result_path(args.job)
        if action=='sweep':
            run_sweep(client,urc,job,results,path)
        else:
            if action=='measure-one':
                path=path.with_name('probe_test.json')
            run_measurement(client,urc,job,path,one=action=='measure-one',remeasure=action=='remeasure')
        client.close(timeout=5.)
        print('DONE. Reload measurements in GH.',flush=True)
        return 0
    except BaseException:
        if connected:
            try:client.abort()
            except Exception:pass
        elif client.rtde is not None:
            client.rtde.close()
        raise


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('Aborted.',file=sys.stderr)
        raise SystemExit(130)
    except Exception as error:
        print('ERROR:',error,file=sys.stderr)
        raise SystemExit(1)
