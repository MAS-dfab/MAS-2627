# Archived from design_ladybug_v2.gh on 2027-01-02, component 'landscape_panels' (6ccfc21d-f006-4e26-8bb3-7e7e3e1070b2)
"""
LANDSCAPE PANELS (Stage 8b / 8c, towards Stage 10). Cuts the merged landscape into trays that are printed standing on one
end, without supports. Every layer is one open line: face, one side wall, (second wall,) back with ribs. The next tray closes
the open side and the open end, so side walls are shared.
Cut: square blocks (panel_x_mm = panel_y_mm in landscape_merge), two trays each, split across the direction they are built
in: along a grid axis, turned into the slope of the tray. Chosen so that the least face leans more than max_lean_deg.
  too large or not stable: halved. Stable = the end on the bed, with its brim, has a shorter side of at least height /
    slender_x, and the weight lies so far inside it that the tray tips only beyond tip_deg
  tongue_mm: the M4 joint (Stage 8d-1). The back runs on this far behind the next tray, at one side and at the end that is
    printed last. Sizes include it; the visible face is that much shorter. 0 = no joint
  brim_mm: one layer of loops offset outwards from the base outline, trimmed off afterwards (drawn in slicing); the bed
    is that much smaller on every side
  leaning too much: halved where that helps;  under min_panel_m2: joins a neighbour
  stack_trays: two trays on top of each other become one, up to bed_z_mm high, where the base is wide enough
The back follows the face at the cavity depth. Tray ends are shown on the grid; they are cut square to the build direction in
slicing. Fine creases (under 60 mm) are not in this surface.
Infill (Stage 8d-2): one more pass of the same line, perforated as the second acoustic wall. Nearly flat trays (flat_from: 1 =
  flat): a wave of wave_mm that touches face and back, which stiffens the face and spreads the light. Folded trays: parallel
  to the face, because a wave would lean too much there. Two bolt channels per tray, where this line follows the back.
Weight and hours: walls of one bead (3 mm), infill, tongues of two beads, three layers to close the end, brim; extrusion only,
10-20 mm/s. Bolt seats and the loose strips are not counted.
Section to build: the trays around the free end of section_wall, where it wraps round and grows into the ceiling:
section_in_mm along the wall, section_out_mm beyond its end, section_side_mm to each side, from section_from_mm above
the floor. It follows the wall when the plan changes (a wall without a free end: its middle).
Colours only tell neighbours apart. panel_index shows one tray.
Keep the outputs: panels (one mesh per colour), colours, tray, tray_on_bed (standing),
section (its trays, one mesh per colour), section_rest (everything else, one mesh), section_trays, report.
"""

import os
import sys
import numpy as np
import System.Drawing as sd

scripts = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "src", "design_ladybug_v2_scripts")
if scripts not in sys.path:
    sys.path.append(scripts)
from mesh_tools import to_mesh
from tray_cut import cut_standing

