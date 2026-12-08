import math
import os

from compas.data import json_load
from compas.geometry import Frame, Transformation, Vector

import compas_rrc as rrc

# Simple move in the air, from wherever the robot is now: lift, tilt around the tip, tilt back, go back down.
# Runs once for each tcp in air_test in ../data/settings.json. The tool values come from tcps in the same file
# The robot itself only uses tool0 and wobj0.

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(HERE)
DATA = os.path.join(GROUP, "data")
CONFIG = json_load(os.path.join(DATA, "settings.json"))
SETTINGS = CONFIG["air_test"]
TCPS = CONFIG["tcps"]

RRC_TURN_SPEED = 500    # degrees/s, fixed in RRC on robot


def load_frame(entry):
    return Frame.from_quaternion(entry["quaternion"], point=entry["point"])

def get_tip(flange, tool):
    return Frame.from_transformation(Transformation.from_frame(flange) * Transformation.from_frame(tool))

def get_flange(tip, tool):
    return Frame.from_transformation(Transformation.from_frame(tip) * Transformation.from_frame(tool).inverted())

def get_speed(start, end):
    speed, turn_speed = SETTINGS["speed"], SETTINGS["turn_speed"]
    distance = start.point.distance_to_point(end.point)
    dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
    turn_time = 2 * math.degrees(math.acos(min(1.0, dot))) / turn_speed
    if turn_time < 0.01 or distance / speed >= turn_time:
        return speed, 100
    if distance < 0.1:
        return speed, 100.0 * turn_speed / RRC_TURN_SPEED
    return max(0.1, distance / turn_time), 100

def get_moves(start):
    lifted = start.translated(Vector(0, 0, SETTINGS["lift"]))
    tilted = lifted.rotated(math.radians(SETTINGS["tilt"]), lifted.yaxis, lifted.point)
    return [("lift", lifted), ("tilt, the tip should stay still", tilted), ("tilt back", lifted), ("back to the start", start)]

def get_tool(tcp):
    entry = TCPS.get(tcp)
    if entry is None or entry["point"] is None:
        raise SystemExit(f"{tcp} has no tool data in settings.json")
    return load_frame(entry)

def show(name, frame):
    print(f"{name}: " + "  ".join(f"{axis} {value:.1f}" for axis, value in zip("xyz", frame.point)))

def run(abb, name, wobj):
    tool = get_tool(name)
    flange = first = abb.send_and_wait(rrc.GetFrame(), timeout=10)

    start = get_tip(flange, tool)
    print(f"\n{name}")
    show("flange, robot base", flange)
    show("tip, robot base", start)
    show("tip, from the sand box corner", Frame.from_transformation(Transformation.from_frame(wobj).inverted() * Transformation.from_frame(start)))
    if start.zaxis.z > -0.9:
        raise SystemExit("the tool does not point down: jog it so that it points down, then try again")

    print(f"The robot will lift {SETTINGS['lift']} mm, tilt {SETTINGS['tilt']} degrees, and come back.")
    if input(f"Is the {TCPS[name]['tool']} mounted, and the area clear? Type go: ").strip() != "go":
        raise SystemExit("cancelled")

    for step, tip in get_moves(start):
        target = get_flange(tip, tool)
        speed, override = get_speed(flange, target)
        abb.send(rrc.SetMaxSpeed(override, SETTINGS["max_speed"]))
        print(step)
        abb.send_and_wait(rrc.MoveToFrame(target, speed, rrc.Zone.FINE, rrc.Motion.LINEAR, rrc.FeedbackLevel.DONE), timeout=60)
        flange = target

    end = abb.send_and_wait(rrc.GetFrame(), timeout=10)
    print(f"done, {end.point.distance_to_point(first.point):.2f} mm from where it started")


def main():
    wobj = load_frame(CONFIG["wobj"])
    mounted = None
    ros = rrc.RosClient()
    try:
        ros.run()
        abb = rrc.AbbClient(ros, "/rob1")
        print("Connected.")
        abb.send(rrc.SetTool("tool0"))          # defines default tool (robot_flange)
        abb.send(rrc.SetWorkObject("wobj0"))    # defines default workobject (robot_base)
        # if you do not set the above, it may just read the last tool and workobject
        abb.send(rrc.SetAcceleration(SETTINGS["accel"], SETTINGS["accel"]))
        for name in SETTINGS["tcps"]:
            tool = TCPS[name]["tool"]
            if mounted not in (None, tool):
                input(f"\nSwap the {mounted} for the {tool}, step away, then press Enter: ")
            mounted = tool
            run(abb, name, wobj)
    except KeyboardInterrupt:
        print("stopped sending: the robot still finishes the move it already has. Use the emergency stop for an immediate stop")
    except rrc.TimeoutException:
        print("no reply from the robot: is RRC running, and did the robot stop?")
    finally:
        ros.close()
        ros.terminate()


if __name__ == "__main__":
    main()
