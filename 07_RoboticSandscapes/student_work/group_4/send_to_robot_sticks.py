import os
import sys

from compas.data import json_load
from compas.geometry import Frame, Vector
from compas.geometry import Point
from compas.geometry import Transformation

import compas_rrc as rrc

DRY_RUN = False  # if True, don't actually send to robot, just print the frames
sys.path.insert(0, os.path.dirname(__file__))

from sand_operation import Sequence, load_tcps
from pickup import pick_up_stick, put_stick

# Reads data/out_sticks_operations.json (made by design.gh) and sends it to the robot with compas_rrc
# https://github.com/compas-rrc/compas_rrc  (pip install git+https://github.com/compas-rrc/compas_rrc)
# Units: mm, mm/s

HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "config.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_sticks_operations.json") 

ACCEL = 100.0   # mm/s2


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
    # wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    load_tcps(CONFIG_FILE)        # each operation class gets its TCP from config.json
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    print(config["group"], sequence)

    if not DRY_RUN:
        # Create Ros Client
        ros = rrc.RosClient()
        ros.run()

        # Create ABB Client
        abb = rrc.AbbClient(ros, '/rob1')
        print('Connected.')

        abb.send_and_wait(rrc.SetTool("t_MAS_presser"))
        print("tooled")
        abb.send_and_wait(rrc.SetWorkObject("ob_MAS_sandbox"))
        print("worked")


    try:
        # tool = None
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        if not DRY_RUN:
            abb.send_and_wait(rrc.MoveToJoints([0, 0, 0, 0, 0, 0], [], 100, rrc.Zone.Z200))
        # Option A: every operation in out_operations.json is one stick: pick one up, place it at operation.frame
        for i, operation in enumerate(sequence.operations):
            if not DRY_RUN:
                pick_up_stick(abb) 
                # move up to safe height, and press to the frame from operation
                put_stick(abb, operation.frame, safe_height=operation.safe_height)

        # # Shovel operations (original): move through every frame of every operation
        # for operation in sequence.operations:
        #     print(len(operation.get_frames()), "frames for", operation)
        #     for frame in operation.get_frames():
        #         if not DRY_RUN:
        #             abb.send(rrc.MoveToFrame(frame, 50, rrc.Zone.FINE, rrc.Motion.LINEAR))
        #             last_ids.append(abb.counter)
        if not DRY_RUN:
            abb.send_and_wait(rrc.MoveToJoints([0, 0, 0, 0, 0, 0], [], 100, rrc.Zone.Z200))


        # while True:
        #     # print feedack on what percentage of the sequence is done, and which operation is currently executing
        #     try:
        #         ur.wait_all(timeout=1.0)
        #         break
        #     except urc.TimeoutException:
        #         done = sum(1 for last_id in last_ids if last_id <= ur.executed)  # operations finished
        #         current = sequence.operations[min(done, len(sequence) - 1)]
        #         print("{:.1f}%  operation {} of {}: {}".format(100.0 * ur.executed / ur.counter, done + 1, len(sequence), current.__class__.__name__))
        # print("all {} operations done".format(len(sequence)))
        # ur.close()
    except KeyboardInterrupt:
        if not DRY_RUN:
            abb.send_and_wait(rrc.Stop())
        print("aborted")


if __name__ == "__main__":
    main()
    print("finished!!!")
