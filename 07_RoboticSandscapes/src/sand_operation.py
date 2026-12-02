import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector

# Parent Class for all robot operations on sand
# Subclasses inherit attributes and methods from parent class, able to implement their own methods
class SandOperation:
    """One robot action on the sand. Subclasses set their TCP and build their own frames in get_frames().
        Attributes:
            frame: Frame, where the operation happens, in the sand-box (wobj) frame, z-axis down into the sand
            speed: float, robot speed in mm/s
            force_limit: float or None, N; None = position only, no force feedback
            safe_height: float, mm, how far above the frame the tool approaches and leaves
    """
    TCP = None  # the tool centre point, a frame in flange coordinates; each subclass gets its own from config.json (load_tcps)

    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0):
        self.frame = frame              # where the operation happens, in the sand-box frame
        self.speed = speed              # mm/s
        self.force_limit = force_limit  # N; None = position only
        self.safe_height = safe_height  # mm above the frame, for approach and retract

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed}, force limit: {self.force_limit})"

    def get_frames(self):
        # list of TCP frames the robot moves through, in the sand-box frame
        # we set this to NotImplementedError so that subclasses have to implement their own get_frames() method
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
        }

    @classmethod
    def from_dict(cls, data):
        # picks the right subclass by its name, e.g. SandOperation.from_dict(d) -> Compaction
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]
        return operation_class(frame, speed=data["speed"], force_limit=data["force_limit"], safe_height=data["safe_height"], **data["params"])


class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""

    def __init__(self, frame, depth=20.0, **kwargs):
        # inherits the __init__ from SandOperation
        # super() required for us to create subclasses of SandOperation that do need to be a part of the parent class
        # kwargs allows the subclasses to pass in extra parameters (depth) without breaking the parent class
        # frame required to be defined because it was not defined in the parent class with a default value
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head presses below the frame

    def params(self):
        return {"depth": self.depth}

    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        return [self.above(self.frame), press_frame, self.above(self.frame)]


class Excavation(SandOperation):
    """Pushes the teeth in, drags the bucket along the frame x-axis, then scoops (tilts back) and lifts out."""

    def __init__(self, frame, depth=20.0, length=60.0, scoop_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        # adds depth, length and scoop angle to the attributes of the Excavation subclass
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


class CurveDrag(SandOperation):
    """Drag continuously with a tilted shovel."""

    def __init__(self, frame, path, scoop_angle=0.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.path = path
        self.scoop_angle = scoop_angle

    def params(self):
        return {
            "path": self.path,
            "scoop_angle": self.scoop_angle
        }

    def get_frames(self):

        surface_frames = []
        cut_frames = []

        for point, xaxis, yaxis, depth in self.path:

            frame = Frame(
                Point(*point),
                Vector(*xaxis),
                Vector(*yaxis)
            )

            # Move down into the sand
            cut_frame = frame.translated(
                frame.zaxis * depth
            )

            # Tilt the shovel at EVERY point
            cut_frame = cut_frame.rotated(
                math.radians(self.scoop_angle),
                cut_frame.yaxis,
                cut_frame.point
            )

            # Keep the same tilt above the sand
            surface_frame = Frame(
                frame.point,
                cut_frame.xaxis,
                cut_frame.yaxis
            )

            surface_frames.append(surface_frame)
            cut_frames.append(cut_frame)

        if len(cut_frames) < 2:
            raise ValueError("CurveDrag needs at least 2 frames")

        approach = self.above(surface_frames[0])
        retract = self.above(surface_frames[-1])

        return [approach] + cut_frames + [retract]



# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "CurveDrag": CurveDrag,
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
    # role of classmethod allows classes to be called by method and return an instance of the class
    # converts a dictionary representation of a sequence back into a Sequence object with the correct subclasses of SandOperation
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
        tcp = tcps["Excavation"] if name == "CurveDrag" else tcps[name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
