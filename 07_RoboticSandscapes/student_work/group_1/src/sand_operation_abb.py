import math

from compas.geometry import Frame

# Library of robot motions on the sand, used by sand_design (GH) and send_to_robot_abb.py
# Units: mm, mm/s, degrees. Frames are in the sand box work object ob_MAS_Sandbox (top edge z = 0)
# A surface frame sits on the sand with its z-axis pointing down into the sand


# Parent class for all robot operations on sand
class SandOperation:
    """One robot action on the sand. Subclasses say which poses the tool presses through in get_poses().
        Attributes:
            frame: Frame on the sand surface, z-axis down into the sand
            speed: float, mm/s near and in the sand
            travel_z: float, mm, height of the first and last target (the robot travels between operations up here)
            roll: float, degrees, the whole tool turned about its own axis (to keep it off the walls)
    """
    TCP = "t_Stamp"     # name of the tool data on the robot (data/settings.json, tcps)
    HOVER = 8.0         # vertical mm above the sand; approach and retreat follow the tool axis
    RETURN = "retrace"  # "retrace": back through the poses to the first one, then up; "lift": up from the last one

    def __init__(self, frame, speed=5.0, travel_z=50.0, roll=0.0):
        self.frame = frame
        self.speed = speed
        self.travel_z = travel_z
        self.roll = roll

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed})"

    def get_poses(self):
        # list of (surface frame, pressed pose) pairs, in order; each subclass builds its own
        raise NotImplementedError

    def params(self):
        # the parameters of this operation type, as a dict; subclasses return their own
        return {}

    def hover(self, surface, pose):
        # pull back along the same tilted axis to the requested height above the sand
        cosine = pose.zaxis.dot(surface.zaxis)
        height = getattr(self, "hover_height", self.HOVER)
        return Frame(surface.point - pose.zaxis * (height / cosine), pose.xaxis, pose.yaxis)

    def get_targets(self):
        # (frame, speed, kind) for every target; kind: "travel" (at travel_z), "hover" (just above the sand), "work" (in the sand)
        frames = self.get_frames()
        kinds = ["travel", "hover"] + ["work"] * (len(frames) - 4) + ["hover", "travel"]
        return [(frame, self.speed, kind) for frame, kind in zip(frames, kinds)]

    def high(self, frame):
        # the same frame lifted (or lowered) to the travel height
        return Frame([frame.point.x, frame.point.y, self.travel_z], frame.xaxis, frame.yaxis)

    def get_frames(self):
        # every target in order: high -> hover -> pressed poses (-> back) -> hover -> high
        pairs = self.get_poses()
        # turn every pose about its own axis by roll (keeps the contact point, moves the rest of the tool)
        poses = [pose.rotated(math.radians(self.roll), pose.zaxis, pose.point) for surface, pose in pairs]
        surfaces = [surface for surface, pose in pairs]
        if self.RETURN == "retrace":
            route = poses + poses[-2::-1]
            last = self.hover(surfaces[0], poses[0])
        else:
            route = poses
            last = self.hover(surfaces[-1], poses[-1])
        first = self.hover(surfaces[0], poses[0])
        return [self.high(first), first] + route + [last, self.high(last)]

    def to_dict(self):
        # for data/out_operations.json
        return {
            "type": self.__class__.__name__,
            "frame": [list(self.frame.point), list(self.frame.xaxis), list(self.frame.yaxis)],
            "speed": self.speed,
            "travel_z": self.travel_z,
            "roll": self.roll,
            "params": self.params(),
        }

    @classmethod
    def from_dict(cls, data):
        # picks the right subclass by its name, e.g. SandOperation.from_dict(d) -> Press
        frame = Frame(*data["frame"])
        return OPERATIONS[data["type"]](frame, speed=data["speed"], travel_z=data["travel_z"], roll=data["roll"], **data["params"])

# Stamps: the tool presses in along its own (tilted) axis; each subclass adds its own second movement
class Stamp(SandOperation):
    """Holds every stamp value; the subclasses only use the ones they need."""

    def __init__(self, frame, depth=1.0, tilt=0.0, extra_depth=0.0, shift=0.0, shift_direction=90.0, twist=0.0, plate_angle=5.0, stamp_shape=None, hover_height=None, **kwargs):
        # kwargs passes speed, travel_z and roll on to SandOperation
        super().__init__(frame, **kwargs)
        self.depth = depth                      # mm, first press, measured straight down from the sand
        self.tilt = tilt                        # degrees, tool leaning about the frame's y-axis
        self.extra_depth = extra_depth          # mm, added for the second press
        self.shift = shift                      # mm, PressShift: how far the second press moves
        self.shift_direction = shift_direction  # degrees in the frame's xy plane, 0 = frame x
        self.twist = twist                      # degrees, Twist: turn about the sand normal
        self.plate_angle = plate_angle          # degrees, PlateRock: rocking angle each way
        if stamp_shape not in (None, "hexagon", "rhombus", "triangle"):
            raise ValueError("Stamp shape must be hexagon, rhombus or triangle.")
        self.stamp_shape = stamp_shape          # physical head; separate from its calibrated TCP name
        self.hover_height = self.HOVER if hover_height is None else float(hover_height)
        if not math.isfinite(self.hover_height) or self.hover_height < 0:
            raise ValueError("Hover height must be finite and nonnegative.")

    def params(self):
        values = {"depth": self.depth, "tilt": self.tilt, "extra_depth": self.extra_depth, "shift": self.shift,
                  "shift_direction": self.shift_direction, "twist": self.twist, "plate_angle": self.plate_angle}
        if self.stamp_shape is not None:
            values["stamp_shape"] = self.stamp_shape
        if self.hover_height != self.HOVER:
            values["hover_height"] = self.hover_height
        return values

    def pose(self, surface, depth, tilt, twist=0.0):
        # lean the tool by tilt, twist it, then push it in along its own axis until the tip is depth below the sand
        axis = surface.zaxis.cross(surface.xaxis)
        pose = surface.rotated(math.radians(tilt), axis, surface.point)
        pose = pose.rotated(math.radians(twist), surface.zaxis, surface.point)
        return pose.translated(pose.zaxis * (depth / pose.zaxis.dot(surface.zaxis)))

