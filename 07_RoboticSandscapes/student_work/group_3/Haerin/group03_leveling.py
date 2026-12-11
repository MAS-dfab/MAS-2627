"""Group 03: readable path functions for Grasshopper and the shared VS runner.

PUBLIC CONTRACT
    survey_frames -> redistribute_frames -> flatten_frames -> verify_frames
    Every function returns (frames, tcp_list, speed). The three lists align 1:1.
    frames are COMPAS Frames in ROBOT-BASE coordinates, in mm.
    speed[i] is the linear feed TO frames[i], in mm/s.
    TCP numbers are tool IDs, NOT TCP XYZ offsets: measurement=1, material=2.
    Nils's Pick and Place block supplies offsets, gripper IO and tool changes.

MEASUREMENT CONTRACT -- important for the shared runner
    Survey / Verify frames are CONTACT-SEARCH STARTS, not contact positions.
    For each start, the runner approaches, tares, searches down the work normal,
    records the ACTUAL TCP contact pose before retracting, and retracts.
    Use search_settings(work, start_frame) and its exported per-target speed
    for that bounded search. This module sends no robot commands.
    Redistribute / Flatten are ordinary positional motion; no force checks.

ONE VS PLAY
    verify_z = run_leveling(measure_contacts, execute_motion, work, bounds)
    # Continue Nils's design using verify_z; no GH reload or manual export.
    The two callbacks belong to the shared robot runner. They share ONE robot
    connection and retain the active tool across calls (0 -> 1 -> 2 -> 1).
    Each callback returns only AFTER its stage has actually finished.

LIVE ORDER
    1. Execute survey_frames using TCP 1 and collect actual contact poses.
    2. Call survey_points_from_contacts; then target_level and the two material
       path functions using those NEW points. Do not replay stale GH previews.
    3. Execute Redistribute, then Flatten, using TCP 2.
    4. Execute the ONE verify_frames target with TCP 1; save_verify_result.
    A single JSON can retain four named stages; stage identity must survive.
    No 'job' object or robot sender is required from this module.

Optional GH feedback is display-only. Pass preview_folder to run_leveling to
save result snapshots; GH watches them automatically while open. Execution
uses in-memory contacts and never waits for GH or those result files.

VS integration sketch (the caller supplies its real contacts and common setup):
    survey_id = save_survey_result(file, contacts, work, bounds, nx, ny)["id"]
    points = survey_points_from_contacts(contacts, work, bounds, nx, ny)
    z = target_level(points, offset)
    r_frames, r_tcp, r_speed = redistribute_frames(work, bounds, points,
                                                  [3, 1], z, [30, 3, 25, 30])
    f_frames, f_tcp, f_speed = flatten_frames(work, bounds, z)
    # After both material stages, measure verify_frames(work, bounds)[0][0].
    save_verify_result(file, actual_center_contact, work, bounds, survey_id)
"""

import json
import math
import os
import re
import time
import uuid
from pathlib import Path

from compas.geometry import Frame, Point, Vector


# Shared values. Edit here so GH and the VS runner use the same definitions.
MEASUREMENT_TCP = 1
MATERIAL_TCP = 2
STAGE_ORDER = ("survey", "redistribute", "flatten", "verify")
BOX_DEPTH = 73.0
PROBE_START_Z = 10.0
PROBE_LOWER_Z = -60.0
PROBE_FORCE_N = 5.0
PROBE_FORCE_CAP_N = 15.0
PROBE_TIMEOUT_S = 35.0
CONTACT_XY_TOLERANCE = 1.0
SURVEY_RESULT = "data/leveling_survey.json"
VERIFY_RESULT = "data/leveling_verify.json"


def xyz(value):
    """Accept a Point, XYZ sequence, Rhino point, GH wrapper or text panel."""
    if hasattr(value, "Value"):
        value = value.Value
    if hasattr(value, "X"):
        values = [value.X, value.Y, value.Z]
    elif isinstance(value, str):
        values = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", value)
    else:
        values = list(value)
    values = [float(v) for v in values]
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError("Expected three finite XYZ values.")
    return values


def as_frame(value):
    if hasattr(value, "Value"):
        value = value.Value
    if isinstance(value, Frame):
        return value
    if hasattr(value, "Origin"):
        return Frame(xyz(value.Origin), xyz(value.XAxis), xyz(value.YAxis))
    return Frame(*value)


