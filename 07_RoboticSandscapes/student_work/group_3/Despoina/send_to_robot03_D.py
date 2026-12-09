import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP_DIR = os.path.dirname(HERE)

if GROUP_DIR not in sys.path:
    sys.path.insert(0, GROUP_DIR)

from compas.data import json_load
from compas.geometry import Frame, Point, Vector
import compas_urc as urc
from sand_operation03_D import Sequence

CONFIG_FILE = os.path.join(GROUP_DIR, "config03.json")
OPERATIONS_FILE = os.path.join(HERE, "data", "rolling_texture.json")

ACCEL = 1500  # mm/s2


def load_config():
    return json_load(CONFIG_FILE)


def load_sequence_with_tcps():
    data = json_load(OPERATIONS_FILE)
    sequence = Sequence.from_dict(data)

    for operation, op_data in zip(sequence.operations, data["operations"]):
        if "tcp" in op_data and op_data["tcp"] is not None:
            pt, xaxis, yaxis = op_data["tcp"]
            operation.TCP = Frame(
                Point(*pt),
                Vector(*xaxis),
                Vector(*yaxis)
            )
        elif operation.TCP is None:
            raise ValueError(
                f"No TCP found for {operation.__class__.__name__}"
            )

    return sequence


def main():
    config = load_config()
    sequence = load_sequence_with_tcps()
    print(config.get("group", "robot"), sequence)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()

    try:
        tool = None
        last_ids = []

        for operation in sequence.operations:
            if operation.TCP != tool:
                tool = operation.TCP
                ur.send(
                    urc.SetTool(
                        urc.Tool(
                            tool,
                            name=operation.__class__.__name__
                        )
                    )
                )

            for frame in operation.get_frames():
                ur.send(
                    urc.MoveToFrame(
                        frame,
                        operation.speed,
                        ACCEL,
                        1.0,
                        urc.Motion.LINEAR
                    )
                )

            last_ids.append(ur.counter)

        while True:
            try:
                ur.wait_all(timeout=1.0)
                break

            except urc.TimeoutException:
                done = sum(
                    1 for last_id in last_ids
                    if last_id <= ur.executed
                )

                current = sequence.operations[
                    min(done, len(sequence.operations) - 1)
                ]

                print("{:.1f}% operation {} of {}: {}".format(
                    100.0 * ur.executed / ur.counter,
                    done + 1,
                    len(sequence.operations),
                    current.__class__.__name__
                ))

        print(f"All {len(sequence.operations)} operations done")

    except KeyboardInterrupt:
        ur.abort()
        print("Aborted")

    finally:
        ur.close()


if __name__ == "__main__":
    main()