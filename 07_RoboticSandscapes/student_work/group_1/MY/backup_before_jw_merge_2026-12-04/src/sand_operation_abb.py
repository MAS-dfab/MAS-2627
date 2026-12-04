import math

from compas.data import json_load
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector

# Master copy of the sand operations for the ABB workflow (stamps, drags, shovel).
# Grasshopper (sand_design.gh) and send_to_robot_abb.py both read this file.
# All frames are in the sand-box (wobj) frame, in mm, with the z-axis pointing down into the sand.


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
    TCP = None  # the tool centre point, a frame in flange coordinates; set by load_tcps, or per stamp (MultiToolStamp)

    def __init__(self, frame, speed=20.0, force_limit=None, safe_height=50.0):
        self.frame = frame              # where the operation happens, in the sand-box frame
        self.speed = speed              # mm/s
        self.force_limit = force_limit  # N; None = position only
        self.safe_height = safe_height  # mm above the frame, for approach and retract

    def __str__(self):
        return f"{self.__class__.__name__} ({self.params()}, speed: {self.speed}, force limit: {self.force_limit})"

    def get_frames(self):
        # list of TCP frames the robot moves through, in the sand-box frame
        # NotImplementedError makes every subclass write its own get_frames()
        raise NotImplementedError

    def params(self):
        # the parameters of this operation type, as a dict; subclasses return their own
        return {}

    def above(self, frame):
        # the same frame, lifted straight up (world z) by safe_height
        return frame.translated(Vector(0, 0, self.safe_height))

    def flange_transformation(self, frame):
        # moves the tool (in flange coordinates) so that its TCP sits on the frame, e.g. to preview the tool mesh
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
        # picks the right subclass by its name, e.g. SandOperation.from_dict(d) -> MultiToolStamp
        point, xaxis, yaxis = data["frame"]
        frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
        operation_class = OPERATIONS[data["type"]]
        return operation_class(frame, speed=data["speed"], force_limit=data["force_limit"], safe_height=data["safe_height"], **data["params"])


# ---------------------------------------------------------------------------
# Shovel operations
# ---------------------------------------------------------------------------

class Compaction(SandOperation):
    """Presses the flat head of the shovel straight down into the sand and lifts it out again."""

    def __init__(self, frame, depth=20.0, **kwargs):
        # kwargs passes speed, force_limit and safe_height on to SandOperation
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