def frame_data(value):
    frame = as_frame(value)
    return [list(frame.point), list(frame.xaxis), list(frame.yaxis)]


def work_object(origin, xpoint, xypoint, divider=285.0, thickness=20.0, side=0):
    """Three measured robot-base points define ONE common sandbox frame."""
    origin, xpoint, xypoint = (Point(*xyz(p)) for p in (origin, xpoint, xypoint))
    xaxis = xpoint - origin
    frame = Frame(origin, xaxis, xypoint - origin)
    length = xaxis.length
    width = (xypoint - origin).dot(frame.yaxis)
    divider, thickness = float(divider), float(thickness)
    if side not in (0, 1) or not 0 < divider < divider + thickness < width:
        raise ValueError("Check A/B selection, divider position and thickness.")
    bounds = [0.0, length, 0.0, divider] if side == 0 else [0.0, length, divider + thickness, width]
    return frame, bounds


def inset_bounds(bounds, inset):
    """Inset is a TCP-center margin INCLUDING the chosen tool's footprint."""
    x0, x1, y0, y1 = checked_bounds(bounds)
    inset = float(inset)
    if not math.isfinite(inset) or inset < 0:
        raise ValueError("TCP-center inset must be nonnegative.")
    return checked_bounds([x0 + inset, x1 - inset, y0 + inset, y1 - inset])


def checked_bounds(bounds):
    values = [float(v) for v in bounds]
    if len(values) != 4 or not all(math.isfinite(v) for v in values):
        raise ValueError("Bounds must be [xmin, xmax, ymin, ymax].")
    if values[1] - values[0] < 5 or values[3] - values[2] < 5:
        raise ValueError("The inset leaves less than 5 mm of working space.")
    return values


def to_world(work_plane, local_point):
    work = as_frame(work_plane)
    x, y, z = xyz(local_point)
    return work.point + work.xaxis * x + work.yaxis * y + work.zaxis * z


def to_local(work_plane, world_point):
    work = as_frame(work_plane)
    delta = Point(*xyz(world_point)) - work.point
    return [delta.dot(work.xaxis), delta.dot(work.yaxis), delta.dot(work.zaxis)]


def tool_frame(work_plane, local_point):
    """Teacher frame convention: X along box X, tool Z down into the sand."""
    work = as_frame(work_plane)
    return Frame(to_world(work, local_point), work.xaxis, -work.yaxis)


def count(value):
    number = int(value)
    if float(value) != number or not 2 <= number <= 15:
        raise ValueError("Grid count must be an integer from 2 to 15.")
    return number


def positive(value, name):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(name + " must be positive and finite.")
    return value


def spaced(start, end, number):
    return [start + (end - start) * i / (number - 1) for i in range(number)]


def grid_xy(bounds, x_count, y_count):
    x0, x1, y0, y1 = checked_bounds(bounds)
    xs = spaced(x0, x1, count(x_count))
    ys = spaced(y0, y1, count(y_count))
    points = []
    for row, y in enumerate(ys):
        for x in (xs if row % 2 == 0 else list(reversed(xs))):
            points.append([x, y])
    return points


def aligned(frames, tcp, speeds):
    """Return the exact three-list interface used by the friend GH."""
    if isinstance(speeds, (int, float)):
        speeds = [float(speeds)] * len(frames)
    speeds = [positive(v, "Speed") for v in speeds]
    if len(frames) != len(speeds):
        raise ValueError("frames, tcp_list and speed must have equal lengths.")
    return frames, [int(tcp)] * len(frames), speeds


def survey_frames(work_plane, bounds, x_count=4, y_count=4, start_z=10.0, speed=5.0):
    """One bounded-contact START per sample; TCP 1. Not a normal drawing path."""
    if not 5 <= float(start_z) <= 150:
        raise ValueError("Measurement start Z must be 5..150 mm above box zero.")
    if not 1 <= float(speed) <= 5:
        raise ValueError("Contact-search speed must be 1..5 mm/s.")
    frames = [tool_frame(work_plane, p + [float(start_z)]) for p in grid_xy(bounds, x_count, y_count)]
    return aligned(frames, MEASUREMENT_TCP, speed)


