import colorsys
import csv
import itertools
import math
import os
import sys
import threading
import time

from compas.data import json_load
from compas.geometry import Frame, Transformation

import compas_rrc as rrc

# Reads the job named in JOB (exported by the sand design GH) and sends it to the ABB robot with compas_rrc
# Units: mm, mm/s, degrees. Targets are in the work object ob_MAS_Sandbox; tool data is stored on the robot and used by name

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE if os.path.isdir(os.path.join(HERE, "data")) else os.path.dirname(HERE)   # group_1 (this copy may sit in MY/ while testing)
sys.path.insert(0, os.path.join(HERE, "src"))
from sand_operation_abb import Sequence, CarvePath

# FILE VARIABLES -------------------------------------------------------------------------------------------------------
SETTINGS = json_load(os.path.join(ROOT, "data", "settings.json"))   # settings.json is the master settings/config file
JOB = os.path.join(ROOT, "data", "out_stamping_gradient.json")           # change this file name for a new exported json
LOGS = os.path.join(ROOT, "data", "logs")                           # one CSV file per run
COMPOSE = os.path.join(ROOT, "docker", "docker-compose.yml")        # its active robot_ip line says where the commands go

# SETTING VARIABLES -------------------------------------------------------------------------------------------------------
WOBJ = SETTINGS["wobj"]["name"]                            # work object name on the pendant (the sand box)
TCPS = SETTINGS["tcps"]                                    # tool data on the pendant, by name, with the numbers checked before go
BOX = SETTINGS["box"]                                      # inside size and depth of the box: every target must lie inside
ONE_MOVE = SETTINGS["one_move"]                            # True: wait for every move, False: send a whole operation at once
JOINT_FIRST = SETTINGS["joint_first"]                      # True: the very first move is a joint move
TRAVEL_SPEED = SETTINGS["travel_speed"]                    # mm/s, every move to or from the travel height
TRAVEL_ZONE = getattr(rrc.Zone, SETTINGS["travel_zone"])   # rounds off targets at the travel height instead of stopping
DRAG_ZONE = getattr(rrc.Zone, SETTINGS["drag_zone"])       # rounds off carving targets that stay in the sand
ACCEL = SETTINGS["accel"]                                  # % of the robot's maximum (not mm/s2)
MAX_SPEED = SETTINGS["max_speed"]                          # mm/s
TURN_SPEED = SETTINGS["turn_speed"]                        # degrees/s, the tool never turns faster than this
LIFT = SETTINGS["lift"]                                    # mm added to every target's z: 150 = a test run in the air, 0 = the real job
COUNT = SETTINGS["count"]                                  # send only the first COUNT operations, 0 = all
RRC_TURN_SPEED = 500                                       # degrees/s, fixed in RRC on the robot
STORED_TOLERANCE = 1.0                                     # mm and degrees: robot's tool + work object vs data/settings.json
SWAP_JOINTS = SETTINGS.get("swap_joints")                   # degrees J1-J6: the robot waits here (flange near horizontal) for a tool or head change; jogged on the robot
# where this run goes: the active (not commented) robot_ip line of docker-compose.yml; host.docker.internal = RobotStudio
ROBOT_IP = next((l.split(":=")[1].split("#")[0].strip() for l in open(COMPOSE, encoding="utf-8") if "robot_ip:=" in l and not l.strip().startswith("#")), "unknown") if os.path.isfile(COMPOSE) else "unknown"
TARGET = "robotstudio" if ROBOT_IP in ("host.docker.internal", "127.0.0.1") else "unknown" if ROBOT_IP == "unknown" else "real" # printed before go and written into the log name
SWAP_Z = SETTINGS["swap_z"]                                # mm above the wall top (box z): the robot lifts to here before a tool change
LIGHTS = SETTINGS["lights"]                                # PoWa light ring: signal names and colours (0xBBGGRR); enabled false = no light commands
MAX_COLOUR = 8388608                                       # RRC sends the colour as a RAPID num: SetGO stops the program above 2^23

# the physical tool an operat/      on needs: its stamp head (hexagon, rhombus, triangle stamp) or the tool of its tool data
def tool_label(operation):
    shape = getattr(operation, "stamp_shape", None)
    return f"{shape} stamp" if shape else TCPS[operation.TCP]["tool"]

# the ring colour (0xBBGGRR) after `done` of `total` operations of one head: start -> end by hue, in LIGHTS["steps"] equal steps
def progress_colour(done, total):
    step = math.floor(LIGHTS["steps"] * done / total) / LIGHTS["steps"]
    start, end = (colorsys.rgb_to_hsv(*[(colour >> shift & 255) / 255 for shift in (0, 8, 16)]) for colour in (LIGHTS["start"], LIGHTS["end"]))
    r, g, b = colorsys.hsv_to_rgb(*[a + (e - a) * step for a, e in zip(start, end)])
    return round(r * 255) | round(g * 255) << 8 | round(b * 255) << 16

