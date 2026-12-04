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


# every operation type that from_dict can rebuild; add new subclasses here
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



# New movement definitions inserted into sand_operation.py before OPERATIONS.
# The original CurveDrag and all original operation classes remain unchanged.

def _finite_number(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(name + ' must be finite')
    return value


def _positive(value, name):
    value = _finite_number(value, name)
    if value <= 0:
        raise ValueError(name + ' must be positive')
    return value


def _depth_value(value):
    value = _finite_number(value, 'depth')
    if value < 0:
        raise ValueError('depth must be nonnegative')
    return value


def _checked_surface_frame(frame):
    if not all(math.isfinite(float(v)) for v in list(frame.point)+list(frame.xaxis)+list(frame.yaxis)):
        raise ValueError('frame must contain finite values')
    if frame.zaxis.z > -0.999999:
        raise ValueError('New sand movements require a horizontal frame with local Z downward')
    return frame


def _check_motion_settings(op):
    op.speed = _positive(op.speed, 'speed')
    op.safe_height = _positive(op.safe_height, 'safe_height')
    _checked_surface_frame(op.frame)


def _angle_settings(angle, angular_step, cycles=1):
    angle = _finite_number(angle, 'rock/twist angle')
    if abs(angle) > 20:
        raise ValueError('Additional rock/twist amplitude must be within -20..20 degrees')
    step = _positive(angular_step, 'angular_step')
    if not 0.25 <= step <= 5:
        raise ValueError('angular_step must be 0.25..5 degrees')
    count = _finite_number(cycles, 'cycles')
    if count != int(count) or not 1 <= count <= 8:
        raise ValueError('cycles must be an integer from 1 to 8')
    return angle, step, int(count)


class RockingDrag(CurveDrag):
    """New motion: continuously oscillate tool pitch while following a curve.

    Uses the friend's CurveDrag path/depth convention. `scoop_angle` is the
    existing mean tilt. `rock_angle` is additional tilt amplitude in degrees,
    `wavelength` is mm along the input polyline, and `phase` is degrees.
    The oscillation eases to zero at both ends. This is orientation geometry,
    not a force-control or physical material simulation.
    """
    TCP = None

    def __init__(self, frame, path, scoop_angle=0.0, rock_angle=5.0,
                 wavelength=60.0, phase=0.0, max_step=5.0,
                 angular_step=2.0, **kwargs):
        super().__init__(frame, path, scoop_angle=scoop_angle, **kwargs)
        _check_motion_settings(self)
        self.scoop_angle = _finite_number(scoop_angle, 'scoop_angle')
        self.rock_angle, self.angular_step, _ = _angle_settings(rock_angle, angular_step)
        self.wavelength = _positive(wavelength, 'wavelength')
        self.max_step = _positive(max_step, 'max_step')
        if self.wavelength < 5 or not 0.5 <= self.max_step <= 20:
            raise ValueError('wavelength must be >=5 mm and max_step within 0.5..20 mm')
        self.phase = _finite_number(phase, 'phase')
        clean, distances = [], [0.0]
        for row in path:
            if len(row) != 4 or any(len(v) != 3 for v in row[:3]):
                raise ValueError('path rows must be [point_xyz, xaxis_xyz, yaxis_xyz, depth]')
            point, xaxis, yaxis = [[_finite_number(v, 'path coordinate') for v in a] for a in row[:3]]
            f = _checked_surface_frame(Frame(Point(*point), Vector(*xaxis), Vector(*yaxis)))
            depth = _depth_value(row[3])
            if clean:
                a = clean[-1][0]
                distance = math.sqrt(sum((point[j]-a[j])**2 for j in range(3)))
                if distance < 1e-7:
                    raise ValueError('RockingDrag requires distinct consecutive path points')
                distances.append(distances[-1]+distance)
            clean.append([point, list(f.xaxis), list(f.yaxis), depth])
        if len(clean) < 2:
            raise ValueError('RockingDrag needs at least 2 path frames')
        self.path = clean

    def params(self):
        data = super().params()
        data.update(rock_angle=self.rock_angle, wavelength=self.wavelength,
                    phase=self.phase, max_step=self.max_step,
                    angular_step=self.angular_step)
        return data

    def get_frames(self):
        if self.rock_angle == 0:
            return super().get_frames()
        distances = [0.0]
        for a, b in zip(self.path, self.path[1:]):
            distances.append(distances[-1]+math.sqrt(sum((b[0][j]-a[0][j])**2 for j in range(3))))
        total = distances[-1]
        # Bound rocking change per sample; half the angle budget is left for yaw.
        pitch_derivative_bound = abs(self.rock_angle)*(2*math.pi/self.wavelength + math.pi/total)
        step = min(self.max_step, self.wavelength/24.0,
                   self.angular_step/(2*pitch_derivative_bound))
        surface_frames, cut_frames = [], []

        def append_at(point, heading, depth, distance):
            base = Frame(point, [math.cos(heading), math.sin(heading), 0],
                         [math.sin(heading), -math.cos(heading), 0])
            u = distance/total
            extra = self.rock_angle*math.sin(2*math.pi*distance/self.wavelength+math.radians(self.phase))*math.sin(math.pi*u)**2
            cut = base.translated(base.zaxis*depth)
            cut = cut.rotated(math.radians(self.scoop_angle+extra), cut.yaxis, cut.point)
            surface_frames.append(Frame(base.point, cut.xaxis, cut.yaxis))
            cut_frames.append(cut)

        for i, (a, b) in enumerate(zip(self.path, self.path[1:])):
            length = distances[i+1]-distances[i]
            cut_length = math.sqrt((b[0][0]-a[0][0])**2 + (b[0][1]-a[0][1])**2
                                   + ((b[0][2]-b[3])-(a[0][2]-a[3]))**2)
            h0, h1 = math.atan2(a[1][1],a[1][0]), math.atan2(b[1][1],b[1][0])
            delta = math.atan2(math.sin(h1-h0),math.cos(h1-h0))
            n = max(1, int(math.ceil(length/step)), int(math.ceil(cut_length/self.max_step)),
                    int(math.ceil(abs(math.degrees(delta))/(self.angular_step/2))))
            if len(cut_frames)+n > 20000:
                raise ValueError('RockingDrag exceeds 20000 frames; shorten path or reduce refinement')
            for k in range(n):
                t = k/n
                point = [a[0][j]+t*(b[0][j]-a[0][j]) for j in range(3)]
                append_at(point, h0+t*delta, a[3]+t*(b[3]-a[3]), distances[i]+t*length)
        last = self.path[-1]
        append_at(last[0], math.atan2(last[1][1],last[1][0]), last[3], total)
        return [self.above(surface_frames[0])] + cut_frames + [self.above(surface_frames[-1])]


def _fixed_tcp_stamp_frames(operation, angle, axis):
    press = operation.frame.translated(operation.frame.zaxis*operation.depth)
    frames = [operation.above(operation.frame), press]
    previous = 0.0
    for cycle in range(operation.cycles):
        for target in (angle, -angle, 0.0):
            if abs(target-previous) < 1e-12:
                continue
            n = int(math.ceil(abs(target-previous)/operation.angular_step))
            for k in range(1,n+1):
                value = previous+(target-previous)*k/n
                frames.append(press.rotated(math.radians(value), axis, press.point))
            previous = target
    frames.append(operation.above(operation.frame))
    return frames


class RockingCompaction(SandOperation):
    """Press, rock +angle/-angle around the fixed TCP local Y, neutral, retract.

    This is not rolling around a blade edge. The TCP stays at the pressed
    position while orientation changes; the full shovel still needs collision
    and contact-force checks.
    """
    TCP = None

    def __init__(self, frame, depth=1.0, rock_angle=5.0, cycles=1,
                 angular_step=2.0, **kwargs):
        super().__init__(frame, **kwargs)
        _check_motion_settings(self)
        self.depth = _depth_value(depth)
        self.rock_angle, self.angular_step, self.cycles = _angle_settings(rock_angle, angular_step, cycles)

    def params(self):
        return dict(depth=self.depth, rock_angle=self.rock_angle, cycles=self.cycles,
                    angular_step=self.angular_step)

    def get_frames(self):
        return _fixed_tcp_stamp_frames(self, self.rock_angle, self.frame.yaxis)


class TwistStamp(SandOperation):
    """Press, twist +angle/-angle around the downward local Z, neutral, retract."""
    TCP = None

    def __init__(self, frame, depth=1.0, twist_angle=6.0, cycles=1,
                 angular_step=2.0, **kwargs):
        super().__init__(frame, **kwargs)
        _check_motion_settings(self)
        self.depth = _depth_value(depth)
        self.twist_angle, self.angular_step, self.cycles = _angle_settings(twist_angle, angular_step, cycles)

    def params(self):
        return dict(depth=self.depth, twist_angle=self.twist_angle, cycles=self.cycles,
                    angular_step=self.angular_step)

    def get_frames(self):
        return _fixed_tcp_stamp_frames(self, self.twist_angle, self.frame.zaxis)



class SurfaceStamp(SandOperation):
    """One independent stamp with one or more pressed poses on a surface.

    frame.zaxis points INTO the sand. Each stroke is a dictionary containing
    surface_frame=[point,xaxis,yaxis], depth (normal penetration), tilt,
    tilt_direction and twist (degrees). Surface frames may vary between
    strokes, allowing the GH caller to reproject a shifted second press.
    TCP denotes a chosen calibrated contact reference, not the geometric
    centre of an unknown end effector. No force or tool-shape model is used.
    """
    TCP = None

    def __init__(self, frame, strokes, return_mode='retrace', normal_lift=8.0,
                 clearance_z=None, linear_step=5.0, angular_step=3.0, **kwargs):
        super().__init__(frame, **kwargs)
        self.speed = _positive(self.speed,'speed')
        self.safe_height = _positive(self.safe_height,'safe_height')
        self.normal_lift = _positive(normal_lift,'normal_lift')
        self.linear_step = _positive(linear_step,'linear_step')
        self.angular_step = _positive(angular_step,'angular_step')
        if self.linear_step<0.1 or not 0.25<=self.angular_step<=10:
            raise ValueError('linear_step >=0.1 mm and angular_step 0.25..10 deg required')
        if return_mode not in ('retrace','lift'):
            raise ValueError('return_mode must be retrace or lift')
        self.return_mode = return_mode
        if not strokes or len(strokes)>20:
            raise ValueError('SurfaceStamp requires 1..20 strokes')
        self.strokes=[]
        for entry in strokes:
            data=entry.get('surface_frame',[list(frame.point),list(frame.xaxis),list(frame.yaxis)])
            if len(data)!=3 or any(len(v)!=3 for v in data):
                raise ValueError('surface_frame must contain point, xaxis, yaxis')
            data=[[_finite_number(v,'surface frame') for v in a] for a in data]
            f=Frame(*data)
            if f.zaxis.z>-0.5:
                raise ValueError('Sand surface must face upwards and slope less than 60 degrees')
            depth=_depth_value(entry.get('depth',0.0))
            tilt=_finite_number(entry.get('tilt',0.0),'tilt')
            twist=_finite_number(entry.get('twist',0.0),'twist')
            direction=_finite_number(entry.get('tilt_direction',0.0),'tilt_direction')
            if abs(tilt)>30 or abs(twist)>45:
                raise ValueError('Design limits: tilt +/-30 deg, twist +/-45 deg')
            self.strokes.append(dict(surface_frame=[list(f.point),list(f.xaxis),list(f.yaxis)],
                                     depth=depth,tilt=tilt,tilt_direction=direction,twist=twist))
        self.frame=Frame(*self.strokes[0]['surface_frame'])
        top=max(s['surface_frame'][0][2] for s in self.strokes)
        self.clearance_z=_finite_number(top+self.safe_height if clearance_z is None else clearance_z,'clearance_z')
        for s in self.strokes:
            f=Frame(*s['surface_frame'])
            if self.clearance_z <= f.point.z-f.zaxis.z*self.normal_lift:
                raise ValueError('clearance_z must be above every normal-lift pose')

    def params(self):
        return dict(strokes=self.strokes,return_mode=self.return_mode,
                    normal_lift=self.normal_lift,clearance_z=self.clearance_z,
                    linear_step=self.linear_step,angular_step=self.angular_step)

    def to_dict(self):
        # A new stamp needs an explicit contact-reference TCP. Do not silently
        # borrow the old shovel TCP when loading an old/ABB configuration.
        if self.TCP is None:
            raise ValueError(self.__class__.__name__ + '.TCP is not configured: add an explicit stamp TCP to tcp or coordinates.tcps before export')
        return super().to_dict()

    def _poses(self):
        poses=[]
        for s in self.strokes:
            f=Frame(*s['surface_frame'])
            direction=f.xaxis*math.cos(math.radians(s['tilt_direction']))+f.yaxis*math.sin(math.radians(s['tilt_direction']))
            axis=f.zaxis.cross(direction)
            # Penetration follows the SURFACE normal; tilt only changes orientation.
            p=f.translated(f.zaxis*s['depth'])
            p=p.rotated(math.radians(s['tilt']),axis,p.point)
            p=p.rotated(math.radians(s['twist']),f.zaxis,p.point)
            poses.append(p)
        return poses

    def get_press_frames(self):
        return self._poses()

    def get_surface_frames(self):
        return [Frame(*s['surface_frame']) for s in self.strokes]

    def _between(self,a,b):
        length=a.point.distance_to_point(b.point)
        dot=abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
        angle=math.degrees(2*math.acos(max(-1.0,min(1.0,dot))))
        # Frame normalization after JSON load can move an exact step boundary
        # by roundoff. Keep the subdivision count stable within 1e-9 of a step.
        n=max(1,int(math.ceil(length/self.linear_step-1e-9)),
              int(math.ceil(angle/self.angular_step-1e-9)))
        if n>10000:
            raise ValueError('Stamp segment exceeds 10000 frames')
        return [a.interpolate_frame(b,i/n) for i in range(1,n+1)]

    def get_frames(self):
        pressed=self._poses()
        first_surface=Frame(*self.strokes[0]['surface_frame'])
        first_hover=Frame(first_surface.point-first_surface.zaxis*self.normal_lift,
                          pressed[0].xaxis,pressed[0].yaxis)
        first_high=Frame([first_hover.point.x,first_hover.point.y,self.clearance_z],
                         pressed[0].xaxis,pressed[0].yaxis)
        frames=[first_high]+self._between(first_high,first_hover)+self._between(first_hover,pressed[0])
        contact=[pressed[0]]
        for a,b in zip(pressed,pressed[1:]):
            contact.extend(self._between(a,b))
        frames.extend(contact[1:])
        if self.return_mode=='retrace':
            # Exact reverse of the pressed trajectory, including intermediate poses.
            frames.extend(f.copy() for f in reversed(contact[:-1]))
            end_surface,end_pose=first_surface,pressed[0]
        else:
            end_surface,end_pose=Frame(*self.strokes[-1]['surface_frame']),pressed[-1]
        hover=Frame(end_surface.point-end_surface.zaxis*self.normal_lift,end_pose.xaxis,end_pose.yaxis)
        high=Frame([hover.point.x,hover.point.y,self.clearance_z],end_pose.xaxis,end_pose.yaxis)
        frames.extend(self._between(end_pose,hover))
        frames.extend(self._between(hover,high))
        return frames


class AngledStamp(SurfaceStamp):
    """Stamp along the tilted tool axis through a chosen contact reference.

    `depth` remains penetration of the reference point along the local inward
    SURFACE normal. Tool-axis travel is depth/cos(tilt), so tilted entry changes
    both orientation and displacement. Actual tool edge depth depends on shape.
    """
    TCP=None

    def _poses(self):
        poses=[]
        for s in self.strokes:
            surface=Frame(*s['surface_frame'])
            direction=surface.xaxis*math.cos(math.radians(s['tilt_direction']))+surface.yaxis*math.sin(math.radians(s['tilt_direction']))
            axis=surface.zaxis.cross(direction)
            oriented=surface.rotated(math.radians(s['tilt']),axis,surface.point)
            oriented=oriented.rotated(math.radians(s['twist']),surface.zaxis,surface.point)
            cosine=oriented.zaxis.dot(surface.zaxis)
            if cosine<0.5:raise ValueError('Angled stamp axis must point into sand, within 60 deg of the inward normal')
            poses.append(oriented.translated(oriented.zaxis*(s['depth']/cosine)))
        return poses

    def _hover(self,index,pressed):
        surface=Frame(*self.strokes[index]['surface_frame'])
        cosine=pressed.zaxis.dot(surface.zaxis)
        return Frame(surface.point-pressed.zaxis*(self.normal_lift/cosine),pressed.xaxis,pressed.yaxis)

    def get_contact_frames(self):
        """Swept-path preview from outward hover through all pressed states.

        Includes oblique entry, secondary motions and retreat; the tool shape
        decides which of these poses intersects the surface. No material model.
        """
        pressed=self._poses()
        first_hover=self._hover(0,pressed[0])
        contact=[pressed[0]]
        for a,b in zip(pressed,pressed[1:]):contact.extend(self._between(a,b))
        frames=[first_hover]+self._between(first_hover,pressed[0])+contact[1:]
        if self.return_mode=='retrace':
            frames.extend(f.copy() for f in reversed(contact[:-1]))
            end,index=pressed[0],0
        else:end,index=pressed[-1],len(pressed)-1
        frames.extend(self._between(end,self._hover(index,end)))
        return frames

    def get_frames(self):
        contact=self.get_contact_frames();first,last=contact[0],contact[-1]
        if self.clearance_z<=max(first.point.z,last.point.z):
            raise ValueError('Clearance must be above the oblique approach and retract poses')
        start=Frame([first.point.x,first.point.y,self.clearance_z],first.xaxis,first.yaxis)
        end=Frame([last.point.x,last.point.y,self.clearance_z],last.xaxis,last.yaxis)
        return [start]+self._between(start,first)+contact[1:]+self._between(last,end)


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
    """Load GH ``tcp`` or ABB ``coordinates.tcps`` without inventing stamp TCPs.

    Legacy shovel operations retain their previous TCP conventions. SurfaceStamp
    and AngledStamp require their own explicit entries for export/tool preview.
    This function only reads a local configuration; it never connects to a robot.
    """
    config = json_load(config_path)
    if "tcp" in config:
        tcps = config["tcp"]
    else:
        tcps = config.get("coordinates", {}).get("tcps")
    if not isinstance(tcps, dict):
        raise ValueError("Configuration must contain tcp or coordinates.tcps")
    for name, operation_class in OPERATIONS.items():
        if name == 'MultiToolStamp':
            continue  # Explicit per-instance model-mount TCP, never a class TCP.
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


# Append after the existing classes, OPERATIONS registry and load_tcps.
# Required loader integration: inside load_tcps's OPERATIONS loop, before any
# config lookup, add:
#     if name == 'MultiToolStamp':
#         continue  # Explicit per-instance model-mount TCP; never load class TCP.


class MultiToolStamp(AngledStamp):
    """Angled stamp using one explicit contact reference on a model assembly.

    ``tcp_frame`` is the selected contact frame expressed in the assembly's
    model-mount coordinates, not a measured hardware flange-to-TCP calibration.
    The per-instance TCP determines the assembly/mount pose needed to realise
    the same contact-target movement as AngledStamp. With an explicit previous
    ``entry_mount_frame``, a sampled model-mount transfer is prepended. This is
    geometry for review, not a calibrated robot/tool-change command.
    """
    TCP = None
    TCP_REFERENCE_SPACE = 'model_mount'

    def __init__(self, frame, strokes, tcp_frame, tool_id, assembly_id,
                 tcp_calibrated=False, entry_mount_frame=None, axial_rotation=0.0, **kwargs):
        if tcp_calibrated is not False:
            raise ValueError('MultiToolStamp uses an uncalibrated model-mount reference; tcp_calibrated must be False')
        if isinstance(tool_id, bool):
            raise ValueError('MultiToolStamp tool_id must be 1, 2, 3 or 4')
        selected = _finite_number(tool_id, 'tool_id')
        if selected not in (1.0, 2.0, 3.0, 4.0):
            raise ValueError('MultiToolStamp tool_id must be 1, 2, 3 or 4')
        axial_rotation = _finite_number(axial_rotation, 'axial_rotation')
        if abs(axial_rotation) > 180.0:
            raise ValueError('axial_rotation must remain within +/-180 degrees')
        if not isinstance(assembly_id, str) or not assembly_id.strip():
            raise ValueError('MultiToolStamp needs a nonempty assembly_id')
        if len(assembly_id) > 256:
            raise ValueError('MultiToolStamp assembly_id is too long')
        if tcp_frame is None:
            raise ValueError('MultiToolStamp requires an explicit contact-in-model-mount tcp_frame')
        contact_in_mount = self._reference_frame(tcp_frame, 'tcp_frame')
        entry = (None if entry_mount_frame is None else
                 self._reference_frame(entry_mount_frame, 'entry_mount_frame'))
        super().__init__(frame, strokes=strokes, **kwargs)
        # Always assign fresh instance frames. Never fall back to the parent's
        # class TCP, and never write a TCP onto either class.
        self.TCP = contact_in_mount
        self.entry_mount_frame = entry
        self.tool_id = int(selected)
        self.assembly_id = assembly_id.strip()
        self.tcp_calibrated = False
        self.axial_rotation = axial_rotation

    def _poses(self):
        """Roll the rigid tool about its instantaneous pressing axis.

        The point, pressing axis and penetration are unchanged. Applying one
        constant local-Z roll also to interpolated poses preserves the original
        contact path; this is not a buried-tool rotation manoeuvre.
        """
        poses = super()._poses()
        if abs(self.axial_rotation) < 1e-12:
            return poses
        angle = math.radians(self.axial_rotation)
        return [pose.rotated(angle, pose.zaxis, pose.point) for pose in poses]

    @staticmethod
    def _reference_frame(value, name):
        if isinstance(value, Frame):
            data = [list(value.point), list(value.xaxis), list(value.yaxis)]
        else:
            try:
                data = [list(row) for row in value]
            except (TypeError, ValueError):
                raise ValueError(name+' must be a Frame or [point, xaxis, yaxis]')
        if len(data) != 3 or any(len(row) != 3 for row in data):
            raise ValueError(name+' must contain point, xaxis and yaxis XYZ rows')
        data = [[_finite_number(v, name) for v in row] for row in data]
        x, y = data[1], data[2]
        if (abs(sum(v*v for v in x)-1.0) > 1e-6
                or abs(sum(v*v for v in y)-1.0) > 1e-6
                or abs(sum(a*b for a, b in zip(x, y))) > 1e-6):
            raise ValueError(name+' axes must be unit-length and perpendicular; no automatic calibration or repair is applied')
        return Frame(*data)

    def params(self):
        data = super().params()
        data.update(tcp_frame=[list(self.TCP.point), list(self.TCP.xaxis), list(self.TCP.yaxis)],
                    tool_id=self.tool_id, assembly_id=self.assembly_id, tcp_calibrated=False,
                    axial_rotation=self.axial_rotation,
                    entry_mount_frame=(None if self.entry_mount_frame is None else
                        [list(self.entry_mount_frame.point), list(self.entry_mount_frame.xaxis),
                         list(self.entry_mount_frame.yaxis)]))
        return data

    def to_dict(self):
        if self.tcp_calibrated is not False:
            raise ValueError('Model-mount stamp references must not be exported as calibrated robot TCPs')
        data = super().to_dict()
        data.update(tcp_calibrated=False, reference_space=self.TCP_REFERENCE_SPACE,
                    robot_execution_supported=False, transfer_review_only=True,
                    contact_space_interpolation_validated=False)
        return data

    def get_frames(self):
        """Contact targets, optionally preceded by a model-mount transfer.

        Both mount endpoints must already be above the highest obstacle by at
        least the assembly's mount-centred radius plus the desired clearance.
        The caller owns that check: this class does not know the whole assembly
        or physical surroundings. Linear mount-origin interpolation keeps that
        height between endpoints; SLERP changes mount orientation. Samples use
        linear_step/angular_step; mount rotation retains its 5-degree upper cap.
        A conservative TCP-offset arc-length bound also keeps successive
        contact-target positions within linear_step. A robot controller that
        interpolates these CONTACT targets can follow a different intermediate
        mount path, so these targets remain review-only, not executable output.

        The inherited near-sand get_contact_frames() path is left unchanged.
        """
        frames = super().get_frames()
        if self.entry_mount_frame is None:
            return frames
        contact_in_mount = Transformation.from_frame(self.TCP)
        start = self.entry_mount_frame
        end = Frame.from_transformation(
            Transformation.from_frame(frames[0])*contact_in_mount.inverse())
        distance = (end.point-start.point).length
        trace = (start.xaxis.dot(end.xaxis)+start.yaxis.dot(end.yaxis)
                 +start.zaxis.dot(end.zaxis))
        angle = math.degrees(math.acos(max(-1.0, min(1.0, (trace-1.0)/2.0))))
        # Apply the same requested sampling settings to model-mount transfers.
        # Retain the 5-degree angular upper bound; floating tolerance
        # keeps subdivision counts stable after JSON frame normalization.
        transfer_linear_step = self.linear_step
        transfer_angular_step = min(5.0, self.angular_step)
        # A rotating offset TCP moves even when the mount origin is stationary.
        # Translation plus the radius-times-angle arc bounds the contact travel
        # along linear mount interpolation and shortest-path orientation SLERP.
        tcp_radius = math.sqrt(sum(value*value for value in self.TCP.point))
        contact_travel_bound = distance+tcp_radius*math.radians(angle)
        count = max(1, int(math.ceil(distance/transfer_linear_step-1e-9)),
                    int(math.ceil(angle/transfer_angular_step-1e-9)),
                    int(math.ceil(contact_travel_bound/self.linear_step-1e-9)))
        # Exclude the transfer endpoint: the original exact first approach
        # target is already frames[0]. Include the previous mount pose exactly.
        prefix = []
        for index in range(count):
            mount = start if index == 0 else start.interpolate_frame(end, index/float(count))
            prefix.append(Frame.from_transformation(
                Transformation.from_frame(mount)*contact_in_mount))
        return prefix+frames

    def get_mount_frames(self):
        """Model-mount poses corresponding to all this operation's targets.

        Includes approach/retract and any explicit entry_mount_frame transfer.
        No current-robot-pose or home is inferred. The entry is a preceding
        operation's MODEL mount pose supplied explicitly by the caller.
        The transform matches inherited flange_transformation algebra, while
        the name and metadata explicitly identify an uncalibrated MODEL mount.
        """
        if self.TCP is None:
            raise ValueError('MultiToolStamp has no explicit model-mount contact reference')
        inverse_contact = Transformation.from_frame(self.TCP).inverse()
        return [Frame.from_transformation(Transformation.from_frame(contact)*inverse_contact)
                for contact in self.get_frames()]


OPERATIONS['MultiToolStamp'] = MultiToolStamp
