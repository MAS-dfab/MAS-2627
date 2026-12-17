import csv
import os
import sys
import time

from compas.data import json_load
from compas.geometry import Frame

import compas_rrc as rrc

# Reads the job named in JOB (exported by the sand design GH) and sends it to the ABB robot with compas_rrc
# Units: mm, mm/s, degrees. Targets are in the work object ob_MAS_Sandbox; tool data is stored on the robot and used by name

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE if os.path.isdir(os.path.join(HERE, "data")) else os.path.dirname(HERE)   # group_1 (this copy may sit in MY/ while testing)
sys.path.insert(0, os.path.join(HERE, "src"))
from sand_operation_abb import Sequence
from abb_lights import Ring, check_colours
from abb_checks import check_job, check_stored
from abb_moves import Moves

# FILE VARIABLES -------------------------------------------------------------------------------------------------------
SETTINGS = json_load(os.path.join(ROOT, "data", "settings.json"))   # settings.json is the master settings/config file
JOB = os.path.join(ROOT, "data", "out_stamping_gradient.json")      # change this file name for a new exported json
LOGS = os.path.join(ROOT, "data", "log", "runs")                           # one CSV file per run
COMPOSE = os.path.join(ROOT, "docker", "docker-compose.yml")        # its active robot_ip line says where the commands go

# SETTING VARIABLES -------------------------------------------------------------------------------------------------------
WOBJ = SETTINGS["wobj"]["name"]                            # work object name on the pendant (the sand box)
TCPS = SETTINGS["tcps"]                                    # tool data on the pendant, by name, with the numbers checked before go
BOX = SETTINGS["box"]                                      # inside size and depth of the box: every target must lie inside
ONE_MOVE = SETTINGS["one_move"]                            # True: wait for every move, False: send a whole operation at once
JOINT_FIRST = SETTINGS["joint_first"]                      # True: the very first move is a joint move
TRAVEL_SPEED = SETTINGS["travel_speed"]                    # mm/s, every move to or from the travel height
ACCEL = SETTINGS["accel"]                                  # % of the robot's maximum (not mm/s2)
MAX_SPEED = SETTINGS["max_speed"]                          # mm/s
LIFT = SETTINGS["lift"]                                    # mm added to every target's z: 150 = a test run in the air, 0 = the real job
COUNT = SETTINGS["count"]                                  # send only the first COUNT operations, 0 = all
SWAP_JOINTS = SETTINGS.get("swap_joints")                  # degrees J1-J6: the robot waits here (flange near horizontal) for a tool or head change; jogged on the robot
# where this run goes: the active (not commented) robot_ip line of docker-compose.yml; host.docker.internal = RobotStudio
ROBOT_IP = next((l.split(":=")[1].split("#")[0].strip() for l in open(COMPOSE, encoding="utf-8") if "robot_ip:=" in l and not l.strip().startswith("#")), "unknown") if os.path.isfile(COMPOSE) else "unknown"
TARGET = "robotstudio" if ROBOT_IP in ("host.docker.internal", "127.0.0.1") else "unknown" if ROBOT_IP == "unknown" else "real" # printed before go and written into the log name
SWAP_Z = SETTINGS["swap_z"]                                # mm above the wall top (box z): the robot lifts to here before a tool change
LIGHTS = SETTINGS["lights"]                                # PoWa light ring: signal names and colours (0xBBGGRR); enabled false = no light commands
MOVES = Moves(SETTINGS)                                    # operations -> robot moves, with the speeds, zones, lift and turn limit of settings.json
robot_moves, get_speed = MOVES.robot_moves, MOVES.get_speed   # the names run() and data/log/scripts/log_metrics.py use

# the physical tool an operation needs: its stamp head (hexagon, rhombus, triangle stamp) or the tool of its tool data.
def tool_label(operation):
    shape = getattr(operation, "stamp_shape", None)
    return f"{shape} stamp" if shape else TCPS[operation.TCP]["tool"]

# the job, checked before connecting (abb_checks, abb_lights)
def load_operations():
    operations = Sequence.from_dict(json_load(JOB)).operations[:COUNT or None]
    check_job(operations, TCPS, BOX, SWAP_JOINTS, tool_label)
    check_colours(LIGHTS)
    return operations

# lift straight up to the swap height, then a joint move to the tool-change pose; returns the lifted frame and the joints it left from
def to_change_pose(abb, previous):
    # defines a frame above the previous frame as a safe spot
    up = Frame([previous.point.x, previous.point.y, max(SWAP_Z, previous.point.z)], previous.xaxis, previous.yaxis)
    # speed override from get_speed: the tool never turns faster than turn_speed (45 deg/s)
    speed, override = get_speed(previous, up, TRAVEL_SPEED)
    # ensures that tool movement does not exceed the previous travel speed
    abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
    # slow movement towards safe frame "up"
    abb.send_and_wait(rrc.MoveToFrame(up, speed, rrc.Zone.FINE, rrc.Motion.LINEAR, rrc.FeedbackLevel.DONE), timeout=60)

    joints, axes = abb.send_and_wait(rrc.GetJoints(), timeout=10)
    abb.send(rrc.SetMaxSpeed(100, MAX_SPEED)) # full speed: the tip travels about 1 m, so the wrist turns at about 20 deg/s, under TURN_SPEED
    print("\nmoving to the tool-change pose")
    abb.send_and_wait(rrc.MoveToJoints(rrc.RobotJoints(*SWAP_JOINTS), axes, TRAVEL_SPEED, rrc.Zone.FINE, rrc.FeedbackLevel.DONE), timeout=120)   # full speed: about 5-8 s each way (RobotStudio estimate)
    return up, joints, axes

