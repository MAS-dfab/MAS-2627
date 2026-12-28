# Archived from design_ladybug_v2.gh on 2026-12-28, component 'landscape_panels' (6ccfc21d-f006-4e26-8bb3-7e7e3e1070b2)
"""
LANDSCAPE PANELS (Stage 7f, towards Stage 10). Cuts the merged landscape into closed trays that fit the print bed.
Ceiling faces: the plan grid of landscape_merge (at most its panel_x_mm x panel_y_mm, in whole voxels). Wall faces: the
short side along the wall, the long side up. The seam
between ceiling and wall panels runs along the middle of the rounded transition.
A panel that does not fit bed_x_mm x bed_y_mm x bed_z_mm is halved until it does; one under min_panel_m2 joins the
neighbour it shares the longest edge with, if the two still fit together. Otherwise the pair is re-cut into
two even halves.
A tray = the panel's face + a flat back plate back_gap_mm behind its deepest point + side walls (closed solid). Sizes are
measured on the tray, in its own frame (back plate on the bed).
Section to build: the trays around the free end of section_wall, where it wraps round and grows into the ceiling:
section_in_mm along the wall, section_out_mm beyond its end, section_side_mm to each side, from section_from_mm above
the floor. It follows the wall when the plan changes (a wall without a free end: its middle).
Colours only tell neighbours apart. panel_index shows one tray. Joints, wall thickness and holes come in Stage 10 / 11.
Keep the outputs: panels (one mesh per colour), colours, tray, tray_on_bed, panel_size (x, y, z, area per panel), section (its trays, one mesh per
colour), section_rest (everything else, one mesh), section_trays (closed trays), report.
"""
import ctypes
import numpy as np
import System
import System.Drawing as sd
import Rhino.Geometry as rg
from System.Runtime.InteropServices import GCHandle, GCHandleType

