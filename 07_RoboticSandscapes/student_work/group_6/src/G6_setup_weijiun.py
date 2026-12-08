import json
import os
import re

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

# endregion

# region ===== TOOLS =====
# Every operation class uses the TCP of its tool part (TCP_NAME, G6_config.json "tcp"), as in G6_sand_operation.py.
# The tool mesh of each part, for the preview and the sim: same table as ShovelPreview in GH/G6_design.ghx.
# The objs are in flange coordinates (flange centre at the origin, tool along +z), placed only by the TCP (not turned),
# as in the course sand_operation.py.
TOOL_DIR = os.path.join(GROUP_DIR, "tools")
TOOL_MODELS = {
    "flat": "shovel_tool.obj",
    "teeth": "shovel_tool.obj",
    "drill_short": "S85_A55_ovalhead_tool.obj",
    "drill_long": "S115_A70_ovalhead_tool.obj",
    "drill_S115_A55": "S115_A55_tool.obj",
    "drill_S85_A70": "S85_A70_tool.obj",
    "drill_S115_A100": "S115_A100_tool.obj",
    "drill_S115_A70_bighead": "S115_A70_bighead_tool.obj",
    "needle": "needle_D10_tool.obj",
    "leveler": "leveler_80_tool.obj",
}


def tool_obj(tcp_name):
    # path of the tool mesh of a tool part, None if the part has no mesh in tools/
    if tcp_name not in TOOL_MODELS:
        return None
    return os.path.join(TOOL_DIR, TOOL_MODELS[tcp_name])


# quick-release base on the flange (esay_flange in GH), carried by every tool. Flange coords like the tool objs:
# it fills the 0..8 mm gap the tools leave (z -5.5..16), so the TCPs in G6_config.json stay the same.
BASE_MODEL = "G6_quick_release_weijiun.obj"


def base_obj():
    # path of the quick-release base mesh
    return os.path.join(TOOL_DIR, BASE_MODEL)

# endregion
