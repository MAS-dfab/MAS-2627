"""Automatic stamp contact origins with explicit, unchanged contact orientations.

The bottom centre is an oriented bounding-box centre on the furthest pressing
face (+contact Z). Mesh positions are never independently recentered. This is
a model reference only, not robot TCP calibration or automatic axis detection.
"""
import os
import sys
import math
import hashlib
import importlib.util


def _finite(value, name):
    if isinstance(value, bool):
        raise ValueError(name+' must be a finite number')
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name+' must be a finite number')
    if not math.isfinite(value):
        raise ValueError(name+' must be finite')
    return value


def _xyz(value, name):
    if all(hasattr(value, key) for key in ('X', 'Y', 'Z')):
        value = (value.X, value.Y, value.Z)
    if isinstance(value, (str, bytes)):
        raise ValueError(name+' must contain XYZ coordinates')
    try:
        values = list(value)
    except TypeError:
        raise ValueError(name+' must contain XYZ coordinates')
    if len(values) != 3:
        raise ValueError(name+' must contain exactly three coordinates')
    return [_finite(v, name) for v in values]


def _dot(a, b):return sum(x*y for x, y in zip(a, b))
def _cross(a, b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]


def compute_bottom_center(vertices, xaxis, yaxis):
    """Return (XYZ centre, [min,max] bounds in contact X/Y/press-Z basis).

    Vertices must share assembly source units. The input axes must already be
    unit length and perpendicular; no axes are inferred, flipped or repaired.
    Up = -cross(X,Y). Therefore the pressing bottom is the MAX basis-Z face.
    Projection is around the common model origin, so no input plane origin or
    independent part recentering changes the assembly's physical registration.
    """
    x = _xyz(xaxis, 'Contact X axis');y = _xyz(yaxis, 'Contact Y axis')
    if abs(_dot(x, x)-1.0)>1e-6 or abs(_dot(y, y)-1.0)>1e-6 or abs(_dot(x, y))>1e-6:
        raise ValueError('Contact X/Y axes must be unit and perpendicular; no automatic orientation is inferred')
    z = _cross(x, y)
    lower = [float('inf')]*3;upper = [float('-inf')]*3;count = 0
    for index, vertex in enumerate(vertices):
        point = _xyz(vertex, 'Stamp vertex %d' % index)
        coordinates = [_dot(point, axis) for axis in (x, y, z)]
        if not all(math.isfinite(v) for v in coordinates):
            raise ValueError('Bounding-box projection overflow; check model units')
        for axis in range(3):
            lower[axis] = min(lower[axis], coordinates[axis])
            upper[axis] = max(upper[axis], coordinates[axis])
        count += 1
    if not count:
        raise ValueError('A nonempty stamp mesh is required for automatic bottom centre')
    bottom = [0.5*lower[0]+0.5*upper[0],0.5*lower[1]+0.5*upper[1],upper[2]]
    centre = [sum(axis[c]*value for axis,value in zip((x,y,z),bottom)) for c in range(3)]
    if not all(math.isfinite(v) for v in centre):
        raise ValueError('Bounding-box centre overflow; check model units')
    return centre,[lower,upper]


def vertices_in_assembly_units(vertices, part_to_mm, assembly_to_mm):
    """Convert complete source coordinates, preserving the common model origin."""
    part = _finite(part_to_mm, 'Part unit scale')
    assembly = _finite(assembly_to_mm, 'Assembly unit scale')
    if part <= 0 or assembly <= 0:
        raise ValueError('File-to-mm unit scales must be positive')
    factor = part/assembly
    if not math.isfinite(factor):raise ValueError('Unit conversion overflow')
    result = [[v*factor for v in _xyz(point, 'Source stamp vertex')] for point in vertices]
    if any(not math.isfinite(v) for point in result for v in point):
        raise ValueError('Converted stamp coordinates overflow')
    return result


def _base_module():
    """Use the v13 implementation next to this module, never another project."""
    folder = os.path.dirname(os.path.realpath(__file__))
    expected = os.path.join(folder, 'stamp_assembly_v13.py')
    if not os.path.isfile(expected):raise ValueError('Required assembly helper missing: '+expected)
    while folder in sys.path:sys.path.remove(folder)
    sys.path.insert(0, folder)
    with open(expected, 'rb') as stream:source = stream.read()
    signature = hashlib.sha256(source).hexdigest()
    current = sys.modules.get('stamp_assembly_v13')
    current_path = getattr(current, '__file__', None)
    if (current_path and os.path.normcase(os.path.realpath(current_path)) == os.path.normcase(expected)
            and getattr(current, '_gh_v15_source_signature', None) == signature):
        return current
    spec = importlib.util.spec_from_file_location('stamp_assembly_v13', expected)
    module = importlib.util.module_from_spec(spec)
    sys.modules['stamp_assembly_v13'] = module
    try:
        exec(compile(source, expected, 'exec'), module.__dict__)
        module._gh_v15_source_signature = signature
    except Exception:
        if sys.modules.get('stamp_assembly_v13') is module:del sys.modules['stamp_assembly_v13']
        raise
    return module


def _enabled(value, base):
    value = base.unwrap(value)
    if value is None:return True
    if not isinstance(value, bool):raise ValueError('auto_centres must be Boolean')
    return value


