import math
import os
import sys

from compas.data import json_load
from compas.geometry import Frame, Point, Vector, Transformation

import compas_rrc as rrc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

from sand_operation import Sequence

SETTINGS = json_load(os.path.join(HERE, "data", "settings.json"))
WOBJ = SETTINGS["wobj"]
TCPS = SETTINGS["tcps"]
ONE_MOVE = SETTINGS["one_move"] # if set at False, sends whole operation
JOINT_FIRST = SETTINGS["joint_first"] # if set at False, first move is straight line

ACCEL = SETTINGS["accel"] # % of the robot's maximum (RRC uses %, not mm/s2)
MAX_SPEED = SETTINGS["max_speed"] # mm/s
TURN_SPEED = SETTINGS["turn_speed"] # degrees/s, the tool never turns faster than this
RRC_TURN_SPEED = 500 # degrees/s, fixed in RRC on robot
TCP_LIFT = SETTINGS["tcp_lift"] # mm, extra height for changing the TCP

def load_operations():
    operations = Sequence.from_dict(json_load(os.path.join(HERE, "data", "out_operations.json"))).operations
    if not operations:
        raise SystemExit("out_operations.json has no operations")
    for operation in operations:
        if operation.force_limit is not None:
            raise SystemExit("force_limit is set, but this script cannot control force")
        if operation.__class__.__name__ not in TCPS:
            raise SystemExit(f"{operation.__class__.__name__} has no TCP: add it to data/settings.json")
    return operations

def get_tcp(operation):
    entry = TCPS[operation.__class__.__name__]
    return entry["tcp"], entry["tool"]

def print_stored(abb, instruction, name):
    # 'float_values' is a shared list of floats present within SetTool, SetWorkObject 
    values = abb.send_and_wait(rrc.Debug(instruction(name, feedback_level = 10001)), timeout = 10)["float_values"]
    frames = [
        Frame.from_quaternion(values[i+3: i+7], point = values[i:i+3])
        for i in range(0, len(values) - 6, 7)
    ]
    print(name, Frame.from_transformation(math.prod(map(Transformation.from_frame, frames), start = Transformation())))

def get_speed(start, end, speed):
    distance = start.point.distance_to_point(end.point)
    dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
    turn_time = 2 * math.degrees(math.acos(min(1.0, dot))) / TURN_SPEED
    if turn_time < 0.01 or distance / speed >= turn_time:
        return speed, 100
    if distance < 0.1:
        return speed, 100.0 * TURN_SPEED / RRC_TURN_SPEED
    return max(0.1, distance / turn_time), 100

def wait(future, show):
    while True:
        try:
            future.result(timeout = 1.0)
            return show()
        except rrc.TimeoutException:
            show()

def move_above(abb, start, frame, speed):
    target = frame.translated(Vector(0, 0, TCP_LIFT))
    speed, override = get_speed(start, target, speed)
    abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
    abb.send_and_wait(rrc.MoveToFrame(target, speed, rrc.Zone.FINE, rrc.Motion.LINEAR, rrc.FeedbackLevel.DONE), timeout = 120)
    return target

def run(abb, operations):
    tcp, (_, mounted) = None, get_tcp(operations[0])
    motion = rrc.Motion.JOINT if JOINT_FIRST else rrc.Motion.LINEAR
    done, total, futures = 0, sum(len(operation.get_frames()) for operation in operations), []
    def show():
        finished = done + sum(future.done for future in futures)
        bar = "#" * (20 * finished // total)
        print(f"\r[{bar:<20}] {100 * finished // total}%  operation {number} of {len(operations)}: {operation.__class__.__name__}   ", end="", flush=True)

    for number, operation in enumerate(operations, start = 1):
        new_tcp, tool = get_tcp(operation)
        change = tcp is not None and new_tcp != tcp
        if change:
            move_above(abb, previous, previous, operation.speed)
        if tool != mounted:
            input(f"\nSwap the {mounted} for the {tool}, step away, then press Enter: ")
            mounted = tool
        if new_tcp != tcp:
            tcp = new_tcp
            abb.send(rrc.SetTool(tcp))
            previous = abb.send_and_wait(rrc.GetFrame(), timeout = 10)
            print(f"\nTCP:{tcp}")
            if change:
                previous = move_above(abb, previous, operation.get_frames()[0], operation.speed)

        futures = []
        for frame in operation.get_frames():
            speed, override = get_speed(previous, frame, operation.speed)
            abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
            futures.append(abb.send(rrc.MoveToFrame(frame, speed, rrc.Zone.FINE, motion, rrc.FeedbackLevel.DONE)))
            if ONE_MOVE:
                wait(futures[-1], show)
            previous, motion = frame, rrc.Motion.LINEAR
        for future in futures:
            wait(future, show)
        done += len(futures)
    print(f"\nall {len(operations)} operations done")


def main():
    operations = load_operations()    # safe heights are already in the frames (above() in each operation)
    ros = rrc.RosClient()
    try:
        ros.run()
        abb = rrc.AbbClient(ros, '/rob1')
        print('Connected.')
        for name in sorted({get_tcp(op)[0] for op in operations}):
            print_stored(abb, rrc.SetTool, name)
        print_stored(abb, rrc.SetWorkObject, WOBJ)
        if input(f"Mount the {get_tcp(operations[0])[1]}. The robot will move. Check the values above, then type go:").strip() != "go":
            raise SystemExit("cancelled")
        abb.send(rrc.SetWorkObject(WOBJ))
        # sets the work object to the sandbox frame
        abb.send(rrc.SetAcceleration(ACCEL, ACCEL))
        # sets the acceleration for linear and joint moves
        run(abb, operations)
    except KeyboardInterrupt:
        print("stopped sending: the robot still finishes the moves it already has. Use the emergency stop for an immediate stop")
    except rrc.TimeoutException:
        print("no reply from the robot: is RRC running, and do all the names exist on the pendant?")
    finally:
        ros.close()
        ros.terminate()
        
if __name__ == "__main__":
    main()
