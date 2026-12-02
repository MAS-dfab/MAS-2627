import math
import os
import sys

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_rrc as rrc
import roslibpy

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(GROUP, "..", "..", "src"))

from sand_operation import OPERATIONS, Sequence, load_tcps

# Reads ../data/out_operations.json (made by design.gh) and sends it to the GoFa with compas_rrc
# Same steps as ../send_to_robot.py, which does this for a UR robot with compas_urc
# Units: mm, mm/s, degrees

CONFIG_FILE = os.path.join(HERE, "config.json")             # ABB settings
TCP_FILE = os.path.join(GROUP, "config.json")               # TCPs, the same file design.gh uses
OPERATIONS_FILE = os.path.join(GROUP, "data", "out_operations.json")

ACCEL = 30          # %, of the robot's maximum (RRC uses %, not mm/s2)
MAX_SPEED = 100     # mm/s, the robot never goes faster than this
ROTATION_SPEED = 20 # degrees/s, RRC alone would allow 500


def load_config():
    load_tcps(TCP_FILE)  # each operation class gets its TCP
    return json_load(CONFIG_FILE)

def load_sequence():
    sequence = Sequence.from_dict(json_load(OPERATIONS_FILE))
    if not sequence.operations:
        raise SystemExit("out_operations.json has no operations")
    if any(operation.force_limit is not None for operation in sequence.operations):
        raise SystemExit("force_limit is set, but this script only controls position, not force")
    return sequence

def get_wobj(config):
    wobj = config["wobj"]
    return Frame.from_points(Point(*wobj["origin"]), Point(*wobj["xaxis"]), Point(*wobj["xypoint"]))

def get_tool(config):
    return OPERATIONS[config["tool"]["tcp"]].TCP

def wobj_to_robot_base(frame, wobj):
    # from the sand-box frame to the robot base frame
    return frame.transformed(Transformation.from_frame_to_frame(Frame.worldXY(), wobj))

def tcp_to_tool(operation, frame, tool):
    # The controller only knows one tool. Find the flange pose that puts this operation's TCP on the frame,
    # then return where the controller's tool is at that flange pose.
    flange = operation.flange_transformation(frame)
    return Frame.from_transformation(flange * Transformation.from_frame(tool))

def get_targets(operation, wobj, tool):
    return [tcp_to_tool(operation, wobj_to_robot_base(frame, wobj), tool) for frame in operation.get_frames()]

def limited_speed(start, end, speed):
    # RRC only takes a travel speed, so slow the travel down until the rotation is slow enough too
    distance = start.point.distance_to_point(end.point)
    dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
    angle = 2 * math.degrees(math.acos(min(1.0, dot)))
    time = max(distance / speed, angle / ROTATION_SPEED)
    if distance < 0.01:
        return speed
    return max(0.1, distance / time)

def same_frame(a, b):
    axes = list(zip(list(a.xaxis) + list(a.yaxis), list(b.xaxis) + list(b.yaxis)))
    return a.point.distance_to_point(b.point) < 0.1 and all(abs(u - v) < 0.001 for u, v in axes)

def read_back(abb, instruction, count):
    # feedback level 10001 = the controller replies with the numbers stored under that name
    try:
        reply = abb.send_and_wait(rrc.Debug(instruction), timeout=10)
    except rrc.TimeoutException:
        raise SystemExit("no reply from the controller: is RRC running, and is MAS_Sand_Scoop.modx loaded?")
    if reply["feedback"].startswith("Done FError"):
        raise SystemExit("the controller reported an error: {}".format(reply["feedback"]))
    values = reply["float_values"]
    return [Frame.from_quaternion(values[i + 3:i + 7], point=values[i:i + 3]) for i in range(0, 7 * count, 7)]

