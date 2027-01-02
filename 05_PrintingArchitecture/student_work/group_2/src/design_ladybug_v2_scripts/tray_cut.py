"""
TRAY CUT (Stage 8b / 8c). Cuts the landscape into trays that are printed standing; the rules are in landscape_panels.
"""

import numpy as np

SMALLEST = 0.01  # m2, when a leaning tray is halved


def cut_standing(
    V,
    Q,
    normal,
    mid,
    area,
    is_wall,
    cavity,
    size,
    panel,
    walls,
    bed_long,
    bed_short,
    bed_up,
    max_lean,
    min_m2,
    slender,
    stack,
    brim,
    tip,
    tongue,
    hold=True,
    turn=True,
):
    F = len(Q)
    corners = V[Q]
    backs = corners - (normal * cavity[:, None])[:, None, :]
    lean = np.degrees(np.arcsin(np.clip(np.abs(normal), 0, 1))) > max_lean  # per face and build axis x, y, z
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
        """Build directions to try (n x K x 3): each grid axis, turned into the tray's slope by 0, half and all of it, and
        from there 15 degrees to either side."""
        n_ = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        out, c, s = [], np.cos(np.radians(15)), np.sin(np.radians(15))
        for b in range(3):
            flat = np.eye(3)[b] - n_ * n_[:, b : b + 1]
            size_ = np.linalg.norm(flat, axis=1)
            turned = size_[:, None] > 0.7  # at most 45 degrees
            flat = np.where(turned, flat / np.maximum(size_, 1e-9)[:, None], np.eye(3)[b])
            half = flat + np.eye(3)[b]
            aside = np.where(turned, np.cross(n_, flat), 0)
            aside = [
                (flat * c + q * aside * s) / np.linalg.norm(flat * c + q * aside * s, axis=1)[:, None] for q in (1, -1)
            ]
            out += [np.broadcast_to(np.eye(3)[b], flat.shape), half / np.linalg.norm(half, axis=1)[:, None], flat]
            out += aside if turn else []
        return np.stack(out, axis=1)

    K = 5 if turn else 3  # directions per grid axis

    def measure(label):
        """For every tray and build direction: size (long, short, up, stable height), share of its face that leans too much.
        Stable height: from the end that stands on the bed (the better of the two), face and back, with the brim around it.
        """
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
        sizes, share = np.zeros((n, 3 * K, 4)), np.zeros((n, 3 * K))
        for k in range(3 * K):
            up = B[:, k]
            d = N - up * (N * up).sum(axis=1)[:, None]
            d = np.where(np.linalg.norm(d, axis=1)[:, None] > 1e-9, d, np.roll(up, 1, axis=1))
            d = d / np.linalg.norm(d, axis=1)[:, None]
            ext = []
            for v in (np.cross(d, up), d, np.broadcast_to(np.eye(3)[k // K], d.shape)):
                w = v[lab]
                h = c_[:, :, 0] * w[:, :1] + c_[:, :, 1] * w[:, 1:2] + c_[:, :, 2] * w[:, 2:]
                ext.append(np.maximum.reduceat(h.max(axis=1), start) - np.minimum.reduceat(h.min(axis=1), start))
            stable, wide = np.zeros(n), np.cross(d, up)
            for rows, lab_m, start_m in on_end[k // K]:
                side, inside = np.full(n, 1e9), np.full(n, 1e9)
                for turn_ in np.radians(np.arange(0, 180, 22.5)):  # the base seen from 8 directions
                    v = np.cos(turn_) * wide + np.sin(turn_) * d
                    w = v[lab_m]
                    h = np.concatenate(
                        [
                            q[rows, :, 0] * w[:, :1] + q[rows, :, 1] * w[:, 1:2] + q[rows, :, 2] * w[:, 2:]
                            for q in (c_, b_)
                        ],
                        axis=1,
                    )
                    l_, h_, at = (
                        np.minimum.reduceat(h.min(axis=1), start_m),
                        np.maximum.reduceat(h.max(axis=1), start_m),
                        (centre * v).sum(axis=1),
                    )
                    side, inside = np.minimum(side, h_ - l_), np.minimum(inside, np.minimum(at - l_, h_ - at))
                stable = np.maximum(
                    stable,
                    np.minimum(
                        slender * (side + 2 * brim), 2 * np.maximum(inside + brim, 0.5) / np.tan(np.radians(tip))
                    ),
                )
            # with the joint: side tongue beside the tray, nut pocket behind it, end tongue on top of it
            w, dp = ext[0] + tongue, ext[1] + cav + 6 + (14 if tongue else 0)
            # the ends are cut square to the build direction, so the height is the grid length along the slope
            sizes[:, k] = np.stack(
                [np.maximum(w, dp), np.minimum(w, dp), ext[2] / np.maximum(up[:, k // K], 0.7) + tongue, stable], axis=1
            )
            share[:, k] = (
                np.add.reduceat((np.abs((n_ * up[lab]).sum(axis=1)) > np.sin(np.radians(max_lean))) * a_, start) / A
            )
        return A, sizes, share, B

    def too_much(sizes):
        """How far a tray is over the bed (less the brim), the height or the height its base can carry."""
        return np.maximum((sizes[..., :3] / bed).max(axis=-1), sizes[..., 2] / sizes[..., 3]) - 1.0005

    bed = np.array([bed_long - 2 * brim, bed_short - 2 * brim, bed_up])

    tag = np.random.default_rng(1).integers(1, 2**62, F, dtype=np.uint64)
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
            known["data"] = (
                [np.concatenate([a, b])[o] for a, b in zip(known["data"], new)]
                if len(known["sig"])
                else [b[o] for b in new]
            )
            known["sig"] = all_sig[o]
        at = np.searchsorted(known["sig"], sig)
        return [a[at] for a in known["data"]]

    def choose(label):
        """Build axis per tray: the least leaning face among the axes that fit, else among all."""
        A, sizes, share, B = measure_new(label)
        over = np.maximum(too_much(sizes), 0)
        score = np.round(share, 3) + 10 * (over > 0) + np.arange(3 * K) * 1e-4
        b = score.argmin(axis=1)
        r = np.arange(len(b))
        return b // K, over[r, b] <= 0, share[r, b], A, sizes[r, b], B[r, b]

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
    best, free = np.full(F, 1e12), np.zeros((F, 2), int)
    free[:] = (0, 1)
    for k, w in enumerate(walls):
        s, p = [(mid[:, 0] - w["A"][0]) * w[a][0] + (mid[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        away = np.hypot(p, np.maximum(0, np.maximum(-s, s - w["length"]))) + np.where(
            mid[:, 2] > w["height"] + 300, 1e6, 0
        )
        mine = is_wall & (away < best)
        best[mine] = away[mine]
        along = 1 if abs(w["u"][1]) > 0.7 else 0
        key[mine] = np.column_stack(
            [np.where(p >= 0, 2 * k + 1, 2 * k + 2), block[:, along], block[:, 2], np.zeros(F, int)]
        )[mine]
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
        for k in np.flatnonzero(~fit | ((bad > 0.02) & (A > 2.2 * min_m2))):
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

    def joints(label):
        """Neighbouring trays and the length of their joint."""
        la, lb = label[fa], label[fb]
        m = la != lb
        pair, where = np.unique(np.sort(np.stack([la[m], lb[m]], axis=1), axis=1), axis=0, return_inverse=True)
        return pair, np.bincount(where.reshape(-1), long[m])

    def join(label, pick, allow, rounds=4):
        """The picked trays join the neighbour that still fits and leans least, where allow(k, o, lean, areas, leans)."""
        for _ in range(rounds):
            b, fit, bad, A, sizes, up_of = choose(label)
            small = np.flatnonzero(pick(label, A))
            if not len(small):
                break
            pair, shared = joints(label)
            G, done, joined = groups(label), set(), 0
            new, near, tests = label.copy(), {}, {}
            for (p, q), l in zip(pair.tolist(), shared.tolist()):
                near.setdefault(p, []).append((q, l))
                near.setdefault(q, []).append((p, l))
            rest = [(k, o, l) for k in small.tolist() for o, l in near.get(k, [])]
            while rest:  # batches in which every tray appears once
                busy, batch, later = set(), [], []
                for c in rest:
                    if c[0] in busy or c[1] in busy:
                        later.append(c)
                        continue
                    batch.append(c)
                    busy |= {c[0], c[1]}
                sub = np.concatenate([np.concatenate([G[k], G[o]]) for k, o, l in batch])
                num = np.repeat(np.arange(len(batch)), [len(G[k]) + len(G[o]) for k, o, l in batch])
                for (k, o, l), ok, lean_ in zip(batch, *small_measure(sub, num)):
                    if ok and allow(k, o, lean_, A, bad):
                        tests.setdefault(k, []).append((round(float(lean_), 2), -l, o))
                rest = later
            for k in small[np.argsort(A[small])].tolist():
                for _lean, _l, o in sorted(tests.get(k, [])):
                    if k not in done and o not in done:
                        new[G[k]] = o
                        done |= {k, o}
                        joined += 1
            label = pieces(new)
            if not joined:
                break
        return label

    def weak(label, A):
        """Trays that do not fit or tip over, and trays whose joints are too few or too short for 3 bolts to 2 neighbours
        (two bolts from 90 mm, one from 50)."""
        pair, shared = joints(label)
        bolts, n = np.where(shared < 50, 0, np.where(shared < 90, 1, 2)), len(A)
        held = sum(np.bincount(pair[:, k], bolts, n) for k in (0, 1))
        by = sum(np.bincount(pair[:, k], bolts > 0, n) for k in (0, 1))
        return (held < 3) | (by < 2) | ~choose(label)[1]

    # small ones join a neighbour, where it does not lean more than before
    label = join(label, lambda label, A: A < min_m2, lambda k, o, lean_, A, bad: lean_ <= max(0.05, bad[o]))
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
        for q in np.argsort(
            -shared / np.maximum(sizes[pair[:, 0], 0], sizes[pair[:, 1], 0])
        ).tolist():  # best matching ends first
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
    # leaning trays are halved where both halves fit and lean less than half as much together
    for _ in range(4 if turn else 0):
        b, fit, bad, A, sizes, up_of = choose(label)
        G, tests = groups(label), []
        for k in np.flatnonzero((bad > 0.03) & (A > 2 * SMALLEST)):
            for d in directions(G[k], b[k]):
                cut = halve(G[k], d)
                if min(area[G[k][cut]].sum(), area[G[k][~cut]].sum()) >= SMALLEST:
                    tests += [(k, G[k][cut]), (k, G[k][~cut])]
        if not tests:
            break
        sub = np.concatenate([f for _k, f in tests])
        ok, lean_ = small_measure(sub, np.repeat(np.arange(len(tests)), [len(f) for _k, f in tests]))
        left = lean_ * np.array([area[f].sum() for _k, f in tests])
        best = {}
        for i in range(0, len(tests), 2):
            k, rest = tests[i][0], left[i] + left[i + 1]
            if ok[i] and ok[i + 1] and rest < min(0.5 * bad[k] * A[k], best.get(k, (1e9,))[0]):
                best[k] = (rest, tests[i][1])
        for i, (_rest, half) in enumerate(best.values()):
            label[half] = len(A) + i
        label = pieces(label)
        if not best:
            break
    # trays that tip over or cannot be bolted well enough join a neighbour wherever the two fit
    if hold:
        label = join(label, weak, lambda *_: True, rounds=6)
    b, fit, bad, A, sizes, up_of = choose(label)
    return label, b, fit, bad, A, sizes, up_of, (fa, fb, edge, long)
