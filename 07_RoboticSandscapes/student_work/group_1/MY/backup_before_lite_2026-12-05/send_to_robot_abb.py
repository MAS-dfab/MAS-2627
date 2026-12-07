import csv
import math
import os
import sys
import time

from compas.data import json_load
from compas.geometry import Frame, Point, Vector, Transformation

import compas_rrc as rrc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

from sand_operation_abb import Sequence

SETTINGS = json_load(os.path.join(HERE, "data", "settings.json"))
WOBJ = SETTINGS["wobj"]["name"]
TCPS = SETTINGS["tcps"]
DEFAULT_TCP = SETTINGS["default_tcp"]
STAMP_TCP = {entry["stamp_id"]: name for name, entry in TCPS.items() if "stamp_id" in entry} # head number -> TCP name
TOOLS = SETTINGS["tools"] # physical tools with a model in the GH: where the model's mount sits on the flange
TOLERANCE = SETTINGS["tcp_tolerance"] # mm, model TCP vs robot TCP
ONE_MOVE = SETTINGS["one_move"] # if set at False, sends whole operation
JOINT_FIRST = SETTINGS["joint_first"] # if set at False, first move is straight line

ACCEL = SETTINGS["accel"] # % of the robot's maximum (RRC uses %, not mm/s2)
MAX_SPEED = SETTINGS["max_speed"] # mm/s
TURN_SPEED = SETTINGS["turn_speed"] # degrees/s, the tool never turns faster than this
RRC_TURN_SPEED = 500 # degrees/s, fixed in RRC on robot
TRAVEL_SPEED = SETTINGS["travel_speed"] # mm/s, for moves in the air
TRAVEL_ZONE = getattr(rrc.Zone, SETTINGS["travel_zone"]) # the robot rounds off targets in the air instead of stopping
STRAIGHT = 0.1 # mm and degrees: a frame this close to the robot's own straight move is left out
DRAG_ZONE = getattr(rrc.Zone, SETTINGS["drag_zone"]) # carving drags round off their targets in the sand instead of stopping
HOVER = 8.0 # mm above the sand: carving moves switch between travel speed and carving speed here
LOGS = os.path.join(HERE, "data", "logs") # one CSV file per run

def load_operations():
    operations = Sequence.from_dict(json_load(os.path.join(HERE, "data", "out_operations.json"))).operations
    if not operations:
        raise SystemExit("out_operations.json has no operations")
    for operation in operations:
        if operation.force_limit is not None:
            raise SystemExit("force_limit is set, but this script cannot control force")
        kind = operation.__class__.__name__
        name = get_name(operation)
        if name not in TCPS:
            raise SystemExit(f"{kind} {getattr(operation, 'tool_id', '')} has no TCP: check default_tcp, stamp_id and tcps in data/settings.json")
        if kind not in TCPS[name]["operations"]:
            raise SystemExit(f"{name} cannot do {kind}: check its operations in data/settings.json")
        if TCPS[name]["point"] is None:
            raise SystemExit(f"{name} has no tool data yet: measure it, put it on the robot, then copy it into data/settings.json")
        if operation.TCP is not None and TCPS[name]["tool"] in TOOLS:
            check_model_tcp(operation, name)
    return operations

def get_name(operation):
    # a stamp picks its TCP by head number (tool_id), any other operation (carving too) by its type
    if hasattr(operation, "tool_id") and not getattr(operation, "is_carving", False):
        return STAMP_TCP.get(operation.tool_id)
    return DEFAULT_TCP.get(operation.__class__.__name__)

def get_tcp(operation):
    name = get_name(operation)
    return name, TCPS[name]["tool"]

def load_frame(entry):
    return Frame.from_quaternion(entry["quaternion"], point = entry["point"])

def check_model_tcp(operation, name):
    # the model TCP from the GH, placed on the flange with its tool's flange_to_mount, must match the robot's tool data
    tool = TCPS[name]["tool"]
    mount = TOOLS[tool]["flange_to_mount"]
    if mount["point"] is None:
        raise SystemExit(f"flange_to_mount of the {tool} is not measured yet: see tools in data/settings.json")
    model = Transformation.from_frame(load_frame(mount)) * Transformation.from_frame(operation.TCP)
    robot = Transformation.from_frame(load_frame(TCPS[name]))
    # three points of each frame: 1 mm apart at 100 mm is about 0.6 degrees
    for local in ([0, 0, 0], [100, 0, 0], [0, 0, 100]):
        gap = Point(*local).transformed(model).distance_to_point(Point(*local).transformed(robot))
        if gap > TOLERANCE:
            raise SystemExit(f"{name}: the model TCP from the GH is {gap:.1f} mm off the robot's tool data (limit {TOLERANCE} mm)")

