# region ===== IMPORTS =====
import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector

# endregion

# region ===== BASE CLASS / SAND =====
class SandOperation:
    """One robot action on the sand. Subclasses set their TCP and build their own frames in get_frames().
        Attributes:
            frame: Frame, where the operation happens, in the sand-box (wobj) frame, z-axis down into the sand
            speed: float, robot speed in mm/s
            force_limit: float or None, N; None = position only, no force feedback
            safe_height: float, mm, how far above the frame the tool approaches and leaves
    """
    TCP = None  # the tcp, a frame in flange coordinates; each subclass gets its own from config.json (load_tcps)
    TCP_NAME = None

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

# endregion

# region ===== OPERATIONS / INHERITANCE =====
class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""
    TCP_NAME = "flat"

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
    TCP_NAME = "teeth"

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

class Entry(SandOperation):
    """Enters the box: down the slope, drags flat, ends at self.frame (start of the design line)."""
    TCP_NAME = "teeth"

    def __init__(self, frame, depth=20.0, length=30.0, embankment_angle=30.0, scoop_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth
        self.length = length
        self.embankment_angle = embankment_angle
        self.scoop_angle = scoop_angle
        self.run = self.depth / math.tan(math.radians(self.embankment_angle))

    def params(self):
        return {"depth": self.depth, "length": self.length, "embankment_angle": self.embankment_angle, "scoop_angle": self.scoop_angle}

    def get_frames(self):
        x, z = self.frame.xaxis, self.frame.zaxis
        rotated_frame = self.frame.rotated(math.radians(-self.scoop_angle), self.frame.yaxis, self.frame.point) 
        enter_frame = rotated_frame.translated(x * -self.length)                           #foot of the slope
        start_frame = enter_frame.translated((x * -self.run) + z * -self.depth)         #top of the slope
        scoop_frame = start_frame.rotated(math.radians(self.scoop_angle), start_frame.yaxis, start_frame.point)         
        return [self.above(scoop_frame), self.above(start_frame), start_frame, enter_frame, rotated_frame]

class Exit(SandOperation):
    """Leaves the box: starts at self.frame (end of the design line), drags flat, scoops, climbs the slope."""
    TCP_NAME = "teeth"

    def __init__(self, frame, depth=20.0, length=30.0, embankment_angle=30.0, scoop_angle=30.0, throw_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth
        self.length = length
        self.embankment_angle = embankment_angle
        self.scoop_angle = scoop_angle
        self.throw_angle = throw_angle
        self.run = self.depth / math.tan(math.radians(self.embankment_angle))

    def params(self):
        return {"depth": self.depth, "length": self.length, "embankment_angle": self.embankment_angle, "scoop_angle": self.scoop_angle, "throw_angle": self.throw_angle}
        
    def get_frames(self):
        x, z = self.frame.xaxis, self.frame.zaxis
        rotated_frame = self.frame.rotated(math.radians(-self.scoop_angle), self.frame.yaxis, self.frame.point)
        drag_frame = rotated_frame.translated(x * self.length)
        out_frame = drag_frame.translated(x * self.run + z * -self.depth)
        scoop_frame = out_frame.rotated(math.radians(self.scoop_angle), out_frame.yaxis, out_frame.point)
        throw_frame = self.above(scoop_frame).rotated(math.radians(-self.throw_angle), self.above(scoop_frame).yaxis, self.above(scoop_frame).point)
        return [rotated_frame, drag_frame, out_frame, scoop_frame, self.above(scoop_frame), throw_frame, self.above(scoop_frame)]

class Stamp(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""
    TCP_NAME = "flat"

    def __init__(self, frame, depth_stamp=5.0, scoop_angle=30.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth_stamp = depth_stamp  # mm, how far the head presses below the frame
        self.scoop_angle = scoop_angle

    def params(self):
        return {"depth_stamp": self.depth_stamp, "scoop_angle": self.scoop_angle}

    def get_frames(self):
        rotated_frame = self.frame.rotated(math.radians(-self.scoop_angle), self.frame.yaxis, self.frame.point)
        rotate_frame = self.frame.rotated(math.radians(self.scoop_angle), self.frame.yaxis, self.frame.point)
        stamp_frame = self.frame.translated(self.frame.zaxis * self.depth_stamp)
        return [rotated_frame, self.frame.copy(), stamp_frame, self.frame.copy(), rotated_frame]

class Tunnel(SandOperation):
    """Positions the tool with angle, Enters the sand in angle, Drills the tunnel while rotating to flat tool and in own axis, Exits the tunnel in reverse"""
    TCP_NAME = "drill_S115_A70_bighead"

    TWIST = 15.0
    TURNS = 3
    RAMP_STEPS = 24
    DRILL_STEPS = 12
    FUNNEL = 20
    FUNNEL_WAVES = 6
    RISE = 2.5
    WIGGLE = 4.0
    WIGGLE_EVERY = 4
    BEAD_TWIST = 15.0

    def __init__(self, frame, depth=30.0, entry_angle=30.0, tool_angle=30.0, length=50.0, wall_thickness=10.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth              # mm, how deep the arm goes (roof of sand above it = depth-tool thickness)
        self.entry_angle = entry_angle  # degrees from horizontal
        self.tool_angle = tool_angle    # degrees the tool has by design (120 L -> 30)
        self.length = length            # mm, drill distance, limited by tool design angle
        self.wall_thickness = wall_thickness
        self.run = self.depth / math.tan(math.radians(self.entry_angle))

    def params(self):
        return {"depth": self.depth, "entry_angle": self.entry_angle, "tool_angle": self.tool_angle, "length": self.length, "wall_thickness": self.wall_thickness}

    def tunnel_ends(self):
        x, z = self.frame.xaxis, self.frame.zaxis
        # Start at mouth of the tunnel
        start = self.frame.translated(x * self.run + z * self.depth)     # foot of the ramp = start of the tunnel
        end = start.translated(x * self.length)                          # end of the tunnel (before the rise)
        # Start at end of the tunnel
        # end = self.frame.translated(x * -self.wall_thickness + z * self.depth)
        # start = end.translated(x * -self.length)
        return start, end

    def twisted(self, f, t, axis):
        angle = self.TWIST * math.sin(2 * math.pi * self.TURNS * t)
        return f.rotated(math.radians(angle), axis, f.point)

    def bead(self, f, arm, side):
        g = f.translated(self.frame.yaxis * side * self.WIGGLE)
        bead = g.rotated(math.radians(side * self.BEAD_TWIST), arm, g.point)
        return bead

    def vent(self, **kwargs):
        _, end = self.tunnel_ends()
        surface = end.translated(self.frame.zaxis * -self.depth)
        ventilation = Vent(Frame(surface.point, self.frame.xaxis, self.frame.yaxis), depth = self.depth - self.RISE, **kwargs)
        return ventilation

    def mark(self, **kwargs):
        _, end = self.tunnel_ends()
        surface = end.translated(self.frame.zaxis * -self.depth)
        mark_crosses = Mark(Frame(surface.point, self.frame.xaxis, self.frame.yaxis), **kwargs)
        return mark_crosses

    def entry_frames(self):
        x, y, z = self.frame.xaxis, self.frame.yaxis, self.frame.zaxis
        bottom_frame, _ = self.tunnel_ends()                                        # foot of the slope
        ramp = x * self.run + z * self.depth                                        # vector top-bottom
        top_frame = bottom_frame.translated(ramp * -1)                              # top of the slope

        a = math.radians(self.tool_angle)
        arm = x * math.cos(a) + z * math.sin(a)

        ramp_frames = []
        for i in range(1, self.RAMP_STEPS + 1):
            t = i / self.RAMP_STEPS
            side = self.FUNNEL * (1 - t) ** 2 * math.sin(2 * math.pi * self.FUNNEL_WAVES * t)
            f = top_frame.translated(ramp * t + y * side)                            # down the ramp + sideways
            f_rotated = self.twisted(f, t, arm)
            ramp_frames.append(f_rotated)
        return [top_frame] + ramp_frames

    def drill_frames(self):
        x, y, z = self.frame.xaxis, self.frame.yaxis, self.frame.zaxis
        bottom_frame, _ = self.tunnel_ends()

        frames = []
        for i in range(1, self.DRILL_STEPS + 1): 
            t = i / self.DRILL_STEPS                                               # 0-1 remap tunnel distance  
            f = bottom_frame.translated(x * self.length * t + z * (-self.RISE * t))# frames across length until end of the tunnel
            f_tilted = f.rotated(math.radians(self.tool_angle * t), y, f.point)    # tip of the tool at each point, tool tilts 0-30 in y (until is horizontal)

            a = math.radians(self.tool_angle * (1-t))
            arm = x * math.cos(a) + z * math.sin(a)                                # twist axis now
            f_twisted = self.twisted(f_tilted, t, arm)
            frames.append(f_twisted)

            if i % self.WIGGLE_EVERY == 0:
                for side in (-1,0,1,0):
                    frames.append(self.bead(f_twisted, arm, side))
        return frames

    def get_frames(self):
        seq_entry = self.entry_frames() + self.drill_frames()
        seq_exit = list(reversed(seq_entry))[1:]
        return [self.above(seq_entry[0])] + seq_entry + seq_exit + [self.above(seq_exit[-1])]

class Vent(SandOperation):
    """Pokes a vertical vent from above the sand column into the end of a tunnel"""
    TCP_NAME = "needle"

    def __init__(self, frame, depth=20.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.depth = depth

    def params(self):
        return {"depth": self.depth}

    def get_frames(self):
        bottom = self.frame.translated(self.frame.zaxis * self.depth)
        return [self.above(self.frame), bottom, self.above(self.frame)]

class Mark(SandOperation):
    """Scratches a cross on the sand surface: where a sand column goes"""
    TCP_NAME = "needle"

    def __init__(self, frame, mark_size=30.0, mark_depth=2.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.mark_size = mark_size
        self.mark_depth = mark_depth

    def params(self):
        return {"mark_size": self.mark_size, "mark_depth": self.mark_depth}

    def get_frames(self):
        x, y, z = self.frame.xaxis, self.frame.yaxis, self.frame.zaxis
        frames = []
        for axis in (x,y):
            a = self.frame.translated(axis * -self.mark_size + z * self.mark_depth)
            b = self.frame.translated(axis * self.mark_size + z * self.mark_depth)
            frames += [self.above(a), a, b, self.above(b)]
        return frames

class Level(SandOperation):
    """Presses the flat 80*80 foot down to the target level and lifts it"""
    TCP_NAME = "leveler"

    def get_frames(self):
        return [self.above(self.frame), self.frame.copy(), self.above(self.frame)]

class Screed(SandOperation):
    """Drags the flat foot along x at the target level: cuts off what sticks out"""
    TCP_NAME = "leveler"

    def __init__(self, frame, length=500.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.length = length

    def params(self):
        return {"length": self.length}

    def get_frames(self):
        end = self.frame.translated(self.frame.xaxis * self.length)
        return [self.above(self.frame), self.frame.copy(), end, self.above(end)]

# endregion

# region ===== FROM_DICT =====
# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "Entry": Entry,
    "Exit": Exit,
    "Stamp": Stamp,
    "Tunnel": Tunnel,
    "Vent": Vent,
    "Mark": Mark,
    "Level": Level,
    "Screed": Screed
}

# endregion

# region ===== SEQUENCE / "PRINTPATH" =====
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

# endregion

# region ===== OPERATIONS ASSIGNMENT TO FRAMES =====
def load_tcps(config_path):
    # gives each operation class the TCP of the tool part it uses (its TCP_NAME)
    # reads the TCP frames from config.json and gives each operation class its own TCP
    # config.json: "tcp": {"Compaction": {"point": [...], "xaxis": [...], "yaxis": [...]}, "Excavation": {...}}
    tcps = json_load(config_path)["tcp"]
    for name, operation_class in OPERATIONS.items():
        if operation_class.TCP_NAME not in tcps:
            raise KeyError(f"{name}.TCP_NAME = {operation_class.TCP_NAME!r} is not in config.json 'tcp'")
        tcp = tcps[operation_class.TCP_NAME]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))

# endregion
