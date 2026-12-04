"""Read ONE Stamp or Carving job without any robot connection or file writes.

CLI: python robot_job.py [path/to/data/out_operations.json]
API: job = load_job(path); job['tool_mode'], job['targets'], job['tool_references']

Each target provides COMPAS contact_frame and model_mount_frame in sandbox
coordinates (mm), tool_id, speed_mm_s and operation/local indices. References
are model-mount -> contact, NOT calibrated flange TCPs. No RRC sender, RAPID,
robot-base conversion, calibration, IK or physical execution is performed.
Requires the exact packaged src/sand_operation.py and COMPAS2.15.1.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PureWindowsPath
import sys
import types

HERE = Path(__file__).resolve().parent
MAX_BYTES = 128 * 1024 * 1024
MAX_OPERATIONS = 300
MAX_FRAMES = 100000
POSITION_TOLERANCE_MM = 1e-7
AXIS_TOLERANCE = 1e-8


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(body):
    return hashlib.sha256(body).hexdigest()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError('Nonfinite JSON constant: ' + value)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf8')


def _number(value, label):
    _require(not isinstance(value, bool) and isinstance(value, (int, float)), label + ' must be numeric')
    result = float(value)
    _require(math.isfinite(result), label + ' must be finite')
    return result


def _integer(value, label, minimum=0, maximum=MAX_FRAMES):
    result = _number(value, label)
    _require(result == int(result) and minimum <= result <= maximum,
             label + ' must be an integer from %d to %d' % (minimum, maximum))
    return int(result)


def _vec(value, size, label):
    _require(isinstance(value, (list, tuple)) and len(value) == size,
             label + ' needs %d numbers' % size)
    return [_number(v, label) for v in value]


def _false_flags(value, names, label):
    _require(isinstance(value, dict), label + ' must be an object')
    for name in names:
        _require(value.get(name) is False, label + '.' + name + ' must remain false')


def _relative_file(root, text, label='Model'):
    _require(isinstance(text, str) and text.strip(), label + ' path must be text')
    _require(not PureWindowsPath(text).drive and not Path(text).is_absolute(),
             label + ' paths must be project-relative: ' + text)
    target = (root / text.replace('\\', '/')).resolve()
    _require(root in target.parents, label + ' path leaves the project: ' + text)
    _require(target.is_file(), 'Missing ' + label.lower() + ' file: ' + text)
    return target


def _reference(value, label):
    from compas.geometry import Frame
    _require(isinstance(value, (list, tuple)) and len(value) == 3,
             label + ' needs [point,xaxis,yaxis]')
    point, x, y = [_vec(row, 3, label) for row in value]
    _require(abs(sum(v*v for v in x)-1.) <= 1e-6 and
             abs(sum(v*v for v in y)-1.) <= 1e-6 and
             abs(sum(a*b for a, b in zip(x, y))) <= 1e-6,
             label + ' axes must be unit-length and perpendicular')
    return Frame(point, x, y)


def _pose(value, label):
    from compas.geometry import Frame
    _require(isinstance(value, dict), label + ' must be an object')
    point = _vec(value.get('point_mm'), 3, label + '.point_mm')
    quaternion = _vec(value.get('quaternion_wxyz'), 4, label + '.quaternion_wxyz')
    _require(abs(sum(v*v for v in quaternion)-1.) <= 1e-7,
             label + ' quaternion must be unit length in w,x,y,z order')
    return Frame.from_quaternion(quaternion, point=point)


def _frame_error(a, b):
    return (a.point.distance_to_point(b.point),
            max((a.xaxis-b.xaxis).length, (a.yaxis-b.yaxis).length))


def _same_frame(a, b, label):
    position, axis = _frame_error(a, b)
    _require(position <= POSITION_TOLERANCE_MM and axis <= AXIS_TOLERANCE,
             label + ' does not match the exact packaged class reconstruction')
    return position, axis


def _load_carving_job(path, root, document, job_bytes):
    """Adapt the existing carving validator to the shared offline target API."""
    modules = {}; sources = {}
    for name in ('stamp_export', 'sand_operation'):
        source_path = _relative_file(root, 'src/' + name + '.py', 'Local source')
        body = source_path.read_bytes(); sources[source_path] = body
        module = types.ModuleType('carving_job_local_' + name)
        module.__file__ = str(source_path)
        exec(compile(body, str(source_path), 'exec'), module.__dict__)
        modules[name] = module
    validated = modules['stamp_export'].read_carving_job(str(path))
    _require(validated == document, 'Job changed during carving validation; export again')
    handoff = validated['handoff']; model = handoff['model_reference']
    model_path = None
    if model.get('identity') != 'contact-local mesh':
        model_path = _relative_file(root, model['source'])
        _require(_sha(model_path.read_bytes()) == model['sha256'],
                 'Referenced model changed; reload the tool and update paths before export')
    sequence = modules['sand_operation'].Sequence.from_dict({'operations': validated['operations']})
    targets = []; ranges = []; references = {}; maximum_position = 0.; maximum_axis = 0.
    for index, (operation, stored) in enumerate(zip(sequence.operations, handoff['expanded_operations'])):
        motion = operation.get_motion_data(); mounts = operation.get_mount_frames()
        _require(len(motion['frames']) == len(mounts) == len(stored['targets']),
                 'Expanded carving targets differ from local reconstruction')
        _require(motion['contact_groups'] == stored['contact_groups'],
                 'Carving contact groups differ from local reconstruction')
        identifier = operation.tool_id
        if identifier in references:
            _same_frame(operation.TCP, references[identifier], 'Repeated carving tool reference')
        else:
            references[identifier] = operation.TCP.copy()
        first = len(targets)
        for local, (contact, mount, saved) in enumerate(zip(motion['frames'], mounts, stored['targets'])):
            for reconstructed, field in ((contact, 'contact_frame_in_sandbox'),
                                         (mount, 'model_mount_frame_in_sandbox')):
                position, axis = _same_frame(_reference(saved[field], field), reconstructed, field)
                maximum_position = max(maximum_position, position); maximum_axis = max(maximum_axis, axis)
            _require(saved['stage'] == motion['stages'][local] and
                     saved['station_id'] == motion['station_ids'][local] and
                     saved['speed_mm_s'] == motion['frame_speeds'][local],
                     'Carving target stage/station/speed differs from local reconstruction')
            targets.append(dict(operation_index=index, local_frame_index=local, tool_id=identifier,
                speed_mm_s=float(saved['speed_mm_s']), contact_frame=contact, model_mount_frame=mount,
                stage=saved['stage'], station_id=saved['station_id'], curve_index=stored['curve_index']))
        ranges.append(dict(operation_index=index, curve_index=stored['curve_index'], tool_id=identifier,
            start=first, end_exclusive=len(targets)))
    _require(len(targets) == handoff['frame_count'], 'Final carving target count mismatch')
    _require(path.read_bytes() == job_bytes and all(p.read_bytes() == body for p, body in sources.items()),
             'Job/class file changed during validation; export again')
    if model_path is not None:
        _require(_sha(model_path.read_bytes()) == model['sha256'], 'Model changed during validation')
    summary = dict(status='OFFLINE_JOB_VALIDATED', tool_mode='carving',
        operation_count=len(sequence.operations), frame_count=len(targets),
        available_tool_ids=sorted(references), used_tool_ids=sorted(references),
        speeds_mm_s=sorted({target['speed_mm_s'] for target in targets}),
        maximum_reconstruction_position_error_mm=maximum_position, maximum_axis_vector_error=maximum_axis,
        job_sha256=_sha(job_bytes), review_only=True, tcp_calibrated=False,
        robot_execution_supported=False, robot_executed=False,
        note='Validated full carving target data only. No robot connection, calibration or controller execution.')
    return dict(tool_mode='carving', assembly_id=model['sha256'], targets=targets,
        tool_references=references, operation_ranges=ranges, summary=summary,
        source_file=str(path), reference_space='model_mount', robot_execution_supported=False)


def load_job(path=None, project_root=None):
    """Validate and reconstruct one immutable export; returns review-only data.

    path defaults to this script's data/out_operations.json. For explicit paths
    the project root is the parent of data/, unless project_root is provided.
    No coordinates are converted to robot base/flange and no tool is selected
    on a controller. Returned frames are new COMPAS objects in sandbox space.
    """
    path = (HERE / 'data' / 'out_operations.json' if path is None else Path(path)).resolve()
    root = (path.parent.parent if project_root is None else Path(project_root)).resolve()
    _require(path.is_file(), 'Missing job JSON: ' + str(path))
    _require(root in path.parents, 'Job JSON must be inside its project root')
    _require(path.stat().st_size <= MAX_BYTES, 'Job JSON exceeds128MiB review limit')
    job_bytes = path.read_bytes()
    document = json.loads(job_bytes.decode('utf-8-sig'), object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
    _require(isinstance(document, dict), 'Job must be a JSON object')
    handoff = document.get('handoff')
    if isinstance(handoff, dict) and handoff.get('schema') == 'carving_job.v1':
        return _load_carving_job(path, root, document, job_bytes)
    _require(isinstance(handoff, dict) and handoff.get('schema') == 'stamp_job.v1',
             'Expected stamp_job.v1 or carving_job.v1 export; press Export JSON in the unified GH')
    mode = handoff.get('tool_mode')
    _require(mode in ('single', 'quad'), 'tool_mode must be single or quad')
    available = [1] if mode == 'single' else [1, 2, 3, 4]
    _require(handoff.get('available_tool_ids') == available and
             all(type(i) is int for i in handoff['available_tool_ids']),
             'Available tool IDs do not match selected mode')
    _require(handoff.get('units') == dict(length='mm', speed='mm/s'), 'Expected millimetres and mm/s')
    _require(handoff.get('quaternion_order') == 'w,x,y,z', 'Unsupported quaternion order')
    _require(handoff.get('reference_space') == 'model_mount', 'Model mount reference space required')
    _require(handoff.get('review_only') is True and handoff.get('transfer_review_only') is True,
             'The file must retain review-only and transfer-review-only flags')
    _false_flags(handoff, ('robot_execution_supported', 'tcp_calibrated', 'robot_executed',
                          'contact_space_interpolation_validated'), 'handoff')
    recipe = {key: value for key, value in document.items() if key != 'handoff'}
    _require(handoff.get('recipe_sha256') == _sha(_canonical(recipe)), 'Recipe SHA256 mismatch')
    items = recipe.get('operations')
    _require(isinstance(items, list) and 1 <= len(items) <= MAX_OPERATIONS,
             'Expected1..300 stamp operations')
    operation_count = _integer(handoff.get('operation_count'), 'operation_count', 1, MAX_OPERATIONS)
    frame_count = _integer(handoff.get('frame_count'), 'frame_count', 1, MAX_FRAMES)
    _require(operation_count == len(items), 'Operation count mismatch')
    assembly_id = handoff.get('assembly_id')
    _require(isinstance(assembly_id, str) and assembly_id, 'Assembly ID is missing')
    review = handoff.get('review')
    _require(isinstance(review, dict) and review.get('export_status') == 'design_draft',
             'Only a valid design_draft export can be reviewed')
    _false_flags(review, ('tcp_calibrated', 'robot_execution_supported', 'robot_executed'), 'review')
    blockers = review.get('export_blockers')
    _require(isinstance(blockers, dict) and blockers.get('blocked_sites') == 0 and
             blockers.get('unknown_support_tool_ids') == [], 'Export has blocked sites or unknown support')
    _require(isinstance(review.get('wall_avoidance'), dict) and review['wall_avoidance'].get('blocked') == [],
             'Wall review contains blocked or missing site records')
    _require(review.get('assembly_id') == assembly_id and review.get('stamps') == operation_count and
             review.get('frames') == frame_count, 'Review assembly/counts do not match the job')
    _require(review.get('tool_mode') == ('single_assembly' if mode == 'single' else 'multi_assembly'),
             'Review tool mode differs from selected job mode')
    profiles = handoff.get('tool_profiles')
    _require(isinstance(profiles, dict) and set(profiles) == {str(i) for i in available},
             'The selected mode must include exactly its available contact references')
    references = {}
    for identifier in available:
        profile = profiles[str(identifier)]
        _require(isinstance(profile, dict) and profile.get('noncontact_coverage_verified') is True,
                 'Missing classified support coverage for tool%d' % identifier)
        references[identifier] = _reference(profile.get('tcp_model'), 'tool%d reference' % identifier)
    models = handoff.get('model_files')
    _require(isinstance(models, list) and len(models) == len(available)+1,
             'The job must list one assembly model and every available stamp model')
    roles = {'assembly'} | {'stamp_%d' % i for i in available}
    _require(all(isinstance(m, dict) for m in models) and {m.get('role') for m in models} == roles,
             'Model roles must match the selected assembly and heads')
    model_hashes = {}
    for model in models:
        model_path = _relative_file(root, model.get('path'))
        _require(model_path not in model_hashes, 'Repeated model path')
        digest = _sha(model_path.read_bytes())
        _require(model.get('sha256') == digest, 'Model file has changed: ' + model['path'])
        model_hashes[model_path] = digest
    source_path = root / 'src' / 'sand_operation.py'
    _require(source_path.is_file(), 'Missing local src/sand_operation.py')
    source_bytes = source_path.read_bytes(); source_hash = _sha(source_bytes)
    _require(handoff.get('source_class_sha256') == source_hash, 'Movement class source has changed since export')
    loader_sources = handoff.get('loader_sources_sha256', {})
    _require(isinstance(loader_sources, dict), 'Loader source hashes must be an object')
    loader_hashes = {}
    for relative, expected in loader_sources.items():
        loader_path = _relative_file(root, relative, 'Loader source')
        digest = _sha(loader_path.read_bytes())
        _require(expected == digest, 'Assembly loader changed since export: ' + relative)
        loader_hashes[loader_path] = digest
    expanded = handoff.get('expanded_operations')
    _require(isinstance(expanded, list) and len(expanded) == operation_count,
             'Expanded operations count mismatch')
    # Check bounded target counts before rebuilding source geometry.
    _require(all(isinstance(row, dict) and isinstance(row.get('targets'), list) for row in expanded),
             'Expanded operation targets must be lists')
    _require(sum(len(row['targets']) for row in expanded) == frame_count,
             'Expanded target total differs from frame_count')
    used = set(); frame_modes = set(); pose_modes = set()
    for index, item in enumerate(items):
        label = 'operation%d' % index
        _require(isinstance(item, dict) and item.get('type') == 'MultiToolStamp',
                 label + ' is not MultiToolStamp')
        _false_flags(item, ('tcp_calibrated', 'robot_execution_supported',
                           'contact_space_interpolation_validated'), label)
        _require(item.get('reference_space') == 'model_mount' and item.get('transfer_review_only') is True,
                 label + ' lost model/transfer reference metadata')
        params = item.get('params')
        _require(isinstance(params, dict) and params.get('tcp_calibrated') is False and
                 params.get('assembly_id') == assembly_id, label + ' has mismatching assembly metadata')
        frame_mode = params.get('frame_mode', 'sampled')
        pose_mode = params.get('pose_mode', 'angled')
        _require(frame_mode in ('sampled', 'keyframes', 'rotation'), label + ' has unsupported frame_mode')
        _require(pose_mode in ('angled', 'fixed_pivot'), label + ' has unsupported pose_mode')
        rotation_step = _number(params.get('rotation_step_deg', 5.0), label + '.rotation_step_deg')
        _require(1.0 <= rotation_step <= 30.0, label + '.rotation_step_deg must be 1..30 degrees')
        frame_modes.add(frame_mode); pose_modes.add(pose_mode)
        identifier = _integer(params.get('tool_id'), label + '.tool_id', 1, 4)
        _require(identifier in available, label + ' uses a head absent from the selected assembly')
        used.add(identifier)
        _same_frame(_reference(params.get('tcp_frame'), label + '.tcp_frame'), references[identifier], label + ' TCP')
        _same_frame(_reference(item.get('tcp'), label + '.tcp'), references[identifier], label + ' serialized TCP')
        _reference(item.get('frame'), label + '.frame')
        _require(_number(item.get('speed'), label + '.speed') > 0, label + ' speed must be positive')
        _require(item.get('force_limit') is None, label + ' unexpectedly requests force control')
    _require(handoff.get('used_tool_ids') == sorted(used) and
             all(type(i) is int for i in handoff['used_tool_ids']),
             'Used tool IDs differ from the operation recipes')
    if 'frame_modes' in handoff:
        _require(handoff['frame_modes'] == sorted(frame_modes), 'Handoff frame modes differ from recipes')
    if 'pose_modes' in handoff:
        _require(handoff['pose_modes'] == sorted(pose_modes), 'Handoff pose modes differ from recipes')
    # Execute only the hash-matched local geometry classes. No sender imports.
    module = types.ModuleType('stamp_job_local_operations')
    module.__file__ = str(source_path)
    exec(compile(source_bytes, str(source_path), 'exec'), module.__dict__)
    sequence = module.Sequence.from_dict(recipe)
    from compas.geometry import Frame, Transformation
    targets = []; ranges = []; maximum_position = 0.; maximum_axis = 0.
    for index, (operation, stored) in enumerate(zip(sequence.operations, expanded)):
        _require(_integer(stored.get('operation_index'), 'expanded operation index', 0, MAX_OPERATIONS-1) == index and
                 _integer(stored.get('tool_id'), 'expanded tool ID', 1, 4) == operation.tool_id,
                 'Expanded operation order or tool ID mismatch')
        _require(_number(stored.get('speed_mm_s'), 'expanded speed') == float(operation.speed) and
                 stored.get('force_limit_n') == operation.force_limit,
                 'Expanded operation speed/force mismatch')
        frame_mode = getattr(operation, 'frame_mode', 'sampled')
        pose_mode = getattr(operation, 'pose_mode', 'angled')
        _require(stored.get('frame_mode', 'sampled') == frame_mode and
                 stored.get('pose_mode', 'angled') == pose_mode,
                 'Expanded operation frame/pose mode mismatch')
        rotation_step = float(getattr(operation, 'rotation_step_deg', 5.0))
        _require(_number(stored.get('rotation_step_deg', 5.0), 'expanded rotation step') == rotation_step,
                 'Expanded operation rotation-step mismatch')
        contacts = operation.get_frames(); mounts = operation.get_mount_frames()
        _require(len(contacts) == len(mounts) == len(stored['targets']) == stored.get('frame_count'),
                 'Expanded frame count differs from exact local reconstruction')
        first = len(targets)
        _require(first + len(contacts) <= MAX_FRAMES, 'Reconstructed frame count exceeds review limit')
        local_contact = Transformation.from_frame(operation.TCP)
        for local, (contact, mount, saved) in enumerate(zip(contacts, mounts, stored['targets'])):
            _require(isinstance(saved, dict) and
                     _integer(saved.get('local_frame_index'), 'expanded local index') == local,
                     'Expanded local target order mismatch')
            for reconstructed, serialised, label in ((contact, saved.get('contact_frame_in_sandbox'), 'contact target'),
                    (mount, saved.get('model_mount_frame_in_sandbox'), 'model mount target')):
                error, axis = _same_frame(_pose(serialised, label), reconstructed, label)
                maximum_position = max(maximum_position, error); maximum_axis = max(maximum_axis, axis)
            recovered = Frame.from_transformation(Transformation.from_frame(mount)*local_contact)
            error, axis = _same_frame(recovered, contact, 'contact = mount * model reference')
            maximum_position = max(maximum_position, error); maximum_axis = max(maximum_axis, axis)
            targets.append(dict(operation_index=index, local_frame_index=local, tool_id=operation.tool_id,
                speed_mm_s=float(operation.speed), frame_mode=frame_mode, pose_mode=pose_mode,
                rotation_step_deg=rotation_step,
                contact_frame=contact, model_mount_frame=mount))
        ranges.append(dict(operation_index=index, tool_id=operation.tool_id, speed_mm_s=float(operation.speed),
            start=first, end_exclusive=len(targets)))
    _require(len(targets) == frame_count, 'Final target count mismatch')
    _require(path.read_bytes() == job_bytes and source_path.read_bytes() == source_bytes,
             'Job/class file changed during validation; export again')
    for model_path, digest in model_hashes.items():
        _require(_sha(model_path.read_bytes()) == digest, 'Model changed during validation: ' + str(model_path))
    for loader_path, digest in loader_hashes.items():
        _require(_sha(loader_path.read_bytes()) == digest, 'Assembly loader changed during validation: ' + str(loader_path))
    summary = dict(status='OFFLINE_JOB_VALIDATED', tool_mode=mode, operation_count=operation_count,
        frame_count=frame_count, available_tool_ids=available, used_tool_ids=sorted(used),
        frame_modes=sorted(frame_modes), pose_modes=sorted(pose_modes),
        speeds_mm_s=sorted({target['speed_mm_s'] for target in targets}), model_files_checked=len(models),
        loader_sources_checked=len(loader_hashes),
        maximum_reconstruction_position_error_mm=maximum_position, maximum_axis_vector_error=maximum_axis,
        source_class_sha256=source_hash, job_sha256=_sha(job_bytes),
        tcp_calibrated=False, robot_execution_supported=False, robot_executed=False,
        note='Validated data consistency only. Model mount/contact poses still require physical calibration and controller-specific path validation.')
    return dict(tool_mode=mode, assembly_id=assembly_id, targets=targets,
        tool_references=references, operation_ranges=ranges, summary=summary,
        source_file=str(path), reference_space='model_mount', robot_execution_supported=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path, default=HERE / 'data' / 'out_operations.json')
    args = parser.parse_args(argv)
    try:
        print(json.dumps(load_job(args.path)['summary'], ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except Exception as error:
        print(json.dumps(dict(status='INVALID_JOB', error=str(error),
            robot_execution_supported=False, robot_executed=False), ensure_ascii=False, indent=2))
        return 2


if __name__ == '__main__':
    sys.exit(main())
