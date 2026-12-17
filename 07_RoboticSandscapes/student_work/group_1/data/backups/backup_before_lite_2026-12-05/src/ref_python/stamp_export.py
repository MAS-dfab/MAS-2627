"""One atomic, portable Single/Quad stamp job JSON; offline design data only.

The unchanged operations recipe remains readable by Sequence.from_dict.
Inline handoff data records tool mode, references, source/model fingerprints,
and exact contact/model-mount targets. No robot connection or calibration.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile


def unwrap(value):
    if hasattr(value,'Value'):value=value.Value
    return value.payload if hasattr(value,'payload') else value


def sha256(body):return hashlib.sha256(body).hexdigest()


def canonical_bytes(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')


def file_key(path):
    stat=os.stat(path)
    return (os.path.normcase(os.path.realpath(path)),stat.st_mtime_ns,stat.st_size)


def frame_data(frame):return [list(frame.point),list(frame.xaxis),list(frame.yaxis)]


def _profile_ids(payload):
    mode=payload.get('mode')
    if mode=='single_assembly':return 'single',[1]
    if mode=='multi_assembly':return 'quad',[1,2,3,4]
    raise ValueError('Export requires the selected Single or Quad assembly')


def build_references(root,sequence,summary):
    root=Path(root).resolve()
    source=root/'src'/'sand_operation_abb.py'
    if not source.is_file():raise ValueError('Local src/sand_operation_abb.py is missing')
    source_body=source.read_bytes();source_sha=sha256(source_body)
    module=sys.modules.get(type(sequence).__module__)
    if (module is None or getattr(module,'_gh_source_digest',None)!=source_sha or
            getattr(sequence,'_gh_class_source_digest',None)!=source_sha):
        raise ValueError('Movement source changed or was not loaded locally. Update paths first.')
    payload=unwrap(getattr(sequence,'_gh_tool_snapshot',None))
    if not isinstance(payload,dict):raise ValueError('The current plan has no assembly snapshot')
    mode,ids=_profile_ids(payload)
    if summary.get('tool_mode')!=payload['mode']:
        raise ValueError('Plan and assembly modes differ; update paths before export')
    if payload.get('available_tool_ids')!=ids:
        raise ValueError('Assembly advertised tool IDs do not match its mode')
    metadata=payload.get('review_metadata')
    if not isinstance(metadata,dict):raise ValueError('Assembly reference metadata is missing')
    raw_paths=metadata.get('files')
    if not isinstance(raw_paths,list) or len(raw_paths)!=len(ids)+1:
        raise ValueError('Selected assembly must have one assembly file plus its actual head files')
    paths=[];relative=[]
    for raw in raw_paths:
        path=Path(raw).resolve()
        if root not in path.parents or not path.is_file():
            raise ValueError('Keep all selected model files inside this project and reload Tool Assembly')
        paths.append(path);relative.append(path.relative_to(root).as_posix())
    auto=metadata.get('auto_contact_centres',{})
    if auto.get('enabled') is True:contacts=[v['source_input_plane'] for v in auto.get('contacts',[])]
    elif auto.get('enabled') is False:contacts=metadata.get('contact_planes_source',[])
    else:raise ValueError('Automatic contact metadata is incomplete')
    if len(contacts)!=len(ids):raise ValueError('Input contact references do not match head count')
    plane_inputs=[metadata['mount_plane_source']]+contacts
    file_keys=tuple(file_key(path) for path in paths)
    if mode=='single':
        if tuple(tuple(key) for key in payload.get('export_source_file_keys',[]))!=file_keys:
            raise ValueError('Single model files changed after loading; reload assembly and paths')
        names=['src/ref_python/stamp_assembly_single.py','src/ref_python/stamp_assembly_v13.py','src/ref_python/stamp_assembly_v15.py','src/ref_python/stamp_tool_v11.py']
        snapshot=payload.get('export_helper_file_keys',[])
        helper_keys=tuple((name,file_key(root/name)) for name in names)
        if [entry[0] for entry in snapshot]!=names or tuple((entry[0],tuple(entry[1])) for entry in snapshot)!=helper_keys:
            raise ValueError('Single assembly helpers changed after loading; reload assembly and paths')
        helper_files=[root/name for name in names]
    else:
        helper_files=[root/'src'/'ref_python'/(name+'.py') for name in ('stamp_assembly_v13','stamp_assembly_v15','stamp_tool_v11')]
        helper_keys=tuple(file_key(path) for path in helper_files)
    cache_key=(file_keys,tuple(tuple(tuple(row) for row in plane) for plane in plane_inputs),
        float(metadata['scale_about_mount']),bool(auto['enabled']),helper_keys)
    if sha256(repr(cache_key).encode('utf8'))!=payload.get('geometry_signature'):
        raise ValueError('Model/reference settings changed since Tool Assembly loaded. Recompute assembly and paths.')
    loader_sources=payload.get('loader_sources_sha256',{})
    if not isinstance(loader_sources,dict):raise ValueError('Invalid assembly loader source snapshot')
    for rel,digest in loader_sources.items():
        path=(root/rel).resolve()
        if root not in path.parents or not path.is_file() or sha256(path.read_bytes())!=digest:
            raise ValueError('Assembly loader source changed; reload assembly and paths')
    tools=unwrap(payload.get('tools'))
    if not isinstance(tools,dict) or set(int(key) for key in tools)!=set(ids):
        raise ValueError('Physical tool profiles do not match the selected mode')
    profiles={}
    for key in ids:
        item=unwrap(tools.get(key,tools.get(str(key))))
        if not isinstance(item,dict) or not item.get('noncontact_coverage_verified'):
            raise ValueError('Tool %d has unclassified support geometry'%key)
        profiles[str(key)]=dict(tcp_model=item['tcp_model'],
            contact_reference=item.get('contact_reference',{}),review_metadata=item.get('review_metadata',{}),
            source=relative[0]+' / Stamp '+str(key),active_source=relative[key],noncontact_coverage_verified=True)
    for operation in sequence.operations:
        if type(operation).__name__!='MultiToolStamp' or operation.assembly_id!=summary.get('assembly_id'):
            raise ValueError('Operation assembly/type differs from the selected plan')
        if operation.tool_id not in ids:raise ValueError('An operation references an unavailable stamp')
        data=frame_data(operation.TCP);expected=profiles[str(operation.tool_id)]['tcp_model']
        if any(abs(float(a)-float(b))>1e-7 for row,other in zip(data,expected) for a,b in zip(row,other)):
            raise ValueError('Operation TCP differs from the selected model reference')
    replacements=sorted(zip(raw_paths,relative),key=lambda pair:len(pair[0]),reverse=True)
    root_texts=(str(root),str(root).replace('\\','/'))
    def portable(value):
        if isinstance(value,dict):return {str(k):portable(v) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [portable(v) for v in value]
        if isinstance(value,str):
            for absolute,rel in replacements:
                value=value.replace(absolute,rel).replace(absolute.replace('\\','/'),rel)
            for prefix in root_texts:
                value=value.replace(prefix+'\\','').replace(prefix+'/','')
            if os.path.isabs(value):raise ValueError('Unexpected absolute path in exported metadata')
        return value
    models=[dict(path=rel,sha256=sha256(path.read_bytes()),role='assembly' if index==0 else 'stamp_'+str(index))
        for index,(path,rel) in enumerate(zip(paths,relative))]
    if file_keys!=tuple(file_key(path) for path in paths) or source.read_bytes()!=source_body:
        raise ValueError('Model/class source changed during export')
    if mode=='single':
        current_helpers=tuple((name,file_key(root/name)) for name in names)
    else:current_helpers=tuple(file_key(path) for path in helper_files)
    if current_helpers!=helper_keys:raise ValueError('Assembly helper source changed during export')
    return dict(tool_mode=mode,available_tool_ids=ids,source_class_sha256=source_sha,
        assembly_id=summary['assembly_id'],model_files=models,model_review_metadata=portable(metadata),
        tool_profiles=portable(profiles),loader_sources_sha256=loader_sources),portable


def pose(frame):
    point=[float(v) for v in frame.point];quaternion=[float(v) for v in frame.quaternion]
    if not all(math.isfinite(v) for v in point+quaternion):raise ValueError('Export target contains a nonfinite number')
    if abs(sum(v*v for v in quaternion)-1.)>1e-7:raise ValueError('Export target quaternion is not unit length')
    return dict(point_mm=point,quaternion_wxyz=quaternion)


def build_document(json_path,sequence,summary):
    if summary.get('export_status')!='design_draft':
        raise ValueError('JSON NOT saved: resolve blocked sites or unknown support coverage. Existing JSON remains older.')
    if not sequence.operations:raise ValueError('No accepted operations; JSON NOT saved')
    blockers=summary.get('export_blockers',{})
    if blockers.get('blocked_sites')!=0 or blockers.get('unknown_support_tool_ids')!=[]:
        raise ValueError('JSON NOT saved: incomplete blocker review')
    if summary.get('wall_avoidance',{}).get('blocked')!=[]:raise ValueError('JSON NOT saved: blocked wall positions')
    root=Path(json_path).resolve().parent.parent
    refs,portable=build_references(root,sequence,summary)
    recipe=sequence.to_dict()
    if 'handoff' in recipe:raise ValueError('Recipe already contains reserved handoff key')
    operations=[];total=0
    from compas.geometry import Frame,Transformation
    for index,operation in enumerate(sequence.operations):
        contacts=operation.get_frames();mounts=operation.get_mount_frames()
        if len(contacts)!=len(mounts):raise ValueError('Contact/mount target counts differ')
        targets=[];tcp=Transformation.from_frame(operation.TCP)
        for local,(contact,mount) in enumerate(zip(contacts,mounts)):
            restored=Frame.from_transformation(Transformation.from_frame(mount)*tcp)
            if (restored.point.distance_to_point(contact.point)>1e-7 or
                    max((restored.xaxis-contact.xaxis).length,(restored.yaxis-contact.yaxis).length)>1e-8):
                raise ValueError('Contact/model-mount transform mismatch')
            targets.append(dict(local_frame_index=local,contact_frame_in_sandbox=pose(contact),model_mount_frame_in_sandbox=pose(mount)))
        total+=len(targets)
        operations.append(dict(operation_index=index,tool_id=int(operation.tool_id),speed_mm_s=float(operation.speed),
            frame_mode=getattr(operation,'frame_mode','sampled'),pose_mode=getattr(operation,'pose_mode','angled'),
            rotation_step_deg=float(getattr(operation,'rotation_step_deg',5.0)),
            force_limit_n=operation.force_limit,frame_count=len(targets),targets=targets))
    if summary.get('frames')!=total or summary.get('stamps')!=len(operations):
        raise ValueError('Review counts differ from the exact exported targets')
    handoff=dict(schema='stamp_job.v1',**refs,used_tool_ids=sorted({op.tool_id for op in sequence.operations}),
        units=dict(length='mm',speed='mm/s'),quaternion_order='w,x,y,z',reference_space='model_mount',
        review_only=True,robot_execution_supported=False,tcp_calibrated=False,robot_executed=False,
        transfer_review_only=True,contact_space_interpolation_validated=False,
        recipe_sha256=sha256(canonical_bytes(recipe)),operation_count=len(operations),frame_count=total,
        frame_modes=sorted({row['frame_mode'] for row in operations}),
        pose_modes=sorted({row['pose_mode'] for row in operations}),
        review=portable(summary),expanded_operations=operations,
        conventions=dict(pose='Child frame expressed in named parent coordinates; p_parent=R(q_wxyz)*p_child+point_mm.',
            relation='T_sandbox_contact = T_sandbox_model_mount * T_model_mount_contact',
            calibration='Model mount is not a calibrated robot flange. Physical flange/mount and workobject transforms are not provided.',
            initial_and_transfer='No current-pose/home/IK/robot configuration is inferred. All target interpolation must be checked against the controller.',
            target_interpolation='sampled: supplied contact targets include model-mount transfer samples. keyframes and rotation: linear contact-origin translation and shortest orientation interpolation between essential poses. rotation adds intermediate targets using each operation rotation_step_deg, while pure translations retain only endpoints. Internal geometric checks do not validate an ABB controller.'))
    result=dict(recipe);result['handoff']=handoff
    # Recheck source/model bytes after expanding potentially thousands of poses.
    for entry in refs['model_files']:
        if sha256((root/entry['path']).read_bytes())!=entry['sha256']:
            raise ValueError('Model file changed while targets were expanded')
    if sha256((root/'src'/'sand_operation_abb.py').read_bytes())!=refs['source_class_sha256']:
        raise ValueError('Movement source changed while targets were expanded')
    for rel,digest in refs['loader_sources_sha256'].items():
        if sha256((root/rel).read_bytes())!=digest:raise ValueError('Assembly source changed while targets were expanded')
    return result


def export_draft(json_path,sequence,summary):
    """Serialize completely before the sole output file is atomically replaced."""
    if getattr(sequence, '_gh_carving', False):
        return export_carving_draft(json_path, sequence, summary)
    document=build_document(json_path,sequence,summary)
    body=json.dumps(document,indent=2,ensure_ascii=False,allow_nan=False).encode('utf8')
    target=Path(json_path).resolve();target.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        fd,temporary=tempfile.mkstemp(prefix='.stamp_job_',suffix='.tmp',dir=str(target.parent))
        with os.fdopen(fd,'wb') as stream:stream.write(body);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,str(target));temporary=None
    finally:
        if temporary and os.path.exists(temporary):os.remove(temporary)
    return sha256(body)


# BEGIN INTEGRATED CARVING EXPORT
# Existing stamp functions above retain their original behavior.
import re

CARVING_SCHEMA = 'carving_job.v1'
CARVING_MAX_FRAMES = 100000
CARVING_MAX_FILE_BYTES = 64 * 1024 * 1024
CARVING_TOLERANCE = 1e-6
CARVING_MODES = {
    'CurveSidePress': 'one_side',
    'CurveDoublePress': 'both_sides',
    'CurveZigzag': 'zigzag',
    'CurvePatternDrag': 'drag',
    'CurveStamp': 'stamp',
}
CARVING_STAGES = {'travel', 'centre_press', 'side_press', 'opposite_press',
          'centre_return', 'drag', 'stamp_press', 'retract'}


def _carving_finite(value, label):
    if isinstance(value, bool):
        raise ValueError(label + ' must be a finite number')
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(label + ' must be a finite number')
    if not math.isfinite(result):
        raise ValueError(label + ' must be finite')
    return result


def _carving_integer(value, label, minimum=0, maximum=CARVING_MAX_FRAMES):
    value = _carving_finite(value, label)
    if value != int(value) or not minimum <= value <= maximum:
        raise ValueError(label + ' is outside the integer range')
    return int(value)


def _carving_json_data(value, label='Metadata', level=0):
    if level > 40:
        raise ValueError(label + ' is nested too deeply')
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return _carving_finite(value, label)
    if isinstance(value, (list, tuple)):
        return [_carving_json_data(item, label, level + 1) for item in value]
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError(label + ' needs string dictionary keys')
        return {key: _carving_json_data(item, label + '.' + key, level + 1)
                for key, item in value.items()}
    raise ValueError(label + ' contains non-JSON data')


def _carving_canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf8')


def _carving_sha(value):
    return hashlib.sha256(value).hexdigest()


def _carving_dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _carving_cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def carving_frame_data(frame, label='Frame'):
    if all(hasattr(frame, key) for key in ('point', 'xaxis', 'yaxis')):
        frame = [list(frame.point), list(frame.xaxis), list(frame.yaxis)]
    if (not isinstance(frame, (list, tuple)) or len(frame) != 3 or
            any(not isinstance(row, (list, tuple)) or len(row) != 3 for row in frame)):
        raise ValueError(label + ' needs origin, x axis and y axis XYZ rows')
    result = [[_carving_finite(value, label) for value in row] for row in frame]
    x, y = result[1:]
    if (abs(_carving_dot(x, x) - 1) > CARVING_TOLERANCE or abs(_carving_dot(y, y) - 1) > CARVING_TOLERANCE or
            abs(_carving_dot(x, y)) > CARVING_TOLERANCE):
        raise ValueError(label + ' axes must be unit length and orthogonal')
    return result


def _carving_axes(frame):
    return [frame[1], frame[2], _carving_cross(frame[1], frame[2])]


def _carving_apply(axes, vector):
    return [sum(axes[k][j] * vector[k] for k in range(3)) for j in range(3)]


def carving_mount_frame(contact, tcp):
    """T(sandbox, model-mount) = T(sandbox, contact) * inverse(T(mount, TCP))."""
    contact = carving_frame_data(contact, 'Contact frame')
    tcp = carving_frame_data(tcp, 'TCP model reference')
    wa, ma = _carving_axes(contact), _carving_axes(tcp)
    displacement = _carving_apply(wa, [_carving_dot(axis, [-v for v in tcp[0]]) for axis in ma])
    origin = [contact[0][i] + displacement[i] for i in range(3)]
    basis = ([1., 0., 0.], [0., 1., 0.])
    vectors = [_carving_apply(wa, [_carving_dot(axis, vector) for axis in ma]) for vector in basis]
    return carving_frame_data([origin] + vectors, 'Model-mount frame')


def _carving_same_frame(a, b):
    return max(abs(x - y) for row, other in zip(a, b) for x, y in zip(row, other)) <= CARVING_TOLERANCE


def _carving_model_reference(value):
    if not isinstance(value, dict):
        raise ValueError('Model reference metadata is required')
    result = _carving_json_data(value, 'Model reference')
    source = result.get('source')
    if not isinstance(source, str):
        raise ValueError('Model source must be a relative path')
    source = source.replace('\\', '/')
    mesh_identity = result.get('identity') == 'contact-local mesh'
    if not source or (not mesh_identity and (source.startswith('/') or ':' in source or
            any(part in ('', '.', '..') for part in source.split('/')))):
        raise ValueError('Model source must stay inside the portable project folder')
    digest = result.get('sha256')
    if not isinstance(digest, str) or not re.fullmatch(r'[a-fA-F0-9]{64}', digest):
        raise ValueError('Model reference requires a SHA-256 fingerprint')
    if result.get('units_mm') is not True:
        raise ValueError('Model reference must use millimetres')
    result.update(source=source, sha256=digest.lower())
    return result


def _carving_verify_model_file(json_path, model):
    """The GH export is project/data/name.json, beside project/tools and src.

    An explicitly identified contact-local mesh has a geometry fingerprint and
    is supplied by the live Tool Assembly; it has no single CAD file to rehash.
    """
    if model.get('identity') == 'contact-local mesh':
        return
    root = os.path.dirname(os.path.dirname(os.path.abspath(json_path)))
    source = os.path.realpath(os.path.join(root, model['source'].replace('/', os.sep)))
    real_root = os.path.realpath(root)
    if os.path.normcase(os.path.commonpath([source, real_root])) != os.path.normcase(real_root):
        raise ValueError('Model source escapes the portable project folder')
    if not os.path.isfile(source):
        raise ValueError('Referenced model file is missing; reload the tool before export')
    with open(source, 'rb') as stream:
        digest = _carving_sha(stream.read())
    if digest != model['sha256']:
        raise ValueError('Referenced model file changed; reload the tool and update paths before export')


def _carving_validation(value, count):
    if not isinstance(value, dict):
        raise ValueError('Carving geometry validation is required')
    result = _carving_json_data(value, 'Validation')
    collision = result.get('collision')
    if not isinstance(collision, dict) or collision.get('ok') is not True:
        raise ValueError('Carving path did not pass the geometry check')
    if collision.get('violations') != []:
        raise ValueError('Resolve all carving geometry violations before export')
    if _carving_integer(collision.get('frame_count'), 'Collision frame count', 1) != count:
        raise ValueError('Collision check does not match the exact exported target count')
    gap = _carving_finite(result.get('support_gap_mm'), 'Support clearance')
    if gap < .5:
        raise ValueError('Support geometry must clear the initial sand by at least 0.5 mm')
    result['support_gap_mm'] = gap
    return result


def _carving_contact_groups(groups, targets, continuous, mode, station_count):
    if not isinstance(groups, list) or not groups:
        raise ValueError('Contact groups are missing')
    expected_count = station_count if mode == 'stamp' or (mode in ('one_side', 'both_sides') and not continuous) else 1
    if len(groups) != expected_count:
        raise ValueError('Contact groups do not match the lift policy')
    result, covered, previous = [], set(), -1
    for group in groups:
        if not isinstance(group, list) or not group:
            raise ValueError('Each contact group needs frame indices')
        ids = [_carving_integer(index, 'Contact frame index', 0, len(targets) - 1) for index in group]
        if ids != list(range(ids[0], ids[-1] + 1)) or ids[0] <= previous:
            raise ValueError('Contact groups must be ordered, disjoint contiguous runs')
        if any(targets[index]['stage'] in ('travel', 'retract') for index in ids):
            raise ValueError('A contact group contains a raised travel/retract pose')
        result.append(ids); covered.update(ids); previous = ids[-1]
    work = {index for index, target in enumerate(targets) if target['stage'] not in ('travel', 'retract')}
    if covered != work:
        raise ValueError('Contact groups must cover every work target exactly once')
    return result


def _carving_stage_routes(targets, mode, continuous, station_count):
    """Check ordered stations and the mode's essential work poses, not sample density."""
    if targets[0]['stage'] != 'travel' or targets[-1]['stage'] != 'retract':
        raise ValueError('A carving curve must start above the sand and finish retracted')
    station_ids = [target['station_id'] for target in targets]
    if station_ids != sorted(station_ids) or set(station_ids) != set(range(station_count)):
        raise ValueError('Carving stations must follow their complete input order')
    routes = []
    for station in range(station_count):
        stages = [target['stage'] for target in targets if target['station_id'] == station]
        reduced = [stage for i, stage in enumerate(stages) if not i or stage != stages[i - 1]]
        routes.append(reduced)
    for station, route in enumerate(routes):
        work = [stage for stage in route if stage not in ('travel', 'retract', 'drag')]
        if mode in ('one_side', 'both_sides'):
            expected = ['centre_press', 'side_press']
            if mode == 'both_sides': expected.append('opposite_press')
            expected.append('centre_return')
            if work != expected:
                raise ValueError('Side-press stages do not match the selected carving mode')
            if not continuous and (route[0] != 'travel' or route[-1] != 'retract' or 'drag' in route):
                raise ValueError('Discrete side presses must fully retract at every station')
        elif mode == 'zigzag':
            expected = (['centre_press'] if station == 0 else []) + ['side_press' if station % 2 == 0 else 'opposite_press']
            if work != expected or 'drag' in route:
                raise ValueError('Zigzag must alternate side targets without centre returns')
        elif mode == 'drag':
            if (station == 0 and work != ['centre_press']) or (station > 0 and (work or 'drag' not in route)):
                raise ValueError('Plain drag cannot contain side-press or stamp cycles')
        else:
            if route != ['travel', 'stamp_press', 'retract']:
                raise ValueError('Curve stamping must descend and retract at every station')
        if continuous or mode in ('zigzag', 'drag'):
            if station and 'travel' in route:
                raise ValueError('Continuous carving cannot raise between stations')
            if station < station_count - 1 and 'retract' in route:
                raise ValueError('Continuous carving cannot retract before its final station')