panels, colours, tray, tray_on_bed, panel_size, section, section_rest, section_trays = [], [], [], [], [], [], [], []
report = "switched off: turn cut_panels on in the merged landscape"
ghenv.Component.Message = "off"
if data is not None:
    d = data.Value if hasattr(data, "Value") else data
    V, Q, normal, mid, area, is_wall, walls = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "walls")]
    z0, turn = d["z0"], d["to_world"]
    step_x, step_y, step_z = d["panel"]  # whole voxels: at most panel_x_mm, panel_y_mm, panel_x_mm
    step_w = d["size"][0] * max(1, round(step_y / d["size"][0] - 0.3))  # along walls parallel to x


    def net_array(values, kind):
        """A .NET array of points or mesh faces, filled in one block."""
        out = System.Array.CreateInstance(kind, len(values))
        pin = GCHandle.Alloc(out, GCHandleType.Pinned)
        ctypes.memmove(pin.AddrOfPinnedObject().ToInt64(), values.ctypes.data, values.nbytes)
        pin.Free()
        return out


    def to_mesh(P, F):
        m = rg.Mesh()
        m.Vertices.AddVertices(net_array(np.ascontiguousarray(P, dtype=np.float64), rg.Point3d))
        m.Faces.AddFaces(net_array(np.ascontiguousarray(F, dtype=np.int32), rg.MeshFace))
        m.Normals.ComputeNormals()
        return m


    def frame(faces):
        """The panel's own axes: along, across, out of the face."""
        n = (normal[faces] * area[faces, None]).sum(axis=0)
        n = n / np.linalg.norm(n)
        a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.6 else np.array([0, 1.0, 0])
        a = a - n * a.dot(n)
        a = a / np.linalg.norm(a)
        return np.array([a, np.cross(n, a), n])


    def tray_size(faces):
        p = V[np.unique(Q[faces])] @ frame(faces).T
        x, y, z = p.max(axis=0) - p.min(axis=0)
        return np.array([max(x, y), min(x, y), z + back_gap_mm])


    bed = np.array([max(bed_x_mm, bed_y_mm), min(bed_x_mm, bed_y_mm), bed_z_mm])
    fits = lambda faces: bool((tray_size(faces) <= bed).all())

    # ===== First cut: plan grid for the ceiling, wall grid for the walls =====
    key = np.zeros((len(Q), 4), int)
    on = mid + d["size"] / 2  # faces sit on the voxel lines: cut half a voxel beside them
    key[:, 1], key[:, 2] = on[:, 0] // step_x, on[:, 1] // step_y
    best = np.full(len(Q), 1e12)
    for k, w in enumerate(walls):
        s, p = [(mid[:, 0] - w["A"][0]) * w[a][0] + (mid[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        away = np.hypot(p, np.maximum(0, np.maximum(-s, s - w["length"]))) + np.where(mid[:, 2] > w["height"] + 300, 1e6, 0)
        mine = is_wall & (away < best)
        best[mine] = away[mine]
        key[mine] = np.column_stack([np.where(p >= 0, 2 * k + 1, 2 * k + 2), np.where(abs(w["u"][1]) > 0.7, on[:, 1] // step_y, on[:, 0] // step_w), on[:, 2] // step_z, np.zeros(len(Q))])[mine].astype(int)
    label = np.unique(key, axis=0, return_inverse=True)[1].reshape(-1)

    # neighbouring faces: pairs that share an edge
    E = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), axis=1)
    face, order = np.tile(np.arange(len(Q)), 4), np.lexsort((E[:, 1], E[:, 0]))
    E, face = E[order], face[order]
    same = (E[1:] == E[:-1]).all(axis=1)
    fa, fb, long = face[1:][same], face[:-1][same], np.linalg.norm(V[E[1:][same][:, 0]] - V[E[1:][same][:, 1]], axis=1)


    def in_one_piece(label):
        """Gives every separate piece of a label its own number."""
        root = np.arange(len(Q))
        a, b = [q[label[fa] == label[fb]] for q in (fa, fb)]
        while True:
            low = np.minimum(root[a], root[b])
            new = root.copy()
            np.minimum.at(new, a, low)
            np.minimum.at(new, b, low)
            new = new[new]
            if (new == root).all():
                return np.unique(root, return_inverse=True)[1].reshape(-1)
            root = new


    # every face's direct neighbours (up to 8, -1 = none)
    one, two = np.concatenate([fa, fb]), np.concatenate([fb, fa])
    order_ = np.argsort(one, kind="stable")
    one, two = one[order_], two[order_]
    slot = np.arange(len(one)) - np.searchsorted(one, one)
    beside = np.full((len(Q), 8), -1)
    beside[one[slot < 8], slot[slot < 8]] = two[slot < 8]
    own = np.full(len(Q) + 1, -1)  # the last entry stays -1: "no neighbour"

    def joined(faces):
        """True when the faces hang together edge to edge."""
        own[faces] = np.arange(len(faces))
        near = own[beside[faces]]
        own[faces] = -1
        reach, front = np.zeros(len(faces), bool), np.array([0])
        while len(front):
            reach[front] = True
            front = np.unique(near[front])
            front = front[front >= 0]
            front = front[~reach[front]]
        return bool(reach.all())

    def all_sizes(label):
        """Tray size of every panel at once (n x 3), as tray_size gives it."""
        n = label.max() + 1
        out = np.stack([np.bincount(label, normal[:, k] * area, n) for k in range(3)], axis=1)
        out = out / np.linalg.norm(out, axis=1)[:, None]
        along = np.where(np.abs(out[:, :1]) < 0.6, [[1.0, 0, 0]], [[0, 1.0, 0]])
        along = along - out * (along * out).sum(axis=1)[:, None]
        along = along / np.linalg.norm(along, axis=1)[:, None]
        axes = np.stack([along, np.cross(out, along), out], axis=1)
        corners = np.einsum("fij,fcj->fci", axes[label], V[Q])
        low, high = np.full((n, 3), 1e12), np.full((n, 3), -1e12)
        np.minimum.at(low, label, corners.min(axis=1))
        np.maximum.at(high, label, corners.max(axis=1))
        d3 = high - low
        return np.column_stack([d3[:, :2].max(axis=1), d3[:, :2].min(axis=1), d3[:, 2] + back_gap_mm])

    def groups(label):
        order = np.argsort(label, kind="stable")
        return np.split(order, np.flatnonzero(np.diff(label[order])) + 1)


    # ===== Halve what does not fit, join what is too small =====
    label = in_one_piece(label)
    for _ in range(6):
        split = 0
        too_large = (all_sizes(label) > bed).any(axis=1)
        for k, faces in enumerate(groups(label)):
            if too_large[k] and len(faces) > 1:
                p = mid[faces] @ frame(faces).T
                axis = int(np.argmax((p.max(axis=0) - p.min(axis=0))[:2] / bed[:2]))
                if tray_size(faces)[2] > bed[2] and tray_size(faces)[0] <= bed[0] and tray_size(faces)[1] <= bed[1]:
                    axis = int(np.argmax([abs(np.corrcoef(p[:, k], p[:, 2])[0, 1]) for k in (0, 1)]))
                label[faces[p[:, axis] > np.median(p[:, axis])]] = label.max() + 1
                split += 1
        label = in_one_piece(label)
        if not split:
            break
    members = {k: f for k, f in enumerate(groups(label))}
    link = {}
    for a, b, l in zip(label[fa].tolist(), label[fb].tolist(), long.tolist()):
        if a != b:
            link.setdefault(a, {})[b] = link.setdefault(a, {}).get(b, 0) + l
            link.setdefault(b, {})[a] = link.setdefault(b, {}).get(a, 0) + l
    for k in sorted(members, key=lambda k: area[members[k]].sum()):
        if area[members[k]].sum() >= min_panel_m2:
            break
        for other in sorted(link.get(k, {}), key=lambda o: -link[k][o]):
            both = np.concatenate([members[k], members[other]])
            if fits(both):
                members[other] = both
                for q, l in link.pop(k).items():
                    link[q].pop(k)
                    if q != other:
                        link[q][other] = link[other][q] = link[q].get(other, 0) + l
                del members[k]
                break
    # a sliver that fits with no neighbour as a whole: the pair is re-cut into two even halves
    for k in [k for k in members if area[members[k]].sum() < min_panel_m2]:
        for other in sorted(link.get(k, {}), key=lambda o: -link[k][o]):
            both = np.concatenate([members[k], members[other]])
            q = mid[both] @ frame(both).T
            halves = []
            for axis in (0, 1):
                upper = q[:, axis] > np.median(q[:, axis])
                pair = (both[~upper], both[upper])
                if all(len(h) and fits(h) and area[h].sum() >= min_panel_m2 and joined(h) for h in pair):
                    halves.append((max(tray_size(h)[0] for h in pair), axis, pair))
            if halves:
                members[k], members[other] = min(halves, key=lambda h: h[:2])[2]
                break
    panel = [members[k] for k in sorted(members)]

    # ===== Colours: no neighbour shares one =====
    palette = [(214, 122, 98), (236, 196, 120), (134, 170, 150), (110, 140, 180), (190, 160, 190), (225, 225, 215), (150, 150, 150), (90, 110, 110)]
    colour_of = {}
    for k in sorted(members):
        used = {colour_of.get(q) for q in link.get(k, {})}
        colour_of[k] = next((i for i in range(len(palette)) if i not in used), len(palette) - 1)
    lift = np.array([0, 0, z0])
    panels, colours = [], []
    for i, rgb in enumerate(palette):
        mine = [members[k] for k in sorted(members) if colour_of[k] == i]
        if mine:
            q = Q[np.concatenate(mine)]
            used, new = np.unique(q, return_inverse=True)
            m = to_mesh(V[used] + lift, new.reshape(-1, 4))
            m.Transform(turn)
            panels.append(m)
            colours.append(sd.Color.FromArgb(*rgb))

    def sub_mesh(faces):
        used, new = np.unique(Q[faces], return_inverse=True)
        m = to_mesh(V[used] + lift, new.reshape(-1, 4))
        m.Transform(turn)
        return m

    # ===== Section to build =====
    centre = np.array([(mid[f] * area[f, None]).sum(axis=0) / area[f].sum() for f in panel])
    in_section = np.zeros(len(panel), bool)
    for w in [w for w in walls if w["name"] == section_wall][:1]:
        s, p = [(centre[:, 0] - w["A"][0]) * w[a][0] + (centre[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        if not w["joined"][0]:
            along = -s
        elif not w["joined"][1]:
            along = s - w["length"]
        else:
            along = np.abs(s - w["length"] / 2) - section_out_mm
        in_section = (along > -section_in_mm) & (along < section_out_mm) & (np.abs(p) < section_side_mm) & (centre[:, 2] > section_from_mm)
    if in_section.any():
        keys = sorted(members)
        chosen = [k for k, i in zip(keys, in_section) if i]
        for i in range(len(palette)):
            mine = [members[k] for k in chosen if colour_of[k] == i]
            if mine:
                section.append(sub_mesh(np.concatenate(mine)))
        section_rest = sub_mesh(np.concatenate([f for f, i in zip(panel, in_section) if not i]))

    # ===== Trays: face, flat back, side walls =====
    def tray_solid(faces):
        """Closed tray in its own frame (back plate at z = 0) and its axes."""
        axes = frame(faces)
        used, new = np.unique(Q[faces], return_inverse=True)
        new, n = new.reshape(-1, 4), len(used)
        P = V[used] @ axes.T
        back = P.copy()
        back[:, 2] = P[:, 2].min() - back_gap_mm
        sides = np.concatenate([new[:, [0, 1]], new[:, [1, 2]], new[:, [2, 3]], new[:, [3, 0]]])
        pairs = {tuple(e) for e in sides.tolist()}
        rim = np.array([e for e in sides.tolist() if (e[1], e[0]) not in pairs])
        F = np.vstack([new, new[:, ::-1] + n, np.column_stack([rim[:, 1], rim[:, 0], rim[:, 0] + n, rim[:, 1] + n])])
        return np.vstack([P, back]), F, axes

    P, F, axes = tray_solid(panel[int(panel_index) % len(panel)])
    tray = to_mesh(P @ axes + lift, F)
    tray.Transform(turn)
    tray_on_bed = to_mesh(P - P.min(axis=0) + np.array([-1500.0, 0, z0]), F)
    for k in np.flatnonzero(in_section):
        P, F, axes = tray_solid(panel[k])
        section_trays.append(to_mesh(P @ axes + lift, F))
        section_trays[-1].Transform(turn)

    # ===== Report =====
    final = np.empty(len(Q), int)
    for k, f in enumerate(panel):
        final[f] = k
    sizes = all_sizes(final)
    areas = np.array([area[f].sum() for f in panel])
    on_wall = np.array([is_wall[f].mean() > 0.5 for f in panel])
    too_big = int((sizes > bed).any(axis=1).sum())
    panel_size = [f"{x:.0f},{y:.0f},{z:.0f},{a:.4f}" for (x, y, z), a in zip(sizes, areas)]
    report = "\n".join([
        f"{len(panel)} panels ({(~on_wall).sum()} ceiling, {on_wall.sum()} wall), {areas.sum():.1f} m2 | bed {bed[0]:.0f} x {bed[1]:.0f} x {bed[2]:.0f} mm",
        f"trays: median {np.median(sizes[:, 0]):.0f} x {np.median(sizes[:, 1]):.0f} x {np.median(sizes[:, 2]):.0f} mm, largest {sizes[:, 0].max():.0f} x {sizes[:, 1].max():.0f} x {sizes[:, 2].max():.0f} mm",
        f"{too_big} do not fit the bed | {(areas < min_panel_m2).sum()} smaller than {min_panel_m2:g} m2 (smallest {areas.min():.4f} m2)",
        f"section at {section_wall}: {in_section.sum()} trays ({(in_section & on_wall).sum()} wall, {(in_section & ~on_wall).sum()} ceiling), {areas[in_section].sum():.1f} m2",
        f"tray {int(panel_index) % len(panel)}: {sizes[int(panel_index) % len(panel)].round().astype(int).tolist()} mm, {'closed solid' if tray.IsClosed else 'NOT closed'}"])
    ghenv.Component.Message = f"{len(panel)} panels"
