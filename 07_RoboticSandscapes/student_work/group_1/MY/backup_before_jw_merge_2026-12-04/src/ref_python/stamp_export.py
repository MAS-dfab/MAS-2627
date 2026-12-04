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
            force_limit_n=operation.force_limit,frame_count=len(targets),targets=targets))
    if summary.get('frames')!=total or summary.get('stamps')!=len(operations):
        raise ValueError('Review counts differ from the exact exported targets')
    handoff=dict(schema='stamp_job.v1',**refs,used_tool_ids=sorted({op.tool_id for op in sequence.operations}),
        units=dict(length='mm',speed='mm/s'),quaternion_order='w,x,y,z',reference_space='model_mount',
        review_only=True,robot_execution_supported=False,tcp_calibrated=False,robot_executed=False,
        transfer_review_only=True,contact_space_interpolation_validated=False,
        recipe_sha256=sha256(canonical_bytes(recipe)),operation_count=len(operations),frame_count=total,
        review=portable(summary),expanded_operations=operations,
        conventions=dict(pose='Child frame expressed in named parent coordinates; p_parent=R(q_wxyz)*p_child+point_mm.',
            relation='T_sandbox_contact = T_sandbox_model_mount * T_model_mount_contact',
            calibration='Model mount is not a calibrated robot flange. Physical flange/mount and workobject transforms are not provided.',
            initial_and_transfer='No current-pose/home/IK/robot configuration is inferred. Model-mount transfer interpolation must be checked against the controller.'))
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
