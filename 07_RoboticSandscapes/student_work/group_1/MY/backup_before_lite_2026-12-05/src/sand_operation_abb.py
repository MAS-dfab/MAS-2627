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
        if getattr(operation_class, 'is_carving', False):
            continue  # Curve carving uses an explicit per-instance model TCP.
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
    """Stamp using one explicit contact reference on a model assembly.

    ``tcp_frame`` is the selected contact frame expressed in the assembly's
    model-mount coordinates, not a measured hardware flange-to-TCP calibration.
    The per-instance TCP determines the assembly/mount pose needed to realise
    the same contact-target movement as AngledStamp. With an explicit previous
    ``entry_mount_frame``, a sampled model-mount transfer is prepended. This is
    geometry for review, not a calibrated robot/tool-change command.

    pose_mode='fixed_pivot' presses vertically, rotates twice around the same
    buried contact origin, returns to the initial pressed pose, then lifts.
    frame_mode='keyframes' outputs the actual essential target sequence.
    frame_mode='rotation' keeps straight legs to their endpoints and inserts
    orientation samples at rotation_step_deg through every rotating segment;
    get_validation_frames() provides a dense contact-space review of that
    sequence. Keyframes are not claimed equivalent to the legacy sampled
    model-mount transfer between differently oriented contacts.
    """
    TCP = None
    TCP_REFERENCE_SPACE = 'model_mount'

    def __init__(self, frame, strokes, tcp_frame, tool_id, assembly_id,
                 tcp_calibrated=False, entry_mount_frame=None, axial_rotation=0.0,
                 pose_mode='angled', frame_mode='sampled', rotation_step_deg=5.0, **kwargs):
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
        if pose_mode not in ('angled', 'fixed_pivot'):
            raise ValueError('pose_mode must be angled or fixed_pivot')
        if frame_mode not in ('sampled', 'keyframes', 'rotation'):
            raise ValueError('frame_mode must be sampled, keyframes or rotation')
        rotation_step_deg = _finite_number(rotation_step_deg, 'rotation_step_deg')
        if not 1.0 <= rotation_step_deg <= 30.0:
            raise ValueError('rotation_step_deg must be 1..30 degrees')
        if pose_mode == 'fixed_pivot':
            # The final stroke already returns to the neutral pressed state.
            # Retracing here would replay the rocking sequence a second time.
            if kwargs.get('return_mode', 'lift') != 'lift':
                raise ValueError('fixed_pivot requires return_mode=lift after its explicit neutral return')
            kwargs['return_mode'] = 'lift'
        super().__init__(frame, strokes=strokes, **kwargs)
        # Always assign fresh instance frames. Never fall back to the parent's
        # class TCP, and never write a TCP onto either class.
        self.TCP = contact_in_mount
        self.entry_mount_frame = entry
        self.tool_id = int(selected)
        self.assembly_id = assembly_id.strip()
        self.tcp_calibrated = False
        self.axial_rotation = axial_rotation
        self.pose_mode = pose_mode
        self.frame_mode = frame_mode
        self.rotation_step_deg = rotation_step_deg
        if pose_mode == 'fixed_pivot':
            self._check_fixed_pivot_strokes()

    def _check_fixed_pivot_strokes(self):
        """Reject accidental shifts, depth changes or nonvertical entry/exit."""
        if len(self.strokes) != 4:
            raise ValueError('fixed_pivot needs four strokes: neutral, rock A, rock B, neutral')
        first = self.strokes[0]
        f0 = Frame(*first['surface_frame'])
        if f0.zaxis.z > -0.999999:
            raise ValueError('fixed_pivot currently requires flat sand with local Z downward')
        reference = [v for row in first['surface_frame'] for v in row]
        for stroke in self.strokes:
            data = [v for row in stroke['surface_frame'] for v in row]
            if any(abs(a-b) > 1e-8 for a,b in zip(data,reference)):
                raise ValueError('fixed_pivot strokes must use one unchanged surface frame')
            if abs(stroke['depth']-first['depth']) > 1e-8:
                raise ValueError('fixed_pivot strokes must keep the initial pressed depth')
        for stroke in (self.strokes[0], self.strokes[-1]):
            if abs(stroke['tilt']) > 1e-8 or abs(stroke['twist']) > 1e-8:
                raise ValueError('fixed_pivot must begin and finish at the neutral vertical pressed pose')

    def _poses(self):
        """Roll the rigid tool about its instantaneous pressing axis.

        The point, pressing axis and penetration are unchanged. Applying one
        constant local-Z roll also to interpolated poses preserves the original
        contact path; this is not a buried-tool rotation manoeuvre.
        """
        # SurfaceStamp rotates at the already-pressed point; AngledStamp also
        # translates along the tilted tool axis. The plate movement needs the
        # former, while all existing modes keep the latter unchanged.
        poses = SurfaceStamp._poses(self) if self.pose_mode == 'fixed_pivot' else super()._poses()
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
                    axial_rotation=self.axial_rotation, pose_mode=self.pose_mode,
                    frame_mode=self.frame_mode, rotation_step_deg=self.rotation_step_deg,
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

    def get_keyframes(self):
        """Ordered essential CONTACT targets, including return and transfer.

        A one-press stamp has five target visits: top, hover, press, hover,
        top. The two hover/top visits are intentional approach/retract phases.
        Plate Rock has eight visits: top, hover, neutral press, rock A,
        rock B, neutral press, hover, top. A previous assembly pose adds one
        transfer-start target expressed using this operation's selected TCP.
        No interpolation samples are silently included in this output.
        """
        pressed = self._poses()
        first_hover = self._hover(0, pressed[0])
        contact = list(pressed)
        if self.return_mode == 'retrace':
            contact.extend(p.copy() for p in reversed(pressed[:-1]))
            last_hover = self._hover(0, pressed[0])
        else:
            last_hover = self._hover(len(pressed)-1, pressed[-1])
        if self.clearance_z <= max(first_hover.point.z,last_hover.point.z):
            raise ValueError('Clearance must be above the approach and retract poses')
        start = Frame([first_hover.point.x,first_hover.point.y,self.clearance_z],first_hover.xaxis,first_hover.yaxis)
        end = Frame([last_hover.point.x,last_hover.point.y,self.clearance_z],last_hover.xaxis,last_hover.yaxis)
        frames = [start,first_hover] + contact + [last_hover,end]
        if self.entry_mount_frame is not None:
            previous_contact = Frame.from_transformation(
                Transformation.from_frame(self.entry_mount_frame)*Transformation.from_frame(self.TCP))
            frames.insert(0,previous_contact)
        return frames

    def get_rotation_frames(self):
        """Essential targets plus angular subdivisions, with no distance ones.

        Contact origins interpolate linearly while orientation follows shortest
        quaternion interpolation. Original keyframes are retained exactly,
        including the previous-mount transfer start and all return visits.
        """
        keys = self.get_keyframes()
        frames = [keys[0]]
        for a,b in zip(keys,keys[1:]):
            dot = abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
            angle = math.degrees(2*math.acos(max(-1.0,min(1.0,dot))))
            count = max(1,int(math.ceil(angle/self.rotation_step_deg-1e-9)))
            frames.extend(a.interpolate_frame(b,i/count) for i in range(1,count))
            frames.append(b.copy())
        return frames

    def get_validation_frames(self):
        """Dense geometric review of the chosen output path; no robot motion.

        Keyframe segments use straight CONTACT-origin interpolation and
        shortest quaternion interpolation. This is an explicit model of the
        sparse command sequence, not the old sampled mount-space transfer.
        Samples never exceed 20mm/2deg (or finer user settings). Actual robot
        controller interpolation, IK and calibration still require review.
        """
        if self.frame_mode == 'sampled':
            return self._get_sampled_frames()
        keys = self.get_rotation_frames() if self.frame_mode == 'rotation' else self.get_keyframes()
        frames = [keys[0]]
        linear_step = min(self.linear_step,20.0)
        angular_step = min(self.angular_step,2.0)
        if self.frame_mode == 'rotation':
            angular_step = min(angular_step,self.rotation_step_deg)
        for a,b in zip(keys,keys[1:]):
            distance = a.point.distance_to_point(b.point)
            dot = abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
            angle = math.degrees(2*math.acos(max(-1.0,min(1.0,dot))))
            count = max(1,int(math.ceil(distance/linear_step-1e-9)),
                        int(math.ceil(angle/angular_step-1e-9)))
            if count > 10000:
                raise ValueError('Stamp validation segment exceeds 10000 frames')
            frames.extend(a.interpolate_frame(b,i/count) for i in range(1,count+1))
        return frames

    def get_frames(self):
        if self.frame_mode == 'keyframes':
            return self.get_keyframes()
        if self.frame_mode == 'rotation':
            return self.get_rotation_frames()
        return self._get_sampled_frames()

    def _get_sampled_frames(self):
        """Contact targets, optionally preceded by a model-mount transfer.

        The caller must check the whole assembly's swept geometry, including
        transfers, against the surroundings and required clearance. This class
        has no tool geometry or obstacle model. Linear mount-origin interpolation
        and SLERP define the model-mount transfer. Samples use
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


# BEGIN CURVE CARVING ADD-ON
# Copy this section to the end of sand_operation.py. The only integration in
# the original code is the is_carving guard inside load_tcps's registry loop.
# Existing stamp classes and their settings are not changed.

def _carving_number(value, name, minimum=None, maximum=None):
    if isinstance(value, bool):
        raise ValueError(name + ' must be a finite number, not Boolean')
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(name + ' must be a finite number')
    if not math.isfinite(number):
        raise ValueError(name + ' must be finite')
    if minimum is not None and number < minimum:
        raise ValueError(name + ' must be >= ' + str(minimum))
    if maximum is not None and number > maximum:
        raise ValueError(name + ' must be <= ' + str(maximum))
    return number


def _carving_frame(value, name, surface=False):
    if isinstance(value, Frame):
        rows = [list(value.point), list(value.xaxis), list(value.yaxis)]
    else:
        try:
            rows = [list(row) for row in value]
        except (TypeError, ValueError):
            raise ValueError(name + ' needs a Frame or [point, xaxis, yaxis]')
    if len(rows) != 3 or any(len(row) != 3 for row in rows):
        raise ValueError(name + ' needs three XYZ rows')
    rows = [[_carving_number(v, name) for v in row] for row in rows]
    x, y = rows[1:]
    if (abs(sum(v*v for v in x)-1) > 1e-6 or
            abs(sum(v*v for v in y)-1) > 1e-6 or
            abs(sum(a*b for a,b in zip(x,y))) > 1e-6):
        raise ValueError(name + ' axes must be unit length and perpendicular')
    frame = Frame(*rows)
    if surface and frame.zaxis.z > -0.999999:
        raise ValueError(name + ' needs a horizontal sand plane with Z downward')
    return frame


def _carving_frame_data(frame):
    return [list(frame.point), list(frame.xaxis), list(frame.yaxis)]


def _carving_angle(a, b):
    dot = abs(sum(x*y for x,y in zip(a.quaternion,b.quaternion)))
    return math.degrees(2*math.acos(max(-1.0,min(1.0,dot))))


class CurveCarving(SandOperation):
    """One ordered curve of carving targets, using the original Sequence API.

    Stations are dictionaries containing ``frame=[point,xaxis,yaxis]`` and
    optional ``depth``, ``angle`` (degrees), ``shift`` (mm), ``speed`` and ``u``.
    Surface X follows the guide tangent, Z points down, and guide-left is -Y.
    Curves are supplied as separate operations in the desired input order.

    ``tcp_frame`` is an explicit contact frame in MODEL-mount coordinates.
    Geometry may be generated without it; preview transforms and serialization
    require it. No class TCP or hardware calibration is inferred.

    Optional ``transit_frames`` is one list per consecutive pair of stations.
    Each list contains surface frames, or dictionaries with ``frame`` and
    ``fraction`` in (0,1). These preserve the guide between work stations in
    continuous side-press and plain-drag modes. They are not extra presses.
    ``closure_frames`` optionally completes the remaining closed-curve seam
    in those same continuous modes. It never repeats a side press or stamp.
    ``entry_frame`` is an explicit preceding CONTACT target in world space;
    it is retained as the start of the first high transfer.

    Output contains only the requested key targets, including explicit guide
    connector targets. Orientation changes never add output targets.
    get_validation_frames supplies separate dense check samples; preview code
    may sample the returned contact groups independently. ``rotation_step`` is
    retained solely for compatibility with existing serialized operations.
    """
    is_carving = True
    TCP = None
    TCP_REFERENCE_SPACE = 'model_mount'
    CARVING_MODE = None
    MAX_FRAMES = 100000

    def __init__(self, frame, stations, continuous=False, side=1,
                 clearance_z=None, rotation_step=5.0, tcp_frame=None,
                 tool_id=1, assembly_id='curve-carving', transit_frames=None,
                 closure_frames=None, entry_frame=None,
                 **kwargs):
        if self.CARVING_MODE is None:
            raise ValueError('Use a concrete CurveCarving subclass')
        frame = _carving_frame(frame, 'frame', surface=True)
        super().__init__(frame, **kwargs)
        self.speed = _carving_number(self.speed,'speed',minimum=1e-9)
        self.safe_height = _carving_number(self.safe_height,'safe_height',minimum=0)
        if self.force_limit is not None:
            self.force_limit = _carving_number(self.force_limit,'force_limit',minimum=0)
        if not isinstance(continuous,bool):
            raise ValueError('continuous must be Boolean')
        self.continuous = (True if self.CARVING_MODE in ('zigzag','drag') else
                           False if self.CARVING_MODE == 'stamp' else continuous)
        side = _carving_number(side,'side')
        if side not in (-1.0,1.0):
            raise ValueError('side must be +1 (guide left) or -1 (guide right)')
        self.side = int(side)
        self.rotation_step = _carving_number(rotation_step,'rotation_step',minimum=1,maximum=30)
        selected = _carving_number(tool_id,'tool_id',minimum=1)
        if selected != int(selected):
            raise ValueError('tool_id must be a positive integer')
        self.tool_id = int(selected)
        if not isinstance(assembly_id,str) or not assembly_id.strip() or len(assembly_id)>256:
            raise ValueError('assembly_id must be nonempty text of at most 256 characters')
        self.assembly_id = assembly_id.strip()
        self.tcp_calibrated = False
        self.TCP = None if tcp_frame is None else _carving_frame(tcp_frame,'tcp_frame')
        self.entry_frame = None if entry_frame is None else _carving_frame(entry_frame,'entry_frame')
        if not isinstance(stations,(list,tuple)) or not 1 <= len(stations) <= 20000:
            raise ValueError('stations needs 1..20000 ordered station dictionaries')
        self.stations = []
        for i,station in enumerate(stations):
            if not isinstance(station,dict) or 'frame' not in station:
                raise ValueError('Each station needs a frame')
            f = _carving_frame(station['frame'],'station frame',surface=True)
            record = dict(frame=_carving_frame_data(f),
                          depth=_carving_number(station.get('depth',0),'depth',minimum=0),
                          angle=_carving_number(station.get('angle',0),'angle',minimum=0,maximum=80),
                          shift=_carving_number(station.get('shift',0),'shift',minimum=0),
                          speed=_carving_number(station.get('speed',self.speed),'station speed',minimum=1e-9),
                          u=_carving_number(station.get('u',0.5 if len(stations)==1 else i/(len(stations)-1)),
                                            'station u',minimum=0,maximum=1))
            if self.stations and record['u'] <= self.stations[-1]['u']:
                raise ValueError('Station u must increase in supplied execution order')
            self.stations.append(record)
        self.clearance_z = (max(s['frame'][0][2] for s in self.stations)+self.safe_height
                            if clearance_z is None else _carving_number(clearance_z,'clearance_z'))
        if self.clearance_z <= max(s['frame'][0][2] for s in self.stations):
            raise ValueError('clearance_z must be above every surface station')
        if transit_frames is None:
            transit_frames = [[] for _ in self.stations[1:]]
        if not isinstance(transit_frames,(list,tuple)) or len(transit_frames)!=len(self.stations)-1:
            raise ValueError('transit_frames needs one list per station gap')
        self.transit_frames = []
        for gap_index,gap in enumerate(transit_frames):
            if not isinstance(gap,(list,tuple)):
                raise ValueError('Each transit gap needs a list of surface frames')
            checked = []
            previous = 0.0
            for j,value in enumerate(gap):
                a,b=self.stations[gap_index],self.stations[gap_index+1]
                fraction = (j+1)/(len(gap)+1)
                if isinstance(value,dict):
                    if 'fraction' in value:
                        fraction=value['fraction']
                    elif 'u' in value:
                        fraction=(_carving_number(value['u'],'transit u')-a['u'])/(b['u']-a['u'])
                fraction = _carving_number(fraction,'transit fraction',minimum=0,maximum=1)
                if not previous < fraction < 1:
                    raise ValueError('Transit fractions must increase strictly between 0 and 1')
                f = _carving_frame(value['frame'] if isinstance(value,dict) else value,
                                   'transit frame',surface=True)
                entry=dict(frame=_carving_frame_data(f),fraction=fraction)
                if isinstance(value,dict):
                    for key,minimum,maximum in [('depth',0,None),('speed',1e-9,None),
                                                ('angle',0,80),('shift',0,None),('u',0,1)]:
                        if key in value:
                            entry[key]=_carving_number(value[key],'transit '+key,minimum,maximum)
                checked.append(entry)
                previous = fraction
            self.transit_frames.append(checked)
        self.closure_frames = []
        if closure_frames is None:
            closure_frames = []
        if not isinstance(closure_frames,(list,tuple)):
            raise ValueError('closure_frames needs a list of station dictionaries')
        previous = self.stations[-1]['u']
        for value in closure_frames:
            if not isinstance(value,dict) or 'frame' not in value or 'u' not in value:
                raise ValueError('Each closure target needs frame and u')
            f = _carving_frame(value['frame'],'closure frame',surface=True)
            u = _carving_number(value['u'],'closure u',minimum=0,maximum=1)
            if u <= previous:
                raise ValueError('Closure u must increase after the last station')
            entry=dict(frame=_carving_frame_data(f),u=u)
            for key,minimum,maximum in [('depth',0,None),('speed',1e-9,None),('angle',0,80),('shift',0,None)]:
                entry[key]=_carving_number(value.get(key,self.stations[-1][key]),'closure '+key,minimum,maximum)
            self.closure_frames.append(entry)
            previous = u
        surface_heights = [s['frame'][0][2] for s in self.stations]
        surface_heights.extend(v['frame'][0][2] for gap in self.transit_frames for v in gap)
        surface_heights.extend(v['frame'][0][2] for v in self.closure_frames)
        if self.clearance_z <= max(surface_heights):
            raise ValueError('clearance_z must be above every guide target')
        if self.entry_frame is not None and self.entry_frame.point.z <= max(surface_heights):
            raise ValueError('entry_frame must be an explicit above-sand travel pose')
        if sum(map(len,self.transit_frames))+len(self.stations)+len(self.closure_frames)>self.MAX_FRAMES:
            raise ValueError('Curve input exceeds the frame budget')

    def params(self):
        # Return independent plain data: changing an exported dictionary cannot
        # mutate the operation or subsequent previews.
        return dict(stations=[dict(s,frame=[row[:] for row in s['frame']]) for s in self.stations],
                    continuous=self.continuous,side=self.side,clearance_z=self.clearance_z,
                    rotation_step=self.rotation_step,
                    tcp_frame=None if self.TCP is None else _carving_frame_data(self.TCP),
                    tool_id=self.tool_id,assembly_id=self.assembly_id,
                    entry_frame=None if self.entry_frame is None else _carving_frame_data(self.entry_frame),
                    closure_frames=[dict(v,frame=[row[:] for row in v['frame']]) for v in self.closure_frames],
                    transit_frames=[[dict(v,frame=[row[:] for row in v['frame']])
                                     for v in gap] for gap in self.transit_frames])

    def to_dict(self):
        if self.TCP is None:
            raise ValueError('Curve carving export requires an explicit model-mount tcp_frame')
        data = super().to_dict()
        data.update(tcp_calibrated=False,reference_space=self.TCP_REFERENCE_SPACE,
                    robot_execution_supported=False,carving_mode=self.CARVING_MODE)
        return data

    def _centre(self, index):
        station = self.stations[index]
        f = Frame(*station['frame'])
        return f.translated(f.zaxis*station['depth'])

    def _side(self, index, side):
        station = self.stations[index]
        f = self._centre(index)
        f = f.translated(f.yaxis*(-side*station['shift']))
        return f.rotated(math.radians(side*station['angle']),f.xaxis,f.point)

    def _high(self, frame):
        return Frame([frame.point.x,frame.point.y,self.clearance_z],frame.xaxis,frame.yaxis)

    def _key_targets(self):
        targets = []
        next_group = -1
        def add(frame,stage,index,group=-1,press=False,speed=None):
            targets.append(dict(frame=frame,stage=stage,station_id=index,contact_group=group,
                                press=press,speed=self.stations[index]['speed'] if speed is None else speed))
            if len(targets)>self.MAX_FRAMES:
                raise ValueError('Carving path exceeds the frame budget')
        def transit(index,group):
            a,b = self.stations[index-1],self.stations[index]
            for item in self.transit_frames[index-1]:
                t = item['fraction'];f = Frame(*item['frame'])
                depth = item.get('depth',a['depth']+(b['depth']-a['depth'])*t)
                speed = item.get('speed',a['speed']+(b['speed']-a['speed'])*t)
                add(f.translated(f.zaxis*depth),'drag',index,group,speed=speed)
        if self.entry_frame is not None:
            add(self.entry_frame.copy(),'travel',0)
        for index in range(len(self.stations)):
            centre = self._centre(index)
            first = index == 0
            if first or not self.continuous:
                next_group += 1
                add(self._high(centre),'travel',index)
            group = next_group
            if self.CARVING_MODE in ('one_side','both_sides'):
                if not first and self.continuous:
                    transit(index,group)
                add(centre,'centre_press',index,group,True)
                add(self._side(index,self.side),'side_press',index,group,True)
                if self.CARVING_MODE == 'both_sides':
                    add(self._side(index,-self.side),'opposite_press',index,group,True)
                add(centre.copy(),'centre_return',index,group,True)
                last = centre
            elif self.CARVING_MODE == 'zigzag':
                if first:
                    add(centre,'centre_press',index,group,True)
                last = self._side(index,self.side*(1 if index%2==0 else -1))
                add(last,'side_press' if index%2==0 else 'opposite_press',index,group,True)
            elif self.CARVING_MODE == 'drag':
                if not first:
                    transit(index,group)
                add(centre,'centre_press' if first else 'drag',index,group,True)
                last = centre
            else:
                add(centre,'stamp_press',index,group,True)
                last = centre
            if index == len(self.stations)-1 and self.continuous and self.CARVING_MODE in ('one_side','both_sides','drag'):
                for item in self.closure_frames:
                    f = Frame(*item['frame'])
                    last = f.translated(f.zaxis*item['depth'])
                    add(last,'drag',index,group,speed=item['speed'])
            if not self.continuous or index == len(self.stations)-1:
                # Lift at the final contact orientation. No buried roll or
                # centre return is introduced after a zigzag's last side pose.
                add(self._high(last),'retract',index)
        return targets

    def get_motion_data(self):
        """Return actual command targets only; dense review samples stay separate."""
        keys = self._key_targets()
        frames=[];stages=[];station_ids=[];speeds=[];groups={};key_indices=[]
        press_frames=[];press_ids=[];press_entries=[];press_by_station={}
        def append(frame,target,group,speed):
            frames.append(frame);stages.append(target['stage']);station_ids.append(target['station_id']);speeds.append(speed)
            if group>=0:
                groups.setdefault(group,[]).append(len(frames)-1)
            if len(frames)>self.MAX_FRAMES:
                raise ValueError('Carving targets exceed the frame budget')
        for target in keys:
            append(target['frame'].copy(),target,target['contact_group'],target['speed'])
            key_indices.append(len(frames)-1)
            if target['press']:
                press_frames.append(target['frame'].copy());press_ids.append(target['station_id'])
                press_by_station.setdefault(target['station_id'],[]).append(target['frame'].copy())
        for index in range(len(self.stations)):
            press_entries.append(dict(station_id=index,frames=press_by_station.get(index,[])))
        return dict(frames=frames,stages=stages,station_ids=station_ids,frame_speeds=speeds,
                    contact_groups=[groups[i] for i in sorted(groups)],
                    keyframe_indices=key_indices,press_frames=press_frames,
                    press_station_ids=press_ids,press_entries=press_entries,
                    mode=self.CARVING_MODE,continuous=self.continuous)

    def get_frames(self):
        return self.get_motion_data()['frames']

    def get_keyframes(self):
        return [v['frame'].copy() for v in self._key_targets()]

    def get_press_frames(self):
        return self.get_motion_data()['press_frames']

    def get_contact_frames(self):
        data = self.get_motion_data()
        return [data['frames'][i] for group in data['contact_groups'] for i in group]

    def get_validation_frames(self, translation_step=20.0, angular_step=2.0):
        translation_step = _carving_number(translation_step,'translation_step',minimum=1e-6)
        angular_step = _carving_number(angular_step,'angular_step',minimum=1e-6,maximum=180)
        source = self.get_frames();frames=[source[0].copy()]
        for a,b in zip(source,source[1:]):
            count=max(1,int(math.ceil(a.point.distance_to_point(b.point)/translation_step-1e-9)),
                      int(math.ceil(_carving_angle(a,b)/angular_step-1e-9)))
            if len(frames)+count>self.MAX_FRAMES:
                raise ValueError('Carving validation exceeds the frame budget')
            frames.extend(a.interpolate_frame(b,i/count) for i in range(1,count))
            frames.append(b.copy())
        return frames

    def get_mount_frames(self):
        if self.TCP is None:
            raise ValueError('Curve carving mount preview requires an explicit model-mount tcp_frame')
        inverse_contact = Transformation.from_frame(self.TCP).inverse()
        return [Frame.from_transformation(Transformation.from_frame(frame)*inverse_contact)
                for frame in self.get_frames()]


class CurveSidePress(CurveCarving):
    """Centre -> one side -> centre; optionally lift between stations."""
    CARVING_MODE = 'one_side'


class CurveDoublePress(CurveCarving):
    """Centre -> first side -> opposite side -> centre, at each station."""
    CARVING_MODE = 'both_sides'


class CurveZigzag(CurveCarving):
    """First centre -> alternating side poses at successive stations."""
    CARVING_MODE = 'zigzag'


class CurvePatternDrag(CurveCarving):
    """Continuous neutral-orientation drag along the ordered guide frames."""
    CARVING_MODE = 'drag'


class CurveStamp(CurveCarving):
    """Descend and retract separately at every ordered curve station."""
    CARVING_MODE = 'stamp'


OPERATIONS.update({operation.__name__: operation for operation in
                   (CurveSidePress,CurveDoublePress,CurveZigzag,CurvePatternDrag,CurveStamp)})
# END CURVE CARVING ADD-ON


# BEGIN CURVE CARVING PLANNER
import math, os, sys, json, hashlib, importlib.util, time, bisect

class CurveCarvingPlanner:
    MODES = {1: 'CurveSidePress', 2: 'CurveDoublePress', 3: 'CurveZigzag', 4: 'CurvePatternDrag', 5: 'CurveStamp'}

    @staticmethod
    def unwrap(value):
        if hasattr(value, 'Value'):
            value = value.Value
        if hasattr(value, 'payload'):
            value = value.payload
        return value

    @staticmethod
    def load(folder, name):
        # sand_operation_abb sits in src, the helper modules in src/ref_python
        path = os.path.join(folder, 'src', name + '.py') if name == 'sand_operation_abb' else os.path.join(folder, 'src', 'ref_python', name + '.py')
        source = open(path, 'rb').read()
        digest = hashlib.sha256(source).hexdigest()
        old = sys.modules.get(name)
        if old is not None and getattr(old, '_carving_digest', None) == digest and (os.path.realpath(old.__file__) == os.path.realpath(path)):
            return old
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        exec(compile(source, path, 'exec'), module.__dict__)
        module._carving_digest = digest
        return module

    @staticmethod
    def number(value, name):
        value = CurveCarvingPlanner.unwrap(value)
        if isinstance(value, bool):
            raise ValueError(name + ' requires a number')
        value = float(value)
        if not math.isfinite(value):
            raise ValueError(name + ' must be finite')
        return value

    @staticmethod
    def counts(value, n):
        value = CurveCarvingPlanner.unwrap(value)
        if value is None or value == '':
            value = 12
        if isinstance(value, str):
            values = value.replace(',', ' ').replace(';', ' ').split()
        elif isinstance(value, (int, float)):
            values = [value]
        else:
            values = list(value)
        if not isinstance(value, str) and len(values) == 1 and isinstance(values[0], str):
            return CurveCarvingPlanner.counts(values[0], n)
        result = [CurveCarvingPlanner.number(v, 'Plane count') for v in values]
        if len(result) not in (1, n) or any((v != int(v) or not 1 <= v <= 200 for v in result)):
            raise ValueError('Plane counts: one integer or one per input curve, 1..200 / 개수 하나 또는 커브마다 하나')
        return [int(v) for v in (result * n if len(result) == 1 else result)]

    @staticmethod
    def guide_geometry(value):
        import Rhino, Rhino.Geometry as rg
        from System import Guid
        curve = CurveCarvingPlanner.unwrap(value)
        if isinstance(curve, Guid):
            import rhinoscriptsyntax as rs
            reference = curve
            curve = rs.coercecurve(reference)
            if curve is None:
                obj = Rhino.RhinoDoc.ActiveDoc.Objects.FindId(reference)
                curve = obj.Geometry if obj else None
        if not isinstance(curve, rg.Curve) or not curve.IsValid:
            raise ValueError('Set valid carving curves / 유효한 커브를 입력하세요')
        curve = curve.DuplicateCurve()
        curve.Transform(rg.Transform.PlanarProjection(rg.Plane.WorldXY))
        length = curve.GetLength()
        if length < 0.01:
            raise ValueError('Curve has no XY length / 커브의 XY 길이가 없습니다')
        (ok, poly) = curve.TryGetPolyline()
        if ok:
            points = list(poly)
        else:
            n = max(2, int(math.ceil(length / 4.0)))
            if n > 10000:
                raise ValueError('Curve is too long')
            ts = curve.DivideByCount(n, True)
            points = [curve.PointAt(t) for t in ts]
        return ([[float(p.X), float(p.Y)] for p in points], bool(curve.IsClosed))

    @staticmethod
    def polyline_spec(points):
        clean = []
        for p in points:
            p = [CurveCarvingPlanner.number(p[0], 'Guide X'), CurveCarvingPlanner.number(p[1], 'Guide Y')]
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-07:
                clean.append(p)
        lengths = [0.0]
        for (a, b) in zip(clean, clean[1:]):
            lengths.append(lengths[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        if len(clean) < 2 or lengths[-1] < 0.01:
            raise ValueError('Guide must have nonzero length')
        return (clean, lengths)

    @staticmethod
    def sample(spec, u, z):
        (points, lengths) = spec
        distance = max(0.0, min(1.0, u)) * lengths[-1]
        k = max(0, min(len(points) - 2, bisect.bisect_right(lengths, distance) - 1))
        (a, b) = points[k:k + 2]
        span = lengths[k + 1] - lengths[k]
        t = (distance - lengths[k]) / span
        (tx, ty) = ((b[0] - a[0]) / span, (b[1] - a[1]) / span)
        return [[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z], [tx, ty, 0], [ty, -tx, 0]]

    @staticmethod
    def curve_stations(points, count, sand, gradient, evaluate, gmod, closed=False):
        spec = CurveCarvingPlanner.polyline_spec(points)
        us = ([0.0] if closed else [0.5]) if count == 1 else [i / float(count if closed else count - 1) for i in range(count)]

        def station(u):
            v = evaluate(gmod, gradient, u)
            return dict(frame=CurveCarvingPlanner.sample(spec, u, sand), depth=v['depth'], angle=v['plate_angle'], shift=v['shift'], speed=v['speed'], u=u)
        stations = [station(u) for u in us]
        knots = [v / spec[1][-1] for v in spec[1]]
        transit = [[station(u) for u in knots if a + 1e-08 < u < b - 1e-08] for (a, b) in zip(us, us[1:])]
        closure = [station(u) for u in knots if u > us[-1] + 1e-08] if closed else []
        return (stations, transit, spec[1][-1], closure)

    @staticmethod
    def plane_data(p):
        return [[p.OriginX, p.OriginY, p.OriginZ], [p.XAxis.X, p.XAxis.Y, p.XAxis.Z], [p.YAxis.X, p.YAxis.Y, p.YAxis.Z]]

    @staticmethod
    def model(folder, path_value, contact, mount, tool, tool_id):
        import Rhino, Rhino.Geometry as rg
        from compas.geometry import Frame, Transformation
        relative = str(path_value or '').strip()
        if not relative:
            tool = CurveCarvingPlanner.unwrap(tool)
            if not isinstance(tool, dict):
                raise ValueError('Connect Tool Assembly or a carving model path')
            variants = CurveCarvingPlanner.unwrap(tool.get('tools', {}))
            selected = CurveCarvingPlanner.unwrap(variants.get(tool_id, variants.get(str(tool_id))))
            if not selected:
                raise ValueError('Carving tool ID is not available in Tool Assembly')
            mesh = selected['mesh']
            support = selected.get('noncontact_mesh', selected.get('inactive_mesh'))
            if support is None or support.Vertices.Count == 0:
                raise ValueError('Selected assembly needs explicit noncontact/support geometry')
            tcp = selected.get('tcp_model')
            if tcp is None:
                raise ValueError('Selected assembly needs an explicit model contact frame')
            if not isinstance(tcp, Frame):
                tcp = Frame(*tcp)
            digest = hashlib.sha256(mesh.ToJSON(Rhino.FileIO.SerializationOptions()).encode()).hexdigest()
            meta = dict(source=str(selected.get('source', tool.get('source', 'Tool Assembly'))), sha256=digest, units_mm=True, identity='contact-local mesh')
            bbox = selected.get('active_mesh', mesh).GetBoundingBox(True)
            preview = dict(blade_width=bbox.Diagonal.X, blade_thickness=bbox.Diagonal.Y, blade_sections=None, approximate_tool_envelope=True)
            return (mesh, support, tcp, tool, meta, preview)
        path = os.path.abspath(os.path.join(folder, relative))
        source = Rhino.FileIO.File3dm.Read(path)
        if source is None or source.Settings.ModelUnitSystem != Rhino.UnitSystem.Millimeters:
            raise ValueError('Carving model must be a valid mm 3dm')
        is_slicer = os.path.basename(path).lower() == 'end_effector_slicer.3dm'
        if contact is None:
            if not is_slicer:
                raise ValueError('Supply carve_contact_model for a different tool')
            contact = rg.Plane(rg.Point3d(0, 0, 126.103187561), rg.Vector3d(2 ** (-0.5), 2 ** (-0.5), 0), rg.Vector3d(-2 ** (-0.5), 2 ** (-0.5), 0))
        if mount is None:
            mount = rg.Plane.WorldXY
        if not contact.IsValid or not mount.IsValid:
            raise ValueError('Invalid model contact/mount plane')
        transform = rg.Transform.PlaneToPlane(contact, rg.Plane.WorldXY)
        whole = rg.Mesh()
        support = rg.Mesh()
        blade = rg.Mesh()
        for obj in source.Objects:
            g = obj.Geometry
            if isinstance(g, rg.Extrusion):
                g = g.ToBrep()
            if not isinstance(g, (rg.Brep, rg.Mesh)):
                continue
            part = g.DuplicateMesh() if isinstance(g, rg.Mesh) else rg.Mesh()
            if isinstance(g, rg.Brep):
                for m in rg.Mesh.CreateFromBrep(g, rg.MeshingParameters.QualityRenderMesh):
                    part.Append(m)
            part.Transform(transform)
            whole.Append(part)
            if is_slicer and g.GetBoundingBox(True).Max.Z <= 13.01:
                support.Append(part)
            else:
                blade.Append(part)
        if not whole.IsValid or not blade.IsValid:
            raise ValueError('Carving model contains no valid tool mesh')
        if not support.IsValid:
            raise ValueError('Supply the existing Tool Assembly for tools with custom support segmentation')
        whole.Normals.ComputeNormals()
        whole.Compact()
        tcp = Frame.from_transformation(Transformation.from_frame(Frame(*CurveCarvingPlanner.plane_data(mount))).inverse() * Transformation.from_frame(Frame(*CurveCarvingPlanner.plane_data(contact))))
        meta = dict(source=os.path.relpath(path, folder).replace('\\', '/'), sha256=hashlib.sha256(open(path, 'rb').read()).hexdigest(), units_mm=True, contact_model=CurveCarvingPlanner.plane_data(contact), mount_model=CurveCarvingPlanner.plane_data(mount))
        vertices = [[v.X, v.Y, v.Z] for v in blade.Vertices]
        sections = []
        for depth in (0, 1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 30):
            ps = [p for p in vertices if p[2] >= -depth - 1e-05]
            if ps:
                sections.append([depth, max((p[0] for p in ps)) - min((p[0] for p in ps)), max((p[1] for p in ps)) - min((p[1] for p in ps))])
        selected = dict(mesh=whole, active_mesh=blade, noncontact_mesh=support, tcp_model=[list(tcp.point), list(tcp.xaxis), list(tcp.yaxis)], source=meta['source'])
        snapshot = dict(tools={tool_id: selected}, source=meta['source'], mode='carving_model', available_tool_ids=[tool_id])
        return (whole, support, tcp, snapshot, meta, dict(blade_sections=sections, blade_width=75, blade_thickness=6))

    @staticmethod
    def generate(folder, curves, closed, plane_counts, mode, continuous, side, gradient, sand, gap, rotation_step, tool, tool_id, model_path, contact, mount, api, gmod, evaluate):
        from compas.geometry import Frame
        boundary = CurveCarvingPlanner.load(folder, 'stamp_boundary_v16')
        (mesh, support, tcp, snapshot, meta, preview) = CurveCarvingPlanner.model(folder, model_path, contact, mount, tool, tool_id)
        prepared = boundary.prepare_mesh(mesh)
        prepared_support = boundary.prepare_mesh(support)
        specifications = [CurveCarvingPlanner.curve_stations(c, n, sand, gradient, evaluate, gmod, isclosed) for (c, n, isclosed) in zip(curves, plane_counts, closed)]
        if mode == 4 and any((n < 2 and (not c) for (n, c) in zip(plane_counts, closed))):
            raise ValueError('Plain drag on an open curve needs at least 2 work planes / 열린 커브 드래그는 작업 플레인 2개 이상')
        cls = getattr(api, CurveCarvingPlanner.MODES[mode])
        clearance = gap + 0.2

        def build(z):
            ops = []
            previous = None
            for (i, (stations, transit, length, closure)) in enumerate(specifications):
                op = cls(Frame(*stations[0]['frame']), stations=stations, continuous=continuous, side=side, clearance_z=z, rotation_step=rotation_step, tcp_frame=tcp, tool_id=tool_id, assembly_id=meta['sha256'], transit_frames=transit, closure_frames=closure, entry_frame=previous, speed=stations[0]['speed'])
                op.curve_id = i
                ops.append(op)
                previous = op.get_frames()[-1]
            return ops
        operations = build(clearance)

        def high_runs(ops):
            previous = None
            for op in ops:
                data = op.get_motion_data()
                frames = data['frames']
                run = []
                for (f, stage) in zip(frames, data['stages']):
                    high = abs(f.point.z - clearance) < 1e-06
                    if high:
                        if not run and previous is not None and (abs(previous.point.z - clearance) < 1e-06):
                            run.append(previous)
                        run.append(f)
                    elif run:
                        yield run
                        run = []
                    previous = f
                if run:
                    yield run
        minimum = min((boundary.minimum_z(prepared, run) for run in high_runs(operations)))
        if minimum < gap:
            clearance += gap - minimum + 0.2
            operations = build(clearance)
        sequence = api.Sequence()
        frames = []
        mount_frames = []
        steps = []
        press = []
        centres = []
        global_station = 0
        for (op, (stations, transit, length, closure)) in zip(operations, specifications):
            data = op.get_motion_data()
            op._gh_frames = data['frames']
            op._gh_press_frames = data['press_frames']
            sequence.add_operation(op)
            frames.extend(data['frames'])
            mount_frames.extend(op.get_mount_frames())
            steps.extend(((op, f, global_station + max(0, sid), i) for (i, (f, sid)) in enumerate(zip(data['frames'], data['station_ids']))))
            press.extend(data['press_frames'])
            centres.extend((Frame(*s['frame']) for s in stations))
            global_station += len(stations)
        if len(frames) > 100000:
            raise ValueError('Too many motion targets; reduce work planes or angle subdivisions')
        validation_frames = [f for op in operations for f in op.get_validation_frames()]
        collision = boundary.check_path(prepared, validation_frames, wall_clearance=5, wall_top=boundary.WALL_TOP, floor_z=boundary.FLOOR_Z)
        collision['validation_frame_count'] = len(validation_frames)
        collision['frame_count'] = len(frames)
        collision['method'] = 'separate dense validation of sparse command targets'
        support_gap = boundary.minimum_z(prepared_support, validation_frames) - sand
        if not collision['ok'] or support_gap < 0.5:
            raise ValueError('Carving path rejected: ' + ', '.join(collision['violations']) + (' | support too close to sand' if support_gap < 0.5 else ''))
        sequence._gh_carving = True
        sequence._gh_frames = frames
        sequence._gh_mount_frames = mount_frames
        sequence._gh_steps = steps
        sequence._gh_press_frames = press
        sequence._gh_tool_snapshot = snapshot
        sequence._gh_surface_spec = dict(target=None, initial_level=sand)
        sequence._gh_inputs_stale = False
        sequence._gh_carving_preview = dict(preview, sand_z=sand, bounds=(0, boundary.BOX_XY[1], 0, boundary.BOX_XY[3]), floor_z=boundary.FLOOR_Z)
        summary = dict(curve_count=len(curves), station_count=len(centres), frame_count=len(frames), mode=mode, operation_class=CurveCarvingPlanner.MODES[mode], continuous=mode in (3, 4) or (mode in (1, 2) and continuous), plane_counts=plane_counts, closed_curves=closed, curve_order=list(range(len(curves))), model_reference=meta, gradient=gradient, validation=dict(collision=collision, support_gap_mm=support_gap), travel_contact_z=clearance, side=side, variable_mapping=dict(depth='depth', angle='plate_angle', side_distance='shift', speed='speed', coordinate='normalized length reset on each curve'))
        sequence._gh_carving_summary = summary
        return (sequence, centres, summary)

    @staticmethod
    def component_result(env, inputs, modules, evaluate):
        import Rhino.Geometry as rg, Grasshopper as gh, scriptcontext as sc
        from compas_rhino.conversions import frame_to_rhino_plane
        c = env.Component
        doc = c.OnPingDocument()
        folder = os.path.dirname(doc.FilePath)

        def setting(name, default):
            v = CurveCarvingPlanner.unwrap(inputs.get(name))
            return default if v is None else v
        out = dict(sequence=None, frames=[], planes=[], preview_planes=[], stamp_planes=[], press_planes=[], stamp_points=[], blocked_points=[], rotated_points=[], info='', json_path=None)
        cache = sc.sticky.setdefault(('stamp_carving_branch_v1', str(doc.DocumentID), doc.FilePath, str(c.InstanceGuid)), {})
        try:
            mode = CurveCarvingPlanner.number(setting('carve_mode', 0), 'Carving mode')
            if mode != int(mode) or int(mode) not in CurveCarvingPlanner.MODES:
                raise ValueError('Carving mode must be 1..5; 0 returns to Stamp')
            mode = int(mode)
            continuous = bool(setting('carve_continuous', False))
            side = CurveCarvingPlanner.number(setting('carve_side', 1), 'Carving side')
            if side not in (-1, 1):
                raise ValueError('Side must be +1 left or -1 right')
            raw = inputs.get('carve_curves')
            raw = [] if raw is None else list(raw) if isinstance(raw, (list, tuple)) or hasattr(raw, 'Count') else [raw]
            raw = [x for x in raw if CurveCarvingPlanner.unwrap(x) is not None]
            if not raw:
                raise ValueError('Set Multiple Curves on Carving Curves / 카빙 커브를 입력하세요')
            if len(raw) > 100:
                raise ValueError('Use at most 100 input curves')
            geometry = [CurveCarvingPlanner.guide_geometry(v) for v in raw]
            curves = [v[0] for v in geometry]
            closed = [v[1] for v in geometry]
            plane_counts = CurveCarvingPlanner.counts(setting('carve_counts', 12), len(curves))
            if sum(plane_counts) > 2000:
                raise ValueError('Use at most 2000 work planes')
            gradient = setting('stamp_settings', None)
            if not isinstance(gradient, dict):
                raise ValueError('Connect existing 04 Stamp Motion settings')
            (api, gmod, _) = modules(folder)
            tool = setting('tool', None)
            tool_id = CurveCarvingPlanner.number(setting('carve_tool_id', 1), 'Carving tool ID')
            if tool_id != int(tool_id) or tool_id < 1:
                raise ValueError('Carving tool ID must be a positive integer')
            tool_id = int(tool_id)
            relative = setting('carve_model', '')
            contact = setting('carve_contact_model', None)
            mount = setting('carve_mount_model', None)
            sand = CurveCarvingPlanner.number(setting('sand_z', -40), 'Sand Z')
            gap = CurveCarvingPlanner.number(setting('clearance', 23), 'Clearance')
            rotation = 5.0
            if not -72 < sand < 0 or not 5 <= gap <= 100:
                raise ValueError('Check Sand Z (-72..0) and clearance (5..100)')
            modelpath = os.path.join(folder, str(relative)) if relative else None
            identity = [os.stat(modelpath).st_mtime_ns, os.stat(modelpath).st_size] if modelpath else str(tool.get('geometry_signature')) if isinstance(tool, dict) else None
            source_names = ('sand_operation_abb', 'ref_python/stamp_gradient', 'ref_python/stamp_boundary_v16')
            signature = hashlib.sha256(json.dumps(dict(curves=curves, closed=closed, counts=plane_counts, mode=mode, continuous=continuous, side=side, gradient=gradient, sand=sand, gap=gap, rotation=rotation, tool_id=tool_id, model=str(relative), identity=identity, contact=CurveCarvingPlanner.plane_data(contact) if contact else None, mount=CurveCarvingPlanner.plane_data(mount) if mount else None, sources=[hashlib.sha256(open(os.path.join(folder, 'src', n + '.py'), 'rb').read()).hexdigest() for n in source_names]), sort_keys=True, allow_nan=False).encode()).hexdigest()
            changed = cache.get('signature') != signature
            if 'result' not in cache or bool(setting('update_paths', False)) or (changed and bool(setting('live_update', True))):
                started = time.perf_counter()
                result = CurveCarvingPlanner.generate(folder, curves, closed, plane_counts, mode, continuous, int(side), gradient, sand, gap, rotation, tool, tool_id, relative, contact, mount, api, gmod, evaluate)
                result[0]._gh_preview_signature = signature
                cache.update(result=result, signature=signature, seconds=time.perf_counter() - started)
            if cache.get('signature') != signature:
                raise ValueError('Inputs changed; press existing Update paths / 패스 갱신을 누르세요')
            (sequence, centres, summary) = cache['result']
            sequence._gh_inputs_stale = False
            frames = sequence._gh_frames
            out.update(sequence=sequence, frames=frames, planes=[frame_to_rhino_plane(f) for f in frames], stamp_planes=[frame_to_rhino_plane(f) for f in centres], press_planes=[frame_to_rhino_plane(f) for f in sequence._gh_press_frames], stamp_points=[rg.Point3d(*f.point) for f in centres])
            out['preview_planes'] = out['stamp_planes']
            out['json_path'] = os.path.join(folder, 'data', 'out_operations.json')
            out['info'] = 'CARVING %d / %s\nCurves %d | Work planes %d | Motion targets %d\nInput curve order / 입력 순서: %s\nPlanes per curve / 커브별 개수: %s\nInter-site movement: %s\n04 shared ranges: Depth / Plate angle / Press shift / Speed + Motion Graph\n04 공용 범위: 깊이·판 각도·옆 이동량·속도 / 그래프 가로=각 커브의 길이 0→1\nCarving uses curve tangents; grid/attractor/automatic wall rotation do not redirect this path.\n카빙은 커브 입력과 접선 기준. 격자·어트랙터·회피 회전은 기존 스탬프에 적용.\nWork planes are curve division sites. Motion targets remain separate.\n작업 플레인=커브 분할 위치. 회전 중간 자세를 출력하지 않습니다.\nPreview: existing 06 tool/path and Update imprint → side block.\n미리보기: 기존 06 사용 / Update imprint로 옆 지형 갱신.\nBuild %.2f s | CAD contact reference / no robot execution' % (mode, CurveCarvingPlanner.MODES[mode], len(curves), len(centres), len(frames), ', '.join((str(i + 1) for i in range(len(curves)))), str(plane_counts), 'CONTINUOUS / 드래그' if summary['continuous'] else 'LIFT EACH SITE / 개별 누름', cache['seconds'])
            if any(closed):
                out['info'] += '\nClosed curves use unique work sites from the curve seam; no duplicate final press.'
            if mode in (4, 5):
                out['info'] += '\nModes 4/5: Depth and Speed apply; side angle and side shift are inactive. / 4·5번은 깊이·속도 사용, 옆 누름 각도·이동은 미사용.'
            c.Message = 'CARVING %d / %d sites' % (mode, len(centres))
            if bool(setting('save', False)):
                CurveCarvingPlanner.load(folder, 'stamp_export').export_draft(out['json_path'], sequence, summary)
                out['info'] += '\nSaved data/out_operations.json'
            return out
        except Exception as error:
            if 'result' in cache:
                cache['result'][0]._gh_inputs_stale = True
            c.Message = 'CARVING INPUT / 입력 확인'
            c.AddRuntimeMessage(gh.Kernel.GH_RuntimeMessageLevel.Warning, str(error))
            out.update(sequence=None, frames=[], planes=[], preview_planes=[], stamp_planes=[], press_planes=[], stamp_points=[], json_path=None)
            out['info'] = str(error) + '\nNo previous carving path is displayed.'
            return out
