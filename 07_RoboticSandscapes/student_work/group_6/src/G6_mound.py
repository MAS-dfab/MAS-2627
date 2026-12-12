"""G6_mound: the cos² mound on the oval of the mouths + the ring grid of stamp points (plain Python, math only).

Rings = curves at a constant distance from the oval of the mouths, inside (on the dome) and outside (on the flat sand),
clipped to the box. Points along each ring every `spacing`, staggered ring to ring (scales), foot long axis along the ring.
"""
import math


def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)

def oval_distance(dx, dy, half_length, half_width):
    """Distance from a point OUTSIDE the oval (dx, dy from its centre) to the oval: closest point by Newton on the angle."""
    a, b = half_length, half_width
    t = math.atan2(dy * a, dx * b)
    for _ in range(8):
        c, s = math.cos(t), math.sin(t)
        ex, ey = a * c - dx, b * s - dy                      # oval point - our point
        f = -ex * a * s + ey * b * c                          # (E - P) . E'
        fp = (a * s) ** 2 + (b * c) ** 2 - ex * a * c - ey * b * s
        if abs(fp) < 1e-12:
            break
        t -= f / fp
    return math.hypot(a * math.cos(t) - dx, b * math.sin(t) - dy)


def mound_z(x, y, centre, half_length, half_width, height, box_min, box_max,
            valley=15.0, wall_rise=0.0, power=0, box_roundness=8.0,
            cast_rise=None, offset=60.0, lip=3.0, lip_width=15.0):
    """Height above the mouths for the whole box.

    Inside the mouth oval: the dome. Outside:
    - cast_rise None (old): valley out to the walls.
    - cast_rise given (OVAL CAST): d = distance from the mouth oval, t = d / offset
        d <= offset : flat at the mouths, dips to (cast_rise - valley) halfway, flat at cast_rise on the offset oval
        d >  offset : a small lip, then flat -> the cast stops on the offset oval
    """
    dx, dy = x - centre[0], y - centre[1]
    rho = math.sqrt((dx / half_length) ** 2 + (dy / half_width) ** 2)
    if rho < 1.0:
        if power == 0:
            return height * math.cos(math.pi * rho / 2.0) ** 2
        return height * (1.0 - rho ** 2) ** power
    if cast_rise is not None:
        d = oval_distance(dx, dy, half_length, half_width)
        if d >= offset:
            return cast_rise + lip * smoothstep(min(1.0, (d - offset) / max(lip_width, 1e-6)))
        t = d / offset
        dip = cast_rise / 2.0 - (cast_rise - valley)          # so that z(0.5) = cast_rise - valley
        return cast_rise * smoothstep(t) - dip * math.sin(math.pi * t) ** 2
    reach_x = (box_max[0] - centre[0]) if dx >= 0 else (centre[0] - box_min[0])
    reach_y = (box_max[1] - centre[1]) if dy >= 0 else (centre[1] - box_min[1])
    sigma = ((abs(dx) / reach_x) ** box_roundness + (abs(dy) / reach_y) ** box_roundness) ** (1.0 / box_roundness)
    rho_at_wall = rho / sigma
    t = min(1.0, (rho - 1.0) / max(rho_at_wall - 1.0, 1e-6))
    return wall_rise * smoothstep(t) - valley * math.sin(math.pi * t) ** 2


def mound_normal(x, y, centre, half_length, half_width, height, box_min, box_max, e=0.25, **shape):
    """Upward unit normal of the terrain (central differences). shape = valley, wall_rise, power, box_roundness."""
    def z(px, py):
        return mound_z(px, py, centre, half_length, half_width, height, box_min, box_max, **shape)
    dzdx = (z(x + e, y) - z(x - e, y)) / (2 * e)
    dzdy = (z(x, y + e) - z(x, y - e)) / (2 * e)
    n = (-dzdx, -dzdy, 1.0)
    length = math.sqrt(sum(c * c for c in n))
    return tuple(c / length for c in n)


def oval_samples(centre, half_length, half_width, count=720):
    """Points on the oval with their outward unit normals."""
    out = []
    for i in range(count):
        t = 2 * math.pi * i / count
        x, y = centre[0] + half_length * math.cos(t), centre[1] + half_width * math.sin(t)
        nx, ny = math.cos(t) / half_length, math.sin(t) / half_width          # gradient of the ellipse equation
        n = math.hypot(nx, ny)
        out.append((x, y, nx / n, ny / n))
    return out


def distance_to_oval(x, y, samples):
    return min(math.hypot(x - sx, y - sy) for sx, sy, _, _ in samples)


def ring_grid(centre, half_length, half_width, box_min, box_max, ring_gap=28.0, spacing=40.0, wall_clear=30.0, max_out=None):
    """Stamp points (x, y, tangent_angle, ring_index), ordered from the top of the dome outward.

    ring_gap: distance between rings (across). spacing: distance between stamps along a ring.
    """
    samples = oval_samples(centre, half_length, half_width)
    coarse = samples[::4]
    inside_rings = int(half_width // ring_gap) + 1
    outside_rings = int(math.hypot(box_max[0] - box_min[0], box_max[1] - box_min[1]) // ring_gap) + 1
    # signed offsets: negative = inside the oval (on the dome), positive = outside (flat sand)
    offsets = [-(k + 0.5) * ring_gap for k in reversed(range(inside_rings))] + [(k + 0.5) * ring_gap for k in range(outside_rings)]
    if max_out is not None:                          # stamp only as far out as the cast goes
        offsets = [d for d in offsets if d <= max_out]
    points = []
    for ring, d in enumerate(offsets):
        curve = [(x + nx * d, y + ny * d) for x, y, nx, ny in samples]
        # inside the oval an offset folds over itself near the tips: keep only the part really at distance |d|
        if d < 0:
            curve = [p if abs(distance_to_oval(p[0], p[1], coarse) - abs(d)) < 3.0 and
                     ((p[0] - centre[0]) / half_length) ** 2 + ((p[1] - centre[1]) / half_width) ** 2 < 1 else None for p in curve]
        # walk along the curve and drop a stamp every `spacing` (stagger every other ring by half a spacing)
        walked, next_at = 0.0, spacing * (0.5 if ring % 2 else 0.0)
        for i in range(len(curve)):
            a, b = curve[i], curve[(i + 1) % len(curve)]
            if a is None or b is None:
                continue
            step = math.hypot(b[0] - a[0], b[1] - a[1])
            while walked + step >= next_at:
                f = (next_at - walked) / step if step else 0.0
                x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                inside_box = box_min[0] + wall_clear <= x <= box_max[0] - wall_clear and box_min[1] + wall_clear <= y <= box_max[1] - wall_clear
                if inside_box:
                    points.append((x, y, math.atan2(b[1] - a[1], b[0] - a[0]), ring))
                next_at += spacing
            walked += step
    # remove stamps that landed on top of each other (the folded inner rings, the centre line)
    kept = []
    for p in points:
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 0.6 * spacing for q in kept):
            kept.append(p)
    return kept