def angle(a, b):
    # degrees between the orientations of two frames
    dot = abs(sum(x * y for x, y in zip(a.quaternion, b.quaternion)))
    return math.degrees(2 * math.acos(min(1.0, dot)))

def thin(frames):
    # leaves out every frame the robot passes anyway when it moves straight between its neighbours
    keep, i = [frames[0]], 0
    while i < len(frames) - 1:
        j = i + 1
        while j + 1 < len(frames) and on_straight_move(frames[i:j + 2]):
            j += 1
        keep.append(frames[j])
        i = j
    return keep

def on_straight_move(frames):
    # True if all inner frames lie on the straight move from the first to the last frame, in order
    a, b = frames[0], frames[-1]
    length, last = a.point.distance_to_point(b.point), 0.0
    for k, frame in enumerate(frames[1:-1], start = 1):
        t = a.point.distance_to_point(frame.point) / length if length > 1e-9 else k / (len(frames) - 1)
        if t < last or t > 1.0:
            return False # the robot only moves forward along a straight move
        last = t
        expected = a.interpolate_frame(b, t)
        if expected.point.distance_to_point(frame.point) > STRAIGHT or angle(expected, frame) > STRAIGHT:
            return False
    return True

def lowest_mount(operation, frames, samples = 20):
    # lowest z of the tool mount while the robot moves straight between the frames
    inverse = Transformation.from_frame(operation.TCP).inverse()
    return min(Frame.from_transformation(Transformation.from_frame(a.interpolate_frame(b, i / samples)) * inverse).point.z
               for a, b in zip(frames, frames[1:]) for i in range(samples + 1))

def carving_moves(operation):
    # (frame, speed, zone) for a carving operation: travel speed in the air, the planned carving speed in the sand
    frames = operation.get_frames()
    speeds = operation.get_motion_data()["frame_speeds"]
    hover = max(station["frame"][0][2] for station in operation.stations) + HOVER
    moves, previous = [], None
    for k, (frame, speed) in enumerate(zip(frames, speeds)):
        in_sand = frame.point.z < hover
        if previous is not None and in_sand != (previous.point.z < hover):
            # the move crosses the hover height: stop there, on the same straight move, to change speed
            t = (previous.point.z - hover) / (previous.point.z - frame.point.z)
            moves.append((previous.interpolate_frame(frame, t), speed if not in_sand else TRAVEL_SPEED, rrc.Zone.FINE))
        if in_sand:
            leaves = k + 1 == len(frames) or frames[k + 1].point.z >= hover
            moves.append((frame, speed, DRAG_ZONE if operation.continuous and not leaves else rrc.Zone.FINE))
        else:
            moves.append((frame, TRAVEL_SPEED, TRAVEL_ZONE))
        previous = frame
    return moves

def robot_moves(operation):
    # (frame, speed, zone) for every move the robot needs; between them it moves straight by itself
    if getattr(operation, "is_carving", False):
        return carving_moves(operation)    
    if not hasattr(operation, "get_contact_frames"):
        return [(frame, operation.speed, rrc.Zone.FINE) for frame in operation.get_frames()] # shovel: already a few frames
    contact = thin(operation.get_contact_frames()) # hover -> press -> back to hover
    high_in, high_out = [Frame([f.point.x, f.point.y, operation.clearance_z], f.xaxis, f.yaxis) for f in (contact[0], contact[-1])]
    frames = operation.get_frames()
    start = next(i for i, f in enumerate(frames) if f.point.distance_to_point(high_in.point) < STRAIGHT and angle(f, high_in) < STRAIGHT)
    # frames[0] is where the robot already is: the last stamp's end, seen from the new head
    transfer = []
    if start and lowest_mount(operation, [frames[0], high_in]) < lowest_mount(operation, frames[:start + 1]) - 1.0:
        transfer = frames[1:start] # one straight move would take the mount lower than planned: keep the planned path
    moves = [(frame, TRAVEL_SPEED, TRAVEL_ZONE) for frame in transfer + [high_in]]
    moves.append((contact[0], TRAVEL_SPEED, rrc.Zone.FINE)) # stop at the hover point, just above the sand
    moves += [(frame, operation.speed, rrc.Zone.FINE) for frame in contact[1:]] # press and back to hover at stamp speed
    moves.append((high_out, TRAVEL_SPEED, TRAVEL_ZONE))
    return moves

