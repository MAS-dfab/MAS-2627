import json
import os

# The real sand box, read from data/settings.json ("box"). Used by the stamp helpers in this folder.
# Box frame = robot work object ob_MAS_Sandbox: origin = near right top inside corner seen from the robot,
# x away from the robot (short side), y to the left (long side), z up. The top edge is z = 0.
SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "settings.json")

with open(SETTINGS, encoding="utf-8") as stream:
    _box = json.load(stream)["box"]

INSIDE_X = float(_box["inside_x"])  # mm, inside, along x
INSIDE_Y = float(_box["inside_y"])  # mm, inside, along y
DEPTH = float(_box["depth"])        # mm, top edge down to the floor
WALL = float(_box["wall"])          # mm, wall thickness
FLOOR = float(_box["floor"])        # mm, floor thickness
FLOOR_Z = -DEPTH                    # z of the inside floor