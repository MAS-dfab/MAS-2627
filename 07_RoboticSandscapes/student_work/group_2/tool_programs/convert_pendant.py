import gzip
import json
import sys
import xml.etree.ElementTree as ET

# Converts a program saved on the UR pendant (.urp) into a JSON list of steps for send_to_robot.py
# Usage (from the tool_programs folder): python convert_pendant.py get_tool/get_tool.urp pick_shovel.json
#
# A .urp file is gzip-compressed XML. The program lines are read in order:
#   Move/Waypoint -> {"move": "joint", "name": ..., "q": [6 joint values, rad], "speed": rad/s, "accel": rad/s2}
#   Set           -> {"io": 0, "kind": "configurable" | "standard" | "tool", "value": true/false}
#   Wait          -> {"wait": seconds}
# Anything else (Halt, loops, ifs, ...) is skipped and listed at the end, so you can check nothing is missing.

KINDS = {"config_out": "configurable", "digital_out": "standard", "tool_out": "tool"}


def read_steps(urp_path):
    root = ET.fromstring(gzip.open(urp_path).read())
    program = root.find("children/MainProgram/children")

    steps = []
    skipped = []
    pin_names = {}  # later Set nodes point back to the first one's pin, so remember it

    def walk(element, move=None):
        for node in element:
            if node.tag == "Move":
                if node.get("motionType") != "MoveJ":
                    raise ValueError("only MoveJ is supported, found " + node.get("motionType"))
                walk(node.find("children"), move=node)
            elif node.tag == "Waypoint":
                angles = node.find("position/JointAngles").get("angles")
                steps.append({
                    "move": "joint",
                    "name": node.get("name"),
                    "q": [float(a) for a in angles.split(",")],
                    "speed": float(move.get("speed")),
                    "accel": float(move.get("acceleration")),
                })
            elif node.tag == "Set" and node.get("type") == "DigitalOutput":
                pin = node.find("pin")
                name = pin.get("referencedName") or pin_names.get("last")
                pin_names["last"] = name
                kind, number = name.rstrip("]").split("[")  # "config_out[0]" -> "config_out", "0"
                steps.append({"io": int(number), "kind": KINDS[kind], "value": node.findtext("digitalValue") == "1"})
            elif node.tag == "Wait" and node.get("type") == "Sleep":
                steps.append({"wait": float(node.findtext("waitTime"))})
            elif node.tag in ("feature", "children"):
                continue
            else:
                skipped.append(node.tag)

    walk(program)
    return steps, skipped


def convert(urp_path, json_path):
    steps, skipped = read_steps(urp_path)
    with open(json_path, "w") as f:
        json.dump(steps, f, indent=2)
    print("{} -> {}: {} steps".format(urp_path, json_path, len(steps)))
    for step in steps:
        if "move" in step:
            print("   move  {:<14} speed {:.2f} rad/s".format(step["name"], step["speed"]))
        elif "io" in step:
            print("   {} output {} = {}".format(step["kind"], step["io"], step["value"]))
        else:
            print("   wait  {} s".format(step["wait"]))
    if skipped:
        print("   skipped:", ", ".join(skipped))


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
