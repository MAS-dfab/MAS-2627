# region ===== IMPORTS =====
import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector
from compas.geometry import Rotation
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

    def get_speeds(self):
        """One speed per frame. Default: the same speed everywhere."""
        return [self.speed] * len(self.get_frames())

    def get_blends(self):
        """One blend radius (mm) per frame. Default: stop exactly at every frame."""
        return [0.0] * len(self.get_frames())
# endregion

# region ===== OPERATIONS / INHERITANCE =====
def hub_2d(length, depth, radius):
        """Circle of the given radius through the mouth (0, 0) and the end (length, -depth), centre above.
        Works in the rib's vertical plane: first coordinate = horizontal toward the end, second = up (sand level = 0).
        Returns (hub_forward, hub_height, sweep_deg, arc_length, entry_deg), or None if the radius is too small.
        """
        chord = math.sqrt(length ** 2 + depth ** 2)                 # straight line mouth -> end
        if chord / 2 >= radius:
            return None                                             # no circle of this radius reaches both points
        bisector = math.sqrt(radius ** 2 - (chord / 2) ** 2)        # midpoint -> hub, along the perpendicular bisector
        hub_forward = length / 2 + depth * bisector / chord         # hub: horizontal distance from the mouth
        hub_height = -depth / 2 + length * bisector / chord         # hub: height above the sand
        angle_mouth = math.atan2(0 - hub_height, 0 - hub_forward)            # hub -> mouth
        angle_end = math.atan2(-depth - hub_height, length - hub_forward)    # hub -> end
        sweep = angle_end - angle_mouth                             # joint-6 rotation (radians, positive)
        arc_length = radius * sweep                                 # tunnel length = minimum blade length
        entry = 90 - math.degrees(math.atan2(hub_height, hub_forward))  # blade angle below horizontal at the mouth
        return hub_forward, hub_height, math.degrees(sweep), arc_length, entry

def safe_blends(frames, blend):
    """One blend per frame: 0 where the path turns back, and never more than 40% of the shorter neighbouring move."""
    blends = [0.0] * len(frames)                      # first and last frame: always stop exactly
    for i in range(1, len(frames) - 1):
        come = frames[i].point - frames[i - 1].point
        go = frames[i + 1].point - frames[i].point
        if come.length < 1e-6 or go.length < 1e-6:
            continue                                  # only rotates here: stop exactly
        if come.dot(go) < 0:
            continue                                  # turns back (bead side, end of the tunnel): stop exactly
        blends[i] = min(blend, 0.4 * min(come.length, go.length))
    return blends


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
    TCP_NAME = "needle_D6_long"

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
    
