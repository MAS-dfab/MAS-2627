# Archived from design_ladybug_v2.gh on 2026-12-31, component 'landscape_merge' (b887b61f-cf51-424e-b4c9-545275ba5c9a)
"""
LANDSCAPE MERGE (Stage 7f). Ceiling and walls as one solid: everything above the ceiling surface and inside the walls,
joined with a rounded transition of blend_radius_mm (tighter beside fixtures), so both are one continuous surface. A wall under the
soffit stands free with a rounded top. It works on distances in a voxel grid (about voxel_mm, a whole number of voxels
per panel), so corners, wall ends and T-junctions join by themselves wherever the walls are.
  distance to air: ceiling gap and wall gap, combined with a smooth minimum; the surface is where it is 0 (surface nets)
Openings: round and exact, stitched into the surface at every fixture.
cut_panels: hands the surface to landscape_panels, which then shows it panel by panel.
volume_on: also the closed solid, its back flat at the soffit (heavier; to look at, or to export).
Every face: alpha from the panel model at the tray cavity of the ceiling or wall it belongs to; absorption per space,
replacing the concrete soffit and the plain walls behind it. The report also gives the speech level per m2 of floor by
zone, to see whether it is the same everywhere, and whether every space gets what it needs (needs, from space_needs).
second_wall ON: a second perforated wall inside the cavity (3/8 of the depth in front of it, 5/8 behind; 1.5 x and 0.5 x
the hole share, same holes). It goes where it is needed: everywhere in rooms with an area target, only in the ceiling of
rooms with a time limit (they would get too dry), nowhere in rooms without a target. The relief stays as it is.
Keep the outputs: landscape, shown (preview: the solid when volume_on, nothing while the panels are shown), volume, data (arrays for landscape_panels), space_alpha, report.
"""
import os
import json
import math
import cmath
import ctypes
import scriptcontext as sc
import numpy as np
import System
import Rhino.Geometry as rg
from System.Runtime.InteropServices import GCHandle, GCHandleType
from Grasshopper.Kernel.Types import GH_ObjectWrapper
from ghpythonlib import treehelpers as th

# ===== Panel absorber (Stage 5a formulas) =====
RHO, ETA = 1.204, 1.81e-5


def panel_z(f, kind, a, t, sigma, c):
    w = 2 * math.pi * f
    s = (a / 2) * math.sqrt(w * RHO / ETA)
    if kind == "hole":
        r = 32 * ETA * t / (sigma * RHO * c * a ** 2) * (math.sqrt(1 + s ** 2 / 32) + math.sqrt(2) / 32 * s * a / t)
        x = w * t / (sigma * c) * (1 + 1 / math.sqrt(9 + s ** 2 / 2) + 0.85 * a / t)
        return complex(r, x)
    q = s * cmath.sqrt(1j)
    z = 1j * w * RHO * t / (1 - cmath.tanh(q) / q) / (sigma * RHO * c)
    end_mass = -(2 * a / math.pi) * math.log(math.sin(math.pi * sigma / 2))
    return z + complex(math.sqrt(2) * s * ETA / (sigma * RHO * c * a), w * end_mass / (sigma * c))


def alpha_random(f, kind, a, t, sigma, D, c, n=15):
    if kind == "double":
        g = 2 * math.pi * f * 0.375 * D / c
        inner = panel_z(f, "hole", a, t, sigma * 0.5, c) - 1j / math.tan(2 * math.pi * f * 0.625 * D / c)
        z = panel_z(f, "hole", a, t, sigma * 1.5, c) + (inner + 1j * math.tan(g)) / (1 + 1j * inner * math.tan(g))
    else:
        z = panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)
    h = (math.pi / 2) / n
    total = 0.0
    for i in range(n):
        k = math.cos((i + 0.5) * h)
        total += 4 * z.real * k / ((1 + z.real * k) ** 2 + (z.imag * k) ** 2) * math.sin(2 * (i + 0.5) * h) * h
    return total


def band_alpha(fc, kind, a, t, sigma, D, c, pts=12):
    return sum(alpha_random(fc / math.sqrt(2) * 2 ** (i / (pts - 1)), kind, a, t, sigma, D, c) for i in range(pts)) / pts


# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
with open(job_file, encoding="utf-8") as f:
    job = json.load(f)
with open(os.path.join(folder, spec["acoustics"]["materials_file"]), encoding="utf-8") as f:
    lib = json.load(f)
bands, air, c = lib["bands_hz"], np.array(lib["air"]["attenuation_m"]), lib["air"]["sound_speed_m_s"]
plain_alpha = {k: np.array(lib["materials"][spec["acoustics"][k]]["alpha"]) for k in ("ceiling", "screens", "partitions_full", "walls")}
L, Dp, z0 = spec["room"]["length"], spec["room"]["depth"], spec["room"]["floor_level"]
to_world = rg.Transform.Rotation(math.radians(orientation_deg or 0.0), rg.Vector3d.ZAxis, rg.Point3d.Origin)
kind = str(opening_type)


def alpha_at(depths, kind):
    """Alpha per band (n x bands) for an array of cavity depths (2 mm steps, cached)."""
    key = (kind, round(opening_mm, 3), round(thickness_mm, 3), round(open_pct, 3), tuple(bands), round(c, 3))
    table = sc.sticky.setdefault("pleated_ceiling_alpha", {}).setdefault(key, {})
    d = np.maximum(2, np.rint(np.asarray(depths) / 2.0).astype(int) * 2)
    used, back = np.unique(d, return_inverse=True)
    for u in used.tolist():
        if u not in table:
            table[u] = [band_alpha(fc, kind, opening_mm / 1000, thickness_mm / 1000, open_pct / 100, u / 1000, c) for fc in bands]
    return np.array([table[u] for u in used.tolist()])[back]


