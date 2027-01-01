# Stage 8b study, off the canvas (2026-12-30): cuts the merged landscape into standing trays. To go into landscape_panels.
# ===== Cut for standing trays ===== (needs V, Q, normal, mid, area, is_wall, cavity, size, panel, walls, bed, limits)
def cut_standing(V, Q, normal, mid, area, is_wall, cavity, size, panel, walls, bed_long, bed_short, bed_up, max_lean, min_m2, refine=True):
    F = len(Q)
    corners = V[Q]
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
        """For every tray and build direction: size (long, short, up), share of its face that leans too much."""
        n = label.max() + 1
        A = np.bincount(label, area, n)
        N = np.stack([np.bincount(label, normal[:, k] * area, n) for k in range(3)], axis=1)
        cav = np.bincount(label, cavity * area, n) / A
        B = builds(N)
        sizes, share = np.zeros((n, 9, 3)), np.zeros((n, 9))
        for k in range(9):
            up = B[:, k]
            d = N - up * (N * up).sum(axis=1)[:, None]
            d = np.where(np.linalg.norm(d, axis=1)[:, None] > 1e-9, d, np.roll(up, 1, axis=1))
            d = d / np.linalg.norm(d, axis=1)[:, None]
            ext = []
            for v in (np.cross(d, up), d, np.broadcast_to(np.eye(3)[k // 3], d.shape)):
                h = np.einsum("fci,fi->fc", corners, v[label])
                lo, hi = np.full(n, 1e12), np.full(n, -1e12)
                np.minimum.at(lo, label, h.min(axis=1))
                np.maximum.at(hi, label, h.max(axis=1))
                ext.append(hi - lo)
            w, dp = ext[0], ext[1] + cav + 6
            # the ends are cut square to the build direction, so the height is the grid length along the slope
            sizes[:, k] = np.stack([np.maximum(w, dp), np.minimum(w, dp), ext[2] / np.maximum(up[:, k // 3], 0.7)], axis=1)
            share[:, k] = np.bincount(label, (np.abs((normal * up[label]).sum(axis=1)) > np.sin(np.radians(max_lean))) * area, n) / A
        return A, sizes, share, B

    bed = np.array([bed_long, bed_short, bed_up])

    def choose(label):
        """Build axis per tray: the least leaning face among the axes that fit, else among all."""
        A, sizes, share, B = measure(label)
        over = np.maximum(sizes / bed - 1.0005, 0).max(axis=2)
        score = np.round(share, 3) + 10 * (over > 0) + np.arange(9) * 1e-4
        b = score.argmin(axis=1)
        r = np.arange(len(b))
        return b // 3, over[r, b] <= 0, share[r, b], A, sizes[r, b], B[r, b]

    def small_measure(sub, num):
        nonlocal corners, normal, area, cavity
        keep = corners, normal, area, cavity
        corners, normal, area, cavity = corners[sub], normal[sub], area[sub], cavity[sub]
        A, sizes, share, B = measure(num)
        corners, normal, area, cavity = keep
        ok = (sizes <= bed * 1.0005).all(axis=2)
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
                cut = halve(faces, up if sizes[k, 2] > bed[2] else wide)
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
        pick = np.full(F, -1)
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
    b, fit, bad, A, sizes, up_of = choose(label)
    return label, b, fit, bad, A, sizes, up_of, (fa, fb, edge, long)