class CurveDrag(SandOperation):
    """Drags the shovel continuously along a path, tilted by scoop_angle.
        Attributes:
            path: list of [point, xaxis, yaxis, depth], one row per surface frame, depth in mm below it
            scoop_angle: float, degrees, tilt of the shovel at every point
    """

    def __init__(self, frame, path, scoop_angle=0.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.path = path
        self.scoop_angle = scoop_angle

    def params(self):
        return {"path": self.path, "scoop_angle": self.scoop_angle}

    def get_frames(self):
        surface_frames = []
        cut_frames = []
        for point, xaxis, yaxis, depth in self.path:
            frame = Frame(Point(*point), Vector(*xaxis), Vector(*yaxis))
            # move down into the sand
            cut_frame = frame.translated(frame.zaxis * depth)
            # tilt the shovel at every point
            cut_frame = cut_frame.rotated(math.radians(self.scoop_angle), cut_frame.yaxis, cut_frame.point)
            # keep the same tilt above the sand
            surface_frames.append(Frame(frame.point, cut_frame.xaxis, cut_frame.yaxis))
            cut_frames.append(cut_frame)

        if len(cut_frames) < 2:
            raise ValueError("CurveDrag needs at least 2 frames")

        approach = self.above(surface_frames[0])
        retract = self.above(surface_frames[-1])
        return [approach] + cut_frames + [retract]


# ---------------------------------------------------------------------------
# Checks shared by the newer movements
# ---------------------------------------------------------------------------

def _finite_number(value, name):
    # a float that is not inf or nan
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(name + " must be finite")
    return value


def _positive(value, name):
    # a finite float above 0
    value = _finite_number(value, name)
    if value <= 0:
        raise ValueError(name + " must be positive")
    return value


def _depth_value(value):
    # a finite depth in mm, 0 or more
    value = _finite_number(value, "depth")
    if value < 0:
        raise ValueError("depth must be nonnegative")
    return value


def _checked_surface_frame(frame):
    # the newer movements need a flat frame with z pointing straight down
    if not all(math.isfinite(float(v)) for v in list(frame.point) + list(frame.xaxis) + list(frame.yaxis)):
        raise ValueError("frame must contain finite values")
    if frame.zaxis.z > -0.999999:
        raise ValueError("New sand movements require a horizontal frame with local Z downward")
    return frame


def _check_motion_settings(operation):
    # speed and safe_height above 0, frame flat and facing down
    operation.speed = _positive(operation.speed, "speed")
    operation.safe_height = _positive(operation.safe_height, "safe_height")
    _checked_surface_frame(operation.frame)


def _angle_settings(angle, angular_step, cycles=1):
    # returns (angle, step, cycles): angle within +/-20 degrees, step 0.25..5 degrees, cycles 1..8
    angle = _finite_number(angle, "rock/twist angle")
    if abs(angle) > 20:
        raise ValueError("Additional rock/twist amplitude must be within -20..20 degrees")
    step = _positive(angular_step, "angular_step")
    if not 0.25 <= step <= 5:
        raise ValueError("angular_step must be 0.25..5 degrees")
    count = _finite_number(cycles, "cycles")
    if count != int(count) or not 1 <= count <= 8:
        raise ValueError("cycles must be an integer from 1 to 8")
    return angle, step, int(count)


# ---------------------------------------------------------------------------
# Rocking and twisting movements
# ---------------------------------------------------------------------------

class RockingDrag(CurveDrag):
    """A CurveDrag whose tilt rocks back and forth along the path. Geometry only, no force control.
        Attributes:
            scoop_angle: float, degrees, the average tilt (as in CurveDrag)
            rock_angle: float, degrees, extra tilt on top of scoop_angle, eased to 0 at both ends
            wavelength: float, mm along the path for one full rock
            phase: float, degrees, where in the rock the path starts
            max_step: float, mm, longest distance between two frames
            angular_step: float, degrees, largest turn between two frames
    """
    TCP = None

    def __init__(self, frame, path, scoop_angle=0.0, rock_angle=5.0, wavelength=60.0, phase=0.0, max_step=5.0, angular_step=2.0, **kwargs):
        super().__init__(frame, path, scoop_angle=scoop_angle, **kwargs)
        _check_motion_settings(self)
        self.scoop_angle = _finite_number(scoop_angle, "scoop_angle")
        self.rock_angle, self.angular_step, _ = _angle_settings(rock_angle, angular_step)
        self.wavelength = _positive(wavelength, "wavelength")
        self.max_step = _positive(max_step, "max_step")
        if self.wavelength < 5 or not 0.5 <= self.max_step <= 20:
            raise ValueError("wavelength must be >=5 mm and max_step within 0.5..20 mm")
        self.phase = _finite_number(phase, "phase")

        # check every path row and store it as plain lists
        clean = []
        for row in path:
            if len(row) != 4 or any(len(v) != 3 for v in row[:3]):
                raise ValueError("path rows must be [point_xyz, xaxis_xyz, yaxis_xyz, depth]")
            point, xaxis, yaxis = [[_finite_number(v, "path coordinate") for v in a] for a in row[:3]]
            frame_check = _checked_surface_frame(Frame(Point(*point), Vector(*xaxis), Vector(*yaxis)))
            depth = _depth_value(row[3])
            if clean:
                previous = clean[-1][0]
                distance = math.sqrt(sum((point[j] - previous[j]) ** 2 for j in range(3)))
                if distance < 1e-7:
                    raise ValueError("RockingDrag requires distinct consecutive path points")
            clean.append([point, list(frame_check.xaxis), list(frame_check.yaxis), depth])
        if len(clean) < 2:
            raise ValueError("RockingDrag needs at least 2 path frames")
        self.path = clean

    def params(self):
        data = super().params()
        data.update(rock_angle=self.rock_angle, wavelength=self.wavelength, phase=self.phase, max_step=self.max_step, angular_step=self.angular_step)
        return data

    def get_frames(self):
        if self.rock_angle == 0:
            return super().get_frames()

        # distance along the path at every path point, mm
        distances = [0.0]
        for a, b in zip(self.path, self.path[1:]):
            distances.append(distances[-1] + math.sqrt(sum((b[0][j] - a[0][j]) ** 2 for j in range(3))))
        total = distances[-1]

        # sample step: small enough that the rocking turns at most half of angular_step per frame (the other half is left for turning along the path)
        pitch_derivative_bound = abs(self.rock_angle) * (2 * math.pi / self.wavelength + math.pi / total)
        step = min(self.max_step, self.wavelength / 24.0, self.angular_step / (2 * pitch_derivative_bound))
        surface_frames = []
        cut_frames = []

        def append_at(point, heading, depth, distance):
            # one frame at this point: heading in radians, depth in mm, distance in mm along the path
            base = Frame(point, [math.cos(heading), math.sin(heading), 0], [math.sin(heading), -math.cos(heading), 0])
            u = distance / total
            wave = math.sin(2 * math.pi * distance / self.wavelength + math.radians(self.phase))
            extra = self.rock_angle * wave * math.sin(math.pi * u) ** 2  # degrees, eased to 0 at both ends
            cut = base.translated(base.zaxis * depth)
            cut = cut.rotated(math.radians(self.scoop_angle + extra), cut.yaxis, cut.point)
            surface_frames.append(Frame(base.point, cut.xaxis, cut.yaxis))
            cut_frames.append(cut)

        for i, (a, b) in enumerate(zip(self.path, self.path[1:])):
            length = distances[i + 1] - distances[i]
            cut_length = math.sqrt((b[0][0] - a[0][0]) ** 2 + (b[0][1] - a[0][1]) ** 2 + ((b[0][2] - b[3]) - (a[0][2] - a[3])) ** 2)
            h0 = math.atan2(a[1][1], a[1][0])
            h1 = math.atan2(b[1][1], b[1][0])
            delta = math.atan2(math.sin(h1 - h0), math.cos(h1 - h0))  # shortest turn between the two headings
            n = max(1, int(math.ceil(length / step)), int(math.ceil(cut_length / self.max_step)), int(math.ceil(abs(math.degrees(delta)) / (self.angular_step / 2))))
            if len(cut_frames) + n > 20000:
                raise ValueError("RockingDrag exceeds 20000 frames; shorten path or reduce refinement")
            for k in range(n):
                t = k / n
                point = [a[0][j] + t * (b[0][j] - a[0][j]) for j in range(3)]
                append_at(point, h0 + t * delta, a[3] + t * (b[3] - a[3]), distances[i] + t * length)
        last = self.path[-1]
        append_at(last[0], math.atan2(last[1][1], last[1][0]), last[3], total)
        return [self.above(surface_frames[0])] + cut_frames + [self.above(surface_frames[-1])]


def _fixed_tcp_stamp_frames(operation, angle, axis):
    # press, turn to +angle, -angle and back to 0 around axis (cycles times), then lift; the TCP stays where it pressed
    press = operation.frame.translated(operation.frame.zaxis * operation.depth)
    frames = [operation.above(operation.frame), press]
    previous = 0.0
    for cycle in range(operation.cycles):
        for target in (angle, -angle, 0.0):
            if abs(target - previous) < 1e-12:
                continue
            n = int(math.ceil(abs(target - previous) / operation.angular_step))
            for k in range(1, n + 1):
                value = previous + (target - previous) * k / n
                frames.append(press.rotated(math.radians(value), axis, press.point))
            previous = target
    frames.append(operation.above(operation.frame))
    return frames


class RockingCompaction(SandOperation):
    """Presses, rocks +rock_angle / -rock_angle around the frame y-axis, back to neutral, then lifts.
    The TCP stays at the pressed point; this is not rolling over an edge. Needs collision and force checks.
        Attributes:
            depth: float, mm below the frame
            rock_angle: float, degrees
            cycles: int, how many times to rock
            angular_step: float, degrees between frames
    """
    TCP = None

    def __init__(self, frame, depth=1.0, rock_angle=5.0, cycles=1, angular_step=2.0, **kwargs):
        super().__init__(frame, **kwargs)
        _check_motion_settings(self)
        self.depth = _depth_value(depth)
        self.rock_angle, self.angular_step, self.cycles = _angle_settings(rock_angle, angular_step, cycles)

    def params(self):
        return {"depth": self.depth, "rock_angle": self.rock_angle, "cycles": self.cycles, "angular_step": self.angular_step}

    def get_frames(self):
        return _fixed_tcp_stamp_frames(self, self.rock_angle, self.frame.yaxis)


class TwistStamp(SandOperation):
    """Presses, twists +twist_angle / -twist_angle around the downward z-axis, back to neutral, then lifts.
        Attributes:
            depth: float, mm below the frame
            twist_angle: float, degrees
            cycles: int, how many times to twist
            angular_step: float, degrees between frames
    """
    TCP = None

    def __init__(self, frame, depth=1.0, twist_angle=6.0, cycles=1, angular_step=2.0, **kwargs):
        super().__init__(frame, **kwargs)
        _check_motion_settings(self)
        self.depth = _depth_value(depth)
        self.twist_angle, self.angular_step, self.cycles = _angle_settings(twist_angle, angular_step, cycles)

    def params(self):
        return {"depth": self.depth, "twist_angle": self.twist_angle, "cycles": self.cycles, "angular_step": self.angular_step}

    def get_frames(self):
        return _fixed_tcp_stamp_frames(self, self.twist_angle, self.frame.zaxis)


# ---------------------------------------------------------------------------
# Stamps
# ---------------------------------------------------------------------------

class SurfaceStamp(SandOperation):
    """One stamp: one or more presses (strokes) on the sand surface, then back up. No force or tool-shape model.
        Attributes:
            strokes: list of dicts, one per press:
                surface_frame: [point, xaxis, yaxis] on the sand, z-axis into the sand
                depth: float, mm into the sand, along the surface normal
                tilt: float, degrees (max +/-30), tilt_direction: float, degrees, twist: float, degrees (max +/-45)
            return_mode: "retrace" = back out the same way, "lift" = straight out from the last press
            normal_lift: float, mm above the surface before and after pressing
            clearance_z: float, mm, travel height between stamps (default: highest surface + safe_height)
            linear_step: float, mm, longest distance between two frames
            angular_step: float, degrees, largest turn between two frames
    """
    TCP = None  # the chosen contact point of the stamp, measured on the real tool; not the centre of the end effector

    def __init__(self, frame, strokes, return_mode="retrace", normal_lift=8.0, clearance_z=None, linear_step=5.0, angular_step=3.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.speed = _positive(self.speed, "speed")
        self.safe_height = _positive(self.safe_height, "safe_height")
        self.normal_lift = _positive(normal_lift, "normal_lift")
        self.linear_step = _positive(linear_step, "linear_step")
        self.angular_step = _positive(angular_step, "angular_step")
        if self.linear_step < 0.1 or not 0.25 <= self.angular_step <= 10:
            raise ValueError("linear_step >=0.1 mm and angular_step 0.25..10 deg required")
        if return_mode not in ("retrace", "lift"):
            raise ValueError("return_mode must be retrace or lift")
        self.return_mode = return_mode

        # check every stroke and store it as plain lists
        if not strokes or len(strokes) > 20:
            raise ValueError("SurfaceStamp requires 1..20 strokes")
        self.strokes = []
        for entry in strokes:
            data = entry.get("surface_frame", [list(frame.point), list(frame.xaxis), list(frame.yaxis)])
            if len(data) != 3 or any(len(v) != 3 for v in data):
                raise ValueError("surface_frame must contain point, xaxis, yaxis")
            data = [[_finite_number(v, "surface frame") for v in a] for a in data]
            surface = Frame(*data)
            if surface.zaxis.z > -0.5:
                raise ValueError("Sand surface must face upwards and slope less than 60 degrees")
            depth = _depth_value(entry.get("depth", 0.0))
            tilt = _finite_number(entry.get("tilt", 0.0), "tilt")
            twist = _finite_number(entry.get("twist", 0.0), "twist")
            direction = _finite_number(entry.get("tilt_direction", 0.0), "tilt_direction")
            if abs(tilt) > 30 or abs(twist) > 45:
                raise ValueError("Design limits: tilt +/-30 deg, twist +/-45 deg")
            self.strokes.append({
                "surface_frame": [list(surface.point), list(surface.xaxis), list(surface.yaxis)],
                "depth": depth,
                "tilt": tilt,
                "tilt_direction": direction,
                "twist": twist,
            })
        self.frame = Frame(*self.strokes[0]["surface_frame"])

        # travel height: above every stroke's normal_lift pose
        top = max(s["surface_frame"][0][2] for s in self.strokes)
        self.clearance_z = _finite_number(top + self.safe_height if clearance_z is None else clearance_z, "clearance_z")
        for s in self.strokes:
            surface = Frame(*s["surface_frame"])
            if self.clearance_z <= surface.point.z - surface.zaxis.z * self.normal_lift:
                raise ValueError("clearance_z must be above every normal-lift pose")

    def params(self):
        return {
            "strokes": self.strokes,
            "return_mode": self.return_mode,
            "normal_lift": self.normal_lift,
            "clearance_z": self.clearance_z,
            "linear_step": self.linear_step,
            "angular_step": self.angular_step,
        }

    def to_dict(self):
        # a stamp needs its own TCP; never borrow the shovel TCP
        if self.TCP is None:
            raise ValueError(self.__class__.__name__ + ".TCP is not configured: add an explicit stamp TCP to tcp or coordinates.tcps before export")
        return super().to_dict()

    def _poses(self):
        # one pressed frame per stroke: pressed along the surface normal, then tilted and twisted in place
        poses = []
        for s in self.strokes:
            surface = Frame(*s["surface_frame"])
            direction = surface.xaxis * math.cos(math.radians(s["tilt_direction"])) + surface.yaxis * math.sin(math.radians(s["tilt_direction"]))
            axis = surface.zaxis.cross(direction)
            pose = surface.translated(surface.zaxis * s["depth"])
            pose = pose.rotated(math.radians(s["tilt"]), axis, pose.point)
            pose = pose.rotated(math.radians(s["twist"]), surface.zaxis, pose.point)
            poses.append(pose)
        return poses

    def get_press_frames(self):
        return self._poses()

    def get_surface_frames(self):
        return [Frame(*s["surface_frame"]) for s in self.strokes]

    def _between(self, a, b):
        # frames from a to b (a left out, b included), no further apart than linear_step and angular_step
        length = a.point.distance_to_point(b.point)
        dot = abs(sum(x * y for x, y in zip(a.quaternion, b.quaternion)))
        angle = math.degrees(2 * math.acos(max(-1.0, min(1.0, dot))))
        # the -1e-9 keeps the count stable when a JSON round trip moves a value by a tiny rounding error
        n = max(1, int(math.ceil(length / self.linear_step - 1e-9)), int(math.ceil(angle / self.angular_step - 1e-9)))
        if n > 10000:
            raise ValueError("Stamp segment exceeds 10000 frames")
        return [a.interpolate_frame(b, i / n) for i in range(1, n + 1)]

    def get_frames(self):
        # high -> hover -> press(es) -> back out -> hover -> high
        pressed = self._poses()
        first_surface = Frame(*self.strokes[0]["surface_frame"])
        first_hover = Frame(first_surface.point - first_surface.zaxis * self.normal_lift, pressed[0].xaxis, pressed[0].yaxis)
        first_high = Frame([first_hover.point.x, first_hover.point.y, self.clearance_z], pressed[0].xaxis, pressed[0].yaxis)
        frames = [first_high] + self._between(first_high, first_hover) + self._between(first_hover, pressed[0])

        # from the first press through all further presses
        contact = [pressed[0]]
        for a, b in zip(pressed, pressed[1:]):
            contact.extend(self._between(a, b))
        frames.extend(contact[1:])

        if self.return_mode == "retrace":
            # back out along exactly the same frames, in reverse
            frames.extend(f.copy() for f in reversed(contact[:-1]))
            end_surface, end_pose = first_surface, pressed[0]
        else:
            end_surface, end_pose = Frame(*self.strokes[-1]["surface_frame"]), pressed[-1]
        hover = Frame(end_surface.point - end_surface.zaxis * self.normal_lift, end_pose.xaxis, end_pose.yaxis)
        high = Frame([hover.point.x, hover.point.y, self.clearance_z], end_pose.xaxis, end_pose.yaxis)
        frames.extend(self._between(end_pose, hover))
        frames.extend(self._between(hover, high))
        return frames


class AngledStamp(SurfaceStamp):
    """A SurfaceStamp that presses along the tilted tool axis instead of the surface normal.
    depth stays the depth along the surface normal, so the tool travels depth / cos(tilt) along its own axis.
    How deep each edge of the real tool goes depends on its shape.
    """
    TCP = None

    def _poses(self):
        # one pressed frame per stroke: tilted and twisted on the surface first, then pushed along the tool axis
        poses = []
        for s in self.strokes:
            surface = Frame(*s["surface_frame"])
            direction = surface.xaxis * math.cos(math.radians(s["tilt_direction"])) + surface.yaxis * math.sin(math.radians(s["tilt_direction"]))
            axis = surface.zaxis.cross(direction)
            oriented = surface.rotated(math.radians(s["tilt"]), axis, surface.point)
            oriented = oriented.rotated(math.radians(s["twist"]), surface.zaxis, surface.point)
            cosine = oriented.zaxis.dot(surface.zaxis)
            if cosine < 0.5:
                raise ValueError("Angled stamp axis must point into sand, within 60 deg of the inward normal")
            poses.append(oriented.translated(oriented.zaxis * (s["depth"] / cosine)))
        return poses

    def _hover(self, index, pressed):
        # normal_lift above the surface, along the tool axis
        surface = Frame(*self.strokes[index]["surface_frame"])
        cosine = pressed.zaxis.dot(surface.zaxis)
        return Frame(surface.point - pressed.zaxis * (self.normal_lift / cosine), pressed.xaxis, pressed.yaxis)

    def get_contact_frames(self):
        # hover -> press(es) -> back out -> hover; the frames near the sand, for the preview
        pressed = self._poses()
        first_hover = self._hover(0, pressed[0])
        contact = [pressed[0]]
        for a, b in zip(pressed, pressed[1:]):
            contact.extend(self._between(a, b))
        frames = [first_hover] + self._between(first_hover, pressed[0]) + contact[1:]
        if self.return_mode == "retrace":
            frames.extend(f.copy() for f in reversed(contact[:-1]))
            end, index = pressed[0], 0
        else:
            end, index = pressed[-1], len(pressed) - 1
        frames.extend(self._between(end, self._hover(index, end)))
        return frames

    def get_frames(self):
        # high -> contact frames -> high
        contact = self.get_contact_frames()
        first, last = contact[0], contact[-1]
        if self.clearance_z <= max(first.point.z, last.point.z):
            raise ValueError("Clearance must be above the oblique approach and retract poses")
        start = Frame([first.point.x, first.point.y, self.clearance_z], first.xaxis, first.yaxis)
        end = Frame([last.point.x, last.point.y, self.clearance_z], last.xaxis, last.yaxis)
        return [start] + self._between(start, first) + contact[1:] + self._between(last, end)


class MultiToolStamp(AngledStamp):
    """An AngledStamp made with one head (tool_id 1-4) of a multi-head tool.
    Each stamp carries its own TCP: the head's contact point in the tool model's mount coordinates.
    This is a model reference, not a TCP measured on the robot flange.
        Attributes:
            tcp_frame: Frame or [point, xaxis, yaxis], the contact point in mount coordinates (mm)
            tool_id: int, 1, 2, 3 or 4
            assembly_id: str, fingerprint of the tool model
            tcp_calibrated: always False (model reference)
            entry_mount_frame: Frame or None, where the mount was at the end of the previous stamp
            axial_rotation: float, degrees (max +/-180), turn of the whole tool around its pressing axis
    """
    TCP = None
    TCP_REFERENCE_SPACE = "model_mount"

    def __init__(self, frame, strokes, tcp_frame, tool_id, assembly_id, tcp_calibrated=False, entry_mount_frame=None, axial_rotation=0.0, **kwargs):
        if tcp_calibrated is not False:
            raise ValueError("MultiToolStamp uses an uncalibrated model-mount reference; tcp_calibrated must be False")
        if isinstance(tool_id, bool):
            raise ValueError("MultiToolStamp tool_id must be 1, 2, 3 or 4")
        selected = _finite_number(tool_id, "tool_id")
        if selected not in (1.0, 2.0, 3.0, 4.0):
            raise ValueError("MultiToolStamp tool_id must be 1, 2, 3 or 4")
        axial_rotation = _finite_number(axial_rotation, "axial_rotation")
        if abs(axial_rotation) > 180.0:
            raise ValueError("axial_rotation must remain within +/-180 degrees")
        if not isinstance(assembly_id, str) or not assembly_id.strip():
            raise ValueError("MultiToolStamp needs a nonempty assembly_id")
        if len(assembly_id) > 256:
            raise ValueError("MultiToolStamp assembly_id is too long")
        if tcp_frame is None:
            raise ValueError("MultiToolStamp requires an explicit contact-in-model-mount tcp_frame")
        contact_in_mount = self._reference_frame(tcp_frame, "tcp_frame")
        entry = None if entry_mount_frame is None else self._reference_frame(entry_mount_frame, "entry_mount_frame")
        super().__init__(frame, strokes=strokes, **kwargs)
        # the TCP belongs to this stamp only, never to the class
        self.TCP = contact_in_mount
        self.entry_mount_frame = entry
        self.tool_id = int(selected)
        self.assembly_id = assembly_id.strip()
        self.tcp_calibrated = False
        self.axial_rotation = axial_rotation

    def _poses(self):
        # the AngledStamp poses, all turned by axial_rotation around their own pressing axis (point and axis stay the same)
        poses = super()._poses()
        if abs(self.axial_rotation) < 1e-12:
            return poses
        angle = math.radians(self.axial_rotation)
        return [pose.rotated(angle, pose.zaxis, pose.point) for pose in poses]

    @staticmethod
    def _reference_frame(value, name):
        # a Frame from a Frame or [point, xaxis, yaxis]; axes must already be unit length and at right angles
        if isinstance(value, Frame):
            data = [list(value.point), list(value.xaxis), list(value.yaxis)]
        else:
            try:
                data = [list(row) for row in value]
            except (TypeError, ValueError):
                raise ValueError(name + " must be a Frame or [point, xaxis, yaxis]")
        if len(data) != 3 or any(len(row) != 3 for row in data):
            raise ValueError(name + " must contain point, xaxis and yaxis XYZ rows")
        data = [[_finite_number(v, name) for v in row] for row in data]
        x, y = data[1], data[2]
        if abs(sum(v * v for v in x) - 1.0) > 1e-6 or abs(sum(v * v for v in y) - 1.0) > 1e-6 or abs(sum(a * b for a, b in zip(x, y))) > 1e-6:
            raise ValueError(name + " axes must be unit-length and perpendicular; no automatic calibration or repair is applied")
        return Frame(*data)

    def params(self):
        data = super().params()
        data.update(
            tcp_frame=[list(self.TCP.point), list(self.TCP.xaxis), list(self.TCP.yaxis)],
            tool_id=self.tool_id,
            assembly_id=self.assembly_id,
            tcp_calibrated=False,
            axial_rotation=self.axial_rotation,
            entry_mount_frame=None if self.entry_mount_frame is None else [list(self.entry_mount_frame.point), list(self.entry_mount_frame.xaxis), list(self.entry_mount_frame.yaxis)],
        )
        return data

    def to_dict(self):
        if self.tcp_calibrated is not False:
            raise ValueError("Model-mount stamp references must not be exported as calibrated robot TCPs")
        data = super().to_dict()
        data.update(tcp_calibrated=False, reference_space=self.TCP_REFERENCE_SPACE, robot_execution_supported=False, transfer_review_only=True, contact_space_interpolation_validated=False)
        return data

    def get_frames(self):
        # the AngledStamp frames; with entry_mount_frame, first a move from the previous stamp's mount pose to this stamp's start
        frames = super().get_frames()
        if self.entry_mount_frame is None:
            return frames
        contact_in_mount = Transformation.from_frame(self.TCP)
        start = self.entry_mount_frame
        end = Frame.from_transformation(Transformation.from_frame(frames[0]) * contact_in_mount.inverse())
        distance = (end.point - start.point).length
        # turn between the two mount poses, degrees
        trace = start.xaxis.dot(end.xaxis) + start.yaxis.dot(end.yaxis) + start.zaxis.dot(end.zaxis)
        angle = math.degrees(math.acos(max(-1.0, min(1.0, (trace - 1.0) / 2.0))))
        # same steps as the stamp, but never more than 5 degrees per frame
        transfer_linear_step = self.linear_step
        transfer_angular_step = min(5.0, self.angular_step)
        # the contact point swings around the mount when it turns: limit that arc too
        tcp_radius = math.sqrt(sum(value * value for value in self.TCP.point))
        contact_travel_bound = distance + tcp_radius * math.radians(angle)
        count = max(
            1,
            int(math.ceil(distance / transfer_linear_step - 1e-9)),
            int(math.ceil(angle / transfer_angular_step - 1e-9)),
            int(math.ceil(contact_travel_bound / self.linear_step - 1e-9)),
        )
        # starts exactly at the previous mount pose; the end is frames[0], so it is left out here
        prefix = []
        for index in range(count):
            mount = start if index == 0 else start.interpolate_frame(end, index / float(count))
            prefix.append(Frame.from_transformation(Transformation.from_frame(mount) * contact_in_mount))
        return prefix + frames

    def get_mount_frames(self):
        # where the tool mount is for every frame of get_frames(), in the sand-box frame
        if self.TCP is None:
            raise ValueError("MultiToolStamp has no explicit model-mount contact reference")
        inverse_contact = Transformation.from_frame(self.TCP).inverse()
        return [Frame.from_transformation(Transformation.from_frame(contact) * inverse_contact) for contact in self.get_frames()]


# every operation type that from_dict can rebuild; add new subclasses here
OPERATIONS = {
    "Compaction": Compaction,
    "Excavation": Excavation,
    "CurveDrag": CurveDrag,
    "RockingDrag": RockingDrag,
    "RockingCompaction": RockingCompaction,
    "TwistStamp": TwistStamp,
    "SurfaceStamp": SurfaceStamp,
    "AngledStamp": AngledStamp,
    "MultiToolStamp": MultiToolStamp,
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
    # role of classmethod allows classes to be called by method and return an instance of the class
    # converts a dictionary representation of a sequence back into a Sequence object with the correct subclasses of SandOperation
    def from_dict(cls, data):
        sequence = cls()
        for item in data["operations"]:
            sequence.add_operation(SandOperation.from_dict(item))
        return sequence


def load_tcps(config_path):
    # reads the TCP frames from a config file and gives each operation class its own TCP
    # accepts "tcp" (Grasshopper config.json) or "coordinates": {"tcps": ...}; only reads the file, never connects to a robot
    # stamps get no borrowed TCP: SurfaceStamp and AngledStamp need their own entry, MultiToolStamp carries its own per stamp
    config = json_load(config_path)
    if "tcp" in config:
        tcps = config["tcp"]
    else:
        tcps = config.get("coordinates", {}).get("tcps")
    if not isinstance(tcps, dict):
        raise ValueError("Configuration must contain tcp or coordinates.tcps")
    for name, operation_class in OPERATIONS.items():
        if name == "MultiToolStamp":
            continue
        if name in ("SurfaceStamp", "AngledStamp") and name not in tcps:
            operation_class.TCP = None
            continue
        if name == "CurveDrag":
            tcp = tcps["Excavation"]
        elif name in ("RockingDrag", "RockingCompaction", "TwistStamp"):
            fallback = "Excavation" if name == "RockingDrag" else "Compaction"
            tcp = tcps[name] if name in tcps else tcps[fallback]
        else:
            tcp = tcps[name]
        operation_class.TCP = Frame(Point(*tcp["point"]), Vector(*tcp["xaxis"]), Vector(*tcp["yaxis"]))
