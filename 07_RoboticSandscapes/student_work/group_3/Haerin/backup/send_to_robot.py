import argparse
import os
import sys

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "src"))

from sand_operation import Sequence

# Reads data/out_operations.json from design_HR.gh.
# Uses the robot's ACTIVE TCP. Does not read/apply config['tcp'] or its confirmation flag.
# All target positions AND orientations still come from the GH operation frames.
# --check performs offline checks only; normal execution sends the whole saved sequence.
# https://github.com/MAS-dfab/compas_urc  (pip install git+https://github.com/MAS-dfab/compas_urc.git)
# Units: mm, mm/s

HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "config.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations.json")

ACCEL = 100.0   # mm/s2


def load_config():
    return json_load(CONFIG_FILE)

def load_sequence():
    return Sequence.from_dict(json_load(OPERATIONS_FILE))

def wobj_to_robot_base(frame, wobj):
    # same idea as rhino_to_robotbase in 04_RoboticBricks: from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

def main(check_only=False):
    config = load_config()
    wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    # Keep the active TCP/payload configured on the robot. Never send SetTool.
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    payload=json_load(OPERATIONS_FILE)
    if 'workspace' in payload:
        from hr_workspace import check_frames
        check_frames(sequence,config['workspace'],payload['workspace']['material'])
    if not sequence.operations:
        raise ValueError("No operations saved. Save a sequence from Grasshopper first.")
    print(config["group"], sequence)
    print("TCP: keep the robot active TCP (select TCP_3 on the controller).")
    print("Position AND orientation: Grasshopper frames transformed by Work Object.")
    if check_only:
        first = wobj_to_robot_base(sequence.get_frames()[0], wobj)
        print("CHECK ONLY - no robot connection")
        print("First target in robot base (mm):", first)
        return

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        for operation in sequence.operations:
            for frame in operation.get_frames():
                ur.send(urc.MoveToFrame(wobj_to_robot_base(frame, wobj), operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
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
    except Exception:
        # Do not close normally on failure: close() could wait for pending moves.
        ur.abort()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute GH-designed frames using the robot's active TCP.")
    parser.add_argument('--check', action='store_true', help='Check saved job without connecting to the robot')
    main(check_only=parser.parse_args().check)
