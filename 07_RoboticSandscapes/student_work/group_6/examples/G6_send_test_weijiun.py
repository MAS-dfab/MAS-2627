import math
import os
import sys

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector

import compas_urc as urc

# Test of the whole chain WITHOUT a measured wobj: GH save -> data/out_operations.json -> config.json TCPs
# -> wobj transform -> compas_urc -> robot. Same steps as G6_send_to_robot.py, with three safety changes:
#   1. the sand-box origin (wobj) = where the TCP is NOW (jog the robot to a free spot in the air first)
#   2. every frame is lifted by Z_OFFSET (mm) on top of that, so nothing reaches the sand or the table
#   3. only the first MAX_OPERATIONS operations are sent
# It prints every target and waits for Enter before anything moves.
# Run:  & "C:\ProgramData\miniconda3\envs\mas26_t1\python.exe" G6_send_test_weijiun.py

GROUP_DIR = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, GROUP_DIR)
import G6_send_to_robot as send     # the group script: load_config, load_sequence, wobj_to_robot_base

from sand_operation import load_tcps

IP_ADDRESS = "169.254.10.10"  # config.json still has the placeholder 192.168.10.10
Z_OFFSET = 0.0                # mm, extra lift here; 0 = heights come only from GH (level = sand -55, z lift slider)
MAX_OPERATIONS = None         # None = every operation of the sequence; a number = only the first ones
ACCEL = 100.0                 # mm/s2

# test wobj, until the real one is measured into config.json (robot base, mm):
# 2026-12-01 the box turned 90 deg with the divider. The 4 corners of the RIGHT compartment (275 wide) were touched
# with the left tooth tip of the shovel (turned 180 deg on the flange); a box frame was fitted to them (max error 4 mm).
# Box top = z 83.5. Box x (600 side) = robot base +Y, box y (400 side) = base -X. The left compartment (300) is
# assumed to be on the far side from the robot (more negative base Y), so the box origin is at the far corner.
TEST_WOBJ_ORIGIN = [537.7, -973.4, 83.5]     # box corner x = 0, y = 0 (far end, left compartment)
TEST_WOBJ_XAXIS = [538.2, -373.4, 83.5]      # along the long side (600), toward the robot
TEST_WOBJ_XYPOINT = [137.7, -973.1, 83.5]    # along the short side (400)
USE_TCP_NOW = False           # True = old test: box origin = where the TCP is now
TOOL_TURN_DEG = 180.0         # degrees, turns every TCP about the flange z-axis (shovel mounted 180 deg turned vs config.json)


def main():
    load_tcps(send.CONFIG_FILE)              # each operation class gets its TCP from config.json
    sequence = send.load_sequence()          # data/out_operations.json, written by save in GH
    operations = sequence.operations[:MAX_OPERATIONS]
    print(send.load_config()["group"], sequence, "-> testing", len(operations), "operations")

    ur = urc.URClient(IP_ADDRESS, frequency=125)
    ur.connect()
    try:
        now = ur.send_and_wait(urc.GetFrame())
        if USE_TCP_NOW:
            # old test wobj: the box origin is where the TCP is now, box axes = robot base axes
            wobj = Frame(now.point, [1, 0, 0], [0, 1, 0])
        else:
            # test wobj from the jogged points (same as Frame.from_points in G6_send_to_robot.py)
            wobj = Frame.from_points(Point(*TEST_WOBJ_ORIGIN), Point(*TEST_WOBJ_XAXIS), Point(*TEST_WOBJ_XYPOINT))
        lift = Vector(0, 0, Z_OFFSET)
        print("test wobj:", wobj)
        print("tool turn about flange z: {:.0f} deg (A6 at the first target should match the photo pose, about 34 deg)".format(TOOL_TURN_DEG))

        # every target in robot base coordinates, printed before anything moves
        targets = []
        for operation in operations:
            for frame in operation.get_frames():
                target = send.wobj_to_robot_base(frame, wobj).translated(lift)
                targets.append((operation, target))
                print("  {:<11} {}".format(operation.__class__.__name__, [round(v, 1) for v in target.point]))
        lowest = min(target.point.z for operation, target in targets)
        print("lowest target z: {:.1f} mm (TCP now z: {:.1f} mm)".format(lowest, now.point.z))
        # the box the TCP moves in, to check the free space around the robot
        xs = [target.point.x for operation, target in targets]
        ys = [target.point.y for operation, target in targets]
        print("TCP moves in x {:.0f}..{:.0f}  y {:.0f}..{:.0f} mm ({} targets)".format(min(xs), max(xs), min(ys), max(ys), len(targets)))
        input("Hand on the E-stop. Press Enter to send, Ctrl+C to stop ")

        tool = None
        for operation, target in targets:
            if operation.TCP != tool:   # the tool changes between compaction and excavation: set its TCP first
                tool = operation.TCP
                # the TCP turned about the flange z-axis, so the shovel faces the other way on the robot
                turned = tool.rotated(math.radians(TOOL_TURN_DEG), [0, 0, 1], [0, 0, 0])
                ur.send(urc.SetTool(urc.Tool(turned, name=operation.__class__.__name__)))
            ur.send(urc.MoveToFrame(target, operation.speed, ACCEL, 0.0, urc.Motion.LINEAR))

        # wait in 1 s steps (like G6_send_to_robot.py): a wait without timeout cannot be stopped with Ctrl+C on Windows
        while True:
            try:
                ur.wait_all(timeout=1.0)
                break
            except urc.TimeoutException:
                print("{:.1f}%  ({} of {} instructions done)".format(100.0 * ur.executed / ur.counter, ur.executed, ur.counter))
        print("all {} targets done".format(len(targets)))
        ur.close()
    except KeyboardInterrupt:
        ur.abort()
        print("aborted")


if __name__ == "__main__":
    main()