# ===== Main =====
panels, colours, tray, tray_on_bed, section, section_rest, section_trays = [], [], [], [], [], [], []
report = "switched off: turn cut_panels on in the merged landscape"
ghenv.Component.Message = "off"
if data is not None:
    d = data.Value if hasattr(data, "Value") else data
    V, Q, normal, mid, area, is_wall, cavity, second, walls = [
        d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "second", "walls")
    ]
    z0, turn = d["z0"], d["to_world"]
    label, axis, fit, bad, A, sizes, up, (fa, fb, edge, long) = cut_standing(
        V,
        Q,
        normal,
        mid,
        area,
        is_wall,
        cavity,
        d["size"],
        np.array(d["panel"]),
        walls,
        max(bed_x_mm, bed_y_mm),
        min(bed_x_mm, bed_y_mm),
        bed_z_mm,
        max_lean_deg,
        min_panel_m2,
        slender_x,
        stack_trays,
        brim_mm,
        tip_deg,
        tongue_mm,
    )
    n = len(A)
    order = np.argsort(label, kind="stable")
    panel = np.split(order, np.flatnonzero(np.diff(label[order])) + 1)

    # the back: every point moved into the solid by the cavity, the same for all trays that share it
    P_n, P_c = np.zeros(V.shape), np.zeros(len(V))
    for k in range(4):
        for i in range(3):
            P_n[:, i] += np.bincount(Q[:, k], normal[:, i] * area, len(V))
        P_c += np.bincount(Q[:, k], cavity * area, len(V))
    weight = sum(np.bincount(Q[:, k], area, len(V)) for k in range(4))
    P_c = P_c / np.maximum(weight, 1e-12)
    behind = V - P_n / np.maximum(np.linalg.norm(P_n, axis=1), 1e-9)[:, None] * P_c[:, None]

    # ===== Colours: no neighbour shares one =====
    palette = [
        (214, 122, 98),
        (236, 196, 120),
        (134, 170, 150),
        (110, 140, 180),
        (190, 160, 190),
        (225, 225, 215),
        (150, 150, 150),
        (90, 110, 110),
    ]
    apart = label[fa] != label[fb]
    near = [set() for _ in range(n)]
    for p, q in np.unique(np.stack([label[fa][apart], label[fb][apart]], axis=1), axis=0).tolist():
        near[p].add(q)
        near[q].add(p)
    colour_of = np.full(n, -1)
    for k in range(n):
        used = {colour_of[q] for q in near[k]}
        colour_of[k] = next((i for i in range(len(palette)) if i not in used), len(palette) - 1)
    lift = np.array([0, 0, z0])

    def sub_mesh(faces):
        used, new = np.unique(Q[faces], return_inverse=True)
        m = to_mesh(V[used] + lift, new.reshape(-1, 4))
        m.Transform(turn)
        return m

    for i, rgb in enumerate(palette):
        mine = np.flatnonzero(colour_of[label] == i)
        if len(mine):
            panels.append(sub_mesh(mine))
            colours.append(sd.Color.FromArgb(*rgb))

    # ===== Section to build =====
    centre = np.array([(mid[f] * area[f, None]).sum(axis=0) / area[f].sum() for f in panel])
    in_section = np.zeros(n, bool)
    for w in [w for w in walls if w["name"] == section_wall][:1]:
        s, p = [(centre[:, 0] - w["A"][0]) * w[a][0] + (centre[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        if not w["joined"][0]:
            along = -s
        elif not w["joined"][1]:
            along = s - w["length"]
        else:
            along = np.abs(s - w["length"] / 2) - section_out_mm
        in_section = (
            (along > -section_in_mm)
            & (along < section_out_mm)
            & (np.abs(p) < section_side_mm)
            & (centre[:, 2] > section_from_mm)
        )
    if in_section.any():
        for i in range(len(palette)):
            mine = np.flatnonzero(in_section[label] & (colour_of[label] == i))
            if len(mine):
                section.append(sub_mesh(mine))
        section_rest = sub_mesh(np.flatnonzero(~in_section[label]))

    # ===== Trays: face, back, side walls =====
    def tray_solid(faces):
        used, new = np.unique(Q[faces], return_inverse=True)
        new, m = new.reshape(-1, 4), len(used)
        sides = np.concatenate([new[:, [0, 1]], new[:, [1, 2]], new[:, [2, 3]], new[:, [3, 0]]])
        pairs = {tuple(e) for e in sides.tolist()}
        rim = np.array([e for e in sides.tolist() if (e[1], e[0]) not in pairs])
        F = np.vstack([new, new[:, ::-1] + m, np.column_stack([rim[:, 1], rim[:, 0], rim[:, 0] + m, rim[:, 1] + m])])
        return np.vstack([V[used], behind[used]]), F

    one = int(panel_index) % n
    P, F = tray_solid(panel[one])
    tray = to_mesh(P + lift, F)
    tray.Transform(turn)
    out = (normal[panel[one]] * area[panel[one], None]).sum(axis=0)
    wide = np.cross(out, up[one])
    wide = wide / np.linalg.norm(wide)
    P = P @ np.array([wide, np.cross(up[one], wide), up[one]]).T
    tray_on_bed = to_mesh(P - P.min(axis=0) + np.array([-1500.0, 0, z0]), F)
    for k in np.flatnonzero(in_section):
        P, F = tray_solid(panel[k])
        section_trays.append(to_mesh(P + lift, F))
        section_trays[-1].Transform(turn)

    # ===== Weight and hours =====
    BEAD, LAYER, KG = 3.0, 1.3, 1.27e-6
    deep = np.bincount(label, cavity * area, n) / A
    # infill: in nearly flat trays a wave between face and back, elsewhere an inner wall parallel to the face; both with two
    # bolt channels (one in narrow trays), whose two walls cross from face to back
    N_ = np.stack([np.bincount(label, normal[:, k] * area, n) for k in range(3)], axis=1)
    waved = np.linalg.norm(N_, axis=1) / A >= flat_from
    high = np.maximum(sizes[:, 2] - tongue_mm, 1)
    broad, gap_ = A * 1e6 / high, np.maximum(deep - 2 * BEAD, 0)
    sheets = (
        A * 1e6 * (2 + np.where(waved, np.sqrt(1 + (2 * gap_ / wave_mm) ** 2), 1))
        + np.where(broad > 110, 4, 2) * gap_ * high
    )
    sheets += 2 * tongue_mm * (high + np.minimum(broad, sizes[:, 0]))  # tongues: two beads
    la, lb = label[fa][apart], label[fb][apart]
    seam = long[apart] * (cavity[fa][apart] + cavity[fb][apart]) / 2
    shared = axis[la] == axis[lb]
    # half a shared wall for each of the two; a whole one each where the build directions differ
    sheets += np.bincount(la, seam * np.where(shared, 0.5, 1.0), n) + np.bincount(
        lb, seam * np.where(shared, 0.5, 1.0), n
    )
    kg = (sheets * BEAD + 3 * LAYER * sizes[:, 0] * deep + LAYER * brim_mm * 2 * (sizes[:, 0] + deep)) * KG
    hours = kg / KG / (BEAD * LAYER) / 3600

    # ===== Report =====
    on_wall = np.bincount(label, is_wall * area, n) / A > 0.5
    total = lambda pick: f"{kg[pick].sum():.0f} kg, {hours[pick].sum() / 20:.0f}-{hours[pick].sum() / 10:.0f} h"
    every = np.ones(n, bool)
    report = "\n".join([
        (
            f"{n} standing trays ({(~on_wall).sum()} ceiling, {on_wall.sum()} wall), {A.sum():.1f} m2, {total(every)} |"
            f" base {max(bed_x_mm, bed_y_mm):.0f} x {min(bed_x_mm, bed_y_mm):.0f}, up to {bed_z_mm:.0f} mm high"
        ),
        (
            f"trays: median {np.median(sizes[:, 0]):.0f} x {np.median(sizes[:, 1]):.0f}, {np.median(sizes[:, 2]):.0f}"
            f" mm high, highest {sizes[:, 2].max():.0f} mm; {(sizes[:, 2] > 200).sum()} over 200 mm"
        ),
        (
            f"{(~fit).sum()} do not fit or are not stable (base with {brim_mm:g} mm brim: short side at least height /"
            f" {slender_x:g}, tips beyond {tip_deg:g} degrees) | {(A < min_panel_m2).sum()} smaller than"
            f" {min_panel_m2:g} m2 | side walls shared: {seam[shared].sum() / seam.sum():.0%}"
        ),
        (
            f"leaning over {max_lean_deg:.0f} degrees: {(bad * A).sum() / A.sum():.1%} of the face, in"
            f" {(bad > 0.01).sum()} trays; {(bad > 0.05).sum()} trays with more than 5 %"
        ),
        (
            f"infill: wave in {waved.sum()} trays ({A[waved].sum() / A.sum():.0%} of the face), parallel wall in"
            f" {(~waved).sum()}"
        ),
        (
            f"section at {section_wall}: {in_section.sum()} trays ({(in_section & on_wall).sum()} wall,"
            f" {(in_section & ~on_wall).sum()} ceiling), {A[in_section].sum():.1f} m2, {total(in_section)};"
            f" {(in_section & (bad > 0.01)).sum()} lean somewhere"
        ),
        (
            f"tray {one}: {sizes[one, :3].round().astype(int).tolist()} mm, {kg[one]:.2f} kg, {bad[one]:.1%} leaning,"
            f" {'closed solid' if tray.IsClosed else 'NOT closed'}"
        ),
    ])
    ghenv.Component.Message = f"{n} standing trays"