class RibArc(SandOperation):
    """Curved rib cut by the sickle: the tip frame rotates about the hub, from the mouth down to the end.

    self.frame = the MOUTH, on the sand surface: x = toward the end (in plan), z = down into the sand.
    """
    TCP_NAME = "sickle_short"
    RADIUS = 240.0              # sickle radius (hub -> head)
    BLADE_ARC = 150.0           # longest tunnel this blade can cut (mm of arc)
    MIN_HUB_HEIGHT = 0.0        # check OFF (was 120: wrist above the mound). Set back to 120 to get the alert again
    STEP = 2.0                  # degrees of rotation between frames
    PRE_ROLL = 10.0             # degrees before the mouth: start with the head still in the air
    SLACK = 4.5                 # (head width 24 - neck width 15) / 2: the neck fits if a move is <= this
    FUNNEL = 0.0               # mm, side move at the mouth (trumpet), fades out ...
    FUNNEL_END = 0.2            # ... over this fraction of the cut (0..1)
    BEAD = 0.0                  # mm, side move of each bead after the funnel (<= SLACK)
    BEAD_EVERY = 4              # a bead every n frames (2 deg = 8.4 mm of arc -> 3 frames = 25 mm)

    def __init__(self, frame, length=100.0, depth=50.0, blend = 0.0, **kwargs):
        super(RibArc, self).__init__(frame, **kwargs)
        self.length = length    # plan distance mouth -> end
        self.depth = depth      # end below the sand surface
        self.blend = blend
        self.solve()

    @classmethod
    def from_points(cls, mouth, end, **kwargs):
        """Build the rib from two points (GH): mouth on the sand surface, end under the mound."""
        mouth, end = Point(*mouth), Point(*end)
        toward_end = Vector(end.x - mouth.x, end.y - mouth.y, 0.0)      # plan direction only
        length = toward_end.length
        toward_end.unitize()
        side = Vector(0, 0, -1).cross(toward_end)                        # y so that z = x × y points down
        frame = Frame(mouth, toward_end, side)
        return cls(frame, length=length, depth=mouth.z - end.z, **kwargs)

    def params(self):
        return {"length": self.length, "depth": self.depth, "blend": self.blend}

    # --------------------------------------------------------------- geometry
    def solve(self):
        result = hub_2d(self.length, self.depth, self.RADIUS)
        self.ok = result is not None
        if not self.ok:
            self.problem = "radius too small for this rib"
            return
        self.hub_forward, self.hub_height, self.sweep, self.arc_length, self.entry = result
        self.problem = ""
        if self.BEAD > self.SLACK:
            self.problem = "bead {:.1f} > slack {:.1f}: the neck would cut the walls".format(self.BEAD, self.SLACK)
        elif self.hub_height < self.MIN_HUB_HEIGHT:
            self.problem = "hub too low ({:.0f} < {:.0f}): wrist hits the mound".format(self.hub_height, self.MIN_HUB_HEIGHT)
        elif self.arc_length > self.BLADE_ARC:
            self.problem = "tunnel arc {:.0f} > blade {:.0f}: use the long blade".format(self.arc_length, self.BLADE_ARC)
        self.ok = self.problem == ""

    def directions(self):
        forward = self.frame.xaxis              # horizontal, toward the end
        up = self.frame.zaxis * -1              # frame z points down into the sand
        axis = forward.cross(up)                # rotation axis: turning forward -> up is a positive rotation
        return forward, up, axis

    def hub_point(self):
        forward, up, axis = self.directions()
        return self.frame.point + forward * self.hub_forward + up * self.hub_height

    def mouth_tip_frame(self):
        """TCP frame with the head at the mouth: x = travel (tangent), y = rotation axis, z = radial (outward)."""
        forward, up, axis = self.directions()
        angle_mouth = math.atan2(-self.hub_height, -self.hub_forward)
        tangent = forward * -math.sin(angle_mouth) + up * math.cos(angle_mouth)
        return Frame(self.frame.point, tangent, axis)

    def side_move(self, t):
        """How far the tool moves sideways at this point of the cut (t: 0 = mouth, 1 = end). Never grows with t."""
        if t < 0:
            return 0.0                                   # pre-roll, still in the air
        if t < self.FUNNEL_END:                          # trumpet: from FUNNEL at the mouth down to BEAD
            fade = (1.0 - t / self.FUNNEL_END) ** 2
            return self.BEAD + (self.FUNNEL - self.BEAD) * fade
        return self.BEAD

    def cut_frames(self):
        forward, up, axis = self.directions()
        hub = self.hub_point()
        tip = self.mouth_tip_frame()
        start, end = -self.PRE_ROLL, self.sweep
        steps = int(math.ceil((end - start) / self.STEP))
        frames = []
        for i in range(steps + 1):
            angle = start + (end - start) * i / steps
            frame = tip.rotated(math.radians(angle), axis, hub)
            t = angle / self.sweep                       # 0 at the mouth, 1 at the end
            move = self.side_move(t)
            in_funnel = 0 <= t < self.FUNNEL_END         # every frame: the trumpet must be wide everywhere
            on_bead = t >= self.FUNNEL_END and i % self.BEAD_EVERY == 0
            frames.append(frame)                                # arrive on the line first
            if move > 0 and (in_funnel or on_bead):
                # stop turning: one side -> centre -> other side -> centre, then carry on along the line
                frames.append(frame.translated(axis * -move))
                frames.append(frame)
                frames.append(frame.translated(axis * move))
                frames.append(frame)
        return frames

    def get_frames(self):
        cut = self.cut_frames()
        back_out = list(reversed(cut))[1:]      # the blade can only leave along its own circle
        return [self.above(cut[0])] + cut + back_out + [self.above(cut[0])]

    def get_blends(self):
        blends = safe_blends(self.get_frames(), self.blend)
        blends[1] = blends[-2] = 0.0                  # start of the cut and back out: stop exactly
        return blends

