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
        # picks the right subclass by its name, e.g. SandOperation.from_dict(d) -> Zen
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]
        return operation_class(frame, speed=data["speed"], force_limit=data["force_limit"], safe_height=data["safe_height"], **data["params"])

class Zen(SandOperation):
    """Makes a zen garden by dragging the teeth of the shovel along the world x and y axes."""

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head presses below the frame

    def params(self):
        return {"depth": self.depth}

    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        press_frame = press_frame.rotated(math.radians(30), press_frame.xaxis, press_frame.point)  # tilt a little to compact more sand
        press_frame = press_frame.rotated(math.radians(90), press_frame.zaxis, press_frame.point)        
# drag_frame = press_frame.translated(self.frame.xaxis * 300)  # drag a little along the frame x-axis to compact more sand
        drag_frame = press_frame.translated(self.frame.yaxis * 200)  # drag a little along the frame x-axis to compact more sand
        return [self.above(self.frame), press_frame, drag_frame, self.above(self.frame)]

class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth  # mm, how far the head presses below the frame

    def params(self):
        return {"depth": self.depth}

    def get_frames(self):
        press_frame = self.frame.translated(self.frame.zaxis * self.depth)
        press_frame = press_frame.rotated(math.radians(-30), press_frame.xaxis, press_frame.point)  # tilt a little to compact more sand
        drag_frame = press_frame.translated(self.frame.xaxis * 10.0)  # drag a little along the frame x-axis to compact more sand
        return [self.above(self.frame), press_frame, drag_frame, self.above(self.frame)]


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
        enter_frame = self.frame.translated(self.frame.zaxis * self.depth + self.frame.xaxis * 50)
        enter_frame = enter_frame.rotated(math.radians(self.scoop_angle), enter_frame.yaxis, enter_frame.point)
        drag_frame = enter_frame.translated(self.frame.xaxis * self.length)
        drag_frame = drag_frame.translated([0, 0 , 15])
        drag_frame = drag_frame.rotated(math.radians(-self.scoop_angle*1.5), drag_frame.yaxis, drag_frame.point)
        scoop_frame = drag_frame.translated([0, 0, 30])  # drag a little along the frame x-axis to hold more sand
        dump_frame = scoop_frame.translated([100, 0, 30])
        dump_frame_1 = dump_frame.rotated(math.radians(-55), dump_frame.yaxis, dump_frame.point)  # drag a little along the frame x-axis to hold more sand
        return [self.above(self.frame), enter_frame, drag_frame, scoop_frame, dump_frame, dump_frame_1, self.above(self.frame)]
        #return [self.above(self.frame), first_scoop_frame, self.above(self.frame)]

class Poke(SandOperation):
    """Turns the shovel, backs off along its x-axis and up, then stabs the teeth in a straight diagonal line
    through the point into the sand, and pulls them out the same way. The shovel itself does not tilt."""

    def __init__(self, frame, depth=100.0, rotation=30, offset=100.0, lift=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth        # mm, how far the teeth go below the frame (vertical)
        self.rotation = rotation  # degrees, turns the shovel around the TCP z-axis, sets the direction of the mark
        self.offset = offset      # mm, how far the start point is behind the point, along the turned x-axis
        self.lift = lift          # mm, how far the start point is above the point; offset/lift sets the angle of the stab

    def params(self):
        return {"depth": self.depth, "rotation": self.rotation, "offset": self.offset, "lift": self.lift}

    def basic(self):
        turned_frame = self.frame.rotated(math.radians(180), self.frame.zaxis, self.frame.point)  # turn in place around the TCP z-axis
        tiled_frame = turned_frame.rotated(math.radians(self.rotation), turned_frame.yaxis, turned_frame.point)
        start_frame = self.above(tiled_frame).translated(turned_frame.xaxis * -self.offset)
        poke_frame = start_frame.translated(start_frame.xaxis.unitized() * self.depth)
        return [self.above(turned_frame), start_frame, poke_frame, start_frame, self.above(turned_frame)]

    def pattern(self):
        basic_frames = self.basic()
        return basic_frames

    def get_frames(self):
        return self.pattern()


# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Zen": Zen,
    "Poke": Poke,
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
    # config.json: "tcp": {"Zen": {"point": [...], "xaxis": [...], "yaxis": [...]}, "Excavation": {...}}
    tcps = json_load(config_path)["tcp"]
    for name, operation_class in OPERATIONS.items():
        tcp = tcps[name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