def verify_frames(work_plane, bounds, start_z=10.0, speed=5.0):
    """Exactly ONE center search start, using TCP 1."""
    x0, x1, y0, y1 = checked_bounds(bounds)
    if not 5 <= float(start_z) <= 150 or not 1 <= float(speed) <= 5:
        raise ValueError("Check Verify start Z and search speed.")
    point = [(x0 + x1) / 2, (y0 + y1) / 2, float(start_z)]
    return aligned([tool_frame(work_plane, point)], MEASUREMENT_TCP, speed)


def probe_settings(start_z=10.0):
    """Named search settings for the shared VS runner; not a GH job output."""
    return {
        "force_n": PROBE_FORCE_N,
        "force_cap_n": PROBE_FORCE_CAP_N,
        "timeout_s": PROBE_TIMEOUT_S,
        "max_travel_mm": float(start_z) - PROBE_LOWER_Z,
        "direction": "negative work-object Z",
        "record": "actual TCP contact pose before retract",
    }


def search_settings(work_plane, start_frame):
    """Runner helper: search length/direction for this exact exported target."""
    work = as_frame(work_plane)
    start = as_frame(start_frame)
    start_z = to_local(work, start.point)[2]
    if not 5 <= start_z <= 150:
        raise ValueError("Contact search must start above the box rim.")
    settings = probe_settings(start_z)
    settings["direction_world"] = list(-work.zaxis)
    return settings


def survey_points_from_contacts(contacts, work_plane, bounds, x_count=4, y_count=4, start_z=10.0):
    """Actual world contacts -> local grid points with measured box-normal Z.

    Contacts must follow survey_frames order. XY is snapped only after checking
    that the actual contact lies within 1 mm of its expected grid position.
    """
    expected = grid_xy(bounds, x_count, y_count)
    if len(contacts) != len(expected):
        raise ValueError("A complete Survey is required before Redistribute / Flatten.")
    points = []
    for contact, point in zip(contacts, expected):
        world = contact.point if isinstance(contact, Frame) else contact
        local = to_local(work_plane, world)
        if math.dist(local[:2], point) > CONTACT_XY_TOLERANCE:
            raise ValueError("A Survey contact does not match this grid / Work Object.")
        if not PROBE_LOWER_Z - 0.5 <= local[2] <= float(start_z) + 0.5:
            raise ValueError("A Survey contact is outside the search range.")
        points.append(Point(point[0], point[1], local[2]))
    return points


def target_level(local_points, offset=0.0):
    """Area-weighted grid mean + user offset, in WORK-OBJECT Z millimeters."""
    points = [xyz(p) for p in local_points]
    if not points:
        return None
    xs = sorted(set(round(p[0], 6) for p in points))
    ys = sorted(set(round(p[1], 6) for p in points))
    if len(xs) < 2 or len(ys) < 2 or len(points) != len(xs) * len(ys):
        raise ValueError("Survey must contain a complete rectangular grid.")
    if len({(round(p[0], 6), round(p[1], 6)) for p in points}) != len(points):
        raise ValueError("Duplicate Survey points.")
    total = weight_sum = 0.0
    for x, y, z in points:
        weight_x = 1 if round(x, 6) in (xs[0], xs[-1]) else 2
        weight_y = 1 if round(y, 6) in (ys[0], ys[-1]) else 2
        weight = weight_x * weight_y
        total += weight * z
        weight_sum += weight
    target = total / weight_sum + float(offset)
    if not math.isfinite(target) or not PROBE_LOWER_Z <= target < PROBE_START_Z - 2:
        raise ValueError("Target is outside the contact-search height range.")
    if target > max(p[2] for p in points) + 0.05:
        raise ValueError("Target is above every sampled contact. Reduce Target offset.")
    return target


def motion_settings(work_speed=30.0, entry_speed=3.0, air_speed=25.0, clearance=30.0):
    """Simple numeric settings: [work feed, entry feed, air feed, clearance]."""
    values = [positive(v, "Motion setting") for v in (work_speed, entry_speed, air_speed, clearance)]
    if values[3] < 10:
        raise ValueError("Clearance must be at least 10 mm above box zero.")
    return values


