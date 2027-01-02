# Archived from design_ladybug_v2.gh on 2027-01-02, component 'space_needs' (c62c9270-5ec1-4e07-82ce-83bd4a1d1529)
"""
SPACE NEEDS (Stage 8a). How much sound absorption the landscape has to bring to every enclosed space at 500 Hz, and
what is left for the ceiling once the shaped walls are counted.
  target (DIN 18041, from the plan file -> acoustics): B3 / B4 / B5 = absorption per m3 of room; A3 = reverberation time,
    here its upper limit (1.2 x T_soll); no target = no need, the ceiling stays plain there
  need of the landscape = target x need_margin - what stays of the empty room (floor, glass, plain walls) - people
  need of the ceiling = need of the landscape - shaped walls (estimate from their slope and the panel model)
The empty room's volume is used; the landscape makes it smaller, so the real room does slightly better.
people_on: adds seated people from people ("part of the space's name, number"), 1 m2 of audience each. Another floor is
set in the plan file (acoustics -> floor).
by_need OFF: sends nothing, and ceiling_landscape works with its own target_level.
Keep the outputs: needs (JSON for ceiling_landscape and landscape_merge), report.
"""

import os
import sys
import json
import math
import numpy as np

BAND = 500
WALL_TRIM = 0.85  # measured by landscape_merge against the estimate here


# ===== Shared helpers =====
scripts = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "src", "design_ladybug_v2_scripts")
if scripts not in sys.path:
    sys.path.append(scripts)
from panel_absorber import band_alpha  # the formulas, shared by all components
from surface_tools import within


def face_alpha(D):
    """Absorption at 500 Hz of the panel in front of a cavity of D mm."""
    opening, wall = opening_mm / 1000, thickness_mm / 1000
    return band_alpha(BAND, str(opening_type), opening, wall, open_pct / 100, D / 1000, c)


needs, report = "", "by_need is off: the ceiling uses target_level"
ghenv.Component.Message = "off"
if by_need:
    # ===== Inputs =====
    folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
    with open(spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file), encoding="utf-8") as f:
        ac = json.load(f)["acoustics"]
    with open(job_file, encoding="utf-8") as f:
        job = json.load(f)
    with open(os.path.join(folder, ac["materials_file"]), encoding="utf-8") as f:
        lib = json.load(f)
    b, c = lib["bands_hz"].index(BAND), lib["air"]["sound_speed_m_s"]
    air = lib["air"]["attenuation_m"][b]
    plain = {k: lib["materials"][ac[k]]["alpha"][b] for k in ("ceiling", "screens", "partitions_full", "walls")}
    person = lib["materials"]["audience_1_m2"]["alpha"][b]
    seats = [str(s).split(",") for s in people or [] if s and not str(s).strip().startswith("#")] if people_on else []

    # ===== Shaped walls: absorption of each face, and the plain face it replaces =====
    faces = []
    for w in [f.Value if hasattr(f, "Value") else f for f in wall_field or []]:
        for side, off, cav in zip((1, -1), w["offset"], w["cavity"]):
            ds, dt = w["length"] / (off.shape[0] - 1), w["height"] / (off.shape[1] - 1)
            slope = np.sqrt(1 + np.gradient(off, ds, axis=0) ** 2 + np.gradient(off, dt, axis=1) ** 2)
            deep = np.maximum(2, np.rint(cav / 10).astype(int) * 10)
            table = {d: face_alpha(d) for d in np.unique(deep).tolist()}
            area = w["length"] * w["height"] / 1e6
            A = float((slope * np.vectorize(table.get)(deep)).mean()) * area * WALL_TRIM
            faces.append((w["A"] + w["u"] * w["length"] / 2 + side * w["n"] * 200, A, plain[w["plain"]] * area))

    # ===== Every space =====
    out, lines = {}, []
    for sp in job["spaces"]:
        corners = [(x * 1000, y * 1000) for x, y in zip(*sp["corners"])]
        V, h = sp["volume"], sp["height"]
        mine = [q for q in faces if within(corners, q[0][0], q[0][1])]
        walls = sum(q[1] for q in mine)
        stays = sp["absorption"][b] - plain["ceiling"] * V / h - sum(q[2] for q in mine)
        seated = sum(float(n) for key, n in seats if key.strip() in sp["name"]) * person
        kind = next(
            (t for key, t in ac.get("targets", {}).items() if key in sp["name"]), ac.get("default_target", "none")
        )
        limit = None
        if kind == "A3":
            limit = 1.2 * (0.32 * math.log10(V) - 0.17)
            goal, text = 24 * math.log(10) / c * V / limit - 4 * air * V, f"{kind}: at most {limit:.2f} s"
        elif kind in ("B3", "B4", "B5"):
            k = {"B3": 3.13, "B4": 2.13, "B5": 1.47}[kind]
            goal = V / (k + 4.69 * math.log10(h)) if h > 2.5 else V * {"B3": 0.20, "B4": 0.25, "B5": 0.30}[kind]
            text = f"{kind}: at least {goal:.0f} m2"
        else:
            out[sp["name"]] = dict(landscape=0.0, ceiling=0.0, must=0.0, people=seated, limit_s=None)
            lines.append(f"{sp['name']}: no target, ceiling plain (its walls bring {walls:.1f} m2)")
            continue
        landscape = max(0.0, goal * need_margin - stays - seated)
        # must and limit_s: what landscape_merge checks, without the margin
        out[sp["name"]] = dict(
            landscape=landscape,
            ceiling=max(0.0, landscape - walls),
            must=max(0.0, goal - stays - seated),
            people=seated,
            limit_s=limit,
        )
        lines.append(
            f"{sp['name']}: {text} | total {goal * need_margin:.1f} m2 = room {stays:.1f} + people {seated:.1f} + walls"
            f" {walls:.1f} + ceiling {out[sp['name']]['ceiling']:.1f}"
        )
    needs = json.dumps(out)
    report = "\n".join([f"absorption needed at {BAND} Hz, margin {need_margin:.2f}"] + lines)
    ghenv.Component.Message = "by need"
