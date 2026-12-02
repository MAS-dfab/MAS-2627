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

    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0):
        self.frame = frame              # where the operation happens, in the sand-box frame
        self.speed = speed              # mm/s
        self.force_limit = force_limit  # N; None = position only
        self.safe_height = safe_height  # mm above the frame, for approach and retract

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


class Imprint(SandOperation):
    """One stamp with the triangle tool: goes in tilted by press_angle, comes out along a tilted direction (exit_angle).

    The frame sits on the sand surface where the stamp goes, z-axis down; the x-axis is the direction the tool leans to.
    Angles are measured from vertical and lean toward +x; negative = toward -x.
    Where the stamps go (e.g. sparse - dense - sparse along a line) is decided outside, see SandLine in design.gh.

    3 frames, all at safe_height above the sand except the press:
        approach: on the tilted tool axis, so the tool enters the sand straight along its own axis
        press:    depth below the sand surface (measured vertically)
        exit:     out along exit_direction, back up to safe_height; the tool keeps its press orientation
    Use a small safe_height (e.g. 10 mm) for dense stamps, so the moves between them stay short.
    """
    MAX_ANGLE = 80.0  # degrees; steeper angles make the approach / exit moves very long

    def __init__(self, frame, depth=10.0, press_angle=15.0, exit_angle=30.0, twist=0.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth              # mm, how deep the stamp goes, measured vertically below the sand surface
        self.press_angle = press_angle  # degrees, tilt of the tool while it presses in (rotation about the frame y-axis)
        self.exit_angle = exit_angle    # degrees, direction in which the tool leaves the sand, from vertical
        self.twist = twist              # degrees, turns the triangle about its own axis (which way its corner points)

    def params(self):
        return {"depth": self.depth, "press_angle": self.press_angle, "exit_angle": self.exit_angle, "twist": self.twist}

    def get_frames(self):
        for name in ("press_angle", "exit_angle"):
            if abs(getattr(self, name)) >= self.MAX_ANGLE:
                raise ValueError(f"Imprint.{name} must be between -{self.MAX_ANGLE} and {self.MAX_ANGLE} degrees")

        press = math.radians(self.press_angle)
        exit_ = math.radians(self.exit_angle)
        point = self.frame.point

        # tilt about the y-axis: the tool z-axis leans toward +x (same rotation as the scoop in Excavation)
        tool = self.frame.rotated(press, self.frame.yaxis, point)
        if self.twist:
            tool = tool.rotated(math.radians(self.twist), tool.zaxis, point)

        # leaving direction: up (against the frame z-axis) and forward along x by exit_angle
        exit_direction = self.frame.xaxis * math.sin(exit_) - self.frame.zaxis * math.cos(exit_)

        approach_frame = tool.translated(tool.zaxis * (-self.safe_height / math.cos(press)))
        press_frame = tool.translated(tool.zaxis * (self.depth / math.cos(press)))
        exit_frame = press_frame.translated(exit_direction * ((self.depth + self.safe_height) / math.cos(exit_)))
        return [approach_frame, press_frame, exit_frame]


# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Imprint": Imprint,
}


class Sequence:
    """An ordered list of SandOperations: the whole job for the robot, in the order it runs.
        Attributes:
            operations: list of SandOperation objects
    """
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
    # config.json: "tcp": {"Compaction": {...}, "Excavation": {...}, "Imprint": {...}}, each {"point": [...], "xaxis": [...], "yaxis": [...]}
    tcps = json_load(config_path)["tcp"]
    for name, operation_class in OPERATIONS.items():
        if name not in tcps:
            raise KeyError(f"config.json has no TCP for {name}: add \"{name}\" under \"tcp\"")
        tcp = tcps[name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