def _carving_expanded_operation(row, recipe, index):
    if not isinstance(recipe, dict) or recipe.get('type') not in CARVING_MODES:
        raise ValueError('Only registered CurveCarving subclasses can be exported')
    mode = CARVING_MODES[recipe['type']]
    if not isinstance(row, dict) or row.get('mode') != mode:
        raise ValueError('Expanded operation mode does not match its recipe class')
    if row.get('operation_index') != index or row.get('curve_index') != index:
        raise ValueError('Carving operations must preserve the input curve order')
    params = recipe.get('params')
    if not isinstance(params, dict):
        raise ValueError('Carving operation parameters are missing')
    stations = params.get('stations')
    if not isinstance(stations, list) or not stations:
        raise ValueError('Carving operation must retain its station recipe')
    count = len(stations)
    if row.get('station_count') != count:
        raise ValueError('Carving station count differs from the recipe')
    tcp = carving_frame_data(recipe.get('tcp'), 'Recipe TCP reference')
    if not _carving_same_frame(tcp, carving_frame_data(params.get('tcp_frame'), 'Parameter TCP reference')):
        raise ValueError('Recipe and parameter TCP references differ')
    carving_frame_data(recipe.get('frame'), 'Recipe starting frame')
    previous_u = -1.
    for station in stations:
        if not isinstance(station, dict): raise ValueError('Station recipe must be a dictionary')
        carving_frame_data(station.get('frame'), 'Station frame')
        for name in ('depth', 'angle', 'shift', 'speed', 'u'):
            _carving_finite(station.get(name), 'Station ' + name)
        if (station['depth'] < 0 or station['shift'] < 0 or station['speed'] <= 0 or
                not 0 <= station['angle'] <= 80 or not 0 <= station['u'] <= 1 or station['u'] <= previous_u):
            raise ValueError('Invalid station depth, shift, speed or curve parameter')
        previous_u = station['u']
    if params.get('side') not in (-1, 1) or isinstance(params.get('side'), bool):
        raise ValueError('Carving side must be -1 or 1')
    if not 0 < _carving_finite(params.get('rotation_step'), 'Rotation step') <= 180:
        raise ValueError('Invalid rotation step')
    if _carving_finite(params.get('clearance_z'), 'Clearance Z') <= max(station['frame'][0][2] for station in stations):
        raise ValueError('Clearance Z must be above all surface stations')
    continuous = params.get('continuous')
    if not isinstance(continuous, bool):
        raise ValueError('Carving continuous mode must be Boolean')
    if mode == 'stamp' and continuous or mode in ('zigzag', 'drag') and not continuous:
        raise ValueError('Carving mode and lift policy are inconsistent')
    if row.get('continuous') is not continuous:
        raise ValueError('Expanded operation lift policy differs from its recipe')
    targets = row.get('targets')
    if not isinstance(targets, list) or not 1 <= len(targets) <= CARVING_MAX_FRAMES or row.get('frame_count') != len(targets):
        raise ValueError('Expanded target count is invalid')
    for local, target in enumerate(targets):
        if target.get('local_frame_index') != local:
            raise ValueError('Target indices must be consecutive')
        if target.get('stage') not in CARVING_STAGES:
            raise ValueError('Unknown carving stage')
        _carving_integer(target.get('station_id'), 'Target station', 0, count - 1)
        if _carving_finite(target.get('speed_mm_s'), 'Target speed') <= 0:
            raise ValueError('Target speed must be positive')
        contact = carving_frame_data(target.get('contact_frame_in_sandbox'), 'Contact frame')
        mount = carving_frame_data(target.get('model_mount_frame_in_sandbox'), 'Model-mount frame')
        if not _carving_same_frame(carving_mount_frame(contact, tcp), mount):
            raise ValueError('Contact/model-mount transform mismatch')
    _carving_stage_routes(targets, mode, continuous, count)
    _carving_contact_groups(row.get('contact_groups'), targets, continuous, mode, count)
    return len(targets)


