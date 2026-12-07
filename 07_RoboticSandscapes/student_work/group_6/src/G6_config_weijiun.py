import json
import os
import re

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector

# Reads group_6/G6_config.json for my scripts and GH components (the file is shared: only read here, never written).
# A "_note" written with triple quotes is not valid JSON, so it is turned into a normal one-line string first.

GROUP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(GROUP_DIR, "G6_config.json")


def load_config(path=CONFIG_FILE):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    # """ ... """ -> "..." on one line
    text = re.sub(r'"""(.*?)"""', lambda m: json.dumps(" ".join(m.group(1).split())), text, flags=re.S)
    return json.loads(text)


def wobj_frame(config):
    # box frame in robot base coordinates, same as Frame.from_points in G6_send_to_robot.py
    w = config["wobj"]
    return Frame.from_points(Point(*w["origin"]), Point(*w["xaxis"]), Point(*w["xypoint"]))


def set_tcps(config, operations):
    # same as load_tcps in sand_operation.py, but from the config dict: each operation class gets its TCP
    # classes without a TCP in the config (Orbit, cone tool) keep their own
    for name, operation_class in operations.items():
        if name not in config["tcp"]:
            continue
        tcp = config["tcp"][name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
