import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector


class SandOperation:
    """One robot action on the sand. Subclasses set their TCP and build their own frames in get_frames().
        Attributes:
            frame: Frame, where the operation happens, in the sand-box (wobj) frame, z-axis down into the sand
            speed: float, robot speed in mm/s
            force_limit: float or None, N; None = position only, no force feedback
            safe_height: float, mm, how far above the frame the tool approaches and leaves
    """
    TCP = None  # the tool centre point, a frame in flange coordinates; each subclass gets its own from config.json (load_tcps)
    BL_R = 0.0
    
    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0, pause=0.0):
        self.frame = frame              # where the operation happens, in the sand-box frame
        self.speed = speed              # mm/s
        self.force_limit = force_limit  # N; None = position only
        self.safe_height = safe_height  # mm above the frame, for approach and retract
        self.pause = pause              # seconds, how long to pause at the operation point

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed}, force limit: {self.force_limit})"

    def get_frames(self):
        # list of TCP frames the robot moves through, in the sand-box frame
        raise NotImplementedError

    def params(self):
        # the parameters of this operation type, as a dict; subclasses return their own
        return {}

    def above(self, frame):
        # the same frame, lifted straight up (world z) by safe_height
        return frame.translated(Vector(0, 0, self.safe_height))

    def flange_transformation(self, frame):
        # moves the tool (in flange coordinates) so that its TCP sits on the frame, e.g. to preview the shovel mesh
        if self.TCP is None:
            raise ValueError(f"{self.__class__.__name__}.TCP is not set: call load_tcps(config_path) first")
        return Transformation.from_frame(frame) * Transformation.from_frame(self.TCP).inverse()

    def to_dict(self):
        return {
            "type": self.__class__.__name__,
            "frame": [list(self.frame.point), list(self.frame.xaxis), list(self.frame.yaxis)],
            "speed": self.speed,
            "force_limit": self.force_limit,
            "safe_height": self.safe_height,
            "params": self.params(),
            "tcp": [list(self.TCP.point), list(self.TCP.xaxis), list(self.TCP.yaxis)],  # for send_to_robot.py
            "pause": self.pause,

        }

    @classmethod
    def from_dict(cls, data):
        # picks the right subclass by its name, e.g. SandOperation.from_dict(d) -> Compaction
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]
        return operation_class(frame, speed=data["speed"], force_limit=data["force_limit"], safe_height=data["safe_height"], **data["params"], pause=data.get("pause", 0.0))


class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head presses below the frame
        

    def params(self):
        return {"depth": self.depth, "pause": self.pause}

    PAUSE_AT = 1  # index of the frame where the robot pauses, if pause > 0
    
    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        return [self.above(self.frame), press_frame, self.above(self.frame)]