def depth_settings(pass_depth=3.0, extra_bite=1.0):
    pass_depth = positive(pass_depth, "Pass depth")
    extra_bite = float(extra_bite)
    if not math.isfinite(extra_bite) or not 0 <= extra_bite <= 3:
        raise ValueError("Extra bite must be 0..3 mm.")
    return [pass_depth, extra_bite]


def perimeter_parameter(point, bounds):
    x0, x1, y0, y1 = bounds
    x, y = point[:2]
    width, height = x1 - x0, y1 - y0
    distances = [abs(y - y0), abs(x - x1), abs(y - y1), abs(x - x0)]
    edge = min(range(4), key=lambda i: distances[i])
    return [x - x0, width + y - y0, width + height + x1 - x, 2 * width + height + y1 - y][edge]


def perimeter_point(distance, bounds):
    x0, x1, y0, y1 = bounds
    width, height = x1 - x0, y1 - y0
    distance %= 2 * (width + height)
    if distance <= width:
        return [x0 + distance, y0]
    if distance <= width + height:
        return [x1, y0 + distance - width]
    if distance <= 2 * width + height:
        return [x1 - (distance - width - height), y1]
    return [x0, y1 - (distance - 2 * width - height)]


def edge_arc(point, bounds, length):
    x0, x1, y0, y1 = bounds
    width, height = x1 - x0, y1 - y0
    if min(width, height) < 1:
        return [point[:2]]
    period = 2 * (width + height)
    start = perimeter_parameter(point, bounds)
    end = start + min(length, period / 4)
    knots = [start]
    for lap in (0, 1):
        for corner in (0, width, width + height, 2 * width + height, period):
            distance = lap * period + corner
            if start + 1e-6 < distance < end - 1e-6:
                knots.append(distance)
    knots = sorted(set(knots + [end]))
    return [perimeter_point(distance, bounds) for distance in knots]


def segment_speed(start, end, work_speed, entry_speed):
    drop = abs(end[2] - start[2])
    if drop <= 1e-8:
        return work_speed
    return min(work_speed, entry_speed * math.dist(start, end) / drop)


