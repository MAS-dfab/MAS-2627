# region ===== IMPORTS =====
import os
import sys
import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc

# endregion

# region ===== PATH SAND_OPERATION =====
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from G6_sand_operation import Sequence, load_tcps

# Reads data/out_operations.json (made by design.gh) and sends it to the robot with compas_urc
# https://github.com/MAS-dfab/compas_urc  (pip install git+https://github.com/MAS-dfab/compas_urc.git)
# Units: mm, mm/s

# endregion

# region ===== JSON FILES LOCATIONS =====
HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "G6_config.json")
STAGES = [
    "level",          # 1
    "vent",           # 2
    "stamp",          # 3
    "mouth_stamp",    # 4
    "rib_y_plus",     # 5
    "rib_y_minus",    # 6
    "rib_x_a",        # 7
    "rib_x_b",        # 8
]
STAGE = "rib_x_b"
OPERATIONS_FILE = os.path.join(HERE, "data", "G6_out_operation_{}.json".format(STAGE))

# endregion

# region ===== PARAMETERS =====
ACCEL = 100.0   # mm/s2
# Start pose (degrees, from the teach pendant): elbow up, wrist above the hub. Set to None to skip.
START_JOINTS = {
    "rib_y_minus": [-266.83, -55.74, 58.43, -14.52, -41.13, 229.88],
    "rib_y_plus":  [-252.70, -60.97, 87.77, -27.12, 108.04, 236.13],
    "rib_x_b": [-244.23, -56.3, 81.20, -26.23, -153.49, 207.45],
    "rib_x_a": [-265.55, -61.43, 90.23, -31.78, 5.10, 210.72],
}
JOINT_SPEED = 0.3   # rad/s  (~17 deg/s, calm)
JOINT_ACCEL = 0.5   # rad/s2
# endregion

# region ===== DEFINITIONS / HELPERS =====
def load_config():
    return json_load(CONFIG_FILE)

def load_sequence():
    return Sequence.from_dict(json_load(OPERATIONS_FILE))

def wobj_to_robot_base(frame, wobj):
    # from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

# endregion

# region ===== MAIN =====
def main():
    config = load_config()
    wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    load_tcps(CONFIG_FILE)           # each operation class gets its TCP from config.json
    sequence = load_sequence()       # safe heights are already in the frames (above() in each operation)
    print(config["group"], STAGE, sequence)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        tool = None
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        start = START_JOINTS.get(STAGE)
        if start is not None:
            ur.send(urc.MoveToJoints([math.radians(q) for q in start], JOINT_SPEED, JOINT_ACCEL))
            print("going to start pose", STAGE)
        for operation in sequence.operations:
            if operation.TCP != tool:   # the tool changes between compaction and excavation: set its TCP first
                tool = operation.TCP
                ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))
            for frame, speed, blend in zip(operation.get_frames(), operation.get_speeds(), operation.get_blends()):
                ur.send(urc.MoveToFrame(wobj_to_robot_base(frame, wobj), speed, ACCEL, blend, urc.Motion.LINEAR))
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

# endregion

# region ===== CALL MAIN =====
if __name__ == "__main__":
    main()

# endregion