import json
from pathlib import Path
import compas_rrc as rrc


def pick_up_stick(abb, speed=None, *, restore_tool=None):
    """Run the taught pickup from a validated starting pose.

    Assumes no active external axes/offsets, as in the source routine.
    speed=None uses the recorded TCP speed (100 mm/s).
    restore_tool optionally reselects the tool for subsequent frame moves.
    """
    path = Path(__file__).resolve().parent / "data" / "pickup_targets.json"
    steps = json.loads(path.read_text())

    # Prepare all instructions before sending anything to the robot.
    commands = []
    for step in steps:
        kind = step["type"]
        if kind == "joint":
            if (len(step["joints"]) != 6 or
                    step["external_axes"] != [9e9] * 6 or
                    step["zone"] != "fine" or
                    step["tool"] != "t_MAS_testpoint"):
                raise ValueError(f"Unsupported motion at step {step['number']}")
            commands.append(rrc.MoveToJoints(
                step["joints"], step["external_axes"],
                step["speed"] if speed is None else speed,
                rrc.Zone.FINE, feedback_level=rrc.FeedbackLevel.DONE
            ))
        elif kind == "do":
            commands.append(rrc.SetDigital(step["signal"], step["value"]))
        elif kind == "wait":
            commands.append(rrc.WaitTime(step["seconds"]))
        else:
            raise ValueError(f"Unknown step type: {kind}")

    abb.send_and_wait(rrc.SetTool("t_MAS_testpoint"))
    for step, command in zip(steps, commands):
        print(f"Pickup step {step['number']}: {step['type']}", flush=True)
        abb.send_and_wait(command)

    if restore_tool is not None:
        abb.send_and_wait(rrc.SetTool(restore_tool))