def smooth_min(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def sample(grid, i, j):
    """Bilinear value of a 2D array at fractional indices, held at its edges."""
    i, j = np.clip(i, 0, grid.shape[0] - 1), np.clip(j, 0, grid.shape[1] - 1)
    i0, j0 = np.minimum(i.astype(int), grid.shape[0] - 2), np.minimum(j.astype(int), grid.shape[1] - 2)
    a, b = i - i0, j - j0
    return (grid[i0, j0] * (1 - a) + grid[i0 + 1, j0] * a) * (1 - b) + (grid[i0, j0 + 1] * (1 - a) + grid[i0 + 1, j0 + 1] * a) * b


def within(corners, x, y):
    odd = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        if ay != by:
            odd ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return odd


def wall_gap(w, x, y, z):
    """Distance from a wall's faces (mm, negative inside) and its tray cavity there."""
    s = (x - w["A"][0]) * w["u"][0] + (y - w["A"][1]) * w["u"][1]
    p = (x - w["A"][0]) * w["n"][0] + (y - w["A"][1]) * w["n"][1]
    i, j = s / w["length"] * (w["offset"][0].shape[0] - 1), z / w["height"] * (w["offset"][0].shape[1] - 1)
    off = np.where(p >= 0, sample(w["offset"][0], i, j), sample(w["offset"][1], i, j))
    cav = np.where(p >= 0, sample(w["cavity"][0], i, j), sample(w["cavity"][1], i, j))
    beyond = np.maximum(-s - (off if w["joined"][0] else 0), s - w["length"] - (off if w["joined"][1] else 0))
    gap = -smooth_min(-(np.abs(p) - off), -beyond, 60)
    if not w["meets"]:
        gap = -smooth_min(-gap, -(z - w["height"]), 60)
    return gap, cav


# ===== Voxel grid: a whole number of voxels per panel =====
ceilings, walls = [f.Value if hasattr(f, "Value") else f for f in ceiling_field], [f.Value if hasattr(f, "Value") else f for f in wall_field or []]
per_x, per_y = [max(1, int(round(panel / voxel_mm))) for panel in (panel_x_mm, panel_y_mm)]
nx, ny = [int(math.ceil(size / panel - 1e-6)) * per for size, panel, per in ((L, panel_x_mm, per_x), (Dp, panel_y_mm, per_y))]
dx, dy = L / nx, Dp / ny
nz = int(math.ceil(soffit_mm / panel_x_mm)) * per_x
dz = soffit_mm / nz
xs, ys, zs = np.arange(nx + 1) * dx, np.arange(ny + 1) * dy, np.arange(nz + 3) * dz
X, Y = np.meshgrid(xs, ys, indexing="ij")
top, tray = np.full(X.shape, float(soffit_mm)), np.zeros(X.shape)
for f in ceilings:
    mine = within(f["corners"], np.clip(X, 1, L - 1), np.clip(Y, 1, Dp - 1))
    i, j = (X[mine] - f["x0"]) / f["gx"], (Y[mine] - f["y0"]) / f["gy"]
    top[mine], tray[mine] = sample(f["height"], i, j), sample(f["cavity"], i, j)
steep = np.sqrt(1 + np.minimum(np.gradient(top, dx, axis=0) ** 2 + np.gradient(top, dy, axis=1) ** 2, 4))
gap = ((top[:, :, None] - zs) / steep[:, :, None]).astype(np.float32)          # to the ceiling, > 0 in the room
walls_gap, walls_cav = np.full(gap.shape, 1e4, np.float32), np.zeros(gap.shape, np.float32)
rising = walls_gap.copy()                                                      # to the walls that reach the ceiling
for w in walls:
    reach = max(o.max() for o in w["offset"]) + blend_radius_mm + 2 * dx
    P = np.array([w["A"], w["A"] + w["u"] * w["length"]])
    a, b = np.maximum(0, np.floor((P.min(axis=0) - reach) / (dx, dy))).astype(int), np.ceil((P.max(axis=0) + reach) / (dx, dy)).astype(int) + 1
    box = (slice(a[0], b[0]), slice(a[1], b[1]))
    g_, cav = wall_gap(w, X[box][:, :, None], Y[box][:, :, None], zs[None, None, :])
    walls_cav[box] = np.where(g_ < walls_gap[box], cav, walls_cav[box])
    walls_gap[box] = smooth_min(walls_gap[box], g_, 100)  # walls join each other
    if w["meets"]:
        rising[box] = smooth_min(rising[box], g_, 100)
# the transition, tighter around every fixture that is close to a wall, so its opening stays in the ceiling
blend = np.full(X.shape, float(max(blend_radius_mm, 1)))
for f in ceilings:
    for _t, fx, fy, r, r_col, R, h_rim in f["fixtures"]:
        to_wall = rising[min(nx, int(round(fx / dx))), min(ny, int(round(fy / dy))), int((f["rim"] - h_rim - 200) / dz)]
        room_left = max(60.0, float(to_wall) - r - 2.5 * max(dx, dy))
        if room_left < blend_radius_mm:
            away = np.clip((np.hypot(X - fx, Y - fy) - r - 3 * max(dx, dy)) / blend_radius_mm, 0, 1)
            blend = np.minimum(blend, room_left + (blend_radius_mm - room_left) * away * away * (3 - 2 * away))
gap = np.minimum(smooth_min(gap, rising, blend[:, :, None].astype(np.float32)), walls_gap)


def surface_net(F):
    """Vertices (index coordinates) and quads of the surface F = 0; quads face the positive side."""
    pos = F > 0
    c8 = [pos[i:F.shape[0] - 1 + i, j:F.shape[1] - 1 + j, k:F.shape[2] - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    mixed = np.logical_or.reduce(c8) & ~np.logical_and.reduce(c8)
    cell = np.argwhere(mixed)
    number = np.full(mixed.shape, -1)
    number[mixed] = np.arange(len(cell))
    total, count = np.zeros((len(cell), 3)), np.zeros(len(cell))
    corner = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    value = np.stack([F[tuple((cell + q).T)] for q in corner], axis=1).astype(float)
    for p in range(8):
        for q in range(p + 1, 8):
            if np.abs(corner[p] - corner[q]).sum() == 1:
                cross = (value[:, p] > 0) != (value[:, q] > 0)
                t = value[cross, p] / (value[cross, p] - value[cross, q])
                total[cross] += corner[p] + t[:, None] * (corner[q] - corner[p])
                count += cross
    quads = []
    for axis in range(3):
        lo, hi = [slice(None)] * 3, [slice(None)] * 3
        lo[axis], hi[axis] = slice(0, -1), slice(1, None)
        e = np.argwhere(pos[tuple(lo)] != pos[tuple(hi)])
        b, d = [k for k in range(3) if k != axis]
        e = e[(e[:, b] > 0) & (e[:, d] > 0) & (e[:, b] < F.shape[b] - 1) & (e[:, d] < F.shape[d] - 1)]
        ring = []
        for sb, sd in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = e.copy()
            q[:, b] -= sb
            q[:, d] -= sd
            ring.append(number[tuple(q.T)])
        Q = np.stack(ring, axis=1)
        up = pos[tuple(hi)][tuple(e.T)] == (axis != 1)
        Q[~up] = Q[~up][:, ::-1]
        quads.append(Q)
    return cell + total / count[:, None], np.vstack(quads)


def untangle(F):
    """Closes the few grid squares where two solid corners touch only across a diagonal, so the solid stays printable."""
    for _ in range(6):
        fixed = 0
        for p, q in ((0, 1), (0, 2), (1, 2)):
            at = lambda i, j: tuple(slice(o, F.shape[k] - 1 + o) if k in (p, q) else slice(None) for k, o in ((k, i if k == p else j) for k in range(3)))
            for one, two, three, four in (((0, 0), (1, 1), (0, 1), (1, 0)), ((0, 1), (1, 0), (0, 0), (1, 1))):
                bad = np.argwhere((F[at(*one)] > 0) & (F[at(*two)] > 0) & (F[at(*three)] <= 0) & (F[at(*four)] <= 0))
                for cell in bad:
                    spots = [tuple(int(v) + (o[0] if k == p else o[1] if k == q else 0) for k, v in enumerate(cell)) for o in (one, two)]
                    F[min(spots, key=lambda c: F[c])] = -1.0
                    fixed += 1
        if not fixed:
            break
    return F


def net_array(values, kind):
    """A .NET array of points or mesh faces, filled in one block (much faster than one by one)."""
    out = System.Array.CreateInstance(kind, len(values))
    pin = GCHandle.Alloc(out, GCHandleType.Pinned)
    ctypes.memmove(pin.AddrOfPinnedObject().ToInt64(), values.ctypes.data, values.nbytes)
    pin.Free()
    return out


def to_mesh(V, Q):
    used, new = np.unique(Q, return_inverse=True)
    m = rg.Mesh()
    m.Vertices.AddVertices(net_array(np.ascontiguousarray(V[used] + (0, 0, z0), dtype=np.float64), rg.Point3d))
    m.Faces.AddFaces(net_array(np.ascontiguousarray(new.reshape(-1, 4), dtype=np.int32), rg.MeshFace))
    m.Normals.ComputeNormals()
    m.Transform(to_world)
    return m


size = np.array([dx, dy, dz])
# no value within 2 mm of 0: the surface never runs exactly through a voxel point, where faces would shrink to nothing
gap = untangle(np.where(np.abs(gap) < 2, np.where(gap > 0, 2, -2), gap).astype(np.float32))
# single voxels: a crumb of solid hanging in the air, or a bubble of air inside a wall
for solid in (True, False):
    this = np.pad((gap <= 0) == solid, 1)
    beside = sum(np.roll(this, s, ax).astype(np.int8) for ax in range(3) for s in (1, -1))[1:-1, 1:-1, 1:-1]
    gap[this[1:-1, 1:-1, 1:-1] & (beside == 0)] = 2 if solid else -2
V, Q = surface_net(gap)
V = V * size

# ===== Round openings, stitched in at the rim height =====
notes, n_open = [], 0
for f in ceilings:
    for kind_, fx, fy, r, r_col, R, h_rim in f["fixtures"]:
        near = np.hypot(V[:, 0] - fx, V[:, 1] - fy) < r + 1.5 * max(dx, dy)
        near &= np.abs(V[:, 2] - (f["rim"] - h_rim)) < 300
        out = near[Q].any(axis=1)
        cut, kept = np.zeros(len(V), bool), np.zeros(len(V), bool)
        cut[Q[out]] = kept[Q[~out]] = True
        loop = np.flatnonzero(cut & kept)
        if len(loop) < 8 or np.hypot(V[loop, 0] - fx, V[loop, 1] - fy).max() > r + 5 * max(dx, dy):
            notes.append(f"{kind_} at {fx:.0f},{fy:.0f}: too close to a wall or edge, left closed")
            continue
        ang = np.arctan2(V[loop, 1] - fy, V[loop, 0] - fx)
        loop, ang = loop[np.argsort(ang)], np.sort(ang) + 1e-3 * np.arange(len(ang))  # no two rim points on one spot
        rim = len(V) + np.arange(len(loop))
        V = np.vstack([V, np.column_stack([fx + r * np.cos(ang), fy + r * np.sin(ang), np.full(len(loop), f["rim"] - h_rim)])])
        Q = np.vstack([Q[~out], np.stack([np.roll(loop, -1), loop, rim, np.roll(rim, -1)], axis=-1)])
        n_open += 1

# ===== Faces: area, direction, cavity, space =====
P = V[Q]
cross = 0.5 * (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) + np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]))
area = np.linalg.norm(cross, axis=1)
normal, mid = cross / np.maximum(area, 1e-9)[:, None], P.mean(axis=1)
area = area / 1e6
idx = tuple(np.clip(np.rint(mid / size).astype(int), 0, np.array(gap.shape) - 1).T)
is_wall = walls_gap[idx] < np.abs((top[idx[0], idx[1]] - mid[:, 2]) / steep[idx[0], idx[1]])
cavity = np.where(is_wall, walls_cav[idx], tray[idx[0], idx[1]])
alpha = alpha_at(cavity, kind)
front = mid[:, :2] + normal[:, :2] * 150
second = np.zeros(len(Q), bool)
if second_wall:
    for sp in job["spaces"]:
        goal = next((t for k, t in spec["acoustics"].get("targets", {}).items() if k in sp["name"]), spec["acoustics"].get("default_target", "none"))
        if goal != "none":
            second |= within([(x * 1000, y * 1000) for x, y in zip(*sp["corners"])], front[:, 0], front[:, 1]) & (~is_wall if goal == "A3" else True)
    second &= cavity >= 25  # room for two walls
    alpha[second] = alpha_at(cavity[second], "double")
