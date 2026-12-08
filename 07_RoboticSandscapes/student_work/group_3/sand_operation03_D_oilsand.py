
import math

from compas.data import json_load
from compas.geometry import Frame, Point, Transformation, Vector


class SandOperation:

    TCP = None

    def __init__(self, frame, speed=20.0,
                 force_limit=None, safe_height=50.0):

        self.frame = frame
        self.speed = speed
        self.force_limit = force_limit
        self.safe_height = safe_height

    def __str__(self):

        return (
            f"{self.__class__.__name__} "
            f"({self.params()}, speed: {self.speed}, "
            f"force limit: {self.force_limit})"
        )

    def get_frames(self):

        raise NotImplementedError

    def params(self):

        return {}

    def above(self, frame):

        return frame.translated(
            Vector(0, 0, self.safe_height)
        )

    def flange_transformation(self, frame):

        if self.TCP is None:
            raise ValueError("TCP is not set")

        return (
            Transformation.from_frame(frame)
            * Transformation.from_frame(self.TCP).inverse()
        )

    def to_dict(self):

        return {
            "type": self.__class__.__name__,
            "frame": [
                list(self.frame.point),
                list(self.frame.xaxis),
                list(self.frame.yaxis)
            ],
            "speed": self.speed,
            "force_limit": self.force_limit,
            "safe_height": self.safe_height,
            "params": self.params(),
            "tcp": [
                list(self.TCP.point),
                list(self.TCP.xaxis),
                list(self.TCP.yaxis)
            ]
        }

    @classmethod
    def from_dict(cls, data):

        point, xaxis, yaxis = data["frame"]

        frame = Frame(
            Point(*point),
            Vector(*xaxis),
            Vector(*yaxis)
        )

        operation_class = OPERATIONS[data["type"]]

        return operation_class(
            frame,
            speed=data["speed"],
            force_limit=data["force_limit"],
            safe_height=data["safe_height"],
            **data["params"]
        )


# COMPACTION

class Compaction(SandOperation):

    def __init__(self, frame, depth=20.0,
                 approach=True, retract=True,
                 press_axis="Z", **kwargs):

        super().__init__(frame, **kwargs)

        self.depth = depth
        self.approach = approach
        self.retract = retract
        self.press_axis = press_axis

    def params(self):

        return {
            "depth": self.depth,
            "approach": self.approach,
            "retract": self.retract,
            "press_axis": self.press_axis
        }

    def get_frames(self):

        axes = {
            "X": self.frame.xaxis,
            "-X": -self.frame.xaxis,
            "Y": self.frame.yaxis,
            "-Y": -self.frame.yaxis,
            "Z": self.frame.zaxis,
            "-Z": -self.frame.zaxis
        }

        axis = axes[self.press_axis]

        press_frame = self.frame.translated(
            axis * self.depth
        )

        frames = []

        if self.approach:
            frames.append(self.above(self.frame))
            frames.append(self.frame)

        frames.append(press_frame)

        if self.retract:

            lift = (
                self.frame.point.z
                + self.safe_height
                - press_frame.point.z
            )

            frames.append(
                press_frame.translated(
                    Vector(0, 0, lift)
                )
            )

        return frames


# EXCAVATION

class Excavation(SandOperation):

    def __init__(self, frame, depth=20.0,
                 length=60.0, scoop_angle=30.0,
                 **kwargs):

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

        enter_frame = self.frame.translated(
            self.frame.zaxis * self.depth
        )

        drag_frame = enter_frame.translated(
            self.frame.xaxis * self.length
        )

        scoop_frame = drag_frame.rotated(
            math.radians(self.scoop_angle),
            drag_frame.yaxis,
            drag_frame.point
        )

        return [
            self.above(self.frame),
            enter_frame,
            drag_frame,
            scoop_frame,
            self.above(scoop_frame)
        ]


# DRAWING

class Drawing(SandOperation):

    def __init__(self, frame, path_frames,
                 approach=True, retract=True,
                 **kwargs):

        super().__init__(frame, **kwargs)

        self.approach = approach
        self.retract = retract

        self.path_frames = []

        for item in path_frames:

            if isinstance(item, Frame):

                self.path_frames.append(item)

            else:

                point, xaxis, yaxis = item

                self.path_frames.append(
                    Frame(
                        Point(*point),
                        Vector(*xaxis),
                        Vector(*yaxis)
                    )
                )

        if not self.path_frames:
            raise ValueError("Drawing path is empty")

    def params(self):

        return {
            "path_frames": [
                [
                    list(f.point),
                    list(f.xaxis),
                    list(f.yaxis)
                ]
                for f in self.path_frames
            ],
            "approach": self.approach,
            "retract": self.retract
        }

    def get_frames(self):

        first = self.path_frames[0]
        last = self.path_frames[-1]

        frames = []

        if self.approach:
            frames.append(self.above(first))

        frames.extend(self.path_frames)

        if self.retract:
            frames.append(self.above(last))

        return frames


# OPERATIONS

OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Drawing": Drawing
}


# SEQUENCE

class Sequence:

    def __init__(self):

        self.operations = []

    def __str__(self):

        return (
            f"SandSequence with "
            f"{len(self.operations)} operations, "
            f"{len(self.get_frames())} frames"
        )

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

            sequence.add_operation(
                SandOperation.from_dict(item)
            )

        return sequence


# LOAD TCPS

def load_tcps(config_path):

    tcps = json_load(config_path)["tcp"]

    for name, operation_class in OPERATIONS.items():

        tcp = tcps[name]

        operation_class.TCP = Frame(
            Point(*tcp["point"]),
            Vector(*tcp["xaxis"]),
            Vector(*tcp["yaxis"])
        )