def redistribute_frames(work_plane, bounds, local_points, depth, target_z, motion):
    """One high source at a time: follow its ring edge, then descend inward."""
    if target_z is None or not local_points:
        return [], [], []
    bounds = checked_bounds(bounds)
    pass_depth, extra = depth_settings(*depth)
    work_speed, entry_speed, air_speed, clearance = motion_settings(*motion)
    points = [xyz(p) for p in local_points]
    target_z = float(target_z)
    if not math.isfinite(target_z) or not PROBE_LOWER_Z <= target_z < PROBE_START_Z - 2:
        raise ValueError("Redistribute target is outside the working Z range.")
    target_level(local_points)  # Validate the full input grid.
    xs = sorted(set(round(p[0], 6) for p in points))
    ys = sorted(set(round(p[1], 6) for p in points))
    center = [(bounds[0] + bounds[1]) / 2, (bounds[2] + bounds[3]) / 2]

    def ring(point):
        col = xs.index(round(point[0], 6))
        row = ys.index(round(point[1], 6))
        return min(col, row, len(xs) - 1 - col, len(ys) - 1 - row)

    def ring_bounds(number):
        return [xs[number], xs[-number - 1], ys[number], ys[-number - 1]]

    def radius(point):
        return max(abs(2 * (point[0] - center[0]) / (bounds[1] - bounds[0])),
                   abs(2 * (point[1] - center[1]) / (bounds[3] - bounds[2])))

    highs = [p for p in points if p[2] > target_z + 0.25]
    lows = [p for p in points if p[2] < target_z - 0.25]
    if not highs:
        # Redistribution is a required stage even for an already level survey.
        # Use four gentle edge-to-center routes instead of silently skipping it.
        highs = [p for p in points if round(p[0], 6) in (xs[0], xs[-1])
                 and round(p[1], 6) in (ys[0], ys[-1])]
    ordered = []
    for number in sorted(set(ring(p) for p in highs)):
        band = [p for p in highs if ring(p) == number]
        limits = ring_bounds(number)
        period = max(1e-6, 2 * (limits[1] - limits[0] + limits[3] - limits[2]))
        first = max(band, key=lambda p: p[2])
        origin = perimeter_parameter(first, limits)
        ordered.extend(sorted(band, key=lambda p: (perimeter_parameter(p, limits) - origin) % period))

    frames, speeds = [], []
    for source in ordered:
        inward = [p for p in lows if radius(p) < radius(source) - 1e-5]
        if inward:
            destination = min(inward, key=lambda p: math.dist(source[:2], p[:2]) / max(0.25, target_z - p[2]))
        else:
            weights = [1 / max(1.0, math.dist(center, p[:2])) ** 2 for p in points]
            center_z = sum(w * p[2] for w, p in zip(weights, points)) / sum(weights)
            destination = center + [center_z]
            if math.dist(source[:2], center) < 1:
                if not lows:
                    continue
                destination = min(lows, key=lambda p: math.dist(source[:2], p[:2]))
        steps = max(1, int(math.ceil((source[2] - target_z) / pass_depth)))
        if steps > 20:
            raise ValueError("More than 20 steps at one source. Review depth and offset.")
        previous_cut = None
        for step in range(1, steps + 1):
            nominal = source[2] + (target_z - source[2]) * step / steps
            cut_z = max(target_z, nominal - extra)
            if previous_cut is not None and abs(cut_z - previous_cut) < 1e-6:
                continue
            previous_cut = cut_z
            entry_z = source[2] + 2
            edge = edge_arc(source, ring_bounds(ring(source)), max(30.0, 4 * (entry_z - cut_z)))
            if len(edge) < 2:
                edge = [source[:2], [(source[i] + destination[i]) / 2 for i in range(2)]]
            distances = [0.0]
            for start, end in zip(edge, edge[1:]):
                distances.append(distances[-1] + math.dist(start, end))
            if distances[-1] < 1e-6:
                continue
            route = [p + [entry_z + (cut_z - entry_z) * d / distances[-1]] for p, d in zip(edge, distances)]
            end_z = max(target_z, min(cut_z, destination[2]))
            if math.dist(route[-1][:2], destination[:2]) < 1e-6:
                continue
            route.append(destination[:2] + [end_z])
            frames.append(tool_frame(work_plane, route[0][:2] + [clearance]))
            speeds.append(air_speed)
            frames.append(tool_frame(work_plane, route[0]))
            speeds.append(entry_speed)
            for start, end in zip(route, route[1:]):
                frames.append(tool_frame(work_plane, end))
                speeds.append(segment_speed(start, end, work_speed, entry_speed))
            frames.append(tool_frame(work_plane, route[-1][:2] + [clearance]))
            speeds.append(air_speed)
            if len(frames) > 20000:
                raise ValueError("Redistribution has over 20,000 frames. Reduce grid density.")
    return aligned(frames, MATERIAL_TCP, speeds)


def serpentine_points(bounds, axis, target_z, spacing, reverse=False):
    """Connected parallel rows with rounded in-plane returns; no row lifts."""
    lo, hi = (bounds[0], bounds[1]) if axis == 0 else (bounds[2], bounds[3])
    bottom, top = (bounds[2], bounds[3]) if axis == 0 else (bounds[0], bounds[1])
    rows = max(2, int(math.ceil((top - bottom) / spacing)) + 1)
    pitch = (top - bottom) / (rows - 1)
    radius = min(pitch / 2, (hi - lo) / 6)
    left, right = lo + radius, hi - radius
    points = []

    def point(x, y):
        return [x, y, target_z] if axis == 0 else [y, x, target_z]

    for row, y in enumerate(spaced(bottom, top, rows)):
        sign = 1 if row % 2 == 0 else -1
        if row == 0:
            points.append(point(left, y))
        end = right if sign == 1 else left
        points.append(point(end, y))
        if row < rows - 1:
            for index in range(1, 7):
                angle = -math.pi / 2 + math.pi * index / 6
                points.append(point(end + sign * radius * math.cos(angle), y + pitch / 2 + pitch / 2 * math.sin(angle)))
    if reverse:
        for p in points:
            p[axis] = lo + hi - p[axis]
    return points