def print_stored(abb, instruction, name):
    # 'float_values' is a shared list of floats present within SetTool, SetWorkObject 
    values = abb.send_and_wait(rrc.Debug(instruction(name, feedback_level = 10001)), timeout = 10)["float_values"]
    frames = [
        Frame.from_quaternion(values[i+3: i+7], point = values[i:i+3])
        for i in range(0, len(values) - 6, 7)
    ]
    print(name, Frame.from_transformation(math.prod(map(Transformation.from_frame, frames), start = Transformation())))

def get_speed(start, end, speed):
    distance = start.point.distance_to_point(end.point)
    dot = abs(sum(a * b for a, b in zip(start.quaternion, end.quaternion)))
    turn_time = 2 * math.degrees(math.acos(min(1.0, dot))) / TURN_SPEED
    if turn_time < 0.01 or distance / speed >= turn_time:
        return speed, 100
    if distance < 0.1:
        return speed, 100.0 * TURN_SPEED / RRC_TURN_SPEED
    return max(0.1, distance / turn_time), 100

def wait(future, show):
    while True:
        try:
            future.result(timeout = 1.0)
            return show()
        except rrc.TimeoutException:
            show()

def log_done(pending, log, last, show):
    # waits for each sent move in turn and writes how long it really took; returns the time the last one finished
    while pending:
        future, row = pending.pop(0)
        wait(future, show)
        now = time.time()
        log.writerow(row + [round(now - last, 2)])
        last = now
    return last

def run(abb, operations, log):
    tcp, (_, mounted) = None, get_tcp(operations[0])
    motion = rrc.Motion.JOINT if JOINT_FIRST else rrc.Motion.LINEAR
    moves = [robot_moves(operation) for operation in operations]
    log.writerow(["operation", "type", "tcp", "move", "x", "y", "z", "speed", "zone (-1 = fine)", "planned_s", "actual_s"])
    last = time.time()
    done, total, futures = 0, sum(len(m) for m in moves), []
    def show():
        finished = done + sum(future.done for future in futures)
        bar = "#" * (20 * finished // total)
        print(f"\r[{bar:<20}] {100 * finished // total}%  operation {number} of {len(operations)}: {operation.__class__.__name__} ({tcp})   ", end="", flush=True)

    for number, operation in enumerate(operations, start = 1):
        new_tcp, tool = get_tcp(operation)
        if tool != mounted:
            input(f"\nSwap the {mounted} for the {tool}, step away, then press Enter: ")
            mounted = tool
        if new_tcp != tcp:
            tcp = new_tcp
            abb.send(rrc.SetTool(tcp))
            previous = abb.send_and_wait(rrc.GetFrame(), timeout = 10)
            print(f"\nTCP:{tcp}")


        futures, pending = [], []
        for move, (frame, speed, zone) in enumerate(moves[number - 1], start = 1):
            speed, override = get_speed(previous, frame, speed)
            abb.send(rrc.SetMaxSpeed(override, MAX_SPEED))
            futures.append(abb.send(rrc.MoveToFrame(frame, speed, zone, motion, rrc.FeedbackLevel.DONE)))
            planned = previous.point.distance_to_point(frame.point) / (speed * override / 100) # s, without acceleration
            pending.append((futures[-1], [number, operation.__class__.__name__, tcp, move, *[round(v, 2) for v in frame.point], round(speed, 2), zone, round(planned, 2)]))
            if ONE_MOVE:
                last = log_done(pending, log, last, show)
            previous, motion = frame, rrc.Motion.LINEAR
        last = log_done(pending, log, last, show)
        done += len(futures)
    print(f"\nall {len(operations)} operations done")

def main():
    operations = load_operations()    # safe heights are already in the frames (above() in each operation)
    ros = rrc.RosClient()
    try:
        ros.run()
        abb = rrc.AbbClient(ros, '/rob1')
        print('Connected.')
        for name in sorted({get_tcp(op)[0] for op in operations}):
            print_stored(abb, rrc.SetTool, name)
        print_stored(abb, rrc.SetWorkObject, WOBJ)
        if input(f"Mount the {get_tcp(operations[0])[1]}. The robot will move. Check the values above, then type go:").strip() != "go":
            raise SystemExit("cancelled")
        abb.send(rrc.SetWorkObject(WOBJ))
        # sets the work object to the sandbox frame
        abb.send(rrc.SetAcceleration(ACCEL, ACCEL))
        # sets the acceleration for linear and joint moves
        os.makedirs(LOGS, exist_ok = True)
        path = os.path.join(LOGS, time.strftime("run_%Y%m%d_%H%M%S.csv"))
        with open(path, "w", newline = "") as stream:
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
    main()
