# Archived from design_ladybug_v2.gh on 2026-12-31, component 'ceiling_landscape' (0172d16f-c232-4c0a-be4e-720d2e95b11b)
"""
CEILING LANDSCAPE (Stage 7a). The ceiling of every space as one landscape of hanging closed PETG trays.
Words (as the user defines them): TROUGH = the surface rises towards the soffit; PEAK = it hangs down towards the floor.
Drop below the tray-top plane (soffit - ridge_gap), H(x, y) in mm, built in this order:
  1 peaks: base_drop_mm + desk_drop_mm over the desk zones (plateau inside, smooth to 0 at the zone edge over
    desk_falloff_mm) + peak_points ("x,y,drop,radius", local plan mm, cosine falloff; drop + = lower)
  2 troughs near the windows: everything x smoothstep(distance to a window wall / window_band_mm)
  3 concealed runs: along every service run H >= run height + run_clear_mm, blending out over run_blend_mm
  4 fixture troughs: at every sprinkler, smoke detector, air outlet (services_layout) and light (light_points "x,y") the
    surface rises to fixture_drop_mm at the opening: flat collar (collar_mm) around a round opening (r_* per type),
    cosine blend out to dimple_radius_mm (sprinklers: at least sprinkler_min_radius_mm, trough depth at most
    sprinkler_max_depth_mm); folds fade out towards the collar.
Folds follow the landscape's contour lines: fold phase = H / contour_mm (+ optional straight background folds,
bg_pitch_mm > 0), profile blend V -> rounded, depth fold_depth_mm (the tray cavity, at most max_cavity_mm).
Where contour folds would be narrower than min_fold_mm (steep flanks) they fade out, so the mesh never aliases.
  surface z = soffit - ridge_gap - H - D * P(phase);  tray cavity = min(base_cavity_mm, space to the soffit) + D * P,
  at most max_cavity_mm (the back plate sits that far behind the face; base_cavity_mm is the speech-tuning lever).
texture replaces the folds by a relief grown out of the ceiling (Stage 8); nothing is attached: folds | drops | cells |
  blades. Depth, pitch and root width come from TEXTURES, times texture_depth_x, texture_pitch_x and texture_root_x.
  texture_stretch_x makes drops and cells longer along x, the direction their trays are built in (no supports: relief there
  may lean 30 degrees at most); 1 = square cells, round drops. Blades run along x anyway.
  At the windows (window_reach_mm) the pattern tightens to window_pitch_x of its pitch, so drops and cells distort there.
  Around fixtures it fades out, over texture_calm_x of the fixture's trough. Hollow trays, texture_cavity_mm behind the face.
even_level ON: the depth is solved place by place until the ceiling absorbs target_level everywhere (speech, m2 per m2 of
  floor, averaged over level_radius_mm), between 0 and max_depth_mm and never below lowest_mm. Absorption is estimated
  here from the slope and the panel model; landscape_merge measures the result.
needs (from space_needs, replaces target_level): the depth is solved until the ceiling of every space brings the absorption it
  needs at 500 Hz in total. window_depth_x, desk_depth_x and other_depth_x share it out: 0 = plain, equal = even.
even_level OFF: depth x window_depth_x, desk_depth_x or other_depth_x, by zone.
H is clamped so the surface stays >= lowest_mm above the floor. The surface is calculated on a grid_mm plan grid.
landscape_merge joins it with the walls, cuts the openings and gives the areas, absorption and panels.
Keep the outputs: field (one per space: the surface as arrays), report.
"""
import os
import json
import math
import cmath
import scriptcontext as sc
import numpy as np
from Grasshopper.Kernel.Types import GH_ObjectWrapper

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
    z = panel_z(f, kind, a, t, sigma, c) - 1j / math.tan(2 * math.pi * f * D / c)
    h = (math.pi / 2) / n
    total = 0.0
    for i in range(n):
        k = math.cos((i + 0.5) * h)
        total += 4 * z.real * k / ((1 + z.real * k) ** 2 + (z.imag * k) ** 2) * math.sin(2 * (i + 0.5) * h) * h
    return total