class RibArcLong(SandOperation):
    """Curved rib cut by the sickle: the tip frame rotates about the hub, from the mouth down to the end.

    self.frame = the MOUTH, on the sand surface: x = toward the end (in plan), z = down into the sand.
    """
    TCP_NAME = "sickle_long"
    RADIUS = 240.0              # sickle radius (hub -> head)
    BLADE_ARC = 235.0           # longest tunnel this blade can cut (mm of arc)
    MIN_HUB_HEIGHT = 0.0        # check OFF (was 120: wrist above the mound). Set back to 120 to get the alert again
    STEP = 2.0                  # degrees of rotation between frames
    PRE_ROLL = 10.0             # degrees before the mouth: start with the head still in the air
    SLACK = 4.5                 # (head width 24 - neck width 15) / 2: the neck fits if a move is <= this
    FUNNEL = 0.0               # mm, side move at the mouth (trumpet), fades out ...
    FUNNEL_END = 0.2            # ... over this fraction of the cut (0..1)
    BEAD = 0.0                  # mm, side move of each bead after the funnel (<= SLACK)
    BEAD_EVERY = 4              # a bead every n frames (2 deg = 8.4 mm of arc -> 3 frames = 25 mm)

    def __init__(self, frame, length=100.0, depth=50.0, blend = 0.0, **kwargs):
        super(RibArcLong, self).__init__(frame, **kwargs)
        self.length = length    # plan distance mouth -> end
        self.depth = depth      # end below the sand surface
        self.blend = blend
        self.solve()

    @classmethod
    def from_points(cls, mouth, end, **kwargs):
        """Build the rib from two points (GH): mouth on the sand surface, end under the mound."""
        mouth, end = Point(*mouth), Point(*end)
        toward_end = Vector(end.x - mouth.x, end.y - mouth.y, 0.0)      # plan direction only
        length = toward_end.length
        toward_end.unitize()
        side = Vector(0, 0, -1).cross(toward_end)                        # y so that z = x × y points down
        frame = Frame(mouth, toward_end, side)
        return cls(frame, length=length, depth=mouth.z - end.z, **kwargs)

    def params(self):
        return {"length": self.length, "depth": self.depth, "blend": self.blend}

    # --------------------------------------------------------------- geometry
    def solve(self):
        result = hub_2d(self.length, self.depth, self.RADIUS)
        self.ok = result is not None
        if not self.ok:
            self.problem = "radius too small for this rib"
            return
        self.hub_forward, self.hub_height, self.sweep, self.arc_length, self.entry = result
        self.problem = ""
        if self.BEAD > self.SLACK:
            self.problem = "bead {:.1f} > slack {:.1f}: the neck would cut the walls".format(self.BEAD, self.SLACK)
        elif self.hub_height < self.MIN_HUB_HEIGHT:
            self.problem = "hub too low ({:.0f} < {:.0f}): wrist hits the mound".format(self.hub_height, self.MIN_HUB_HEIGHT)
        elif self.arc_length > self.BLADE_ARC:
            self.problem = "tunnel arc {:.0f} > blade {:.0f}: use the long blade".format(self.arc_length, self.BLADE_ARC)
        self.ok = self.problem == ""

    def directions(self):
        forward = self.frame.xaxis              # horizontal, toward the end
        up = self.frame.zaxis * -1              # frame z points down into the sand
        axis = forward.cross(up)                # rotation axis: turning forward -> up is a positive rotation
        return forward, up, axis

    def hub_point(self):
        forward, up, axis = self.directions()
        return self.frame.point + forward * self.hub_forward + up * self.hub_height

    def mouth_tip_frame(self):
        """TCP frame with the head at the mouth: x = travel (tangent), y = rotation axis, z = radial (outward)."""
        forward, up, axis = self.directions()
        angle_mouth = math.atan2(-self.hub_height, -self.hub_forward)
        tangent = forward * -math.sin(angle_mouth) + up * math.cos(angle_mouth)
        return Frame(self.frame.point, tangent, axis)

    def side_move(self, t):
        """How far the tool moves sideways at this point of the cut (t: 0 = mouth, 1 = end). Never grows with t."""
        if t < 0:
            return 0.0                                   # pre-roll, still in the air
        if t < self.FUNNEL_END:                          # trumpet: from FUNNEL at the mouth down to BEAD
            fade = (1.0 - t / self.FUNNEL_END) ** 2
            return self.BEAD + (self.FUNNEL - self.BEAD) * fade
        return self.BEAD

    def cut_frames(self):
        forward, up, axis = self.directions()
        hub = self.hub_point()
        tip = self.mouth_tip_frame()
        start, end = -self.PRE_ROLL, self.sweep
        steps = int(math.ceil((end - start) / self.STEP))
        frames = []
        for i in range(steps + 1):
            angle = start + (end - start) * i / steps
            frame = tip.rotated(math.radians(angle), axis, hub)
            t = angle / self.sweep                       # 0 at the mouth, 1 at the end
            move = self.side_move(t)
            in_funnel = 0 <= t < self.FUNNEL_END         # every frame: the trumpet must be wide everywhere
            on_bead = t >= self.FUNNEL_END and i % self.BEAD_EVERY == 0
            frames.append(frame)                                # arrive on the line first
            if move > 0 and (in_funnel or on_bead):
                # stop turning: one side -> centre -> other side -> centre, then carry on along the line
                frames.append(frame.translated(axis * -move))
                frames.append(frame)
                frames.append(frame.translated(axis * move))
                frames.append(frame)
        return frames

    def get_frames(self):
        cut = self.cut_frames()
        back_out = list(reversed(cut))[1:]      # the blade can only leave along its own circle
        return [self.above(cut[0])] + cut + back_out + [self.above(cut[0])]

    def get_blends(self):
        blends = safe_blends(self.get_frames(), self.blend)
        blends[1] = blends[-2] = 0.0                  # start of the cut and back out: stop exactly
        return blends