class Traction(SandOperation):
    """Presses the shovel straight on to the sand and drags it along the x-axis."""

    def __init__(self, frame, depth=20.0, length=60.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head presses below the frame
        self.length = length  # mm, how far it drags along the frame x-axis

    def params(self):
        return {"depth": self.depth, "length": self.length}

    PAUSE_AT = 1  # index of the frame where the robot pauses, if pause > 0


    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        drag_frame = press_frame.translated(self.frame.xaxis * self.length)
        end_frame = self.frame.translated(self.frame.xaxis * self.length)
        return [self.above(self.frame), press_frame, drag_frame, self.above(end_frame)]


class Insertion(SandOperation):
    """Inserts the head of the tool into the sand."""

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head inserts into the sand

    def params(self):
        return {"depth": self.depth, "pause": self.pause}

    PAUSE_AT = 1  # index of the frame where the robot pauses, if pause > 0

    def get_frames(self):
        insert_frame = self.frame.translated(self.frame.zaxis * self.depth)
        return [self.above(self.frame), insert_frame, self.above(self.frame)]


class Excavation(SandOperation):
    """Pushes the teeth in, drags the bucket along the frame x-axis, then scoops (tilts back) and lifts out."""

    def __init__(self, frame, depth=20.0, length=60.0, scoop_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth              # mm, how deep the tip goes below the frame
        self.length = length            # mm, how far it drags along the frame x-axis
        self.scoop_angle = scoop_angle  # degrees, how far the tool tilts back at the end to hold the sand

    def params(self):
        return {"depth": self.depth, "length": self.length, "scoop_angle": self.scoop_angle}

    def get_frames(self):
        enter_frame = self.frame.translated(self.frame.zaxis * self.depth)
        drag_frame = enter_frame.translated(self.frame.xaxis * self.length)
        scoop_frame = drag_frame.rotated(math.radians(self.scoop_angle), drag_frame.yaxis, drag_frame.point)
        return [self.above(self.frame), enter_frame, drag_frame, scoop_frame, self.above(scoop_frame)]

class PathFollow(SandOperation):
    """Follows a list of points from Grasshopper without lifting to the safe plane between them.
    Goes up to the safe height once above the first point, moves through every point, then lifts once after the last.
    Every point uses the orientation of self.frame; put self.frame on the first point.
    """

    BL_R = 1.0

    def __init__(self, frame, points=None, depth=0.0, **kwargs):
        super().__init__(frame, **kwargs)
        # [[x, y, z], ...] in the sand-box frame; plain lists so they can be saved to JSON
        self.points = [list(point) for point in (points or [list(frame.point)])]
        self.depth = depth  # mm, extra push along the frame z-axis (down into the sand) at every point

    def params(self):
        return {"points": self.points, "depth": self.depth}

    PAUSE_AT = 1  # index of the frame where the robot pauses, if pause > 0

    def get_frames(self):
        path_frames = []
        for point in self.points:
            frame = Frame(Point(*point), self.frame.xaxis, self.frame.yaxis)
            path_frames.append(frame.translated(self.frame.zaxis * self.depth))
        return [self.above(path_frames[0])] + path_frames + [self.above(path_frames[-1])]

class CircularInsertion(Insertion):

    def __init__(self, frame, depth=20.0, radius=0.0, tilt=0.0, **kwargs):
        super().__init__(frame, depth=depth, **kwargs)
        self.radius = radius
        self.tilt = tilt

    def params(self):
        return {"depth": self.depth, "radius": self.radius, "tilt": self.tilt}

    def get_frames(self):
        insert_frame = self.frame.translated(self.frame.zaxis * self.depth)

        frames = [self.above(self.frame), insert_frame]

        steps = 36
        tilt = math.radians(self.tilt)

        for i in range(steps + 1):
            angle = 2 * math.pi * i / steps
            radial = (self.frame.xaxis * math.cos(angle) + self.frame.yaxis * math.sin(angle))
            tangent = (self.frame.xaxis * -math.sin(angle) + self.frame.yaxis * math.cos(angle))
            point = insert_frame.point + radial * self.radius
            frame = Frame(point, self.frame.xaxis, self.frame.yaxis)
            frame = frame.rotated(-tilt, tangent, frame.point)
            frames.append(frame)

        frames.append(insert_frame)
        frames.append(self.above(self.frame))

        return frames


# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Traction": Traction,
    "Excavation": Excavation,
    "Insertion": Insertion,
    "PathFollow": PathFollow,
    "CircularInsertion": CircularInsertion
}


class Sequence:
    """An ordered list of SandOperations: the whole job for the robot, in the order it runs.
        Attributes:
            operations: list of SandOperation objects
    """
    def __init__(self):
        self.operations =  []


    def __str__(self):
        return f"SandSequence with {len(self.operations)} operations, {len(self.get_frames())} frames"

    def __len__(self):
        return len(self.operations)

    def add_operation(self, operation):
        self.operations.append(operation)

    def get_frames(self):
        # every TCP frame of every operation, in order
        return [frame for operation in self.operations for frame in operation.get_frames()]

    def to_dict(self):
        # for data/out_operations.json
        return {"operations": [operation.to_dict() for operation in self.operations]}

    @classmethod
    def from_dict(cls, data):
        sequence = cls()
        for item in data["operations"]:
            sequence.add_operation(SandOperation.from_dict(item))
        return sequence


def load_tcps(config_path):
    # reads the TCP frames from config.json and gives each operation class its own TCP
    # config.json: "tcp": {"Compaction": {"point": [...], "xaxis": [...], "yaxis": [...]}, "Excavation": {...}}
    tcps = json_load(config_path)["tcp"]
    for name, operation_class in OPERATIONS.items():
        tcp_name = "Insertion" if name == "CircularInsertion" else name
        tcp = tcps[tcp_name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