def band_alpha(fc, kind, a, t, sigma, D, c, pts=12):
    return sum(alpha_random(fc / math.sqrt(2) * 2 ** (i / (pts - 1)), kind, a, t, sigma, D, c) for i in range(pts)) / pts


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def cosfall(r, r_in, r_out):
    """1 inside r_in, cosine down to 0 at r_out."""
    return 0.5 * (1 + np.cos(math.pi * np.clip((r - r_in) / (r_out - r_in), 0.0, 1.0)))


# ===== Inputs =====
folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
    spec = json.load(f)
with open(job_file, encoding="utf-8") as f:
    job = json.load(f)
room = spec["room"]
L, Dp = room["length"], room["depth"]
fold_d = min(max(fold_depth_mm, 0.0), max_cavity_mm)
h_cap = soffit_mm - ridge_gap_mm - lowest_mm            # largest drop of the tray top so the face stays >= lowest



def profile(fr):
    return (1 - blend) * (1 - np.abs(1 - 2 * fr)) + blend * 0.5 * (1 - np.cos(2 * math.pi * fr))


def rows(panel):
    """Number lists from a text panel, without empty lines and # comments."""
    text = [str(s).strip() for s in (panel or []) if s is not None]
    return [[float(x) for x in s.replace(";", ",").split(",")] for s in text if s and not s.startswith("#")]


