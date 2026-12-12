import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector


class SandOperation:
    """Base class for robot operations on the sand."""

    TCP = None

    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0, io=None):
        self.frame = frame
        self.speed = speed
        self.force_limit = force_limit
        self.safe_height = safe_height
        self.io = io

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed}, io: {self.io}, force limit: {self.force_limit})"

    def get_frames(self):
        raise NotImplementedError

    def get_steps(self):
        """Returns (frame, speed, io) tuples for execution."""
        return [(f, self.speed, self.io) for f in self.get_frames()]

    def params(self):
        return {}

    def above(self, frame):
        return frame.translated(Vector(0, 0, self.safe_height))

    def flange_transformation(self, frame):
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
            "io": self.io,
            "params": self.params(),
            "tcp": [list(self.TCP.point), list(self.TCP.xaxis), list(self.TCP.yaxis)],
        }

    @classmethod
    def from_dict(cls, data):
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]

        return operation_class(
            frame,
            speed=data["speed"],
            force_limit=data["force_limit"],
            safe_height=data["safe_height"],
            io=data.get("io"),
            **data["params"]
        )


class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth

    def params(self):
        return {"depth": self.depth}

    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        return [
            self.above(self.frame),
            press_frame,
            self.above(self.frame)
        ]


class Excavation(SandOperation):
    """Pushes the teeth in, drags the bucket along the frame x-axis, then scoops and lifts out."""

    def __init__(self, frame, depth=20.0, length=60.0, scoop_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth
        self.length = length
        self.scoop_angle = scoop_angle

    def params(self):
        return {
            "depth": self.depth,
            "length": self.length,
            "scoop_angle": self.scoop_angle
        }

    def get_frames(self):
        enter_frame = self.frame.translated(self.frame.zaxis * self.depth)
        drag_frame = enter_frame.translated(self.frame.xaxis * self.length)
        scoop_frame = drag_frame.rotated(math.radians(self.scoop_angle), drag_frame.yaxis, drag_frame.point)

        return [
            self.above(self.frame),
            enter_frame,
            drag_frame,
            scoop_frame,
            self.above(scoop_frame)
        ]


class Drawing(SandOperation):
    """Minimal container for explicit Grasshopper toolpaths with per-waypoint speed and IO."""

    def __init__(self, frame, path_frames, path_speeds=None, path_ios=None, **kwargs):
        super().__init__(frame, **kwargs)
        self.path_frames = [
            item if isinstance(item, Frame)
            else Frame(Point(*item[0]), Vector(*item[1]), Vector(*item[2]))
            for item in path_frames
        ]
        if not self.path_frames:
            raise ValueError("Drawing path is empty")

        n = len(self.path_frames)
        self.path_speeds = [float(s) for s in path_speeds] if path_speeds is not None else [float(self.speed)] * n
        self.path_ios = list(path_ios) if path_ios is not None else [self.io] * n

    def params(self):
        return {
            "path_frames": [
                [list(f.point), list(f.xaxis), list(f.yaxis)]
                for f in self.path_frames
            ],
            "path_speeds": self.path_speeds,
            "path_ios": self.path_ios,
        }

    def get_frames(self):
        return list(self.path_frames)

    def get_steps(self):
        return list(zip(self.path_frames, self.path_speeds, self.path_ios))


OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Drawing": Drawing,
}


class Sequence:
    """An ordered list of SandOperations."""

    def __init__(self):
        self.operations = []

    def __str__(self):
        return f"SandSequence with {len(self.operations)} operations, {len(self.get_frames())} frames"

    def __len__(self):
        return len(self.operations)

    def add_operation(self, operation):
        self.operations.append(operation)

    def get_frames(self):
        return [
            frame
            for operation in self.operations
            for frame in operation.get_frames()
        ]

    def to_dict(self):
        return {
            "operations": [
                operation.to_dict()
                for operation in self.operations
            ]
        }

    @classmethod
    def from_dict(cls, data):
        sequence = cls()
        for item in data["operations"]:
            sequence.add_operation(SandOperation.from_dict(item))
        return sequence


def load_tcps(config_path):
    tcps = json_load(config_path)["tcp"]
    for name, operation_class in OPERATIONS.items():
        tcp = tcps[name]
        operation_class.TCP = Frame(
            Point(*tcp["point"]),
            Vector(*tcp["xaxis"]),
            Vector(*tcp["yaxis"])
        )