def validate_carving_document(document):
    document = _carving_json_data(document, 'Carving document')
    if not isinstance(document, dict) or set(document) != {'operations', 'handoff'}:
        raise ValueError('Carving document needs operations and handoff')
    recipe = {'operations': document['operations']}
    operations = recipe['operations']
    handoff = document['handoff']
    if not isinstance(handoff, dict) or handoff.get('schema') != CARVING_SCHEMA:
        raise ValueError('Unsupported carving job schema')
    if not isinstance(operations, list) or not 1 <= len(operations) <= 500:
        raise ValueError('Carving job must contain 1..500 input curves')
    if handoff.get('recipe_sha256') != _carving_sha(_carving_canonical(recipe)):
        raise ValueError('Carving recipe fingerprint mismatch')
    if any(handoff.get(key) is not expected for key, expected in (
            ('review_only', True), ('robot_execution_supported', False),
            ('tcp_calibrated', False), ('robot_executed', False))):
        raise ValueError('Carving job must remain an unexecuted model-reference draft')
    if handoff.get('units') != {'length': 'mm', 'speed': 'mm/s', 'angle': 'deg'}:
        raise ValueError('Unsupported carving job units')
    if handoff.get('curve_count') != len(operations):
        raise ValueError('Carving curve count does not match operations')
    rows = handoff.get('expanded_operations')
    if not isinstance(rows, list) or len(rows) != len(operations):
        raise ValueError('Expanded operations do not match recipe')
    count = sum(_carving_expanded_operation(row, recipe, index)
                for index, (row, recipe) in enumerate(zip(rows, operations)))
    if count > CARVING_MAX_FRAMES or handoff.get('frame_count') != count:
        raise ValueError('Carving frame count does not match expanded targets')
    _carving_model_reference(handoff.get('model_reference'))
    _carving_validation(handoff.get('validation'), count)
    return document


