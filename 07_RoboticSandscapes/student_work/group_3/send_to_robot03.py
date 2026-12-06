import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector

import compas_urc as urc

from sand_operation03_D_oilsand import Sequence

# Reads data/out_operations_test03.json (already in robot-base coordinates + with TCP)
# and sends it to the robot with compas_urc
# Units: mm, mm/s

CONFIG_FILE = os.path.join(HERE, "config03.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "operations_test03.json")

ACCEL = 100.0   # mm/s2


def load_config():
    return json_load(CONFIG_FILE)


def load_sequence_with_tcps():
    data = json_load(OPERATIONS_FILE)
    sequence = Sequence.from_dict(data)

    # Restore the TCP frame saved inside each operation dict in the JSON
    for operation, op_data in zip(sequence.operations, data["operations"]):
        if "tcp" in op_data and op_data["tcp"] is not None:
            pt, xaxis, yaxis = op_data["tcp"]
            operation.TCP = Frame(Point(*pt), Vector(*xaxis), Vector(*yaxis))
        elif operation.TCP is None:
            raise ValueError(f"No TCP found in {OPERATIONS_FILE} for {operation.__class__.__name__}")

    return sequence


def main():
    config = load_config()
    sequence = load_sequence_with_tcps()
    print(config.get("group", "robot"), sequence)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        tool = None
        last_ids = []  # sequence id of the last instruction of each operation, to show progress
        for operation in sequence.operations:
            if operation.TCP != tool:   # set or update TCP if it changes between operations
                tool = operation.TCP
                ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))
            for frame in operation.get_frames():
                # Frames are already in robot-base coordinates from Grasshopper
                ur.send(urc.MoveToFrame(frame, operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
            last_ids.append(ur.counter)

        while True:
            # print feedback on what percentage of the sequence is done, and which operation is currently executing
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                done = sum(1 for last_id in last_ids if last_id <= ur.executed)  # operations finished
                current = sequence.operations[min(done, len(sequence) - 1)]
                print("{:.1f}%  operation {} of {}: {}".format(
                    100.0 * ur.executed / ur.counter, done + 1, len(sequence), current.__class__.__name__
                ))
        print("all {} operations done".format(len(sequence)))
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()