def run(abb, operations, log, ring):
    # sets up the csv format file for the operations
    log.writerow(["operation", "type", "tcp", "move", "x", "y", "z", "speed", "zone (-1 = fine)", "planned_s", "actual_s"])
    # initialises the tool, tcp and previous variables
    tool, tcp, previous = tool_label(operations[0]), None, None
    # resets the ring light to initial progress colour
    ring.next_head()
    # the very first  move is a joint move only if joint_first is true; all later moves are linear (the change-pose moves are separate joint moves)
    motion = rrc.Motion.JOINT if JOINT_FIRST else rrc.Motion.LINEAR
    for number, operation in enumerate(operations, start=1):
        # 1. Another tool or head: ring orange, lift straight up to the swap height, joint move to the tool-change pose, wait for "go" (ring blinking), then back the same way. Another TCP: switch to it
        if tool_label(operation) != tool:
            # change the tool variable
            tool = tool_label(operation)
            # triggers a signal light for tool change
            ring.tool_change()
            # lift, then joint move to the tool-change pose
            previous, joints, axes = to_change_pose(abb, previous)
            if ring.blink_while_waiting(f"Tool change: mount the {tool}, step away, then type go: ").strip() != "go":
                raise SystemExit(f"stopped at the tool change: nothing for the {tool} was sent")
            abb.send_and_wait(rrc.MoveToJoints(joints, axes, TRAVEL_SPEED, rrc.Zone.FINE, rrc.FeedbackLevel.DONE), timeout=120)
            ring.next_head()
        if operation.TCP != tcp:
            tcp = operation.TCP
            abb.send(rrc.SetTool(tcp))
            previous = abb.send_and_wait(rrc.GetFrame(), timeout=10)
        # 2. Send the operation's moves, then wait for them and log how long each really took
        pending, last, moves = [], time.time(), robot_moves(operation)
        for move, (frame, speed, zone) in enumerate(moves, start=1):
            speed, override = get_speed(previous, frame, speed)
            abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
            future = abb.send(rrc.MoveToFrame(frame, speed, zone, motion, rrc.FeedbackLevel.DONE))
            planned = previous.point.distance_to_point(frame.point) / (speed * override / 100)   # s, without acceleration
            pending.append((future, [number, type(operation).__name__, tcp, move, *[round(v, 2) for v in frame.point], round(speed, 2), zone, round(planned, 2)]))
            previous, motion = frame, rrc.Motion.LINEAR
            if ONE_MOVE or move == len(moves):
                for future, row in pending:
                    # wait in short steps: on Windows a wait without timeout ignores Ctrl+C
                    while True:
                        try:
                            future.result(timeout=1.0)
                            break
                        except rrc.TimeoutException:
                            pass
                    now = time.time()
                    log.writerow(row + [round(now - last, 2)])
                    last = now
                pending = []
        # 3. Light ring: one step closer to the end colour when this head's progress reaches the next step
        ring.operation_done()
        print(f"\roperation {number} of {len(operations)} done ({type(operation).__name__}, {tcp})   ", end="", flush=True)
    print(f"\nall {len(operations)} operations done")
    # 4. End of the job: park at the tool-change pose, so the head can come off (skipped while swap_joints is null)
    if SWAP_JOINTS:
        to_change_pose(abb, previous)


def main():
    operations = load_operations()
    if LIFT or COUNT:
        print(f"TEST RUN: {len(operations)} operation(s), {LIFT} mm above the planned targets")
    print(f"Job: {os.path.relpath(JOB, ROOT)}, {len(operations)} operations")
    print(f"Target: {TARGET} (robot_ip {ROBOT_IP} in docker/docker-compose.yml; restart Docker after changing it)")
    ros, ring = rrc.RosClient(), None
    try:
        ros.run()
        abb = rrc.AbbClient(ros, "/rob1")
        ring = Ring(abb, LIGHTS, operations, tool_label)
        print("Connected.")
        for name in sorted({operation.TCP for operation in operations}):
            check_stored(abb, name, TCPS[name], SETTINGS["wobj"])
        if input(f"Mount the {tool_label(operations[0])}. The robot will move. Check the values above, then type go: ").strip() != "go":
            raise SystemExit("cancelled")
        abb.send(rrc.SetWorkObject(WOBJ))
        abb.send(rrc.SetAcceleration(ACCEL, ACCEL))
        os.makedirs(LOGS, exist_ok=True)
        path = os.path.join(LOGS, time.strftime("run_%Y%m%d_%H%M%S") + f"_{TARGET}.csv")   # e.g. run_20261209_133742_robotstudio.csv
        with open(path, "w", newline="") as stream:
            run(abb, operations, csv.writer(stream), ring)
        print(f"log: {path}")
    except KeyboardInterrupt:
        print("stopped sending: the robot still finishes the moves it already has. Use the emergency stop for an immediate stop")
    except rrc.TimeoutException:
        print("no reply from the robot: is RRC running, and do all the names exist on the pendant?")
    finally:
        if ring:
            ring.hand_back()   # end of the job or a stop: the ring shows hand_back once the robot has done what it was sent
        ros.close()
        ros.terminate()


if __name__ == "__main__":
    # run from the command line in the mas26_t1 environment, not from Rhino/Grasshopper
    main()