def flatten_frames(work_plane, bounds, target_z, spacing=20.0, direction=0, motion=(30, 3, 25, 30)):
    """TCP 2. direction: 0=X then Y, 1=Y then X, 2=X only, 3=Y only."""
    if target_z is None:
        return [], [], []
    bounds = checked_bounds(bounds)
    spacing = positive(spacing, "Lane spacing")
    work_speed, entry_speed, air_speed, clearance = motion_settings(*motion)
    direction = int(direction)
    if direction not in (0, 1, 2, 3):
        raise ValueError("Direction must be 0, 1, 2 or 3.")
    if not PROBE_LOWER_Z <= float(target_z) < PROBE_START_Z - 2:
        raise ValueError("Flatten target is outside the working Z range.")
    axes = (direction % 2, 1 - direction % 2) if direction < 2 else (direction % 2,)
    frames, speeds = [], []
    for number, axis in enumerate(axes):
        points = serpentine_points(bounds, axis, float(target_z), spacing, reverse=bool(number))
        frames.append(tool_frame(work_plane, points[0][:2] + [clearance]))
        speeds.append(air_speed)
        for index, point in enumerate(points):
            frames.append(tool_frame(work_plane, point))
            speeds.append(entry_speed if index == 0 else work_speed)
        frames.append(tool_frame(work_plane, points[-1][:2] + [clearance]))
        speeds.append(air_speed)
    return aligned(frames, MATERIAL_TCP, speeds)


def read_json(path):
    # Short-lived file handle plus retry avoids Windows reader/writer clashes.
    for attempt in range(20):
        try:
            return json.loads(Path(path).read_bytes().decode("utf-8-sig"))
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.02)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        temporary.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
        for attempt in range(20):
            try:
                os.replace(str(temporary), str(path))
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.02)
    finally:
        if temporary.exists():
            temporary.unlink()


def save_survey_result(path, actual_contacts, work_plane, bounds, x_count=4, y_count=4, start_z=10.0):
    """Call AFTER all physical contacts succeed, before planning material work."""
    survey_points_from_contacts(actual_contacts, work_plane, bounds, x_count, y_count, start_z)
    points = [xyz(p.point if isinstance(p, Frame) else p) for p in actual_contacts]
    data = {
        "schema": "group03-leveling-survey-v1", "id": uuid.uuid4().hex,
        "status": "complete", "simulated": False, "work_frame": frame_data(work_plane),
        "bounds": list(bounds), "grid": [int(x_count), int(y_count)],
        "start_z": float(start_z),
        "points": [{"index": i + 1, "status": "ok", "world_xyz": p} for i, p in enumerate(points)],
    }
    write_json(path, data)
    return data


def load_survey_points(path, work_plane, bounds, x_count=4, y_count=4, start_z=10.0):
    """Read new feedback or a complete legacy Survey, validating every contact."""
    if not Path(path).is_file():
        return []
    data = read_json(path)
    if not data.get("id"):
        raise ValueError("Survey result needs an ID so Verify can match this run.")
    if data.get("simulated") or data.get("status") != "complete":
        raise ValueError("The Survey result is incomplete or simulated.")
    if "work_frame" in data:
        if len(data["work_frame"]) != 3 or any(math.dist(xyz(a), b) > 1e-5 for a, b in zip(data["work_frame"], frame_data(work_plane))):
            raise ValueError("Survey Work Object changed. Use matching measurements.")
    if "bounds" in data:
        if len(data["bounds"]) != 4 or any(abs(a - b) > 1e-5 for a, b in zip(data["bounds"], bounds)):
            raise ValueError("Survey working area changed.")
    if "grid" in data and list(data["grid"]) != [int(x_count), int(y_count)]:
        raise ValueError("Survey grid count changed.")
    points = sorted(data.get("points", []), key=lambda p: p["index"])
    if [p["index"] for p in points] != list(range(1, int(x_count) * int(y_count) + 1)):
        raise ValueError("Survey indices are incomplete or duplicated.")
    if any(p.get("status") != "ok" for p in points):
        raise ValueError("Some Survey contacts did not succeed.")
    return survey_points_from_contacts([p["world_xyz"] for p in points], work_plane, bounds, x_count, y_count, data.get("start_z", start_z))


