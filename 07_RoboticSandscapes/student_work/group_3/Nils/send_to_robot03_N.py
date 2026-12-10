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

from sand_operation03_N import Sequence

CONFIG_FILE = os.path.join(HERE, "config03_N.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations_N03.json")

ACCEL = 1000.0        # mm/s2
GRIPPER_PIN = 0       # DO0 on the UR controller (0V / 24V)
GRIPPER_WAIT = 0.4    # seconds to wait for gripper open/close actuation


def load_config():
    return json_load(CONFIG_FILE)


def load_sequence_with_tcps():
    data = json_load(OPERATIONS_FILE)
    sequence = Sequence.from_dict(data)

    for operation, op_data in zip(sequence.operations, data["operations"]):
        if "tcp" in op_data and op_data["tcp"] is not None:
            pt, xaxis, yaxis = op_data["tcp"]
            operation.TCP = Frame(Point(*pt), Vector(*xaxis), Vector(*yaxis))
        elif operation.TCP is None:
            raise ValueError(f"No TCP found in {OPERATIONS_FILE} for {operation.__class__.__name__}")

        if "io" in op_data:
            operation.io = op_data["io"]

    return sequence


def frames_equal(f1, f2, tol=1e-4):
    """Checks if two frames are identical in position and orientation."""
    if f1 is None or f2 is None:
        return False
    return (
        f1.point.distance_to_point(f2.point) <= tol
        and (f1.xaxis - f2.xaxis).length <= tol
        and (f1.yaxis - f2.yaxis).length <= tol
    )


def set_gripper_io(ur, io_state):
    """Sets DO0 (pin 0) to True (1 = closed / 24V) or False (0 = open / 0V)."""
    ur.send(urc.SetDigital(GRIPPER_PIN, bool(io_state)))
    ur.send(urc.WaitTime(GRIPPER_WAIT))


def main():
    config = load_config()
    sequence = load_sequence_with_tcps()
    print(config.get("group", "robot"), sequence)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        tool = None
        current_io = None
        last_sent_frame = None
        last_ids = []

        for operation in sequence.operations:
            if operation.TCP != tool:
                tool = operation.TCP
                ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))

            steps = operation.get_steps()
            for idx, (frame, step_speed, step_io) in enumerate(steps):
                io_will_change = (step_io is not None and step_io != current_io)
                is_last = (idx == len(steps) - 1)

                if not frames_equal(frame, last_sent_frame):
                    radius = 0.0 if (is_last or io_will_change) else 1.2
                    ur.send(urc.MoveToFrame(frame, step_speed, ACCEL, radius, urc.Motion.LINEAR))
                    last_sent_frame = frame

                if io_will_change:
                    set_gripper_io(ur, step_io)
                    current_io = step_io

            last_ids.append(ur.counter)

        print(f"Sent {ur.counter} instructions total.")
        while True:
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                done = sum(1 for last_id in last_ids if last_id <= ur.executed)
                current = sequence.operations[min(done, len(sequence) - 1)]
                print("{:.1f}% ({}/{})  operation {} of {}: {}".format(
                    100.0 * ur.executed / ur.counter,
                    ur.executed,
                    ur.counter,
                    done + 1,
                    len(sequence),
                    current.__class__.__name__
                ))
        print("all {} operations done".format(len(sequence)))
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()