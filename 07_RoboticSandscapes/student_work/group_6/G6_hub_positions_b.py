# region ===== IMPORTS =====
import os
import sys
import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation

import compas_urc as urc

# endregion

# region ===== PATH SAND_OPERATION =====
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from G6_sand_operation import Sequence, load_tcps

# Sends the robot to the START of ONE hook and stops there. Then you turn joint 6 by hand on the pendant.
# The sickle hub is on the flange axis, so turning J6 IS the cut. One run per hook.
# The hooks are saved by HOOK GRID in Grasshopper (button 'save hooks') in data/hooks/hook_<name>.json
# Units: mm, mm/s

# endregion

# region ===== JSON FILES LOCATIONS =====
HERE = os.path.dirname(__file__)
CONFIG_FILE = os.path.join(HERE, "G6_config.json")
HOOKS = [
    # corners - long blade too (sickle_long)
    "X_red_1",        # 1
    "X_red_2",        # 2
    "X_red_3",        # 3
    "X_red_4",        # 4
    "Y_blue_1",       # 5
    "Y_blue_2",       # 6
    "Y_blue_3",       # 7
    "Y_blue_4",       # 8
    # big circle - long blade (sickle_long): cut the deepest first
    "C_orange",       # 9   110 deep at the centre
    "C_blue",         # 10   70 deep
    "C_red",          # 11   30 deep
]
HOOK = "C_red"     # <-- the hook to send: copy one name from the list above
HOOK_FILE = os.path.join(HERE, "data", "hooks", "hook_{}.json".format(HOOK))

# endregion

# region ===== PARAMETERS =====
SPEED = 30.0    # mm/s   linear moves to the start
ACCEL = 300.0   # mm/s2
# Start pose per hook (degrees): the robot goes there with a JOINT move = exactly above the start of the cut,
# then only goes straight down. No long linear move through the box -> no protective stops.
# Calculated for the hooks saved at sand_z 75, corners: red depth 40 / blue 90, all at 45 or 315 deg,
# ALL hooks with the long blade (sickle_long)
# (UR10e, elbow up), checked so the blade keeps away from the forearm
# while J6 turns. Missing hook -> old way (linear moves only).
START_JOINTS = {
    "X_red_1": [-261.83, -42.19, 47.33, -4.95, -36.09, 207.45],     # J6 +35.9 deg  (45 deg, long blade)
    "X_red_2": [-265.55, -65.27, 85.57, -21.02, 50.19, 208.74],     # J6 +35.9 deg  (315 deg, long blade)
    "X_red_3": [-238.25, -86.08, 112.41, -26.90, 77.49, 208.40],     # J6 +35.9 deg  (315 deg, long blade)
    "X_red_4": [-275.07, -84.38, 110.70, -26.17, -49.33, 207.50],     # J6 +35.9 deg  (45 deg, long blade)
    "Y_blue_1": [-247.86, -57.01, 79.96, -23.56, 67.88, 185.01],    # J6 +42.6 deg  (315 deg, long blade)
    "Y_blue_2": [-276.45, -51.33, 70.71, -19.23, -50.71, 184.01],    # J6 +42.6 deg  (45 deg, long blade)
    "Y_blue_3": [-259.72, -80.37, 113.92, -33.35, -33.98, 183.94],    # J6 +42.6 deg  (45 deg, long blade)
    "Y_blue_4": [-251.88, -96.57, 130.80, -34.86, 63.86, 185.06],    # J6 +42.6 deg  (315 deg, long blade)
    "C_orange": [-268.00, -63.66, 92.32, -28.49, -42.26, 180.11],    # J6 +57.1 deg  (direction 45 deg)
    "C_blue": [-249.45, -47.40, 59.89, -13.41, -143.70, 194.96],      # J6 +51.0 deg  (direction 165 deg)
    "C_red": [-253.60, -76.21, 99.40, -23.62, 92.15, 214.03],        # J6 +47.1 deg  (direction 285 deg)
}
JOINT_SPEED = 0.3   # rad/s  (~17 deg/s, calm)
JOINT_ACCEL = 0.5   # rad/s2
# endregion

# region ===== DEFINITIONS / HELPERS =====
def load_config():
    return json_load(CONFIG_FILE)

def load_hook():
    if not os.path.exists(HOOK_FILE):
        raise SystemExit("no file for hook {!r}: {}\n(press 'save hooks' in Grasshopper, or check the name)".format(HOOK, HOOK_FILE))
    return Sequence.from_dict(json_load(HOOK_FILE)).operations[0]

def wobj_to_robot_base(frame, wobj):
    # from the sand-box frame to the robot base frame
    transformation = Transformation.from_frame_to_frame(Frame.worldXY(), wobj)
    return frame.transformed(transformation)

# endregion

# region ===== MAIN =====
def main():
    config = load_config()
    wobj = Frame.from_points(Point(*config["wobj"]["origin"]), Point(*config["wobj"]["xaxis"]), Point(*config["wobj"]["xypoint"]))

    load_tcps(CONFIG_FILE)           # RibArc -> sickle_turned, RibArcLong -> sickle_long (from config.json)
    rib = load_hook()
    if not rib.ok:
        raise SystemExit("hook {}: {}".format(HOOK, rib.problem))

    turn = rib.sweep + rib.PRE_ROLL                  # degrees to turn J6 for the whole cut
    start = rib.cut_frames()[0]                      # head in the air, PRE_ROLL degrees before the mouth
    print(config["group"], HOOK, rib.__class__.__name__, "tool:", rib.TCP)
    print("plan {:.0f} mm, depth {:.0f} mm, hub {:.0f} mm above the sand".format(rib.length, rib.depth, rib.hub_height))

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        ur.send(urc.SetTool(urc.Tool(rib.TCP, name=HOOK)))
        start_joints = START_JOINTS.get(HOOK)
        if start_joints is not None:
            ur.send(urc.MoveToJoints([math.radians(q) for q in start_joints], JOINT_SPEED, JOINT_ACCEL))     # joint move: above the start
            print("going to the start pose of", HOOK, "(joint move)")
        else:
            print("no START_JOINTS for", HOOK, "-> linear move to above the start")
        ur.send(urc.MoveToFrame(wobj_to_robot_base(rib.above(start), wobj), SPEED, ACCEL, 0.0, urc.Motion.LINEAR))   # above (already there after the joint move)
        ur.send(urc.MoveToFrame(wobj_to_robot_base(start, wobj), SPEED, ACCEL, 0.0, urc.Motion.LINEAR))              # straight down
        print("going to the start of", HOOK, "...")
        ur.wait_all()
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")
        return

    print("\nAT THE START of {}.  On the pendant:".format(HOOK))
    print("  1. J6 +{:.1f} deg (J6 value goes UP) - the head must go DOWN into the sand".format(turn))
    print("  2. J6 back the same {:.1f} deg (the blade leaves along its own circle)".format(turn))
    print("  3. lift straight up")

# endregion

# region ===== CALL MAIN =====
if __name__ == "__main__":
    main()

# endregion