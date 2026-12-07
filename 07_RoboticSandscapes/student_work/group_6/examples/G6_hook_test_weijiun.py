import math
import os
import sys

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector

import compas_urc as urc

# Hook tool test: push the hook tip into the sand along its own axis, turn A6 a little, pull it out.
# Tool: hook 40 + 40 (dia 10-8-4, round tip) on the quick-change tool plate, printed 2026-12-03.
# The tip segment is parallel to the flange face, so to point it 60 deg down into the sand the tool axis
# lies 30 deg below the horizontal, pointing away from the robot base; the arm stays above.
# Without "--send" it only prints the targets and the clearances, nothing connects.
# Run (print only):  & "C:\ProgramData\miniconda3\envs\mas26_t1\python.exe" G6_hook_test_weijiun.py
# Run (robot):       & "C:\ProgramData\miniconda3\envs\mas26_t1\python.exe" G6_hook_test_weijiun.py --send
# First run with LIFT = 30 (the tip stays 30 mm above the sand), check the pose, then LIFT = 0.

SPEED = 10.0          # mm/s
ACCEL = 50.0          # mm/s2
JOINT_SPEED = 0.2     # rad/s, first move only (movej takes joint speed, not mm/s)
JOINT_ACCEL = 0.5     # rad/s2

# hook tool, TCP = far point of the round tip, flange coordinates (mm), from GH HookTool (40 + 40 version)
# TCP z-axis = tip direction (flange -x), TCP x-axis = flange z (tool axis), TCP y-axis = flange y
HOOK_TCP = Frame([-60.0, 0.0, 54.641], [0, 0, 1], [0, 1, 0])

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from G6_config_weijiun import load_config, wobj_frame
SAND_Z = -55.0        # mm, sand surface in the box frame (calibrated 2026-12-01, as G6_roll_line_weijiun.py)

POINT = [463.5, 200.0]  # entry point in the box frame (x, y in mm): middle of the right compartment
ANGLE = 60.0          # deg, tip axis to the sand surface
DEPTH = 20.0          # mm, tip below the sand surface, measured vertically
TURN = 10.0           # deg, A6 turn while the tip is in the sand (sign: + = counterclockwise about the tool axis)
LIFT = 30.0           # mm, test lift: the whole path this much higher (0 = into the sand)
SAFE = 50.0           # mm, start and end this far back along the tip axis from the entry point

# tool points in flange coordinates, to check how close the tool comes to the sand
TOOL_POINTS = {
    "elbow": [-20.0, 0.0, 54.641],
    "cap rim": [[29.8 * math.cos(math.radians(a)), 29.8 * math.sin(math.radians(a)), 20.0] for a in range(0, 360, 15)],
    "dock rim": [[37.5 * math.cos(math.radians(a)), 37.5 * math.sin(math.radians(a)), z] for a in range(0, 360, 15) for z in (0.0, 16.0)],
}


def build_targets(wobj):
    # TCP targets in robot base coordinates: above, bottom, bottom turned, above (turned)
    entry = wobj.to_world_coordinates(Point(POINT[0], POINT[1], SAND_Z + LIFT))
    to_base = Vector(-entry.x, -entry.y, 0.0).unitized()           # horizontal, toward the robot base
    a = math.radians(ANGLE)
    zaxis = to_base * math.cos(a) + Vector(0, 0, -math.sin(a))      # tip direction: down into the sand, toward the base
    xaxis = (to_base * -math.sin(a) + Vector(0, 0, -math.cos(a)))   # tool axis: away from the base, 30 deg below horizontal
    yaxis = zaxis.cross(xaxis)
    along = DEPTH / math.sin(a)                                     # along the tip axis to DEPTH below the surface
    entry_frame = Frame(entry, xaxis, yaxis)
    bottom = entry_frame.translated(zaxis * along)
    above = entry_frame.translated(zaxis * -SAFE)
    # turn about the tool axis (A6): the axis goes through the flange centre
    centre = Point(0, 0, 0).transformed(flange_transform(bottom))
    turned = bottom.rotated(math.radians(TURN), xaxis, centre)
    out = turned.translated(turned.zaxis * -(along + SAFE))           # back along the turned tip axis
    return [("above", above), ("in sand", bottom), ("turned %+.0f" % TURN, turned), ("out", out)]


def flange_transform(target):
    # flange coordinates -> robot base, for this TCP target
    return Transformation.from_frame(target) * Transformation.from_frame(HOOK_TCP).inverse()


def lowest(target, surface_z):
    # lowest point of each tool part above the sand surface (mm)
    xf = flange_transform(target)
    result = {}
    for name, pts in TOOL_POINTS.items():
        pts = pts if isinstance(pts[0], list) else [pts]
        result[name] = min(Point(*p).transformed(xf).z for p in pts) - surface_z
    return result


def main():
    config = load_config()
    wobj = wobj_frame(config)      # measured wobj from G6_config.json
    targets = build_targets(wobj)
    surface_z = wobj.to_world_coordinates(Point(POINT[0], POINT[1], SAND_Z)).z

    print("hook test: angle {:.0f} deg to the sand, depth {:.0f} mm, turn {:+.0f} deg, lift {:.0f} mm".format(ANGLE, DEPTH, TURN, LIFT))
    print("sand surface z {:.1f} mm (robot base)".format(surface_z))
    for name, frame in targets:
        low = lowest(frame, surface_z)
        print("  {:<10} tip {}  tip above sand {:6.1f}  elbow {:6.1f}  cap {:6.1f}  dock {:6.1f}".format(
            name, [round(v, 1) for v in frame.point], frame.point.z - surface_z, low["elbow"], low["cap rim"], low["dock rim"]))

    if "--send" not in sys.argv:
        print("print only (add --send to move the robot)")
        return

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        input("Hand on the E-stop. Press Enter to send, Ctrl+C to stop ")
        ur.send(urc.SetTool(urc.Tool(HOOK_TCP, name="hook")))
        for i, (name, frame) in enumerate(targets):
            # first move as a joint move (from wherever the robot stands), then straight lines
            if i == 0:
                ur.send(urc.MoveToFrame(frame, JOINT_SPEED, JOINT_ACCEL, 0.0, urc.Motion.JOINT))
            else:
                ur.send(urc.MoveToFrame(frame, SPEED, ACCEL, 0.0, urc.Motion.LINEAR))

        # wait in 1 s steps: a wait without timeout cannot be stopped with Ctrl+C on Windows
        while True:
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                print("{:.0f}%".format(100.0 * ur.executed / ur.counter))
        print("hook test done")
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()
