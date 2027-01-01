# Archived from design_ladybug_v2.gh on 2027-01-01, component 'landscape_panels' (6ccfc21d-f006-4e26-8bb3-7e7e3e1070b2)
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
Keep the outputs: panels (one mesh per colour), colours, tray, tray_on_bed (standing), panel_size (long, short, height, area,
share leaning), section (its trays, one mesh per colour), section_rest (everything else, one mesh), section_trays, report.
"""
import ctypes
import numpy as np
import System
import System.Drawing as sd
import Rhino.Geometry as rg
from System.Runtime.InteropServices import GCHandle, GCHandleType


# ===== The cut =====
def cut_standing(V, Q, normal, mid, area, is_wall, cavity, size, panel, walls, bed_long, bed_short, bed_up, max_lean, min_m2, slender, stack, brim, tip, tongue, refine=True):
    F = len(Q)
    corners = V[Q]
    backs = corners - (normal * cavity[:, None])[:, None, :]
    lean = np.degrees(np.arcsin(np.clip(np.abs(normal), 0, 1))) > max_lean      # per face and build axis x, y, z
    others = np.array([(1, 2), (2, 0), (0, 1)])

    # neighbouring faces
    E = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), axis=1)
    face, order = np.tile(np.arange(F), 4), np.lexsort((E[:, 1], E[:, 0]))
    E, face = E[order], face[order]
    same = (E[1:] == E[:-1]).all(axis=1)
    fa, fb, edge = face[1:][same], face[:-1][same], E[1:][same]
    long = np.linalg.norm(V[edge[:, 0]] - V[edge[:, 1]], axis=1)

    def pieces(label):
        """Every separate piece of a label gets its own number."""
        root = np.arange(F)
        keep = label[fa] == label[fb]
        a, b = fa[keep], fb[keep]
        while True:
            low, new = np.minimum(root[a], root[b]), root.copy()
            np.minimum.at(new, a, low)
            np.minimum.at(new, b, low)
            new = new[new]
            if (new == root).all():
                return np.unique(root, return_inverse=True)[1].reshape(-1)
            root = new

    def builds(N):
        """Build directions to try (n x 9 x 3): each grid axis, turned into the tray's slope by 0, half and all of it."""
        n_ = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        out = []
        for b in range(3):
            flat = np.eye(3)[b] - n_ * n_[:, b:b + 1]
            size_ = np.linalg.norm(flat, axis=1)
            flat = np.where(size_[:, None] > 0.7, flat / np.maximum(size_, 1e-9)[:, None], np.eye(3)[b])  # at most 45 degrees
            half = flat + np.eye(3)[b]
            out += [np.broadcast_to(np.eye(3)[b], flat.shape), half / np.linalg.norm(half, axis=1)[:, None], flat]
        return np.stack(out, axis=1)

    def measure(label):
        """For every tray and build direction: size (long, short, up, stable height), share of its face that leans too much.
        Stable height: from the end that stands on the bed (the better of the two), face and back, with the brim around it."""
        order = np.argsort(label, kind="stable")
        lab = label[order]
        start = np.flatnonzero(np.r_[True, lab[1:] != lab[:-1]])
        n, a_, n_, c_, b_ = len(start), area[order], normal[order], corners[order], backs[order]
        lab = np.repeat(np.arange(n), np.diff(np.r_[start, len(lab)]))
        A = np.add.reduceat(a_, start)
        N = np.add.reduceat(n_ * a_[:, None], start)
        cav = np.add.reduceat(cavity[order] * a_, start) / A
        B = builds(N)
        centre = np.add.reduceat((c_.mean(axis=1) + b_.mean(axis=1)) / 2 * a_[:, None], start) / A[:, None]
        on_end = []  # per grid axis: faces at its low and at its high end
        for e in range(3):
            lo, hi = c_[:, :, e].min(axis=1), c_[:, :, e].max(axis=1)
            ends = []
            for m in (lo < np.minimum.reduceat(lo, start)[lab] + 5, hi > np.maximum.reduceat(hi, start)[lab] - 5):
                rows = np.flatnonzero(m)
                ends.append((rows, lab[rows], np.flatnonzero(np.r_[True, np.diff(lab[rows]) > 0])))
            on_end.append(ends)
        sizes, share = np.zeros((n, 9, 4)), np.zeros((n, 9))
        for k in range(9):
            up = B[:, k]
            d = N - up * (N * up).sum(axis=1)[:, None]
            d = np.where(np.linalg.norm(d, axis=1)[:, None] > 1e-9, d, np.roll(up, 1, axis=1))
            d = d / np.linalg.norm(d, axis=1)[:, None]
            ext = []
            for v in (np.cross(d, up), d, np.broadcast_to(np.eye(3)[k // 3], d.shape)):
                w = v[lab]
                h = c_[:, :, 0] * w[:, :1] + c_[:, :, 1] * w[:, 1:2] + c_[:, :, 2] * w[:, 2:]
                ext.append(np.maximum.reduceat(h.max(axis=1), start) - np.minimum.reduceat(h.min(axis=1), start))
            stable, wide = np.zeros(n), np.cross(d, up)
            for rows, lab_m, start_m in on_end[k // 3]:
                side, inside = np.full(n, 1e9), np.full(n, 1e9)
                for turn_ in np.radians(np.arange(0, 180, 22.5)):  # the base seen from 8 directions
                    v = np.cos(turn_) * wide + np.sin(turn_) * d
                    w = v[lab_m]
                    h = np.concatenate([q[rows, :, 0] * w[:, :1] + q[rows, :, 1] * w[:, 1:2] + q[rows, :, 2] * w[:, 2:] for q in (c_, b_)], axis=1)
                    l_, h_, at = np.minimum.reduceat(h.min(axis=1), start_m), np.maximum.reduceat(h.max(axis=1), start_m), (centre * v).sum(axis=1)
                    side, inside = np.minimum(side, h_ - l_), np.minimum(inside, np.minimum(at - l_, h_ - at))
                stable = np.maximum(stable, np.minimum(slender * (side + 2 * brim), 2 * np.maximum(inside + brim, 0.5) / np.tan(np.radians(tip))))
            # with the joint: side tongue beside the tray, nut pocket behind it, end tongue on top of it
            w, dp = ext[0] + tongue, ext[1] + cav + 6 + (14 if tongue else 0)
            # the ends are cut square to the build direction, so the height is the grid length along the slope
            sizes[:, k] = np.stack([np.maximum(w, dp), np.minimum(w, dp), ext[2] / np.maximum(up[:, k // 3], 0.7) + tongue, stable], axis=1)
            share[:, k] = np.add.reduceat((np.abs((n_ * up[lab]).sum(axis=1)) > np.sin(np.radians(max_lean))) * a_, start) / A
        return A, sizes, share, B

    def too_much(sizes):
        """How far a tray is over the bed (less the brim), the height or the height its base can carry."""
        return np.maximum((sizes[..., :3] / bed).max(axis=-1), sizes[..., 2] / sizes[..., 3]) - 1.0005

    bed = np.array([bed_long - 2 * brim, bed_short - 2 * brim, bed_up])

    tag = np.random.default_rng(1).integers(1, 2 ** 62, F, dtype=np.uint64)
    known = {"sig": np.zeros(0, np.uint64)}

    def measure_new(label):
        """measure, but only for trays that are not known yet (recognised by the sum of their faces' random numbers)."""
        order = np.argsort(label, kind="stable")
        start = np.flatnonzero(np.r_[True, np.diff(label[order]) > 0])
        sig = np.add.reduceat(tag[order], start)
        miss = ~np.isin(sig, known["sig"])
        if miss.any():
            sub = np.flatnonzero(miss[label])
            new = subset(sub, (np.cumsum(miss) - 1)[label[sub]])
            all_sig = np.concatenate([known["sig"], sig[miss]])
            o = np.argsort(all_sig)
            known["data"] = [np.concatenate([a, b])[o] for a, b in zip(known["data"], new)] if len(known["sig"]) else [b[o] for b in new]
            known["sig"] = all_sig[o]
        at = np.searchsorted(known["sig"], sig)
        return [a[at] for a in known["data"]]

    def choose(label):
        """Build axis per tray: the least leaning face among the axes that fit, else among all."""
        A, sizes, share, B = measure_new(label)
        over = np.maximum(too_much(sizes), 0)
        score = np.round(share, 3) + 10 * (over > 0) + np.arange(9) * 1e-4
        b = score.argmin(axis=1)
        r = np.arange(len(b))
        return b // 3, over[r, b] <= 0, share[r, b], A, sizes[r, b], B[r, b]

    def subset(sub, num):
        """measure on some of the faces only."""
        nonlocal corners, backs, normal, area, cavity
        keep = corners, backs, normal, area, cavity
        corners, backs, normal, area, cavity = corners[sub], backs[sub], normal[sub], area[sub], cavity[sub]
        out = measure(num)
        corners, backs, normal, area, cavity = keep
        return out

    def small_measure(sub, num):
        A, sizes, share, B = subset(sub, num)
        ok = too_much(sizes) <= 0
        return ok.any(axis=1), np.where(ok, share, 9).min(axis=1)

    # first cut: square blocks, two trays each, split across the axis they are built along
    key = np.zeros((F, 4), int)
    on = mid + size / 2
    block = np.floor(on / panel).astype(int)
    key[:, 1:3] = block[:, :2]
    best, free, run = np.full(F, 1e12), np.zeros((F, 2), int), np.zeros(F, int)
    free[:] = (0, 1)
    for k, w in enumerate(walls):
        s, p = [(mid[:, 0] - w["A"][0]) * w[a][0] + (mid[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        away = np.hypot(p, np.maximum(0, np.maximum(-s, s - w["length"]))) + np.where(mid[:, 2] > w["height"] + 300, 1e6, 0)
        mine = is_wall & (away < best)
        best[mine] = away[mine]
        along = 1 if abs(w["u"][1]) > 0.7 else 0
        key[mine] = np.column_stack([np.where(p >= 0, 2 * k + 1, 2 * k + 2), block[:, along], block[:, 2], np.zeros(F, int)])[mine]
        free[mine] = (along, 2)
    label = pieces(np.unique(key, axis=0, return_inverse=True)[1].reshape(-1))
    n = label.max() + 1
    A = np.bincount(label, area, n)
    lay = np.zeros((n, 2), int)
    lay[label] = free
    share = np.stack([np.bincount(label, lean[:, k] * area, n) / A for k in range(3)], axis=1)
    r = np.arange(n)
    # equal: up the wall; on the ceiling along the first axis
    second = share[r, lay[:, 1]] + np.where(lay[:, 1] == 2, -1e-3, 1e-3) < share[r, lay[:, 0]]
    b = np.where(second, lay[:, 1], lay[:, 0])[label]
    f = np.arange(F)
    half = np.floor(on[f, b] / (panel[b] / 2)).astype(int)
    label = pieces(np.unique(np.column_stack([label, half]), axis=0, return_inverse=True)[1].reshape(-1))

    def groups(label):
        o = np.argsort(label, kind="stable")
        return np.split(o, np.flatnonzero(np.diff(label[o])) + 1)

    def halve(faces, axis_dir):
        v = mid[faces] @ axis_dir
        return v > (v.min() + v.max()) / 2

    def directions(faces, b):
        p, q = others[b]
        d = (normal[faces] * area[faces, None]).sum(axis=0)
        d[b] = 0
        d = d / max(np.linalg.norm(d), 1e-9)
        up = np.eye(3)[b]
        return np.cross(d, up), up, d

    # what does not fit is halved; what leans too much is halved where that helps
    for step in range(9):
        b, fit, bad, A, sizes, up_of = choose(label)
        G, split = groups(label), 0
        new = label.copy()
        top = label.max() + 1
        for k in np.flatnonzero(~fit | ((bad > 0.02) & (A > 2.2 * min_m2) & refine)):
            faces = G[k]
            if len(faces) < 2:
                continue
            wide, up, deep = directions(faces, b[k])
            if not fit[k]:
                flat = max(sizes[k, 0] / bed[0], sizes[k, 1] / bed[1]) > 1.0005
                if not flat and sizes[k, 2] <= bed[2] and sizes[k, 2] - tongue < 90:
                    continue  # one row of faces: cannot be cut lower here
                cut = halve(faces, wide if flat and sizes[k, 2] <= min(bed[2], sizes[k, 3]) else up)
                if not cut.any() or cut.all():
                    cut = halve(faces, deep)
            else:
                cut, least = None, 0.6 * bad[k] * A[k]
                for d in (wide, up, deep):
                    h = halve(faces, d)
                    if not h.any() or h.all() or min(area[faces[h]].sum(), area[faces[~h]].sum()) < min_m2:
                        continue
                    left = sum(min((lean[faces[m]] * area[faces[m], None]).sum(axis=0)) for m in (h, ~h))
                    if left < least:
                        cut, least = h, left
                if cut is None:
                    continue
            if cut.any() and not cut.all():
                new[faces[cut]] = top
                top += 1
                split += 1
        label = pieces(new)
        if not split:
            break

    # small ones join the neighbour that still fits and leans least
    for _ in range(4):
        b, fit, bad, A, sizes, up_of = choose(label)
        small = np.flatnonzero(A < min_m2)
        if not len(small):
            break
        la, lb = label[fa], label[fb]
        m = la != lb
        pair, where = np.unique(np.sort(np.stack([la[m], lb[m]], axis=1), axis=1), axis=0, return_inverse=True)
        shared = np.bincount(where.reshape(-1), long[m])
        G, done, joined = groups(label), set(), 0
        new = label.copy()
        near = {}
        for (p, q), l in zip(pair.tolist(), shared.tolist()):
            near.setdefault(p, []).append((q, l))
            near.setdefault(q, []).append((p, l))
        cand = [(k, o, l) for k in small.tolist() for o, l in near.get(k, [])]
        tests = {}
        rest, busy = list(cand), None
        while rest:  # batches in which every tray appears once
            busy, batch, later = set(), [], []
            for c in rest:
                (later if c[0] in busy or c[1] in busy else batch).append(c)
                if later and later[-1] is c:
                    continue
                busy |= {c[0], c[1]}
            sub = np.concatenate([np.concatenate([G[k], G[o]]) for k, o, l in batch])
            num = np.repeat(np.arange(len(batch)), [len(G[k]) + len(G[o]) for k, o, l in batch])
            fit_, bad_ = small_measure(sub, num)
            for c, ok, bd in zip(batch, fit_, bad_):
                if ok and bd <= max(0.05, bad[c[1]]):
                    tests.setdefault(c[0], []).append((round(float(bd), 2), -c[2], c[1]))
            rest = later
        for k in small[np.argsort(A[small])].tolist():
            for bd, l, o in sorted(tests.get(k, [])):
                if k not in done and o not in done:
                    new[G[k]] = o
                    done |= {k, o}
                    joined += 1
        label = pieces(new)
        if not joined:
            break
    # taller trays: two that stand on each other become one, where the base is wide enough
    for _ in range(2 if stack else 0):
        b, fit, bad, A, sizes, up_of = choose(label)
        la, lb = label[fa], label[fb]
        m = (la != lb) & (b[la] == b[lb])
        pair, where = np.unique(np.sort(np.stack([la[m], lb[m]], axis=1), axis=1), axis=0, return_inverse=True)
        shared = np.bincount(where.reshape(-1), long[m])
        centre = np.stack([np.bincount(label, mid[:, k] * area) for k in range(3)], axis=1) / A[:, None]
        step = np.abs(centre[pair[:, 0]] - centre[pair[:, 1]])
        good = (step.argmax(axis=1) == b[pair[:, 0]]) & (sizes[pair, 2].sum(axis=1) - tongue <= bed[2] * 1.05)
        pair, shared = pair[good], shared[good]
        G, used, take = groups(label), set(), []
        for q in np.argsort(-shared / np.maximum(sizes[pair[:, 0], 0], sizes[pair[:, 1], 0])).tolist():  # best matching ends first
            p, o = pair[q].tolist()
            if p not in used and o not in used:
                used |= {p, o}
                take.append((p, o))
        if not take:
            break
        sub = np.concatenate([np.concatenate([G[p], G[o]]) for p, o in take])
        num = np.repeat(np.arange(len(take)), [len(G[p]) + len(G[o]) for p, o in take])
        fit_, bad_ = small_measure(sub, num)
        joined = 0
        for (p, o), ok, bd in zip(take, fit_, bad_):
            if ok and bd <= max(0.01, (bad[p] * A[p] + bad[o] * A[o]) / (A[p] + A[o])):
                label[G[o]] = p
                joined += 1
        label = pieces(label)
        if not joined:
            break
    b, fit, bad, A, sizes, up_of = choose(label)
    return label, b, fit, bad, A, sizes, up_of, (fa, fb, edge, long)


# ===== Main =====
panels, colours, tray, tray_on_bed, panel_size, section, section_rest, section_trays = [], [], [], [], [], [], [], []
report = "switched off: turn cut_panels on in the merged landscape"
ghenv.Component.Message = "off"
if data is not None:
    d = data.Value if hasattr(data, "Value") else data
    V, Q, normal, mid, area, is_wall, cavity, second, walls = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "second", "walls")]
    z0, turn = d["z0"], d["to_world"]
    label, axis, fit, bad, A, sizes, up, (fa, fb, edge, long) = cut_standing(V, Q, normal, mid, area, is_wall, cavity, d["size"], np.array(d["panel"]), walls,
        max(bed_x_mm, bed_y_mm), min(bed_x_mm, bed_y_mm), bed_z_mm, max_lean_deg, min_panel_m2, slender_x, stack_trays, brim_mm, tip_deg, tongue_mm)
    n = len(A)
    order = np.argsort(label, kind="stable")
    panel = np.split(order, np.flatnonzero(np.diff(label[order])) + 1)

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
    palette = [(214, 122, 98), (236, 196, 120), (134, 170, 150), (110, 140, 180), (190, 160, 190), (225, 225, 215), (150, 150, 150), (90, 110, 110)]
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
        in_section = (along > -section_in_mm) & (along < section_out_mm) & (np.abs(p) < section_side_mm) & (centre[:, 2] > section_from_mm)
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
    sheets = A * 1e6 * (2 + np.where(waved, np.sqrt(1 + (2 * gap_ / wave_mm) ** 2), 1)) + np.where(broad > 110, 4, 2) * gap_ * high
    sheets += 2 * tongue_mm * (high + np.minimum(broad, sizes[:, 0]))  # tongues: two beads
    la, lb = label[fa][apart], label[fb][apart]
    seam = long[apart] * (cavity[fa][apart] + cavity[fb][apart]) / 2
    shared = axis[la] == axis[lb]
    # half a shared wall for each of the two; a whole one each where the build directions differ
    sheets += np.bincount(la, seam * np.where(shared, 0.5, 1.0), n) + np.bincount(lb, seam * np.where(shared, 0.5, 1.0), n)
    kg = (sheets * BEAD + 3 * LAYER * sizes[:, 0] * deep + LAYER * brim_mm * 2 * (sizes[:, 0] + deep)) * KG
    hours = kg / KG / (BEAD * LAYER) / 3600

    # ===== Report =====
    on_wall = np.bincount(label, is_wall * area, n) / A > 0.5
    panel_size = [f"{x:.0f},{y:.0f},{z:.0f},{a:.4f},{s:.3f}" for (x, y, z), a, s in zip(sizes[:, :3], A, bad)]
    total = lambda pick: f"{kg[pick].sum():.0f} kg, {hours[pick].sum() / 20:.0f}-{hours[pick].sum() / 10:.0f} h"
    every = np.ones(n, bool)
    report = "\n".join([
        f"{n} standing trays ({(~on_wall).sum()} ceiling, {on_wall.sum()} wall), {A.sum():.1f} m2, {total(every)} | base {max(bed_x_mm, bed_y_mm):.0f} x {min(bed_x_mm, bed_y_mm):.0f}, up to {bed_z_mm:.0f} mm high",
        f"trays: median {np.median(sizes[:, 0]):.0f} x {np.median(sizes[:, 1]):.0f}, {np.median(sizes[:, 2]):.0f} mm high, highest {sizes[:, 2].max():.0f} mm; {(sizes[:, 2] > 200).sum()} over 200 mm",
        f"{(~fit).sum()} do not fit or are not stable (base with {brim_mm:g} mm brim: short side at least height / {slender_x:g}, tips beyond {tip_deg:g} degrees) | {(A < min_panel_m2).sum()} smaller than {min_panel_m2:g} m2 | side walls shared: {seam[shared].sum() / seam.sum():.0%}",
        f"leaning over {max_lean_deg:.0f} degrees: {(bad * A).sum() / A.sum():.1%} of the face, in {(bad > 0.01).sum()} trays; {(bad > 0.05).sum()} trays with more than 5 %",
        f"infill: wave in {waved.sum()} trays ({A[waved].sum() / A.sum():.0%} of the face), parallel wall in {(~waved).sum()}",
        f"section at {section_wall}: {in_section.sum()} trays ({(in_section & on_wall).sum()} wall, {(in_section & ~on_wall).sum()} ceiling), {A[in_section].sum():.1f} m2, {total(in_section)}; {(in_section & (bad > 0.01)).sum()} lean somewhere",
        f"tray {one}: {sizes[one, :3].round().astype(int).tolist()} mm, {kg[one]:.2f} kg, {bad[one]:.1%} leaning, {'closed solid' if tray.IsClosed else 'NOT closed'}"])
    ghenv.Component.Message = f"{n} standing trays"