class SurfaceStamp(SandOperation):
    """Press the domed oval foot into the sand, square to the surface; optionally rock it in place, then leave the same way.

    self.frame = the point ON the target surface: z = -normal (into the sand), x = long axis of the oval foot.
    lift_before / lift_after: absolute box z (or None), travel high above the dome for long hops.
    rock: degrees the foot rolls about rock_axis (through the TCP) while pressed, then rolls back. 0 = no rock.
    rock_axis: [x, y, z] horizontal axis to roll about (mouth stamps: across the rib).
    """
    TCP_NAME = "stamp_oval"

    def __init__(self, frame, press_depth=2.0, approach=30.0, lift_before=None, lift_after=None, travel_speed=150.0,
                 rock=0.0, rock_axis=None, **kwargs):
        super().__init__(frame, **kwargs)
        self.press_depth = press_depth
        self.approach = approach
        self.lift_before = lift_before
        self.lift_after = lift_after
        self.travel_speed = travel_speed      # mm/s for moves in the air (to hover, lifts)
        self.rock = rock
        self.rock_axis = rock_axis

    @classmethod
    def from_point_normal_tangent(cls, point, normal, tangent, **kwargs):
        point, normal, tangent = Point(*point), Vector(*normal), Vector(*tangent)
        normal.unitize()
        z = normal * -1
        x = tangent - normal * tangent.dot(normal)
        x.unitize()
        y = z.cross(x)
        return cls(Frame(point, x, y), **kwargs)

    def params(self):
        return {"press_depth": self.press_depth, "approach": self.approach,
                "lift_before": self.lift_before, "lift_after": self.lift_after, "travel_speed": self.travel_speed,
                "rock": self.rock, "rock_axis": self.rock_axis}

    def rocking(self):
        return bool(self.rock) and self.rock_axis is not None

    @staticmethod
    def lifted(frame, z):
        """Same frame, moved straight up to the absolute height z (box coordinates)."""
        return Frame(Point(frame.point.x, frame.point.y, z), frame.xaxis, frame.yaxis)

    def get_frames(self):
        z = self.frame.zaxis
        hover = self.frame.translated(z * -self.approach)
        press = self.frame.translated(z * self.press_depth)
        frames = [hover, press]
        if self.rocking():
            rocked = press.rotated(math.radians(self.rock), Vector(*self.rock_axis), press.point)   # roll on the TCP
            frames += [rocked, press]
        frames.append(hover)                                        # leave the way it came in
        if self.lift_before is not None:
            frames.insert(0, self.lifted(hover, self.lift_before))
        if self.lift_after is not None:
            frames.append(self.lifted(hover, self.lift_after))
        return frames

    def get_speeds(self):
        core = len(self.get_frames()) - (self.lift_before is not None) - (self.lift_after is not None)
        speeds = [self.travel_speed] if self.lift_before is not None else []
        speeds += [self.travel_speed] + [self.speed] * (core - 1)  # hop to hover fast, everything in the sand slow
        if self.lift_after is not None:
            speeds.append(self.travel_speed)
        return speeds

    def get_blends(self):
        core = len(self.get_frames()) - (self.lift_before is not None) - (self.lift_after is not None)
        blends = [5.0] if self.lift_before is not None else []
        blends += [0.0] * (core - 1) + [3.0]                       # stop exactly at every frame in the sand
        if self.lift_after is not None:
            blends.append(0.0)
        return blends
# endregion

# region ===== FROM_DICT / OPERATIONS=====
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
    "Screed": Screed,
    "RibArc": RibArc,
    "RibArcLong": RibArcLong,
    "SurfaceStamp": SurfaceStamp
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
