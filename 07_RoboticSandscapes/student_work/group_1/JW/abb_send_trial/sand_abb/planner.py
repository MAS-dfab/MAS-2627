"""Dependency-free, offline planning for the original SandOperation JSON format.

The original GH and source files remain untouched. Geometry reproduces their
Compaction/Excavation get_frames methods. Positions and directions remain in
the named ABB workobject; there is deliberately no robot-base transform.
Validation bounds are illustrative process checks, never safety functions.
"""

import json
import math
import re
from pathlib import Path


SUPPORTED = ("Compaction", "Excavation")
AXIS_TOLERANCE = 0.01  # permits the tutor's 3-decimal TCP axes
TCP_POINT_TOLERANCE_MM = 0.01
TCP_AXIS_TOLERANCE = 0.0001


def _fail(label, message):
    raise ValueError("{}: {}".format(label, message))


def _mapping(value, label):
    if not isinstance(value, dict):
        _fail(label, "must be an object")
    return value


def _required(value, key, label):
    if key not in value:
        _fail(label, "missing required field {!r}".format(key))
    return value[key]


def _number(value, label, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(label, "must be a finite number, not a boolean/string")
    try:
        value = float(value)
    except (OverflowError, ValueError):
        _fail(label, "must be finite")
    if not math.isfinite(value):
        _fail(label, "must be finite")
    if minimum is not None and value < minimum:
        _fail(label, "must be >= {}".format(minimum))
    if maximum is not None and value > maximum:
        _fail(label, "must be <= {}".format(maximum))
    return value


def _positive(value, label):
    value = _number(value, label)
    if value <= 0:
        _fail(label, "must be positive")
    return value


def _vector(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        _fail(label, "must contain exactly three numbers")
    return [_number(v, "{}[{}]".format(label, i)) for i, v in enumerate(value)]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _length(v):
    return math.hypot(*v)


def _scale(v, s):
    return [x * s for x in v]


def _add(a, b):
    return [x + y for x, y in zip(a, b)]


def _unit(v):
    return _scale(v, 1.0 / _length(v))


def _frame(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        _fail(label, "must be [point, xaxis, yaxis]")
    point, xaxis, yaxis = [_vector(v, "{}[{}]".format(label, i)) for i, v in enumerate(value)]
    for name, axis in (("xaxis", xaxis), ("yaxis", yaxis)):
        if abs(_length(axis) - 1.0) > AXIS_TOLERANCE:
            _fail(label + "." + name, "must be near unit length (tolerance 0.01)")
    xaxis, yaxis = _unit(xaxis), _unit(yaxis)
    if abs(_dot(xaxis, yaxis)) > AXIS_TOLERANCE:
        _fail(label, "axes must be near perpendicular; collinear/skew axes are rejected")
    # COMPAS Frame sets x first, then orthogonalizes y through x cross y.
    zaxis = _unit(_cross(xaxis, yaxis))
    yaxis = _unit(_cross(zaxis, xaxis))
    return [point, xaxis, yaxis]


def _reference_frame(value, label):
    value = _mapping(value, label)
    return _frame([_required(value, key, label) for key in ("point", "xaxis", "yaxis")], label)


def _identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", value):
        _fail(label, "must be a RAPID identifier of 1-32 ASCII letters/digits/underscores, beginning with a letter")
    return value


def _reject_constant(value):
    raise ValueError("JSON contains non-finite constant {}".format(value))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON contains duplicate key {!r}".format(key))
        result[key] = value
    return result


def load_json(path):
    """Load UTF-8 JSON without duplicate keys or NaN/Infinity constants."""
    try:
        with Path(path).open("r", encoding="utf-8-sig") as stream:
            return json.load(stream, parse_constant=_reject_constant, object_pairs_hook=_unique_object)
    except (OSError, ValueError) as error:
        raise ValueError("{}: {}".format(path, error)) from error


def validate_config(config):
    """Check configuration; return the same object, without changing any field."""
    config = _mapping(config, "config")
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        _fail("config.schema_version", "must be integer 1")
    connection = _mapping(_required(config, "connection", "config"), "connection")
    for key in ("rosbridge_host", "controller_ip"):
        value = _required(connection, key, "connection")
        if not isinstance(value, str) or not value.strip() or value != value.strip() or any(c.isspace() for c in value):
            _fail("connection." + key, "must be a nonempty address without whitespace")
    port = _required(connection, "rosbridge_port", "connection")
    if type(port) is not int or not 1 <= port <= 65535:
        _fail("connection.rosbridge_port", "must be an integer in 1..65535")
    ns = _required(connection, "robot_namespace", "connection")
    if not isinstance(ns, str) or not re.fullmatch(r"/[A-Za-z][A-Za-z0-9_/]*", ns) or ns.endswith("/") or "//" in ns:
        _fail("connection.robot_namespace", "must be an absolute ROS namespace, e.g. /rob1")
    _positive(_required(connection, "timeout_s", "connection"), "connection.timeout_s")
    execution = _mapping(_required(config, "execution", "config"), "execution")
    for key in ("enabled", "commissioned"):
        if type(_required(execution, key, "execution")) is not bool:
            _fail("execution." + key, "must be a JSON boolean")
    _identifier(_required(execution, "workobject", "execution"), "execution.workobject")
    tools = _mapping(_required(execution, "tools", "execution"), "execution.tools")
    for operation_type in SUPPORTED:
        _identifier(_required(tools, operation_type, "execution.tools"), "execution.tools." + operation_type)
    if len({tools[name].casefold() for name in SUPPORTED}) != len(SUPPORTED):
        _fail("execution.tools", "Compaction and Excavation require distinct RAPID tool names (case-insensitive)")
    _positive(_required(execution, "command_timeout_s", "execution"), "execution.command_timeout_s")
    coordinates = _mapping(_required(config, "coordinates", "config"), "coordinates")
    if coordinates.get("units") != "mm":
        _fail("coordinates.units", "must be mm")
    if coordinates.get("frame_mode") != "workobject":
        _fail("coordinates.frame_mode", "must be workobject; base transforms are not supported")
    tcps = _mapping(_required(coordinates, "tcps", "coordinates"), "coordinates.tcps")
    for operation_type in SUPPORTED:
        _reference_frame(_required(tcps, operation_type, "coordinates.tcps"), "coordinates.tcps." + operation_type)
    limits = _mapping(_required(config, "limits", "config"), "limits")
    for key in ("max_speed_mm_s", "max_depth_mm", "max_length_mm", "max_scoop_angle_deg", "max_safe_height_mm", "min_safe_height_mm", "max_step_mm"):
        _positive(_required(limits, key, "limits"), "limits." + key)
    if limits["max_scoop_angle_deg"] > 90:
        _fail("limits.max_scoop_angle_deg", "must be <= 90 for this adapter")
    if limits["min_safe_height_mm"] > limits["max_safe_height_mm"]:
        _fail("limits", "min_safe_height_mm must not exceed max_safe_height_mm")
    count = _required(limits, "max_operations", "limits")
    if type(count) is not int or count < 1:
        _fail("limits.max_operations", "must be a positive integer")
    low = _vector(_required(limits, "workspace_min_mm", "limits"), "limits.workspace_min_mm")
    high = _vector(_required(limits, "workspace_max_mm", "limits"), "limits.workspace_max_mm")
    if any(a >= b for a, b in zip(low, high)):
        _fail("limits", "each workspace minimum must be smaller than its maximum")
    return config


def _translated(frame, vector):
    return [_add(frame[0], vector), list(frame[1]), list(frame[2])]


def _rotate(vector, axis, theta):
    # Rodrigues rotation; axis is a normalized local y-axis.
    return _add(_add(_scale(vector, math.cos(theta)), _scale(_cross(axis, vector), math.sin(theta))), _scale(axis, _dot(axis, vector) * (1 - math.cos(theta))))


def _operation_frames(operation_type, frame, params, safe_height):
    above = _translated(frame, [0.0, 0.0, safe_height])
    enter = _translated(frame, _scale(_cross(frame[1], frame[2]), params["depth"]))
    if operation_type == "Compaction":
        return [above, enter, _translated(frame, [0.0, 0.0, safe_height])]
    drag = _translated(enter, _scale(frame[1], params["length"]))
    theta = math.radians(params["scoop_angle"])
    scoop = [list(drag[0]), _rotate(drag[1], drag[2], theta), _rotate(drag[2], drag[2], theta)]
    return [above, enter, drag, scoop, _translated(scoop, [0.0, 0.0, safe_height])]


def build_plan(config, document):
    """Validate all input before returning a JSON-serializable position-only plan.

    This function imports no robot libraries and performs no network calls.
    The plan is a preview, not authorization to execute. It is not an IK,
    collision, dynamics, tool-load, controller, or safety validation.
    """
    validate_config(config)
    document = _mapping(document, "operations document")
    operations = _required(document, "operations", "operations document")
    if not isinstance(operations, list) or not operations:
        _fail("operations", "must be a nonempty list; export a sequence from GH first")
    limits = config["limits"]
    if len(operations) > limits["max_operations"]:
        _fail("operations", "count exceeds limits.max_operations")
    planned = []
    all_points = []
    previous = None
    tool_changes = 0
    total_distance = 0.0
    for index, item in enumerate(operations):
        label = "operations[{}]".format(index)
        item = _mapping(item, label)
        operation_type = _required(item, "type", label)
        if operation_type not in SUPPORTED:
            _fail(label + ".type", "unsupported operation {!r}; only Compaction/Excavation position control are implemented".format(operation_type))
        expected_keys = {"type", "frame", "speed", "force_limit", "safe_height", "params", "tcp"}
        extras = set(item) - expected_keys
        if extras:
            _fail(label, "unknown fields {} (not silently ignored)".format(sorted(extras)))
        if _required(item, "force_limit", label) is not None:
            _fail(label + ".force_limit", "force control is UNIMPLEMENTED; must be null, never silently downgraded")
        frame = _frame(_required(item, "frame", label), label + ".frame")
        if _cross(frame[1], frame[2])[2] >= -1e-6:
            _fail(label + ".frame", "local z-axis must point down into the sand (negative workobject z)")
        speed = _number(_required(item, "speed", label), label + ".speed", maximum=limits["max_speed_mm_s"])
        if speed <= 0:
            _fail(label + ".speed", "must be positive")
        safe_height = _number(_required(item, "safe_height", label), label + ".safe_height", limits["min_safe_height_mm"], limits["max_safe_height_mm"])
        params = _mapping(_required(item, "params", label), label + ".params")
        param_names = {"depth"} if operation_type == "Compaction" else {"depth", "length", "scoop_angle"}
        if set(params) != param_names:
            _fail(label + ".params", "must contain exactly {}".format(sorted(param_names)))
        clean_params = {"depth": _number(params["depth"], label + ".params.depth", 0, limits["max_depth_mm"])}
        if operation_type == "Excavation":
            clean_params["length"] = _number(params["length"], label + ".params.length", 0, limits["max_length_mm"])
            clean_params["scoop_angle"] = _number(params["scoop_angle"], label + ".params.scoop_angle", 0, limits["max_scoop_angle_deg"])
        tcp = _frame(_required(item, "tcp", label), label + ".tcp")
        expected_tcp = _reference_frame(config["coordinates"]["tcps"][operation_type], "coordinates.tcps." + operation_type)
        if _length([a - b for a, b in zip(tcp[0], expected_tcp[0])]) > TCP_POINT_TOLERANCE_MM:
            _fail(label + ".tcp", "serialized GH TCP position differs from configured reference; reconcile GH config and measured ABB tooldata")
        if any(_length([a - b for a, b in zip(tcp[i], expected_tcp[i])]) > TCP_AXIS_TOLERANCE for i in (1, 2)):
            _fail(label + ".tcp", "serialized GH TCP orientation differs from configured reference")
        frames = _operation_frames(operation_type, frame, clean_params, safe_height)
        for number, target in enumerate(frames):
            point = target[0]
            if any(not math.isfinite(v) for row in target for v in row):
                _fail(label + ".frames", "computed geometry is not finite")
            if any(not low <= coordinate <= high for coordinate, low, high in zip(point, limits["workspace_min_mm"], limits["workspace_max_mm"])):
                _fail(label + ".frames[{}]".format(number), "TCP point exceeds illustrative workspace bounds")
            if previous is not None:
                distance = _length([a - b for a, b in zip(point, previous)])
                if distance > limits["max_step_mm"]:
                    _fail(label + ".frames[{}]".format(number), "target spacing exceeds limits.max_step_mm")
                total_distance += distance
                if not math.isfinite(total_distance):
                    _fail("plan.summary", "accumulated target spacing is not finite")
            previous = point
            all_points.append(point)
        tool = config["execution"]["tools"][operation_type]
        if planned and planned[-1]["tool"] != tool:
            tool_changes += 1
        planned.append({"index": index, "type": operation_type, "tool": tool, "speed_mm_s": speed, "tcp_reference": tcp, "params": clean_params, "frames": frames})
    return {
        "schema_version": 1,
        "mode": "position_only",
        "units": "mm",
        "frame_mode": "workobject",
        "workobject": config["execution"]["workobject"],
        "operations": planned,
        "summary": {
            "operation_count": len(planned),
            "frame_count": len(all_points),
            "tool_changes": tool_changes,
            "position_min_mm": [min(p[i] for p in all_points) for i in range(3)],
            "position_max_mm": [max(p[i] for p in all_points) for i in range(3)],
            "target_spacing_sum_mm": total_distance,
        },
        "warnings": [
            "OFFLINE PLAN ONLY: no IK, reachability, collision, singularity, joint-limit, tool-load or controller validation.",
            "Initial pose to first target is unknown. Teach and verify a collision-free start and escape route separately.",
            "Inter-operation linear transfers and orientation changes need cell-specific collision review; target bounds do not bound tool/flange/swept volume.",
            "Switching a named TCP changes the reference point, not the physical tool; verify transition poses and all tooldata on the controller.",
            "Illustrative limits and unmeasured tutor TCP values are not safety-rated limits or commissioning evidence.",
            "Frames are workobject-relative. Select the calibrated named workobject once; do not also transform targets to robot base.",
            "Excavation retract is exactly the tutor geometry: scoop point plus safe_height in workobject Z, not surface height plus safe_height.",
            "Force control is unimplemented. A null force_limit requests position-only motion and provides no contact-force protection.",
        ],
    }


plan = build_plan
