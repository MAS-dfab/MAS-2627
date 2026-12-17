"""Spatial parameter gradients for the existing stamp workflow.

Pure Python; no Rhino, robot connection, or motion execution dependencies.
Coordinates and spacing/depth/shift are in mm. Angles are in degrees.
"""
import math

SCHEMA = 'stamp_gradient_v1'
MODES = ('press', 'rock', 'press_shift', 'twist', 'plate_rock')
DEFAULT_RANGES = {
    'spacing': (40.0, 25.0),
    'depth': (0.5, 2.0),
    'tilt': (0.0, 0.0),
    'plate_angle': (5.0, 5.0),
    'rotation': (0.0, 45.0),
    'extra_depth': (0.0, 1.0),
    'shift': (0.0, 4.0),
    'shift_direction': (90.0, 90.0),
    'twist': (0.0, 6.0),
    'speed': (5.0, 5.0),
}


class GradientSettings:
    """One opaque GH Item: avoids automatic dictionary-key enumeration."""
    def __init__(self, payload):
        self.payload = payload

    def __str__(self):
        return 'GradientSettings / ' + self.payload['motion']


def _finite(value, name):
    if hasattr(value, 'Value'):
        value = value.Value
    if isinstance(value, bool):
        raise ValueError(name + ' needs a number, not Boolean')
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(name + ' must be finite')
    return value


def parse_range(value, name):
    """Accept a two-number list or a panel such as '40,25'. One value is constant."""
    if hasattr(value, 'Value'):
        value = value.Value
    if value is None:
        return list(DEFAULT_RANGES[name])
    if isinstance(value, str):
        value = value.replace(',', ' ').replace(';', ' ').split()
    elif isinstance(value, (int, float)):
        value = [value]
    else:
        value = list(value)
        # List access can wrap one text panel in a list.
        if len(value) == 1 and isinstance(value[0], str):
            return parse_range(value[0], name)
    if len(value) == 1:
        value = [value[0], value[0]]
    if len(value) != 2:
        raise ValueError(name + '_range needs exactly start,end (or one constant)')
    values = [_finite(v, name) for v in value]
    if name == 'spacing' and min(values) < 2:
        raise ValueError('spacing must be at least 2 mm')
    if name in ('depth', 'extra_depth', 'shift') and min(values) < 0:
        raise ValueError(name + ' must be nonnegative')
    if name == 'speed' and min(values) <= 0:
        raise ValueError('speed must be positive')
    if name == 'tilt' and max(abs(v) for v in values) > 30:
        raise ValueError('tilt design range is -30..30 degrees')
    if name == 'plate_angle' and (min(values)<0 or max(values)>80):
        raise ValueError('Plate / carving press angle must be 0..80 degrees')
    if name == 'twist' and max(abs(v) for v in values) > 45:
        raise ValueError('twist design range is -45..45 degrees')
    return values


def make_gradient(direction=0.0, reverse=False, exponent=1.0,
                  spacing_range=None, depth_range=None, tilt_range=None,
                  rotation_range=None, extra_depth_range=None, shift_range=None,
                  shift_direction_range=None, twist_range=None, speed_range=None,
                  motion=0, plate_angle_range=None):
    direction = _finite(direction, 'direction') % 360.0
    exponent = _finite(exponent, 'exponent')
    if not 0.25 <= exponent <= 4:
        raise ValueError('exponent must be 0.25..4')
    if hasattr(reverse, 'Value'):
        reverse = reverse.Value
    if isinstance(reverse, str):
        if reverse.strip().lower() not in ('true', 'false'):
            raise ValueError('reverse needs True or False')
        reverse = reverse.strip().lower() == 'true'
    elif not isinstance(reverse, bool):
        if reverse not in (0, 1):
            raise ValueError('reverse needs True or False')
        reverse = bool(reverse)
    if hasattr(motion, 'Value'):
        motion = motion.Value
    if isinstance(motion, str) and motion in MODES:
        mode = motion
    else:
        mode_index = _finite(motion, 'motion')
        if int(mode_index) != mode_index or not 0 <= mode_index < len(MODES):
            raise ValueError('motion: 0=press, 1=rock, 2=press_shift, 3=twist, 4=plate_rock')
        mode = MODES[int(mode_index)]
    raw = dict(spacing=spacing_range, depth=depth_range, tilt=tilt_range,
               rotation=rotation_range, extra_depth=extra_depth_range,
               shift=shift_range, shift_direction=shift_direction_range,
               twist=twist_range, speed=speed_range,plate_angle=plate_angle_range)
    return dict(schema=SCHEMA, direction=direction, reverse=reverse,
                exponent=exponent, motion=mode,
                ranges={name: parse_range(value, name) for name, value in raw.items()})


def gradient_coordinate(config, x, y, bbox):
    """Raw spatial coordinate 0..1 along the XY direction over all guide bounds.

    bbox is (xmin, xmax, ymin, ymax). This function does not apply reverse or
    exponent; evaluate_gradient does that exactly once. A zero projected span
    returns 0, so a perpendicular straight guide receives a constant field.
    """
    if config.get('schema') != SCHEMA:
        raise ValueError('Unsupported stamp gradient schema')
    if len(bbox) != 4:
        raise ValueError('bbox must be xmin,xmax,ymin,ymax')
    xmin, xmax, ymin, ymax = [_finite(v, 'bbox') for v in bbox]
    if xmax < xmin or ymax < ymin:
        raise ValueError('bbox bounds are reversed')
    x, y = _finite(x, 'x'), _finite(y, 'y')
    angle = math.radians(config['direction'])
    dx, dy = math.cos(angle), math.sin(angle)
    corners = [a*dx+b*dy for a in (xmin, xmax) for b in (ymin, ymax)]
    lo, hi = min(corners), max(corners)
    if hi-lo < 1e-9:
        return 0.0
    return max(0.0, min(1.0, (x*dx+y*dy-lo)/(hi-lo)))


def evaluate_gradient(config, u):
    """Evaluate every range from a raw spatial coordinate; no parameter is implicit."""
    if config.get('schema') != SCHEMA:
        raise ValueError('Unsupported stamp gradient schema')
    raw_u = max(0.0, min(1.0, _finite(u, 'gradient coordinate')))
    t = ((1.0-raw_u) if config['reverse'] else raw_u) ** config['exponent']
    result = {name: a+(b-a)*t for name, (a, b) in config['ranges'].items()}
    result.update(u=raw_u, weight=t, motion=config['motion'])
    return result


def describe_gradient(config):
    rows = ['SPATIAL GRADIENT / ' + config['motion'],
            'Direction %.1f deg: 0=+X, 90=+Y; reverse=%s; exponent=%.2f' %
            (config['direction'], config['reverse'], config['exponent'])]
    units = dict(spacing='mm', depth='mm', tilt='deg', plate_angle='deg', rotation='deg',
                 extra_depth='mm', shift='mm', shift_direction='deg', twist='deg', speed='mm/s')
    for name, values in config['ranges'].items():
        rows.append('%s: %g -> %g %s' % (name, values[0], values[1], units[name]))
    rows.extend(['Tilt=0 aligns tool Z with inward surface normal. Rotation turns it around that normal.',
                 'Equal range endpoints keep a variable constant. Tool footprint/force are not modeled.',
                 'Ranges apply across guide XY bounds, not traversal order.'])
    return '\n'.join(rows)