class Press(Stamp):
    """One press."""

    def get_poses(self):
        return [(self.frame, self.pose(self.frame, self.depth, self.tilt))]

class Rock(Stamp):
    """Press, then press again with the opposite tilt (and extra depth)."""

    def get_poses(self):
        return [(self.frame, self.pose(self.frame, self.depth, self.tilt)),
                (self.frame, self.pose(self.frame, self.depth + self.extra_depth, -self.tilt))]

class PressShift(Stamp):
    """Press, then slide by shift (in shift_direction) and press again with the opposite tilt."""

    def get_poses(self):
        f = self.frame
        a = math.radians(self.shift_direction)
        moved = Frame(f.point + (f.xaxis * math.cos(a) + f.yaxis * math.sin(a)) * self.shift, f.xaxis, f.yaxis)
        return [(f, self.pose(f, self.depth, self.tilt)),
                (moved, self.pose(moved, self.depth + self.extra_depth, -self.tilt))]

class Twist(Stamp):
    """Press, then twist about the sand normal while pressing deeper."""

    def get_poses(self):
        return [(self.frame, self.pose(self.frame, self.depth, self.tilt)),
                (self.frame, self.pose(self.frame, self.depth + self.extra_depth, self.tilt, self.twist))]

class PlateRock(Stamp):
    """Press straight down, rock to +plate_angle and -plate_angle about the buried tip, back to straight, lift."""
    RETURN = "lift"

    def get_poses(self):
        press = self.frame.translated(self.frame.zaxis * self.depth)
        axis = self.frame.zaxis.cross(self.frame.xaxis)
        return [(self.frame, press.rotated(math.radians(a), axis, press.point)) for a in (0.0, self.plate_angle, -self.plate_angle, 0.0)]

# Carving: the blade works at points (stations) along a curve; each station is a small class picked by a character
class CarveStation:
    """One work point on a carve curve. Subclasses say which poses the blade goes through there.
        Attributes:
            frame: Frame on the sand, x-axis along the curve, z-axis down into the sand
            depth: float, mm below the sand
            angle: float, degrees, side presses tilt the blade about the curve direction
            shift: float, mm, side presses move the blade sideways
            speed: float, mm/s
            side: +1 = the side press goes to the left of the curve direction first, -1 = right
    """
    STAYS_IN = False  # True: the blade stays in the sand to and from this station (drag, zigzag), unless a neighbour LIFTS
    LIFTS = False     # True: the blade always comes down and lifts out at this station

    def __init__(self, frame, depth=1.0, angle=0.0, shift=0.0, speed=5.0, side=1):
        self.frame = frame
        self.depth = depth
        self.angle = angle
        self.shift = shift
        self.speed = speed
        self.side = side

    def centre(self):
        # the blade straight down at depth
        return self.frame.translated(self.frame.zaxis * self.depth)

    def side_pose(self, side):
        # moved sideways by shift and tilted by angle about the curve direction (side +1 left, -1 right)
        f = self.centre()
        f = f.translated(f.yaxis * (-side * self.shift))
        return f.rotated(math.radians(side * self.angle), f.xaxis, f.point)

    def poses(self, index):
        # poses in the sand at this station; index = the station's number along the curve
        raise NotImplementedError

    def to_dict(self):
        return {"type": self.__class__.__name__, "frame": [list(self.frame.point), list(self.frame.xaxis), list(self.frame.yaxis)],
                "depth": self.depth, "angle": self.angle, "shift": self.shift, "speed": self.speed, "side": self.side}

    @classmethod
    def from_dict(cls, data):
        data = dict(data)
        return STATIONS[data.pop("type")](Frame(*data.pop("frame")), **data)

class SidePress(CarveStation):
    """1: centre -> one side -> centre."""

    def poses(self, index):
        return [self.centre(), self.side_pose(self.side), self.centre()]

class DoublePress(CarveStation):
    """2: centre -> one side -> the other side -> centre."""

    def poses(self, index):
        return [self.centre(), self.side_pose(self.side), self.side_pose(-self.side), self.centre()]

