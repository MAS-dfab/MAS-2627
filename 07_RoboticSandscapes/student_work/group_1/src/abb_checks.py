import math

from compas.geometry import Frame, Transformation

import compas_rrc as rrc

# Safety checks for send_to_robot_abb.py: the job before connecting, the robot's stored numbers before "go"
# Every value comes from data/settings.json, passed in by the sender (this file never reads it itself)

STORED_TOLERANCE = 1.0   # mm and degrees: robot's tool + work object vs data/settings.json


# DEFINITIONS -------------------------------------------------------------------------------------------------------
# before connecting: every TCP on the robot, every target inside the box and above its floor, a tool-change pose if the job changes tools
def check_job(operations, tcps, box, swap_joints, label):
    if not operations:
        raise SystemExit("json file has no operations")
    for i, operation in enumerate(operations):
        entry = tcps.get(operation.TCP)
        if entry is None or not entry["on_robot"]:
            raise SystemExit(f"{operation.TCP} is not on the robot yet: store it there first (guide A10), then set on_robot in data/settings.json")
        for frame in operation.get_frames():
            x, y, z = frame.point
            if not (0 <= x <= box["inside_x"] and 0 <= y <= box["inside_y"]) or z <= -box["depth"]:
                raise SystemExit(f"operation {i} ({type(operation).__name__}): target {x:.1f}, {y:.1f}, {z:.1f} is outside the box or below its floor")
    if len({label(op) for op in operations}) > 1 and not swap_joints:
        raise SystemExit("this job changes tools: jog the robot to a tool-change pose and put its joints into swap_joints in data/settings.json first")

# before "go": the tip read with the robot's stored tool and work object must sit where the flange plus the file's numbers put it
def check_stored(abb, name, tcp, wobj):
    abb.send(rrc.SetTool("tool0"))
    abb.send(rrc.SetWorkObject("wobj0"))
    flange = abb.send_and_wait(rrc.GetFrame(), timeout=10)
    abb.send(rrc.SetTool(name))
    abb.send(rrc.SetWorkObject(wobj["name"]))
    robot = abb.send_and_wait(rrc.GetFrame(), timeout=10)
    box, tool = (Frame.from_quaternion(e["quaternion"], point=e["point"]) for e in (wobj, tcp))
    file = Frame.from_transformation(Transformation.from_frame(box).inverse() * Transformation.from_frame(flange) * Transformation.from_frame(tool))
    gap = robot.point.distance_to_point(file.point)
    turn = 2 * math.degrees(math.acos(min(1.0, abs(sum(a * b for a, b in zip(robot.quaternion, file.quaternion))))))
    print(f"{name} in {wobj['name']}: tip now at x {robot.point.x:.1f}  y {robot.point.y:.1f}  z {robot.point.z:.1f}; robot vs settings.json {gap:.2f} mm, {turn:.2f} deg")
    if gap > STORED_TOLERANCE or turn > STORED_TOLERANCE:
        raise SystemExit(f"{name} or {wobj['name']} on the robot differs from data/settings.json: copy the robot's numbers into the file (the robot is the master)")
