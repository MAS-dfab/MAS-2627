import json
import math
import os
import re

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Rotation
from compas.geometry import Transformation
from compas.geometry import Vector

# Setup for my scripts and GH components: the shared config (wobj, TCPs) and the tool heads.
# (Merged 2026-12-07 from G6_config_weijiun.py and G6_tools_weijiun.py.)

# region ===== CONFIG =====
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

# endregion

# region ===== TOOLS =====
# All tool heads, by index = order of the meshes in the GH parameter "all_tool_mesh" (shovel = 0).
# Pick the index in GH with the value list "tool_index". save in SandOperations writes it to data/G6_tool_weijiun.json,
# G6_104_send_test_weijiun.py reads it from there, so GH and the robot always use the same tool.
# New tool: add its mesh at the end of all_tool_mesh, one ToolHead at the end of ALL_TOOL_MESH, one item in tool_index.

TOOL_FILE = os.path.join(GROUP_DIR, "data", "G6_tool_weijiun.json")

# the meshes in all_tool_mesh stand in a row in Rhino: flange centre of mesh k at x = ROW_X + ROW_STEP * k, y = ROW_Y, z = 0,
# tool along +z (down when mounted). Checked on the spiral (= mesh 1 in all_tool_mesh, GH/G6_design_weijiun.ghx) and the shovel (= tools/shovel_tool.obj).
ROW_X = -73.795 - 160.0   # mm, index 0 would be here; the shovel (index 0) stands at the end of the row instead
ROW_STEP = 160.0
ROW_Y = -446.085

# TCP depth: lowest point of the mesh (largest z in flange coordinates) + SHOVEL_OFFSET.
# SHOVEL_OFFSET = shovel TCP z in G6_config.json (126.1) - lowest point of the shovel mesh (126.1)
SHOVEL_OFFSET = 126.1 - 126.1


class ToolHead:
    """One tool head on the flange.
        Attributes:
            name: str, shown in GH and printed by the send script
            origin: list of 3 floats, flange centre of its mesh in all_tool_mesh (Rhino coordinates)
            xaxis: list of 3 floats, direction in Rhino of the flange x-axis (the shovel mesh is turned 90 deg in Rhino)
            tcp: Frame or None, TCP in flange coordinates for every operation; None = each operation its own TCP from G6_config.json
            turn: float, degrees, the TCP (and the mesh in the sim) turned about the flange z-axis
            mount: float, degrees, only the mesh turned about the flange z-axis, so the preview matches how the real
                tool sits on the flange (+ = counterclockwise seen from the tool side); the path does not change
    """
    def __init__(self, name, origin, tcp=None, turn=0.0, xaxis=(1, 0, 0), mount=0.0):
        self.name = name
        self.origin = origin
        self.xaxis = xaxis
        self.tcp = tcp
        self.turn = turn
        self.mount = mount

    def __str__(self):
        return f"{self.name} (TCP {'from G6_config.json' if self.tcp is None else list(self.tcp.point)}, turned {self.turn:.0f} deg)"

    def to_flange(self, extra_mount=0.0):
        # moves its mesh from all_tool_mesh to flange coordinates (flange centre at the origin, tool along +z),
        # then turns it by mount (+ extra_mount, the GH test slider) about the flange z-axis
        yaxis = [-self.xaxis[1], self.xaxis[0], 0]
        to_flange = Transformation.from_frame_to_frame(Frame(self.origin, self.xaxis, yaxis), Frame.worldXY())
        mount = Rotation.from_axis_and_angle([0, 0, 1], math.radians(self.mount + extra_mount))
        return mount * to_flange

    def set_tcps(self, operations, a6=0.0):
        # a tool with one TCP gives it to every operation class; the shovel (tcp None) keeps the ones from G6_config.json
        # a6: degrees, every TCP spun about the tool axis (call once, right after set_tcps from the config)
        for operation_class in operations.values():
            if self.tcp is not None:
                operation_class.TCP = self.tcp
            elif operation_class.TCP is None and "Compaction" in operations:
                operation_class.TCP = operations["Compaction"].TCP   # shovel: classes without a TCP in the config (Insert) use the Compaction TCP
        for operation_class in operations.values():
            if operation_class.TCP is not None:
                operation_class.TCP = spin(operation_class.TCP, a6)


