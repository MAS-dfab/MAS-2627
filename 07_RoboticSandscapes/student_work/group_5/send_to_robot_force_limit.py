import os
import sys

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from sand_operation import Sequence, load_tcps

# Reads data/out_operations.json (made by design.gh) and sends it to the robot with compas_urc
# https://github.com/MAS-dfab/compas_urc  (pip install git+https://github.com/MAS-dfab/compas_urc.git)
# Units: mm, mm/s

HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "config.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations.json")

ACCEL = 100.0   # mm/s2
PUSH_TIME = 3          # s, how long each push lasts
FORCE_SPEED_LIMIT = 10.0  # mm/s, max speed down while pushing


def load_config():
    return json_load(CONFIG_FILE)

def load_sequence():
    return Sequence.from_dict(json_load(OPERATIONS_FILE))

def wobj_to_robot_base(frame, wobj):
    # same idea as rhino_to_robotbase in 04_RoboticBricks: from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

def main():
    config = load_config()
    wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    load_tcps(CONFIG_FILE)        # each operation class gets its TCP from config.json
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    print(config["group"], sequence)
    
    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        tool = None
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        for operation in sequence.operations:
            if operation.TCP != tool:   # the tool changes between compaction and excavation: set its TCP first
                tool = operation.TCP
                ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))
            if operation.force_limit is None:
                for frame in operation.get_frames():
                    ur.send(urc.MoveToFrame(wobj_to_robot_base(frame, wobj), operation.speed, ACCEL, operation.BL_R, urc.Motion.LINEAR))
            else:
                above = wobj_to_robot_base(operation.above(operation.frame), wobj)
                ur.send(urc.MoveToFrame(above, operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
                ur.send(urc.ZeroForceSensor())
                task_frame = Frame(above.point, [1, 0, 0], [0, 1, 0])
                ur.send(urc.ForceMode(task_frame, "z", -operation.force_limit, FORCE_SPEED_LIMIT))
                ur.send(urc.WaitTime(PUSH_TIME))
                ur.send(urc.EndForceMode())
                ur.send(urc.MoveToFrame(above, operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
            last_ids.append(ur.counter)

        while True:
            # print feedack on what percentage of the sequence is done, and which operation is currently executing
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                done = sum(1 for last_id in last_ids if last_id <= ur.executed)  # operations finished
                current = sequence.operations[min(done, len(sequence) - 1)]
                print("{:.1f}%  operation {} of {}: {}".format(100.0 * ur.executed / ur.counter, done + 1, len(sequence), current.__class__.__name__))
        print("all {} operations done".format(len(sequence)))
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()
