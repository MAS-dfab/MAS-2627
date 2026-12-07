import math
import os
import sys

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector

import compas_urc as urc

# Test of the whole chain: GH save -> data/out_operations.json -> G6_config.json (TCPs, wobj)
# -> wobj transform -> compas_urc -> robot. Same steps as G6_send_to_robot.py, with three safety changes:
#   1. every frame is lifted by Z_OFFSET (mm), so nothing reaches the sand or the table
#   2. only the first MAX_OPERATIONS operations are sent
#   3. it prints every target and waits for Enter before anything moves
# Run:  & "C:\ProgramData\miniconda3\envs\mas26_t1\python.exe" G6_send_test_weijiun.py

GROUP_DIR = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, GROUP_DIR)
sys.path.insert(0, os.path.join(GROUP_DIR, "src"))
import G6_send_to_robot as send     # the group script: load_sequence, wobj_to_robot_base

from sand_operation import OPERATIONS
from G6_config_weijiun import CONFIG_FILE, load_config, set_tcps, wobj_frame
from G6_orbit_operation_weijiun import Orbit
OPERATIONS["Orbit"] = Orbit         # pattern letter O (cone tool), so load_sequence can rebuild it from the JSON
from G6_insert_operation_weijiun import Insert
OPERATIONS["Insert"] = Insert       # pattern letter I (tool in at an angle)
from G6_insert_operation_weijiun import Hook
OPERATIONS["Hook"] = Hook           # pattern letter H (hook tool: in, A6 turn, out)
from G6_tools_weijiun import TOOL_FILE, get_tool, load_tool_a6, load_tool_index

Z_OFFSET = 0.0                # mm, extra lift here; 0 = heights come only from GH (level = sand -55, z lift slider)
MAX_OPERATIONS = None         # None = every operation of the sequence; a number = only the first ones
ACCEL = 100.0                 # mm/s2

USE_TCP_NOW = False           # True = old test: box origin = where the TCP is now

# the tool head is picked in GH (value list all_tool_mesh) and saved with the operations:
# data/G6_tool_weijiun.json -> index in ALL_TOOL_MESH (src/G6_tools_weijiun.py): 0 shovel, 1 spiral ...

def main():
    config = load_config()                   # G6_config.json: robot_ip, wobj (measured 2026-12-01), tcp
    set_tcps(config, OPERATIONS)             # each operation class gets its TCP from G6_config.json
    tool = get_tool(load_tool_index())       # the tool saved by GH
    a6 = load_tool_a6()                      # degrees, the tool spun about its own axis (GH slider a6)
    tool.set_tcps(OPERATIONS, a6)            # one-TCP tools give their TCP to every operation; a6 spins every TCP
    turn = tool.turn                         # degrees about the flange z-axis (shovel 180, spiral 0)
    sequence = send.load_sequence()          # data/out_operations.json, written by save in GH
    operations = sequence.operations[:MAX_OPERATIONS]
    print(config["group"], sequence, "-> testing", len(operations), "operations")
    print("config:", CONFIG_FILE)

    ur = urc.URClient(config["robot_ip"], frequency=125)
    ur.connect()
    try:
        now = ur.send_and_wait(urc.GetFrame())
        if USE_TCP_NOW:
            # old test wobj: the box origin is where the TCP is now, box axes = robot base axes
            wobj = Frame(now.point, [1, 0, 0], [0, 1, 0])
        else:
            # measured wobj from G6_config.json (same as Frame.from_points in G6_send_to_robot.py)
            wobj = wobj_frame(config)
        lift = Vector(0, 0, Z_OFFSET)
        print("wobj from G6_config.json:", wobj)
        print("tool {} from {}: {}, a6 {:.0f} deg, Compaction TCP z {:.2f} mm".format(
            load_tool_index(), TOOL_FILE, tool, a6, OPERATIONS["Compaction"].TCP.point.z))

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
                # the TCP turned about the flange z-axis (tool.turn: shovel 180 deg, spiral 0 deg)
                turned = tool.rotated(math.radians(turn), [0, 0, 1], [0, 0, 0])
                ur.send(urc.SetTool(urc.Tool(turned, name="{}_{}".format(tool.name, operation.__class__.__name__))))
            ur.send(urc.MoveToFrame(target, operation.speed, ACCEL, 0.0, urc.Motion.PROCESS))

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