def save_verify_result(path, actual_contact, work_plane, bounds, survey_id):
    """Save the actual TCP-1 center contact BEFORE retract, not the target Z."""
    world = xyz(actual_contact.point if isinstance(actual_contact, Frame) else actual_contact)
    if not survey_id:
        raise ValueError("Verify result must identify the Survey used for this run.")
    local = to_local(work_plane, world)
    x0, x1, y0, y1 = checked_bounds(bounds)
    if math.dist(local[:2], [(x0 + x1) / 2, (y0 + y1) / 2]) > CONTACT_XY_TOLERANCE:
        raise ValueError("Verify contact is not at the working-area center.")
    if not PROBE_LOWER_Z - 0.5 <= local[2] <= PROBE_START_Z + 0.5:
        raise ValueError("Verify contact is outside the probing range.")
    data = {
        "schema": "group03-leveling-center-v1", "id": uuid.uuid4().hex,
        "survey_id": str(survey_id),
        "status": "ok", "simulated": False, "tcp_id": MEASUREMENT_TCP,
        "work_frame": frame_data(work_plane), "bounds": list(bounds),
        "world_xyz": world, "local_xyz": local, "verify_z": world[2],
    }
    write_json(path, data)
    return data


def read_verify_z(path, work_plane, bounds, survey_id=None):
    """Actual robot-base center Z, or None until a matching real result exists."""
    if not Path(path).is_file():
        return None
    data = read_json(path)
    if not survey_id or data.get("survey_id") != str(survey_id):
        return None
    if data.get("status") != "ok" or data.get("simulated") or data.get("tcp_id") != MEASUREMENT_TCP:
        return None
    if data.get("schema") != "group03-leveling-center-v1":
        return None
    if len(data.get("work_frame", [])) != 3 or any(math.dist(xyz(a), b) > 1e-5 for a, b in zip(data["work_frame"], frame_data(work_plane))):
        return None
    if len(data.get("bounds", [])) != 4 or any(abs(a - b) > 1e-5 for a, b in zip(data["bounds"], bounds)):
        return None
    world = xyz(data["world_xyz"])
    local = to_local(work_plane, world)
    x0, x1, y0, y1 = checked_bounds(bounds)
    if math.dist(local[:2], [(x0 + x1) / 2, (y0 + y1) / 2]) > CONTACT_XY_TOLERANCE:
        return None
    if not PROBE_LOWER_Z - 0.5 <= local[2] <= PROBE_START_Z + 0.5:
        return None
    return world[2]


