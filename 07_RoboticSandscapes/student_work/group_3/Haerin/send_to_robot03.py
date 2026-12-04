"""Send the GH targets; use --check to inspect them without connecting."""
import argparse
import math
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE in sys.path:
    sys.path.remove(HERE)
sys.path.insert(0, HERE)

from compas.data import json_load
from compas.geometry import Frame, Point, Vector
import compas_urc as urc
import sand_operation03 as sand_ops

CONFIG_FILE = os.path.join(HERE, "config03.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "out_operations_test02.json")
ACCEL = 100.0  # mm/s2


def load_sequence_with_tcps():
    data = json_load(OPERATIONS_FILE)
    sequence = sand_ops.Sequence.from_dict(data)
    if not sequence.operations:
        raise ValueError("The operations file is empty.")
    if len(sequence.operations) != len(data["operations"]):
        raise ValueError("Loaded operation count differs from the JSON.")
    for index, (operation, saved) in enumerate(zip(sequence.operations, data["operations"]), 1):
        raw_yaw = float(saved.get("tool_yaw", 0.0))
        loaded_yaw = float(getattr(operation, "tool_yaw", 0.0))
        if not math.isfinite(raw_yaw) or not math.isclose(raw_yaw, loaded_yaw, abs_tol=1e-9):
            raise ValueError("Operation {} lost tool_yaw while loading. Replace the sibling sand_operation03.py.".format(index))
        if saved.get("tcp") is not None:
            pt, xaxis, yaxis = saved["tcp"]
            operation.TCP = Frame(Point(*pt), Vector(*xaxis), Vector(*yaxis))
        if operation.TCP is None:
            raise ValueError("Operation {} has no saved TCP.".format(index))
    return sequence, data


def prepare_targets(sequence):
    prepared = []
    for operation in sequence.operations:
        frames = operation.get_frames()
        if not frames:
            raise ValueError("An operation has no target frames.")
        commands = []
        for frame in frames:
            numbers = list(frame.point) + list(frame.xaxis) + list(frame.yaxis)
            if not all(math.isfinite(float(value)) for value in numbers):
                raise ValueError("A target frame contains a non-finite number.")
            commands.append(urc.MoveToFrame(frame, operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))
        prepared.append((operation, frames, commands))
    return prepared


def show_check(config, data, prepared):
    print("PYTHON:", sys.executable)
    print("SENDER:", os.path.abspath(__file__))
    print("MODULE:", os.path.abspath(sand_ops.__file__))
    print("JSON:", OPERATIONS_FILE)
    print("JSON MODIFIED:", datetime.fromtimestamp(os.path.getmtime(OPERATIONS_FILE)).isoformat(timespec="seconds"))
    print("ROBOT IP:", config["robot_ip"])
    print("OPERATIONS:", len(prepared))
    print("JSON YAW (deg):", [item.get("tool_yaw", 0.0) for item in data["operations"]])
    print("LOADED YAW (deg):", [getattr(item[0], "tool_yaw", 0.0) for item in prepared])
    operation, frames, commands = prepared[0]
    first = frames[0]
    print("FIRST TARGET XYZ (mm):", list(first.point))
    print("FIRST TARGET X AXIS:", list(first.xaxis))
    print("FIRST TARGET Y AXIS:", list(first.yaxis))
    print("FIRST TARGET ROTATION VECTOR (rad):", list(first.axis_angle_vector))
    print("FIRST COMMAND XYZ (m), RX RY RZ (rad):", commands[0].params[:6])
    print("FIRST TCP XYZ (mm):", list(operation.TCP.point))
    print("FIRST TCP X AXIS:", list(operation.TCP.xaxis))
    print("FIRST TCP Y AXIS:", list(operation.TCP.yaxis))
    print("CHECK: Target commands were prepared. This does not verify robot reachability or clearance.")


def main(check_only=False):
    config = json_load(CONFIG_FILE)
    sequence, data = load_sequence_with_tcps()
    prepared = prepare_targets(sequence)
    show_check(config, data, prepared)
    if check_only:
        print("CHECK ONLY: No robot connection or movement was requested.")
        return

    # No extra work-object transform: GH exports robot-base target frames.
    ur = urc.URClient(config["robot_ip"], frequency=125)
    try:
        ur.connect()
        tool = None
        last_ids = []
        for operation, frames, commands in prepared:
            if operation.TCP != tool:
                tool = operation.TCP
                ur.send(urc.SetTool(urc.Tool(tool, name=operation.__class__.__name__)))
            for command in commands:
                ur.send(command)
            last_ids.append(ur.counter)
        while True:
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                done = sum(1 for last_id in last_ids if last_id <= ur.executed)
                index = min(done, len(prepared) - 1)
                print("{:.1f}%  operation {} of {}: {}".format(
                    100.0 * ur.executed / ur.counter, index + 1, len(prepared),
                    prepared[index][0].__class__.__name__))
        print("all {} operations done".format(len(prepared)))
        ur.close()
    except BaseException:
        try:
            ur.abort()
        except Exception:
            pass
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Inspect saved targets without connecting to the robot")
    args = parser.parse_args()
    main(check_only=args.check)
