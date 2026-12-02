"""Execute Nils_Group03_design.gh exports without a second coordinate transform.

Copy this file and config.json beside the GH and sand_operation03.py.
--check is offline. Without it the saved job is sent to the robot.
"""
import argparse
import importlib.util
import json
import math
from pathlib import Path

from compas.geometry import Frame, Point, Transformation, Vector
import compas_urc as urc


HERE = Path(__file__).resolve().parent


def read_json(path):
    with open(path, encoding="utf-8-sig") as stream:
        return json.load(stream)


def frame_from_data(data, label):
    if len(data) != 3 or any(len(v) != 3 for v in data):
        raise ValueError(label + ": expected point, xaxis, yaxis")
    if not all(math.isfinite(float(n)) for v in data for n in v):
        raise ValueError(label + ": non-finite coordinate")
    p, x, y = data
    vx, vy = Vector(*x), Vector(*y)
    if vx.length < 1e-8 or vy.length < 1e-8 or vx.cross(vy).length < 1e-8:
        raise ValueError(label + ": degenerate axes")
    return Frame(Point(*p), vx, vy)


def load_module(path):
    if not path.is_file():
        raise FileNotFoundError("Place this sender beside sand_operation03.py and the GH: " + str(path))
    spec = importlib.util.spec_from_file_location("nils_sand_operation", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_job(config, payload, operation_module, first=False):
    # This GH transforms POINTS into robot-base coordinates before building operations.
    # Its exported frame axes are also interpreted literally in robot-base coordinates.
    # Never apply wobj_to_robot_base to these frames again.
    if config.get("frame_space") != "robot_base":
        raise ValueError("This sender expects Nils GH export frame_space=robot_base")
    if config.get("tcp_mode") != "gh_export":
        raise ValueError("This sender uses the TCP stored in each GH operation")
    raw_operations = payload.get("operations", [])
    if not raw_operations:
        raise ValueError("No saved operations. Press Save in Nils_Group03_design.gh first.")
    raw_operations = raw_operations[:1] if first else raw_operations
    config_wobj = config["wobj"]
    o, xp, yp = [Point(*config_wobj[k]) for k in ("origin", "xaxis", "xypoint")]
    vx, vy = xp-o, yp-o
    if vx.length < 1e-8 or vy.length < 1e-8 or vx.cross(vy).length < 1e-8:
        raise ValueError("Work Object points must be distinct and non-collinear")
    wobj = Frame.from_points(o, xp, yp)
    inverse = Transformation.from_frame(wobj).inverse()
    x_size, y_size = vx.length, (yp-o).dot(wobj.yaxis)
    workspace = config["workspace"]
    split = float(workspace["divider_start_y_mm"])
    gap = float(workspace["divider_thickness_mm"])
    if not (0 < split < split+gap < y_size):
        raise ValueError("Divider is outside the measured workspace")
    areas = {"side_a / LS": (0.,split), "side_b / OS": (split+gap,y_size)}
    tolerance = .25  # numerical tolerance, not a clearance margin
    possible = set(areas)
    jobs = []
    speed_limit = float(config["max_speed_mm_s"])
    for index, raw in enumerate(raw_operations):
        frame_from_data(raw["frame"], "Operation %d frame" % index)
        tcp = frame_from_data(raw["tcp"], "Operation %d TCP" % index)
        if raw.get("force_limit") is not None:
            raise ValueError("This sender is position-controlled; force_limit is not implemented")
        speed = float(raw["speed"])
        if not math.isfinite(speed) or not 0 < speed <= speed_limit:
            raise ValueError("Operation %d speed exceeds the configured range" % index)
        for name, value in raw.get("params", {}).items():
            if not math.isfinite(float(value)):
                raise ValueError("Non-finite operation parameter: " + name)
        safe_height = float(raw["safe_height"])
        if not math.isfinite(safe_height) or safe_height <= 0:
            raise ValueError("safe_height must be positive")
        op = operation_module.SandOperation.from_dict(raw)
        # Teacher from_dict ignores raw['tcp']. Restore it PER INSTANCE explicitly.
        # Do not call load_tcps(config) and do not substitute the teacher shovel TCP.
        op.TCP = tcp
        frames = op.get_frames()
        for frame in frames:
            frame_from_data([list(frame.point),list(frame.xaxis),list(frame.yaxis)],"Generated target")
            local = frame.point.transformed(inverse)
            if not -tolerance <= local.x <= x_size+tolerance:
                raise ValueError("Point %d is outside measured box X. Export again from Nils GH; old local-coordinate jobs are incompatible." % index)
            if local.z < -float(workspace["box_depth_mm"])-tolerance:
                raise ValueError("Point %d TCP is below the box floor" % index)
            containing = {name for name,(lo,hi) in areas.items() if lo-tolerance <= local.y <= hi+tolerance}
            possible &= containing
        jobs.append({"index":index,"operation":op,"tcp":tcp,"frames":frames})
    if not possible:
        raise ValueError("Targets cross the divider, mix compartments, or lie outside the box. Save a job for one compartment.")
    return jobs, sorted(possible)[0]


def tcp_key(frame):
    return tuple(round(v,9) for vector in (frame.point,frame.xaxis,frame.yaxis) for v in vector)


def report(jobs, region, operations_path):
    print("Job:", operations_path)
    print("Modified:", operations_path.stat().st_mtime, "(filesystem timestamp)")
    print("Operations: %d | targets: %d | compartment: %s" % (len(jobs),sum(len(j['frames']) for j in jobs),region))
    print("Coordinates: ROBOT BASE from GH; no second Work Object transform.")
    print("Orientation: exactly the GH/exported Frame axes.")
    seen = set()
    for job in jobs:
        key = tcp_key(job["tcp"])
        if key not in seen:
            seen.add(key)
            print("GH TCP (flange mm):", list(job["tcp"].point))
            print("  xaxis:",list(job["tcp"].xaxis),"yaxis:",list(job["tcp"].yaxis))
    first = jobs[0]["frames"][0]
    print("First target XYZ (robot-base mm):",list(first.point))
    print("First target rotation vector (rad):",list(first.axis_angle_vector))
    print("Limits checked: TCP centres only; not full tool/robot collision or reachability.")


def execute(jobs, config, client_factory=None):
    factory = client_factory or urc.URClient
    ur = factory(config["robot_ip"],frequency=int(config["frequency_hz"]))
    try:
        ur.connect()
        active = None
        for job in jobs:
            key = tcp_key(job["tcp"])
            if key != active:
                # Use the actual exported TCP. Keep existing payload (mass=None).
                ur.send_and_wait(urc.SetTool(urc.Tool(job["tcp"],name="GH exported TCP")))
                active = key
            op = job["operation"]
            print("Operation %d / %d: %s"%(job["index"]+1,len(jobs),op.__class__.__name__))
            for frame in job["frames"]:
                # Already robot-base targets. No extra transform, shift or auto rotation.
                ur.send_and_wait(urc.MoveToFrame(frame,op.speed,float(config["acceleration_mm_s2"]),0.,urc.Motion.LINEAR))
        ur.close()
        print("done")
    except BaseException:
        if getattr(ur,"rtde",None) is not None:
            try:ur.abort()
            except Exception:pass
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description="Nils GH sender: exported TCP + robot-base Frames")
    parser.add_argument("--check",action="store_true",help="Offline report only; no robot connection")
    parser.add_argument("--first",action="store_true",help="Only the first complete operation")
    args = parser.parse_args(argv)
    config = read_json(HERE/"config.json")
    operations_path = HERE/config["operations_file"]
    if not operations_path.is_file():
        raise FileNotFoundError("Press Save in Nils_Group03_design.gh to create " + str(operations_path))
    module = load_module(HERE/config["operation_module"])
    jobs,region = prepare_job(config,read_json(operations_path),module,args.first)
    report(jobs,region,operations_path)
    if args.check:
        print("CHECK ONLY: no robot connection or movement")
        return
    execute(jobs,config)


if __name__ == "__main__":
    main()