class Zigzag(CarveStation):
    """3: one side pose, alternating sides from station to station; stays in the sand."""
    STAYS_IN = True

    def poses(self, index):
        return [self.side_pose(self.side if index % 2 == 0 else -self.side)]

class Drag(CarveStation):
    """4: passes straight through the centre; stays in the sand."""
    STAYS_IN = True

    def poses(self, index):
        return [self.centre()]

class CurveStamp(CarveStation):
    """5: comes down, presses the centre, lifts out."""
    LIFTS = True

    def poses(self, index):
        return [self.centre()]

# every station type that CarveStation.from_dict can rebuild
STATIONS = {"SidePress": SidePress, "DoublePress": DoublePress, "Zigzag": Zigzag, "Drag": Drag, "CurveStamp": CurveStamp}


class CarvePath(SandOperation):
    """Carving along one curve: its stations in order, dragging along the curve between them or lifting out.
        Attributes:
            stations: list of CarveStation objects (any mix of types)
            paths: per gap between stations, the curve points the drag follows: [[point, xaxis, yaxis], depth, speed]
            closure: same, after the last station back round to the start (closed curves only)
            continuous: True = side and double presses also stay in the sand between stations
    """
    TCP = "t_Carve"

    def __init__(self, frame, stations, paths=None, closure=None, continuous=False, tcp="t_Carve", **kwargs):
        super().__init__(frame, **kwargs)
        # stations may come as objects (GH) or as dicts (out_operations.json)
        self.stations = [s if isinstance(s, CarveStation) else CarveStation.from_dict(s) for s in stations]
        self.paths = paths or [[] for s in self.stations[1:]]
        self.closure = closure or []
        self.continuous = continuous
        self.TCP = tcp   # older job files without "tcp" carve with t_Carve

    def params(self):
        return {"stations": [s.to_dict() for s in self.stations], "paths": self.paths, "closure": self.closure, "continuous": self.continuous, "tcp": self.TCP}

    def stays_in(self, a, b):
        # does the blade stay in the sand from station a to station b?
        if a.LIFTS or b.LIFTS:
            return False
        return a.STAYS_IN or b.STAYS_IN or self.continuous

    def drag(self, path):
        # the curve points between two stations: (surface frame, blade pushed down to its depth, speed)
        return [(Frame(*f), Frame(*f).translated(Frame(*f).zaxis * depth), speed) for f, depth, speed in path]

    def get_targets(self):
        # (frame, speed, kind) for every target: travel -> hover -> work ... -> hover -> travel, for every stretch in the sand
        targets, inside = [], False
        for k, station in enumerate(self.stations):
            poses = station.poses(k)
            if not inside:
                # come down to the first pose (a zigzag starts at the centre), stopping at the hover point above it
                if isinstance(station, Zigzag):
                    poses = [station.centre()] + poses
                hover = self.hover(station.frame, poses[0])
                targets += [(self.high(hover), station.speed, "travel"), (hover, station.speed, "hover")]
            elif not isinstance(station, Zigzag):
                # still in the sand: follow the curve to this station (a zigzag cuts straight across)
                targets += [(pose, speed, "work") for surface, pose, speed in self.drag(self.paths[k - 1])]
            targets += [(pose, station.speed, "work") for pose in poses]
            surface = station.frame
            last = k == len(self.stations) - 1
            inside = not last and self.stays_in(station, self.stations[k + 1])
            if last and self.closure and not isinstance(station, Zigzag) and self.stays_in(station, self.stations[0]):
                # closed curve: drag on round to the start before lifting
                dragged = self.drag(self.closure)
                targets += [(pose, speed, "work") for s, pose, speed in dragged]
                surface = dragged[-1][0]
            if not inside:
                # lift out: back along the tool axis to the hover point, then up to the travel height
                hover = self.hover(surface, targets[-1][0])
                targets += [(hover, station.speed, "hover"), (self.high(hover), station.speed, "travel")]
        return targets

    def get_frames(self):
        return [frame for frame, speed, kind in self.get_targets()]

# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Press": Press,
    "Rock": Rock,
    "PressShift": PressShift,
    "Twist": Twist,
    "PlateRock": PlateRock,
    "CarvePath": CarvePath,
}

class Sequence:
    """An ordered list of SandOperations: the whole job for the robot, in the order it runs.
        Attributes:
            operations: list of SandOperation objects
    """
    def __init__(self):
        self.operations = []

    def __str__(self):
        return f"Sequence with {len(self.operations)} operations, {len(self.get_frames())} frames"

    def __len__(self):
        return len(self.operations)

    def add_operation(self, operation):
        self.operations.append(operation)

    def get_frames(self):
        # every target of every operation, in order
        return [frame for operation in self.operations for frame in operation.get_frames()]

    def to_dict(self):
        # for data/out_operations.json
        return {"operations": [operation.to_dict() for operation in self.operations]}

    @classmethod
    def from_dict(cls, data):
        # rebuilds a Sequence with the right subclass for every operation
        sequence = cls()
        for item in data["operations"]:
            sequence.add_operation(SandOperation.from_dict(item))
        return sequence