def build_carving_document(sequence, summary):
    if getattr(sequence, '_gh_carving', False) is not True:
        raise ValueError('Use the existing stamp exporter for non-carving sequences')
    if getattr(sequence, '_gh_inputs_stale', False):
        raise ValueError('Carving paths are stale; update paths before exporting')
    if not isinstance(summary, dict):
        raise ValueError('Carving review summary is required')
    recipe = _carving_json_data(sequence.to_dict(), 'Operation recipe')
    if set(recipe) != {'operations'}:
        raise ValueError('Unexpected data in the operation recipe')
    operations = list(sequence.operations)
    if len(operations) != len(recipe['operations']):
        raise ValueError('Sequence recipe count mismatch')
    cached_contacts = [carving_frame_data(frame) for frame in getattr(sequence, '_gh_frames', [])]
    cached_mounts = [carving_frame_data(frame) for frame in getattr(sequence, '_gh_mount_frames', [])]
    expanded, actual_contacts, actual_mounts = [], [], []
    for index, operation in enumerate(operations):
        name = type(operation).__name__
        if name not in CARVING_MODES or getattr(operation, 'is_carving', False) is not True:
            raise ValueError('Only registered CurveCarving subclasses can be exported')
        motion = operation.get_motion_data()
        frames = [carving_frame_data(frame) for frame in motion['frames']]
        keys = ('stages', 'station_ids', 'frame_speeds')
        if any(len(motion.get(key, [])) != len(frames) for key in keys):
            raise ValueError('Carving frame metadata arrays have different lengths')
        tcp = carving_frame_data(operation.TCP, 'Operation TCP reference')
        mounts = [carving_mount_frame(frame, tcp) for frame in frames]
        actual_contacts.extend(frames); actual_mounts.extend(mounts)
        targets = [dict(local_frame_index=local, contact_frame_in_sandbox=frame,
                        model_mount_frame_in_sandbox=mounts[local], stage=motion['stages'][local],
                        station_id=motion['station_ids'][local], speed_mm_s=motion['frame_speeds'][local])
                   for local, frame in enumerate(frames)]
        params = recipe['operations'][index]['params']
        expanded.append(dict(operation_index=index, curve_index=index, mode=CARVING_MODES[name],
            continuous=params['continuous'], station_count=len(params['stations']),
            frame_count=len(frames), contact_groups=motion['contact_groups'], targets=targets))
    if (len(cached_contacts) != len(actual_contacts) or len(cached_mounts) != len(actual_mounts) or
            any(not _carving_same_frame(a, b) for a, b in zip(cached_contacts, actual_contacts)) or
            any(not _carving_same_frame(a, b) for a, b in zip(cached_mounts, actual_mounts))):
        raise ValueError('Cached path/preview targets differ from the exact exported motion')
    count = len(actual_contacts)
    if summary.get('curve_count') != len(operations) or summary.get('frame_count') != count:
        raise ValueError('Review counts differ from the exact exported targets')
    handoff = dict(schema=CARVING_SCHEMA, units=dict(length='mm', speed='mm/s', angle='deg'),
        review_only=True, robot_execution_supported=False, tcp_calibrated=False, robot_executed=False,
        recipe_sha256=_carving_sha(_carving_canonical(recipe)), curve_count=len(operations), frame_count=count,
        model_reference=_carving_model_reference(summary.get('model_reference')),
        validation=_carving_validation(summary.get('validation'), count), expanded_operations=expanded,
        review=_carving_json_data(summary),
        conventions=dict(curve_order='Input curve list order; each operation contains one complete curve.',
            target_interpolation='Linear contact origin and shortest orientation interpolation between supplied targets.',
            relation='T_sandbox_contact = T_sandbox_model_mount * T_model_mount_contact',
            reference='Model mount and TCP are CAD references, not a calibrated physical robot flange/TCP.',
            speed='Each target retains the requested incoming segment speed in mm/s; not a measured speed.',
            execution='No home/current pose, IK, robot configuration, calibration, or controller motion is inferred.'))
    document = dict(recipe, handoff=handoff)
    return validate_carving_document(document)


def export_carving_draft(path, sequence, summary):
    """Fully validate and serialize before atomically replacing the requested file."""
    document = build_carving_document(sequence, summary)
    _carving_verify_model_file(path, document['handoff']['model_reference'])
    body = json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False).encode('utf8')
    if len(body) > CARVING_MAX_FILE_BYTES:
        raise ValueError('Carving draft exceeds the file size limit')
    target = os.path.abspath(path)
    parent = os.path.dirname(target)
    os.makedirs(parent, exist_ok=True)
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix='.carving_job_', suffix='.tmp', dir=parent)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
        _carving_verify_model_file(path, document['handoff']['model_reference'])
        os.replace(temporary, target); temporary = None
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.remove(temporary)
    return _carving_sha(body)


def read_carving_job(path):
    """Validate a local draft without importing COMPAS, opening Rhino, or executing it."""
    if os.path.getsize(path) > CARVING_MAX_FILE_BYTES:
        raise ValueError('Carving draft exceeds the file size limit')
    with open(path, 'r', encoding='utf8') as stream:
        document = json.load(stream)
    return validate_carving_document(document)
# END INTEGRATED CARVING EXPORT