def check_controller(abb, config, wobj, tool):
    # the tool and work object stored on the controller must match config.json
    stored_tool = read_back(abb, rrc.SetTool(config["tool"]["name"], feedback_level=10001), 1)[0]
    user_frame, object_frame = read_back(abb, rrc.SetWorkObject(config["wobj"]["name"], feedback_level=10001), 2)
    stored_wobj = Frame.from_transformation(Transformation.from_frame(user_frame) * Transformation.from_frame(object_frame))
    for name, stored, expected in ((config["tool"]["name"], stored_tool, tool), (config["wobj"]["name"], stored_wobj, wobj)):
        if not same_frame(stored, expected):
            raise SystemExit("{} on the controller is {}\nbut the config says {}\nRun make_rapid.py and load MAS_Sand_Scoop.modx".format(name, stored, expected))

def check_robot(ros, config):
    # asks Docker which robot it is connected to, so the choice is made in one place: docker-compose.yml
    ip = roslibpy.Param(ros, config["namespace"] + "/robot_ip_address").get(timeout=10)
    names = [name for name, robot_ip in config["robots"].items() if robot_ip == ip]
    if not names:
        raise SystemExit("Docker points at {}, which is not in config.json".format(ip))
    print("robot: {} ({})".format(names[0].upper(), ip))
    if names[0] != "virtual":
        if not config["measured"]:
            raise SystemExit("\"measured\" is false in config.json: measure the real setup first")
        if input("This moves the REAL robot. Type real to continue: ").strip() != "real":
            raise SystemExit("cancelled")

def wait_all(futures, print_progress):
    # wait in 1 s steps, so Ctrl+C works and the progress is printed
    for future in futures:
        while True:
            try:
                future.result(timeout=1.0)
                break
            except rrc.TimeoutException:
                print_progress()

def main():
    config = load_config()
    if not config["home_joints"] or len(config["home_joints"]) != 6:
        raise SystemExit("fill in the six home_joints in config.json first")
    wobj = get_wobj(config)
    tool = get_tool(config)
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    print(sequence)

    ros = rrc.RosClient()
    try:
        ros.run()
        check_robot(ros, config)
        abb = rrc.AbbClient(ros, config["namespace"])
        check_controller(abb, config, wobj, tool)
        abb.send(rrc.SetWorkObject("wobj0"))   # the frames are sent in robot base coordinates
        abb.send(rrc.SetAcceleration(ACCEL, ACCEL))
        abb.send(rrc.SetMaxSpeed(100, MAX_SPEED))

        def go_home():
            move = rrc.MoveToJoints(config["home_joints"], [], config["home_speed"], rrc.Zone.FINE, feedback_level=rrc.FeedbackLevel.DONE)
            wait_all([abb.send(move)], lambda: print("moving home"))

        go_home()
        total = len(sequence.get_frames())
        executed = 0
        previous = None
        # One operation is sent at a time: after Ctrl+C the robot only finishes the operation it already has
        for number, operation in enumerate(sequence.operations, 1):
            futures = []
            for target in get_targets(operation, wobj, tool):
                if previous is None:  # from home to the first frame
                    speed, motion = config["home_speed"], rrc.Motion.JOINT
                else:
                    speed, motion = limited_speed(previous, target, operation.speed), rrc.Motion.LINEAR
                futures.append(abb.send(rrc.MoveToFrame(target, speed, rrc.Zone.FINE, motion, feedback_level=rrc.FeedbackLevel.DONE)))
                previous = target

            def print_progress():
                done = executed + sum(1 for future in futures if future.done)
                print("{:.1f}%  operation {} of {}: {}".format(100.0 * done / total, number, len(sequence), operation.__class__.__name__))

            wait_all(futures, print_progress)
            executed += len(futures)

        go_home()
        print("all {} operations done".format(len(sequence)))
    except KeyboardInterrupt:
        print("stopped sending. The robot still finishes the operation (or home move) it already has.")
        print("To stop it now, use the FlexPendant or the emergency stop.")
    finally:
        ros.close()
        ros.terminate()


if __name__ == "__main__":
    main()