lines, space_alpha, k_sab = [], [], 24 * math.log(10) / c
need_of = json.loads(needs) if needs else {}
for sp in job["spaces"]:
    corners = [(x * 1000, y * 1000) for x, y in zip(*sp["corners"])]
    mine = within(corners, front[:, 0], front[:, 1])
    A_new = (alpha[mine] * area[mine, None]).sum(axis=0)
    room = within(corners, X[:-1, :-1] + dx / 2, Y[:-1, :-1] + dy / 2)
    A_old, plan = plain_alpha["ceiling"] * room.sum() * dx * dy / 1e6, room.sum() * dx * dy / 1e6
    for w in walls:
        for side in (1, -1):
            q = w["A"] + w["u"] * w["length"] / 2 + side * w["n"] * 200
            if within(corners, q[0], q[1]):
                A_old = A_old + plain_alpha[w["plain"]] * w["length"] * w["height"] / 1e6
    solid = (gap[:-1, :-1, :nz] <= 0)[room].sum() * dx * dy * dz / 1e9
    V0, V1, A0 = sp["volume"], sp["volume"] - solid, np.array(sp["absorption"])
    t0, t1 = k_sab * V0 / (A0 + 4 * air * V0), k_sab * V1 / (A0 - A_old + A_new + 4 * air * V1)
    space_alpha.append((A_new / area[mine].sum()).tolist())
    lines.append(f"{sp['name']}: {area[mine].sum():.1f} m2 of landscape on {plan:.1f} m2 of floor, {solid:.1f} m3 taken from the room")
    lines.append("    landscape A m2 " + " | ".join(f"{b}: {a:.1f}" for b, a in zip(bands, A_new)))
    need = need_of.get(sp["name"])
    if need and need["must"] > 0:
        b5 = bands.index(500)
        got, on_walls = A_new[b5], float((alpha[mine & is_wall, b5] * area[mine & is_wall]).sum())
        if need["limit_s"]:  # a time limit: checked with the smaller volume of the finished room
            have = k_sab * V1 / (A0 - A_old + A_new + need["people"] + 4 * air * V1)[b5]
            verdict = f"{have:.2f} s, at most {need['limit_s']:.2f} s -> {'met' if have <= need['limit_s'] else 'NOT met'}"
        else:
            verdict = f"needs {need['must']:.1f} m2 -> {'met' if got >= need['must'] else 'NOT met'} ({got / need['must'] - 1:+.1%})"
        lines.append(f"    need at 500 Hz: landscape {got:.1f} m2 (walls {on_walls:.1f}), {verdict}")
    lines.append("    Sabine est.  " + " | ".join(f"{b}: {p:.2f}->{q:.2f}" for b, p, q in zip(bands, t0, t1)) + " s")