def build_assembly(assembly_mesh, stamp1_mesh, stamp2_mesh, mount_plane,
                   contact1_plane, contact2_plane, scale=1.0,
                   unit_scales=(1.0,1.0,1.0), sources=None, unit_notes=None,
                   auto_centres=True):
    """Resolve automatic origins, then delegate unchanged geometry placement."""
    base = _base_module()
    enabled = _enabled(auto_centres, base)
    if not enabled:
        return base.build_assembly(assembly_mesh,stamp1_mesh,stamp2_mesh,mount_plane,
            contact1_plane,contact2_plane,scale=scale,unit_scales=unit_scales,
            sources=sources,unit_notes=unit_notes)
    import Rhino.Geometry as rg
    factors = [_finite(v, 'File unit scale') for v in unit_scales]
    if len(factors)!=3 or any(v<=0 for v in factors):
        raise ValueError('Provide three positive file-to-mm unit scales')
    # Both orientations and mount are explicit inputs even in automatic mode.
    base._plane(mount_plane, 'mount_plane')
    original = [base._plane(contact1_plane,'contact1_plane'),base._plane(contact2_plane,'contact2_plane')]
    resolved=[];details=[]
    for index,(mesh,plane) in enumerate(zip((stamp1_mesh,stamp2_mesh),original)):
        raw = base._mesh_copy(mesh,'stamp %d' % (index+1))
        vertices = vertices_in_assembly_units(raw.Vertices,factors[index+1],factors[0])
        x,y = _xyz(plane.XAxis,'Contact X'),_xyz(plane.YAxis,'Contact Y')
        centre,bounds = compute_bottom_center(vertices,x,y)
        resolved.append(rg.Plane(rg.Point3d(*centre),plane.XAxis,plane.YAxis))
        details.append(dict(tool_id=index+1,source_input_plane=base._plane_data(plane),
            resolved_source_plane=base._plane_data(resolved[-1]),source_centre=list(centre),
            bbox_basis=dict(xaxis=x,yaxis=y,press_zaxis=_cross(x,y)),
            bbox_bounds_in_basis_source_units=bounds,
            part_file_to_mm=factors[index+1],assembly_file_to_mm=factors[0],
            part_to_assembly_units=factors[index+1]/factors[0]))
    result = base.build_assembly(assembly_mesh,stamp1_mesh,stamp2_mesh,mount_plane,
        resolved[0],resolved[1],scale=scale,unit_scales=factors,sources=sources,unit_notes=unit_notes)
    metadata = dict(enabled=True,method='oriented_bbox_bottom_center',
        bottom='midpoint of basis X/Y bounds, MAX basis Z; +Z is pressing direction',
        source_units='assembly file coordinates before uniform scale about mount',
        contact_axes='unchanged explicit input X/Y axes; no normal/axis inference',
        geometry='original positions retained; no independent part recentering',
        mount='explicit input retained',contacts=details,robot_tcp_calibrated=False)
    result.payload['review_metadata']['auto_contact_centres'] = metadata
    result.payload['auto_contacts_source_planes'] = [base._plane_data(p) for p in resolved]
    for index in (1,2):
        contact = result.payload['tools'][index]['contact_reference']
        contact.update(mode='auto_bottom_center_existing_axes',automatic_origin=details[index-1],
                       source_input_plane=details[index-1]['source_input_plane'])
    result.payload['report'] += (
        '\nAUTO CONTACT CENTRES / 접촉 중심 자동 계산'
        '\nEach stamp uses its oriented bounding-box bottom centre along the existing pressing direction.'
        '\n각 스탬프는 기존 누르는 방향 기준 바운딩박스 바닥면 중심을 사용합니다.'
        '\nChanging a model updates its centre; existing Contact X/Y axes and Mount remain explicit.'
        '\n모델 변경 시 중심은 갱신됩니다. Contact X/Y 방향과 Mount는 기존 입력을 유지합니다.'
        '\nThe mesh is not moved independently. Outputs use assembly-file units before assembly scale.'
        '\n메시를 따로 원점 정렬하지 않습니다. 출력 Plane은 조립체 배율 적용 전 파일 단위입니다.'
        '\nThis bounding-box reference is geometric, not a measured contact patch or calibrated robot TCP.'
        '\n기하학적 바운딩박스 기준이며 실제 접촉 영역 측정값·로봇 TCP 보정값은 아닙니다.')
    return result


def load_assembly(folder, legacy_tool=None, assembly_path=None, stamp1_path=None,
                  stamp2_path=None, mount_plane=None, contact1_plane=None,
                  contact2_plane=None, scale=1.0, auto_centres=True):
    base = _base_module();enabled = _enabled(auto_centres,base)
    values=(legacy_tool,assembly_path,stamp1_path,stamp2_path,mount_plane,contact1_plane,contact2_plane)
    if not enabled:
        return base.load_assembly(folder,*values,scale=scale)
    paths=[base._path_text(v) for v in (assembly_path,stamp1_path,stamp2_path)]
    planes=[base.unwrap(v) for v in (mount_plane,contact1_plane,contact2_plane)]
    if not any(paths) and not any(p is not None for p in planes):
        return base.load_assembly(folder,*values,scale=scale)
    missing=[name for name,value in zip(('assembly_path','stamp1_path','stamp2_path'),paths) if not value]
    missing.extend(name for name,value in zip(('mount_plane','contact1_plane','contact2_plane'),planes) if value is None)
    if missing:
        raise ValueError('Automatic centres still need all files, Mount and explicit Contact orientations. Missing: '+', '.join(missing))
    fullpaths=[base.resolve_tool_path(folder,path) for path in paths]
    loaded=[base._read_mesh_file(path) for path in fullpaths]
    return build_assembly(loaded[0][0],loaded[1][0],loaded[2][0],*planes,
        scale=scale,unit_scales=[item[1] for item in loaded],sources=fullpaths,
        unit_notes=[item[2] for item in loaded],auto_centres=True)