def run_leveling(
    measure_contacts,
    execute_motion,
    work_plane,
    bounds,
    x_count=4,
    y_count=4,
    start_z=10.0,
    survey_speed=5.0,
    verify_speed=5.0,
    target_offset=0.0,
    pass_depth=3.0,
    extra_bite=1.0,
    redistribute_motion=(30.0, 5.0, 25.0, 30.0),
    flatten_motion=(30.0, 5.0, 25.0, 30.0),
    lane_spacing=20.0,
    direction=0,
    preview_folder=None,
):
    """Run all four stages automatically and return ACTUAL robot-base Verify Z.

    measure_contacts(stage, frames, tcp_list, speed) -> list of actual contacts
        Called only for 'survey' and 'verify'. It must do the bounded contact
        searches described by search_settings, record each contact BEFORE
        retracting, then return world XYZ points or COMPAS Frames in mm.

    execute_motion(stage, frames, tcp_list, speed) -> None
        Called only for 'redistribute' and 'flatten'. It sends positional moves
        with no application force checks and WAITS for completion before return.

    Both callbacks use the friend's existing robot connection / tool changer.
    Do not reconnect or assume an empty gripper at each callback. Preserve tool
    state so Survey uses 1, material stages share 2, then Verify uses 1 again.

    Contact errors or robot errors propagate to the shared runner. There is no
    intermediate confirmation, GH dependency, file reload or automatic retry.
    preview_folder is optional: write failures cannot block robot progression.
    Pass the common setup and GH motion/depth settings once at startup; the
    runner does not poll GH controls while a physical sequence is running.
    """
    if not callable(measure_contacts) or not callable(execute_motion):
        raise TypeError("Provide the shared runner's contact and motion callbacks.")
    work = as_frame(work_plane)
    bounds = checked_bounds(bounds)
    x_count, y_count = count(x_count), count(y_count)
    depth = depth_settings(pass_depth, extra_bite)
    r_motion = motion_settings(*redistribute_motion)
    f_motion = motion_settings(*flatten_motion)
    survey_id = uuid.uuid4().hex

    # 1. Measure fresh contacts. Material paths are NOT computed beforehand.
    survey = survey_frames(work, bounds, x_count, y_count, start_z, survey_speed)
    contacts = measure_contacts("survey", *survey)
    points = survey_points_from_contacts(contacts, work, bounds, x_count, y_count, start_z)
    target_z = target_level(points, target_offset)

    if preview_folder is not None:
        try:
            result = save_survey_result(Path(preview_folder) / SURVEY_RESULT, contacts, work, bounds, x_count, y_count, start_z)
            survey_id = result["id"]
        except OSError as error:
            print("Optional Survey preview feedback could not be saved:", error)

    # 2. Finish redistribution before issuing any finishing moves.
    redistribute = redistribute_frames(work, bounds, points, depth, target_z, r_motion)
    if not redistribute[0]:
        raise ValueError("Redistribution produced no route; the required stage cannot be skipped.")
    execute_motion("redistribute", *redistribute)

    # 3. Generate and finish the positional flattening stage.
    flatten = flatten_frames(work, bounds, target_z, lane_spacing, direction, f_motion)
    execute_motion("flatten", *flatten)

    # 4. Tool 1: one actual center contact. Never return a planned/retracted Z.
    verify = verify_frames(work, bounds, start_z, verify_speed)
    center_contacts = measure_contacts("verify", *verify)
    if center_contacts is None or len(center_contacts) != 1:
        raise ValueError("Verify must return exactly one actual center contact.")
    contact = center_contacts[0]
    world = xyz(contact.point if isinstance(contact, Frame) else contact)
    local = to_local(work, world)
    center = [(bounds[0] + bounds[1]) / 2, (bounds[2] + bounds[3]) / 2]
    if math.dist(local[:2], center) > CONTACT_XY_TOLERANCE:
        raise ValueError("Verify result is not at the working-area center.")
    if not PROBE_LOWER_Z - 0.5 <= local[2] <= float(start_z) + 0.5:
        raise ValueError("Verify result is outside the contact-search range.")
    if preview_folder is not None:
        try:
            save_verify_result(Path(preview_folder) / VERIFY_RESULT, world, work, bounds, survey_id)
        except OSError as error:
            print("Optional Verify preview feedback could not be saved:", error)
    return world[2]


def watch_preview_files(component, file_paths):
    """GH-only display helper. Poll file stamps, never start or pause the robot.

    A changed result expires Read Survey and its downstream preview / Verify
    display automatically. Unchanged files do not trigger path recalculation.
    """
    import scriptcontext as sc

    document = component.OnPingDocument()
    if document is None:
        return
    paths = [Path(path) for path in file_paths]
    key = ("group03_preview_files", str(document.RuntimeID), str(component.InstanceGuid))
    state = sc.sticky.get(key)
    if state is None:
        state = {"stamp": None, "scheduled": False}
        sc.sticky[key] = state
    state["paths"] = paths

    def stamp():
        answer = []
        for path in state["paths"]:
            try:
                stat = path.stat()
                answer.append((str(path), stat.st_mtime_ns, stat.st_size))
            except OSError:
                answer.append((str(path), None, None))
        return tuple(answer)

    state["stamp"] = stamp()
    if state["scheduled"]:
        return
    state["scheduled"] = True

    def poll(current_document):
        if component.OnPingDocument() is None:
            sc.sticky.pop(key, None)
            return
        current = stamp()
        if current != state["stamp"]:
            state["stamp"] = current
            state["scheduled"] = False
            component.ExpireSolution(False)
            return
        current_document.ScheduleSolution(1000, poll)

    document.ScheduleSolution(1000, poll)


def example_points(bounds, x_count=4, y_count=4):
    """In-memory preview only. Never used by GH's executable stage outputs."""
    x0, x1, y0, y1 = checked_bounds(bounds)
    points = []
    for x, y in grid_xy(bounds, x_count, y_count):
        u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        z = -43 + 6 * u - 10 * math.exp(-((u - 0.5) ** 2 + (v - 0.5) ** 2) / 0.13)
        points.append(Point(x, y, z))
    return points