# sets the whole light ring to one colour; queued with the moves, so it changes when the robot gets there
def set_ring(abb, colour):
    if LIGHTS["enabled"]:
        for name in LIGHTS["signals"]:
            abb.send(rrc.SetGroup(name, colour))

# blinks the ring between colour and off until stop is set; runs only while the robot stands still, so each change shows at once
def blink_ring(abb, colour, stop):
    on = True
    while not stop.wait(LIGHTS["blink"]):
        on = not on
        set_ring(abb, colour if on else 0)

# the job, checked before connecting: every TCP on the robot, every target inside the box and above its floor
def load_operations():
    operations = Sequence.from_dict(json_load(JOB)).operations[:COUNT or None]
    if not operations:
        raise SystemExit("json file has no operations")
    for i, operation in enumerate(operations):
        entry = TCPS.get(operation.TCP)
        if entry is None or not entry["on_robot"]:
            raise SystemExit(f"{operation.TCP} is not on the robot yet: store it there first (guide A10), then set on_robot in data/settings.json")
        for frame in operation.get_frames():
            x, y, z = frame.point
            if not (0 <= x <= BOX["inside_x"] and 0 <= y <= BOX["inside_y"]) or z <= -BOX["depth"]:
                raise SystemExit(f"operation {i} ({type(operation).__name__}): target {x:.1f}, {y:.1f}, {z:.1f} is outside the box or below its floor")
    if len({tool_label(op) for op in operations}) > 1 and not SWAP_JOINTS:
        raise SystemExit("this job changes tools: jog the robot to a tool-change pose and put its joints into swap_joints in data/settings.json first")
    colours = [progress_colour(k, LIGHTS["steps"]) for k in range(LIGHTS["steps"] + 1)] + [LIGHTS["tool_change"], LIGHTS["hand_back"]]
    if LIGHTS["enabled"] and max(colours) > MAX_COLOUR:
        raise SystemExit(f"a light colour is above {MAX_COLOUR} (blue over 127): RAPID would stop the program; change lights in data/settings.json")
    return operations

# (frame, speed, zone) for every target; the robot moves straight between them
def robot_moves(operation):
    targets = operation.get_targets()
    moves = []
    for k, (frame, speed, kind) in enumerate(targets):
        before = targets[k - 1][2] if k else "travel"
        after = targets[k + 1][2] if k + 1 < len(targets) else "travel"
        if "travel" in (kind, before):
            speed = TRAVEL_SPEED      # up at the travel height, or on the way down to / up from the hover point
        if kind == "travel":
            zone = TRAVEL_ZONE
        elif kind == after == "work" and isinstance(operation, CarvePath):
            zone = DRAG_ZONE          # the blade carries on through the sand to the next target
        else:
            zone = rrc.Zone.FINE      # stop exactly: hover points, presses
        moves.append((frame.translated([0, 0, LIFT]), speed, zone))
    return moves

# slows a move down so the tool never turns faster than TURN_SPEED; returns (speed, override %)
def get_speed(start, end, speed):
    distance = start.point.distance_to_point(end.point)
    dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
    turn_time = 2 * math.degrees(math.acos(min(1.0, dot))) / TURN_SPEED
    if turn_time < 0.01 or distance / speed >= turn_time:
        return speed, 100
    if distance < 0.1:
        return speed, 100.0 * TURN_SPEED / RRC_TURN_SPEED   # turning on the spot: slow the robot's own turn speed
    return max(0.1, distance / turn_time), 100

# the tool and work object stored on the robot must match data/settings.json:
# the tip read with them (robot) must sit where the flange plus the file's numbers put it
def check_stored(abb, name):
    abb.send(rrc.SetTool("tool0"))
    abb.send(rrc.SetWorkObject("wobj0"))
    flange = abb.send_and_wait(rrc.GetFrame(), timeout=10)
    abb.send(rrc.SetTool(name))
    abb.send(rrc.SetWorkObject(WOBJ))
    robot = abb.send_and_wait(rrc.GetFrame(), timeout=10)
    wobj, tool = (Frame.from_quaternion(e["quaternion"], point=e["point"]) for e in (SETTINGS["wobj"], TCPS[name]))
    file = Frame.from_transformation(Transformation.from_frame(wobj).inverse() * Transformation.from_frame(flange) * Transformation.from_frame(tool))
    gap = robot.point.distance_to_point(file.point)
    turn = 2 * math.degrees(math.acos(min(1.0, abs(sum(a * b for a, b in zip(robot.quaternion, file.quaternion))))))
    print(f"{name} in {WOBJ}: tip now at x {robot.point.x:.1f}  y {robot.point.y:.1f}  z {robot.point.z:.1f}; robot vs settings.json {gap:.2f} mm, {turn:.2f} deg")
    if gap > STORED_TOLERANCE or turn > STORED_TOLERANCE:
        raise SystemExit(f"{name} or {WOBJ} on the robot differs from data/settings.json: copy the robot's numbers into the file (the robot is the master)")


