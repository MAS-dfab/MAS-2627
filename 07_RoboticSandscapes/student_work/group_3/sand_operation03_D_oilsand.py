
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

    TCP = None

    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0):
        self.frame = frame
        self.speed = speed
        self.force_limit = force_limit
        self.safe_height = safe_height

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed}, force limit: {self.force_limit})"

    def get_frames(self):
        # list of TCP frames the robot moves through
        raise NotImplementedError

    def params(self):
        # the parameters of this operation type
        return {}

    def above(self, frame):
        # the same frame, lifted straight up (world z) by safe_height
        return frame.translated(Vector(0, 0, self.safe_height))

    def flange_transformation(self, frame):
        # moves the tool so that its TCP sits on the frame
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
            "tcp": [list(self.TCP.point), list(self.TCP.xaxis), list(self.TCP.yaxis)],
        }

    @classmethod
    def from_dict(cls, data):
        # picks the right subclass by its name
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]

        return operation_class(
            frame,
            speed=data["speed"],
            force_limit=data["force_limit"],
            safe_height=data["safe_height"],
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
    """Follows a continuous toolpath generated in Grasshopper."""

    def __init__(self, frame, path_frames, **kwargs):
        super().__init__(frame, **kwargs)

        self.path_frames = []

        for item in path_frames:
            if isinstance(item, Frame):
                self.path_frames.append(item)
            else:
                point, xaxis, yaxis = item
                self.path_frames.append(
                    Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
                )

        if not self.path_frames:
            raise ValueError("Drawing path is empty")

    def params(self):
        return {
            "path_frames": [
                [list(f.point), list(f.xaxis), list(f.yaxis)]
                for f in self.path_frames
            ]
        }

    def get_frames(self):
        first = self.path_frames[0]
        last = self.path_frames[-1]

        return [
            self.above(first),
            *self.path_frames,
            self.above(last)
        ]


# every operation type that from_dict can rebuild
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Drawing": Drawing,
}


class Sequence:
    """An ordered list of SandOperations: the whole job for the robot, in the order it runs."""

    def __init__(self):
        self.operations = []

    def __str__(self):
        return f"SandSequence with {len(self.operations)} operations, {len(self.get_frames())} frames"

    def __len__(self):
        return len(self.operations)

    def add_operation(self, operation):
        self.operations.append(operation)

    def get_frames(self):
        # every TCP frame of every operation, in order
        return [
            frame
            for operation in self.operations
            for frame in operation.get_frames()
        ]

    def to_dict(self):
        # for data/out_operations.json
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
    # reads the TCP frames from config.json
    tcps = json_load(config_path)["tcp"]

    for name, operation_class in OPERATIONS.items():
        tcp = tcps[name]
        operation_class.TCP = Frame(
            Point(*tcp["point"]),
            Vector(*tcp["xaxis"]),
            Vector(*tcp["yaxis"])
        )
