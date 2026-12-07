import os
import sys

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from sand_operation import Sequence, Deposit_point, Deposit_curve, load_tcps

# Reads data/out_operations.json (made by design.gh) and sends it to the robot with compas_urc
# https://github.com/MAS-dfab/compas_urc  (pip install git+https://github.com/MAS-dfab/compas_urc.git)
# Units: mm, mm/s

HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "config.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations.json")

ACCEL = 200.0   # mm/s2


def load_config():
    return json_load(CONFIG_FILE)

def load_sequence():
    return Sequence.from_dict(json_load(OPERATIONS_FILE))

def wobj_to_robot_base(frame, wobj):
    # same idea as rhino_to_robotbase in 04_RoboticBricks: from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

def run_tool_program(ur, config, file_name):
    # plays one converted pendant program, e.g. "tool_programs/pick_shovel.json"
    steps = json_load(os.path.join(HERE, file_name))
    for step in steps:
        if "move" in step:
            ur.send(urc.MoveToJoints(step["q"], step["speed"], step["accel"]))
        elif "wait" in step:
            ur.send(urc.WaitTime(step["wait"]))
        elif "io" in step:
            ur.send(urc.SetDigital(config["io"]["clamp"], step["value"]))   # on = clamp closed 

def main():
    config = load_config()
    wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    load_tcps(CONFIG_FILE)        # each operation class gets its TCP from config.json
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    print(config["group"], sequence)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        tool = None   # the gripper starts empty
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        for operation in sequence.operations:
            needed = config["tcp"][operation.__class__.__name__]["tool"]   # "shovel" or "dispenser"
            if needed != tool:
                if tool is not None:
                    run_tool_program(ur, config, config["tool_programs"][tool]["drop"])   # put the old tool back
                run_tool_program(ur, config, config["tool_programs"][needed]["get"])     # pick up the new one
                tool = needed

            ur.send(urc.SetTool(urc.Tool(operation.TCP, name=operation.__class__.__name__)))

            frames = operation.get_frames()

            for n, frame in enumerate(frames):
                ur.send(urc.MoveToFrame(wobj_to_robot_base(frame, wobj), operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))

                if isinstance(operation, Deposit_point):
                    ur.send(urc.SetDigital(config["io"]["auger"], True))    # auger on
                    ur.send(urc.WaitTime(operation.time))                    # for `time` seconds
                    ur.send(urc.SetDigital(config["io"]["auger"], False))   # auger off

                elif isinstance(operation, Deposit_curve):
                    if n == 1:                                               # reached the first point of the string
                        ur.send(urc.SetDigital(config["io"]["auger"], True))
                    if n == len(frames) - 2:                                 # reached the last point of the string
                        ur.send(urc.SetDigital(config["io"]["auger"], False))
            last_ids.append(ur.counter)

        if tool is not None:
            run_tool_program(ur, config, config["tool_programs"][tool]["drop"])   # empty gripper at the end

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
        ur.abort(digital_outputs={config["io"]["auger"]: False})
        print("aborted")


if __name__ == "__main__":
    main()