def spin(tcp, a6):
    # the TCP turned about the flange z-axis (the tool axis), through the TCP point.
    # The robot puts the TCP on the same frame, so the tool turns by a6 about its own axis on the spot (A6 only, path the same).
    return tcp.rotated(math.radians(-a6), [0, 0, 1], tcp.point)


# mount of the tools in the row: their flange adapter has the same locating notch as the shovel's;
# fitting the adapter of the row meshes onto the shovel adapter as the sim (= real, checked) places it gives 90 deg
ROW_MOUNT = 90.0


def row_tool(name, k, depth, mount=ROW_MOUNT):
    # tool k of the row in Rhino, TCP right under the flange centre at the lowest point of the mesh, not turned
    return ToolHead(name, [ROW_X + ROW_STEP * k, ROW_Y, 0.0], Frame([0, 0, depth + SHOVEL_OFFSET], [1, 0, 0], [0, 1, 0]), mount=mount)


ALL_TOOL_MESH = [
    ToolHead("shovel", [2325.9, -446.4, 0.0], None, 180.0, (0, 1, 0)),  # 0: TCPs from G6_config.json, mounted turned 180 deg; origin fitted to tools/shovel_tool.obj
    row_tool("roller_1", 1, 88.0),
    row_tool("roller_2", 2, 130.0),
    row_tool("roller_3", 3, 130.0),
    row_tool("base_4", 4, 119.0),
    row_tool("tool_5", 5, 68.0),
    row_tool("roller_6", 6, 68.0),
    row_tool("tool_7", 7, 130.0),
    row_tool("spiral", 8, 130.0),        # TCP Sand_01 measured on the pendant: [-0.34, -1.92, 131.08]
    row_tool("tool_9", 9, 68.0),
    row_tool("part_10", 10, 22.0, 0.0),       # no adapter; part only, centred on z = 0 (not hanging from the flange)
    row_tool("tool_11", 11, 68.0),
    row_tool("tool_12", 12, 85.0),
    row_tool("part_13", 13, 22.0, 0.0),       # no adapter; part only, centred on z = 0
    row_tool("part_14", 14, 21.25, 0.0),      # no adapter; part only, centred on z = 0
    row_tool("extension_base_15", 15, 12.0, 0.0),  # no adapter; part only, centred on z = 0
    # 16: hook 40 + 40 (dia 10-8-4, round tip) on the quick-change dock, printed 2026-12-03
    # (mesh = tools/print/G6_hooktool_40x40_d10_weijiun_20261203-1546.stl + the dock from GH QuickChange, one place after the shovel).
    # TCP at the far point of the round tip, z-axis = tip direction (flange -x), x-axis = -flange z,
    # so Insert / Hook with tilt 30 put the tip 60 deg to the sand and the flange stays above the tip.
    ToolHead("hook", [ROW_X + ROW_STEP * 17, ROW_Y, 0.0], Frame([-60.0, 0.0, 54.641], [0, 0, -1], [0, -1, 0])),
]


def get_tool(index):
    # index from GH (number, text or None); None = 0 (shovel)
    index = 0 if index is None else int(round(float(str(index))))
    if not 0 <= index < len(ALL_TOOL_MESH):
        raise ValueError(f"tool index {index} not in ALL_TOOL_MESH (0..{len(ALL_TOOL_MESH) - 1})")
    return ALL_TOOL_MESH[index]


def save_tool_index(index, a6=0.0, path=TOOL_FILE):
    tool = get_tool(index)
    with open(path, "w") as f:
        json.dump({"tool": ALL_TOOL_MESH.index(tool), "name": tool.name, "a6": a6}, f, indent=2)


def load_tool_index(path=TOOL_FILE):
    # no file yet = 0 (shovel)
    if not os.path.exists(path):
        return 0
    with open(path) as f:
        return json.load(f)["tool"]


def load_tool_a6(path=TOOL_FILE):
    # degrees the tool is spun about its own axis; no file yet = 0
    if not os.path.exists(path):
        return 0.0
    with open(path) as f:
        return json.load(f).get("a6", 0.0)

# endregion