def run(abb, operations, log):
    log.writerow(["operation", "type", "tcp", "move", "x", "y", "z", "speed", "zone (-1 = fine)", "planned_s", "actual_s"])
    sizes = iter([len(list(group)) for _, group in itertools.groupby(operations, tool_label)])   # operations per head, in job order
    tool, tcp, previous, total, done = tool_label(operations[0]), None, None, next(sizes), 0
    set_ring(abb, progress_colour(0, total))
    motion = rrc.Motion.JOINT if JOINT_FIRST else rrc.Motion.LINEAR
    for number, operation in enumerate(operations, start=1):
        # 1. Another tool or head: ring orange, lift straight up to the swap height, joint move to the tool-change pose, wait for "go" (ring blinking), then back the same way. Another TCP: switch to it
        if tool_label(operation) != tool:
            tool = tool_label(operation)
            set_ring(abb, LIGHTS["tool_change"])
            up = Frame([previous.point.x, previous.point.y, max(SWAP_Z, previous.point.z)], previous.xaxis, previous.yaxis)
            speed, override = get_speed(previous, up, TRAVEL_SPEED)
            abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
            abb.send_and_wait(rrc.MoveToFrame(up, speed, rrc.Zone.FINE, rrc.Motion.LINEAR, rrc.FeedbackLevel.DONE), timeout=60)
            previous = up
            joints, axes = abb.send_and_wait(rrc.GetJoints(), timeout=10)
            abb.send(rrc.SetMaxSpeed(100, MAX_SPEED)) # full speed: the tip travels about 1 m, so the wrist turns at about 20 deg/s, under TURN_SPEED
            print("\nmoving to the tool-change pose")
            abb.send_and_wait(rrc.MoveToJoints(rrc.RobotJoints(*SWAP_JOINTS), axes, TRAVEL_SPEED, rrc.Zone.FINE, rrc.FeedbackLevel.DONE), timeout=120)   # full speed: about 5-8 s each way (RobotStudio estimate)
            stop = threading.Event()
            blinker = threading.Thread(target=blink_ring, args=(abb, LIGHTS["tool_change"], stop), daemon=True)
            blinker.start()
            try:
                answer = input(f"Tool change: mount the {tool}, step away, then type go: ")
            finally:
                stop.set()
                blinker.join()
            set_ring(abb, LIGHTS["tool_change"])
            if answer.strip() != "go":
                raise SystemExit(f"stopped at the tool change: nothing for the {tool} was sent")
            abb.send_and_wait(rrc.MoveToJoints(joints, axes, TRAVEL_SPEED, rrc.Zone.FINE, rrc.FeedbackLevel.DONE), timeout=120)
            total, done = next(sizes), 0
            set_ring(abb, progress_colour(0, total))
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
        done += 1
        if progress_colour(done, total) != progress_colour(done - 1, total):
            set_ring(abb, progress_colour(done, total))
        print(f"\roperation {number} of {len(operations)} done ({type(operation).__name__}, {tcp})   ", end="", flush=True)
    print(f"\nall {len(operations)} operations done")


def main():
    operations = load_operations()
    if LIFT or COUNT:
        print(f"TEST RUN: {len(operations)} operation(s), {LIFT} mm above the planned targets")
    print(f"Job: {os.path.relpath(JOB, ROOT)}, {len(operations)} operations")
    print(f"Target: {TARGET} (robot_ip {ROBOT_IP} in docker/docker-compose.yml; restart Docker after changing it)")
    ros = rrc.RosClient()
    try:
        ros.run()
        abb = rrc.AbbClient(ros, "/rob1")
        print("Connected.")
        for name in sorted({operation.TCP for operation in operations}):
            check_stored(abb, name)
        if input(f"Mount the {tool_label(operations[0])}. The robot will move. Check the values above, then type go: ").strip() != "go":
            raise SystemExit("cancelled")
        abb.send(rrc.SetWorkObject(WOBJ))
        abb.send(rrc.SetAcceleration(ACCEL, ACCEL))
        os.makedirs(LOGS, exist_ok=True)
        path = os.path.join(LOGS, time.strftime("run_%Y%m%d_%H%M%S") + f"_{TARGET}.csv")   # e.g. run_20261209_133742_robotstudio.csv
        with open(path, "w", newline="") as stream:
            run(abb, operations, csv.writer(stream))
        print(f"log: {path}")
    except KeyboardInterrupt:
        print("stopped sending: the robot still finishes the moves it already has. Use the emergency stop for an immediate stop")
    except rrc.TimeoutException:
        print("no reply from the robot: is RRC running, and do all the names exist on the pendant?")
    finally:
        ros.close()
        ros.terminate()


if __name__ == "__main__":
    # run from the command line in the mas26_t1 environment, not from Rhino/Grasshopper
    main()