# speech absorption per m2 of floor: is it the same everywhere?
SPEECH = {500: 0.230, 1000: 0.233, 2000: 0.309}  # IEC 60268-16 octave factors
speech = sum(w * alpha[:, bands.index(f)] for f, w in SPEECH.items()) / sum(SPEECH.values()) * area
to_window = {"front": lambda p: p[1], "back": lambda p: Dp - p[1], "left": lambda p: p[0], "right": lambda p: L - p[0]}
beside = lambda p: np.min([to_window[w["wall"]](p) for w in spec["windows"]], axis=0) < 2000 if spec["windows"] else np.zeros(np.shape(p[0]), bool)
at_desk = lambda p: np.any([(p[0] >= r[0]) & (p[0] <= r[2]) & (p[1] >= r[1]) & (p[1] <= r[3]) for r in [z["rect"] for z in spec["zones"] if "desk" in z["name"]]] or [np.zeros(np.shape(p[0]), bool)], axis=0)
floor_xy, face_xy = (X[:-1, :-1] + dx / 2, Y[:-1, :-1] + dy / 2), (mid[:, 0], mid[:, 1])
zones = []
for sp in job["spaces"]:
    corners = [(x * 1000, y * 1000) for x, y in zip(*sp["corners"])]
    zones += ([("beside the windows", lambda p, c_=corners: within(c_, *p) & beside(p)), ("over the desks", lambda p, c_=corners: within(c_, *p) & ~beside(p) & at_desk(p)),
               ("rest of the open office", lambda p, c_=corners: within(c_, *p) & ~beside(p) & ~at_desk(p))] if "desk" in sp["name"] else [(sp["name"], lambda p, c_=corners: within(c_, *p))])