# ===== Landscape ingredients from the spec (local plan mm) =====
walls_xy = {"front": ((0, 0), (L, 0)), "back": ((0, Dp), (L, Dp)), "left": ((0, 0), (0, Dp)), "right": ((L, 0), (L, Dp))}
window_lines = [walls_xy[w["wall"]] for w in spec["windows"]]
desk_rects = [z["rect"] for z in spec["zones"] if "desk" in z["name"]]
peaks = [v for v in rows(peak_points) if len(v) == 4 and v[3] > 0]
sv = json.loads(services)  # from services_layout
radius_by_type = {"sprinkler": r_sprinkler_mm, "smoke_detector": r_detector_mm, "diffuser": r_diffuser_mm}
fixtures = [(it["type"], it["at"][0], it["at"][1]) for it in sv.get("items", []) if it["type"] in radius_by_type and it["shape"] in ("point", "rect")]
for g in sv.get("grids", []):
    if g["type"] in radius_by_type:
        (sx, sy), (dx, dy) = g["spacing"], g["start"]
        fixtures += [(g["type"], dx + i * sx, dy + j * sy) for i in range(int((L - dx) // sx) + 1) for j in range(int((Dp - dy) // sy) + 1)]
fixtures += [("light", v[0], v[1]) for v in rows(light_points) if len(v) >= 2]
radius_by_type["light"] = r_light_mm
runs = [(r["from"], r["to"], r["width"] / 2, r["height"]) for r in sv.get("runs", [])]


# ===== Height field (x, y: arrays) =====
def seg_dist(x, y, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return np.hypot(x - (a[0] + t * vx), y - (a[1] + t * vy))


def base_field(x, y):
    """Steps 1-2: peaks and window troughs."""
    h = np.full(np.shape(x), float(base_drop_mm))
    for r in desk_rects:
        inside_by = np.minimum(np.minimum(x - r[0], r[2] - x), np.minimum(y - r[1], r[3] - y))
        h = h + desk_drop_mm * smooth(inside_by / max(desk_falloff_mm, 1))
    for px, py, drop, rad in peaks:
        h = h + drop * cosfall(np.hypot(x - px, y - py), 0, rad)
    if window_lines and window_band_mm > 0:
        h = h * smooth(np.min([seg_dist(x, y, a, b) for a, b in window_lines], axis=0) / window_band_mm)
    return np.maximum(0.0, h)


def with_runs(x, y, h):
    """Step 3 (last): concealed runs win over everything else; where runs meet, the lowest surface counts."""
    low = h
    for a, b, half, height in runs:
        w = cosfall(seg_dist(x, y, a, b), half, half + run_blend_mm)
        low = np.maximum(low, (height + run_clear_mm) * w + h * (1 - w))
    return low


# fixture troughs: (type, x, y, opening radius, collar radius, dimple radius, drop at the rim)
fix_data = []
for t_, fx, fy in fixtures:
    r = radius_by_type[t_]
    h_here = float(base_field(fx, fy))
    R = max(dimple_radius_mm, r + collar_mm + 100)
    h_rim = min(fixture_drop_mm, h_here)
    if t_ == "sprinkler":
        R = max(R, sprinkler_min_radius_mm)
        h_rim = max(h_rim, h_here - sprinkler_max_depth_mm)
    fix_data.append((t_, fx, fy, r, r + collar_mm, R, float(with_runs(fx, fy, h_rim))))  # under a run: below it


def field_at(x, y, fix_list):
    """Final drop H and fold fade; only the fixtures of this space shape it."""
    h, fade = base_field(x, y), np.zeros(np.shape(x))
    for t_, fx, fy, r, r_col, R, h_rim in fix_list:
        w = cosfall(np.hypot(x - fx, y - fy), r_col, R)
        h, fade = np.minimum(h, h * (1 - w) + h_rim * w), np.maximum(fade, w)
    return with_runs(x, y, h), fade


# ===== Textures: depth, pitch, root width (mm) =====
TEXTURES = {"drops": (400, 450, 330), "cells": (300, 500, 220), "blades": (400, 400, 220)}
NEED_TRIM = {"drops": 1.06, "cells": 1.0, "blades": 1.0}  # the same for needs, at 500 Hz
TRIM = {"drops": 1.07, "cells": 0.98, "blades": 0.97}  # measured by landscape_merge against the estimate here
SPEECH = {500: 0.230, 1000: 0.233, 2000: 0.309}  # IEC 60268-16 octave factors


def weighted_alpha(weights):
    """Alpha of a tray, averaged over the octaves in weights, for every cavity depth 0, 2, 4 ... max_cavity_mm (cached)."""
    key = (tuple(weights), str(opening_type), opening_mm, thickness_mm, open_pct, max_cavity_mm)
    store = sc.sticky.setdefault("texture_alpha", {})
    if key not in store:
        store[key] = np.array([sum(w * band_alpha(f, key[1], opening_mm / 1000, thickness_mm / 1000, open_pct / 100, max(2, d) / 1000, 344.02) for f, w in weights.items())
                               for d in range(0, int(max_cavity_mm) + 2, 2)]) / sum(weights.values())
    return store[key]


def around(v, mask, cells):
    """Mean over a square of the space around every point."""
    def run(a):
        for ax in (0, 1):
            pad = [(cells + 1, cells) if k == ax else (0, 0) for k in (0, 1)]
            c = np.cumsum(np.pad(a, pad), axis=ax)
            n = a.shape[ax]
            a = np.take(c, np.arange(2 * cells + 1, 2 * cells + 1 + n), axis=ax) - np.take(c, np.arange(n), axis=ax)
        return a
    return run(v * mask) / np.maximum(run(mask * 1.0), 1e-9)


def tightened(x, y, pitch):
    """Coordinates in pattern units: the pitch shrinks to window_pitch_x beside a window wall, across that wall."""
    out = []
    for v, size, low, high in ((x, L, "left", "right"), (y, Dp, "front", "back")):
        t = np.linspace(0, size, 1500)
        away = np.zeros(1500) + np.minimum(t if any(w["wall"] == low for w in spec["windows"]) else 1e9, size - t if any(w["wall"] == high for w in spec["windows"]) else 1e9)
        step = pitch * (window_pitch_x + (1 - window_pitch_x) * smooth(away / window_reach_mm))
        out.append((np.interp(v, t, np.concatenate([[0], np.cumsum((1 / step[1:] + 1 / step[:-1]) / 2 * np.diff(t))])), np.interp(v, t, step)))
    return out


def relief_shape(x, y):
    """The pattern, 0 .. 1."""
    depth, pitch, root = TEXTURES[texture]
    share = texture_root_x * root / pitch / 2  # half root width in pattern units
    (u, pu), (v, pv) = tightened(x, y + (60 * np.sin(2 * math.pi * x / 1700) if texture == "blades" else 0), pitch * texture_pitch_x)
    off = lambda t: np.abs(t - np.floor(t) - 0.5)
    u = u / texture_stretch_x  # longer along x, the direction the trays are built in: relief there stays under the lean limit
    if texture == "drops":
        return cosfall(np.hypot(off(u), off(v)), 0.06, share)
    return cosfall(np.minimum(off(u), off(v)) if texture == "cells" else off(v), 0.06, share)


def relief(x, y, H, my_fix, mask, gx, gy, need):
    """Protrusion of the texture (mm) and, what the solve reached (None by hand)."""
    depth = TEXTURES[texture][0] * texture_depth_x
    calm = np.zeros(x.shape)
    for t_, fx, fy, r, r_col, R, h_rim in my_fix:
        calm = np.maximum(calm, cosfall(np.hypot(x - fx, y - fy), r_col, r_col + (R - r_col) * texture_calm_x))
    shape = relief_shape(x, y) * (1 - calm)
    room = np.minimum(max_depth_mm, np.maximum(0, h_cap - H))
    window = np.min([seg_dist(x, y, a, b) for a, b in window_lines], axis=0) if window_lines else np.full(x.shape, 1e9)
    near = 1 - smooth((window - window_reach_mm + 700) / 700)
    if need is not None or not even_level:
        desk = np.max([smooth(1 + np.minimum(np.minimum(x - r[0], r[2] - x), np.minimum(y - r[1], r[3] - y)) / 700) for r in desk_rects] or [np.zeros(x.shape)], axis=0)
        factor = window_depth_x * near + (1 - near) * (desk_depth_x * desk + other_depth_x * (1 - desk))
        if need is None:
            return np.minimum(depth * factor, room) * shape, None
    alpha, cells = weighted_alpha(SPEECH if need is None else {500: 1.0}), max(1, int(level_radius_mm / ((gx + gy) / 2)))

    def level(F):
        area = np.sqrt(1 + np.gradient(H + F, gx, axis=0) ** 2 + np.gradient(H + F, gy, axis=1) ** 2)
        cavity = np.clip(np.minimum(texture_cavity_mm, H + F), 0, max_cavity_mm)
        return around(area * alpha[(cavity / 2).astype(int)], mask, cells)

    amp = np.full(x.shape, min(depth, max_depth_mm), float)
    flat = level(np.zeros(x.shape))
    if need is not None:
        # share = m2 per m2 of floor where the factor is 1; it follows the total until the whole ceiling fits the need
        total = lambda F: float(level(F)[mask].sum()) * gx * gy / 1e6 / NEED_TRIM[texture]
        share, amp = need / max(float(factor[mask].sum()) * gx * gy / 1e6, 1e-6), amp * (need > 0)
        for _ in range(60 if need > 0 else 0):
            gain = np.maximum(level(np.minimum(amp, room) * shape) - flat, 1e-3)
            amp = np.clip(around(np.maximum(amp, 5) * np.clip((share * factor - flat) / gain, 0.6, 1.6), mask, 3), 0, max_depth_mm)
            share *= min(1.1, max(0.9, need / max(total(np.minimum(amp, room) * shape), 1e-6))) ** 0.4
        F = np.minimum(amp, room) * shape
        return F, f"ceiling {total(F):.1f} m2 at 500 Hz, needs {need:.1f} (estimate; plain ceiling {total(0 * F):.1f})"
    for _ in range(25):
        gain = np.maximum(level(np.minimum(amp, room) * shape) - flat, 1e-4)
        amp = np.clip(around(amp * np.clip((TRIM[texture] * target_level - flat) / gain, 0.6, 1.6), mask, 3), 0, max_depth_mm)
    F = np.minimum(amp, room) * shape
    reached = float((level(F) >= 0.95 * TRIM[texture] * target_level)[mask].mean())
    return F, f"{reached:.0%} of the floor reaches the target level {target_level:.2f} (estimate)"


# ===== The surface of every space =====
lines, fields, clamped, narrowest = [], [], 0, 1e9
need_of = json.loads(needs) if needs else {}
for sp in job["spaces"]:
    corners = [(x * 1000, y * 1000) for x, y in zip(*sp["corners"])]
    edges = list(zip(corners, corners[1:] + corners[:1]))

    def inside(x, y, margin):
        """In the space polygon (ray casting) and at least margin from its edges."""
        odd = np.zeros(np.shape(x), dtype=bool)
        for (ax_, ay_), (bx_, by_) in edges:
            if ay_ != by_:
                odd ^= ((ay_ > y) != (by_ > y)) & (x < ax_ + (y - ay_) * (bx_ - ax_) / (by_ - ay_))
        return odd & (np.min([seg_dist(x, y, a, b) for a, b in edges], axis=0) >= margin)

    (x0, y0), (x1, y1) = np.min(corners, axis=0).tolist(), np.max(corners, axis=0).tolist()
    nx, ny = int(math.ceil((x1 - x0) / grid_mm)), int(math.ceil((y1 - y0) / grid_mm))
    gx, gy = (x1 - x0) / nx, (y1 - y0) / ny
    my_fix = [f for f in fix_data if inside(f[1], f[2], 0.1)]
    # a rim never hangs below the trough of a neighbour: it takes the height the surface really has there
    my_fix = [f[:6] + (float(field_at(f[1], f[2], my_fix)[0]),) for f in my_fix]
    X, Y = np.meshgrid(x0 + np.arange(nx + 1) * gx, y0 + np.arange(ny + 1) * gy, indexing="ij")
    H, fade = field_at(X, Y, my_fix)
    # contour folds narrower than min_fold_mm fade out (steep flanks of troughs and runs)
    slope = np.hypot(*np.gradient(H, gx, gy))
    width = np.where(slope > 1e-9, contour_mm / np.maximum(slope, 1e-9), 1e9)
    narrowest = min(narrowest, float(width.min()))
    D = fold_d * (1 - fade) * smooth((width - min_fold_mm) / max(min_fold_mm, 1))
    over = H > h_cap - D
    clamped += int(over.sum())
    H = np.where(over, np.maximum(0.0, h_cap - D), H)
    phase = H / max(contour_mm, 1e-6)
    if bg_pitch_mm > 0:
        axis = math.radians(bg_axis_deg)
        phase = phase + (Y * math.cos(axis) - X * math.sin(axis)) / bg_pitch_mm
    F = D * profile(phase - np.floor(phase))
    if texture != "folds":
        H = np.minimum(H, h_cap)
        F, reached = relief(X, Y, H, my_fix, inside(X, Y, 1), gx, gy, need_of[sp["name"]]["ceiling"] if sp["name"] in need_of else None)
    # tray cavity: base cavity behind the face (limited by the space up to the soffit) + the fold
    C = np.minimum(max_cavity_mm, np.minimum(base_cavity_mm, H + ridge_gap_mm) + F)
    if texture != "folds":
        C = np.minimum(texture_cavity_mm, np.maximum(H + F, 2))
    fields.append(dict(corners=corners, x0=x0, y0=y0, gx=gx, gy=gy, height=soffit_mm - ridge_gap_mm - H - F, cavity=C, fixtures=my_fix, rim=soffit_mm - ridge_gap_mm))
    low = (soffit_mm - ridge_gap_mm - H - F)[inside(X, Y, 1)]
    kinds = [f[0] for f in my_fix]
    if texture != "folds" and reached is not None:
        lines.append(f"{sp['name']}: {reached}")
    lines.append(f"{sp['name']}: {low.min():.0f}..{low.max():.0f} mm above the floor | " + ", ".join(f"{kinds.count(k)} {k}" for k in sorted(set(kinds))))

lines.insert(0, f"tray base cavity {base_cavity_mm:.0f} mm | landscape: base {base_drop_mm:.0f}, desks +{desk_drop_mm:.0f} (falloff {desk_falloff_mm:.0f}), window band {window_band_mm:.0f}, "
                f"{len(peaks)} peak points, runs +{run_clear_mm:.0f} | folds: contour {contour_mm:.0f} mm, depth {fold_d:.0f}, blend {blend:.2f}"
                + (f", background pitch {bg_pitch_mm:.0f}" if bg_pitch_mm > 0 else "") +
                f" | {len(fix_data)} fixtures | grid {grid_mm:.0f}")
if clamped:
    lines.append(f"drop clamped at {clamped} vertices (surface kept >= {lowest_mm:.0f} mm above the floor)")
if min_fold_mm < 3 * grid_mm:
    lines.append(f"NOTE: min_fold_mm {min_fold_mm:.0f} is under 3 grid cells ({3 * grid_mm:.0f} mm): folds that narrow alias on the mesh")
lines.append(f"folds narrower than {min_fold_mm:.0f} mm faded out (narrowest contour spacing in the field {narrowest:.0f} mm)")
report = "\n".join(lines)
field = [GH_ObjectWrapper(f) for f in fields]
ghenv.Component.Message = texture
