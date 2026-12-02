import os
import sys

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc
import compas_rrc as rrc


sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from sand_operation import Sequence, load_tcps

# Reads data/out_operations.json (made by design.gh) and sends it to the robot with compas_urc
# https://github.com/MAS-dfab/compas_urc  (pip install git+https://github.com/MAS-dfab/compas_urc.git)
# Units: mm, mm/s

HERE = os.path.dirname(__file__)
# CONFIG_FILE = os.path.join(HERE, "config.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations.json")

ACCEL = 100.0   # mm/s2

# def load_config():
#     return json_load(CONFIG_FILE)
def load_sequence():
    return Sequence.from_dict(json_load(OPERATIONS_FILE))

def wobj_to_robot_base(frame, wobj):
    # same idea as rhino_to_robotbase in 04_RoboticBricks: from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

def main():
    # config = load_config()
    # wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))
    # load_tcps(CONFIG_FILE)        # each operation class gets its TCP from config.json
    sequence = load_sequence()    # safe heights are already in the frames (above() in each operation)
    ros = rrc.RosClient()
    ros.run()
    abb = rrc.AbbClient(ros, '/rob1')
    print('Connected.')
    abb.send(rrc.SetWorkObject('ob_MAS_Sandbox'))
    frame = abb.send_and_wait(rrc.GetFrame())
    # ur = urc.URClient(config["robot_ip"], frequency=125)
    # ur.connect()
    try:
        tool = None
        executed = 0
        total = len(sequence.get_frames())
        # last_ids = []  # sequence id of the last instruction of each operation, to show progress
        for number, operation in enumerate(sequence.operations, start = 1):
            # ensure that the first frame of the operation is numbered as 1
            futures = []
            if operation.TCP != tool:   # the tool changes between compaction and excavation: set its TCP first
                # tool = operation.TCP
                tool = 't_MAS_Shovel'
                abb.send(rrc.SetTool(tool))
                # ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))
            for frame in operation.get_frames():
                future =abb.send(rrc.MoveToFrame(frame, operation.speed, rrc.Zone.FINE, rrc.Motion.LINEAR))
                # does 2 things; executes send function of MoveToFrame and stores return value to be used in appending to list
                futures.append(future)
                # ur.send(urc.MoveToFrame(wobj_to_robot_base(frame, wobj), operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
            # last_ids.append(executed)
            for future in futures:
                    while True:
                        try:
                            future.result(timeout=1.0)
                            break
                        except rrc.TimeoutException:
                            done = executed + sum(1 for f in futures if f.done)  # operations finished
                            print(f"{100.0 * done / total:.1f}%  operation {number} of {len(sequence.operations)}: {operation.__class__.__name__}")
            executed += len(futures)
        print(f"all {len(sequence.operations)} operations done")
        # ur.close()
    except KeyboardInterrupt:
        print("aborted")
    finally:
        ros.close()


if __name__ == "__main__":
    main()