levels = {}
for name, rule in zones:
    floor_m2, there = rule(floor_xy).sum() * dx * dy / 1e6, rule(face_xy)
    if floor_m2 > 0.5:
        levels[name] = (speech[there & ~is_wall].sum() / floor_m2, speech[there].sum() / floor_m2)
if second_wall:
    lines.append(f"second wall behind {area[second].sum():.1f} of {area.sum():.1f} m2")
lines.append("speech level, m2 per m2 of floor, ceiling only (with walls): " + " | ".join(f"{k} {a:.2f} ({b:.2f})" for k, (a, b) in levels.items()))
landscape = to_mesh(V, Q)
data = GH_ObjectWrapper(dict(V=V, Q=Q, normal=normal, mid=mid, area=area, is_wall=is_wall, cavity=cavity, second=second, size=size, panel=(dx * per_x, dy * per_y, dz * per_x), walls=walls, z0=z0, to_world=to_world)) if cut_panels else []
volume = []
if volume_on:
    # one layer of air around the room, so the solid ends 2 % of a voxel outside it (never at zero thickness)
    G, inner = np.pad(gap[:, :, :nz + 1], 1, mode="edge"), (slice(1, -1),) * 3
    shell = np.ones(G.shape, bool)
    shell[inner] = False
    G[shell] = np.where(G[shell] <= 0, -49 * G[shell], G[shell])
    Vs, Qs = surface_net(G)
    volume = to_mesh((Vs - 1) * size, Qs)
    notes.append(f"volume: {'closed solid' if volume.IsClosed else 'NOT closed'}, {volume.Faces.Count} faces")
lines.insert(0, f"{len(Q)} faces, {area.sum():.1f} m2 ({area[is_wall].sum():.1f} m2 walls), voxels {dx:.1f} x {dy:.1f} x {dz:.1f} mm, transition {blend_radius_mm:.0f} mm, {n_open} openings, {landscape.DisjointMeshCount} separate surfaces")
report = "\n".join(lines + notes)
space_alpha = th.list_to_tree(space_alpha)
shown = [] if cut_panels else [volume] if volume_on else [landscape]
ghenv.Component.Message = f"{len(Q)} faces"
