import os

from send_to_robot import HERE, get_tool, get_wobj, load_config

# Writes MAS_Sand_Scoop.modx from config.json, so RobotStudio and the robot use the same tool and work object as Python

RAPID_FILE = os.path.join(HERE, "MAS_Sand_Scoop.modx")

TEMPLATE = """MODULE MAS_Sand_Scoop
    ! Made by make_rapid.py from config.json. Do not edit by hand.
    TASK PERS tooldata {tool_name}:=[TRUE,{tool},[{mass},{cog},[1,0,0,0],0,0,0]];
    TASK PERS wobjdata {wobj_name}:=[FALSE,TRUE,"",{wobj},[[0,0,0],[1,0,0,0]]];
ENDMODULE
"""

def rapid_list(values):
    return "[" + ",".join("{:.9g}".format(round(value, 9) + 0.0) for value in values) + "]"

def rapid_pose(frame):
    return "[{},{}]".format(rapid_list(frame.point), rapid_list(frame.quaternion))

def main():
    config = load_config()
    text = TEMPLATE.format(
        tool_name=config["tool"]["name"], tool=rapid_pose(get_tool(config)),
        mass=config["tool"]["mass"], cog=rapid_list(config["tool"]["cog"]),
        wobj_name=config["wobj"]["name"], wobj=rapid_pose(get_wobj(config)))
    with open(RAPID_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
