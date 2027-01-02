"""
ASSEMBLY (Stage 10, off the canvas). Loads, bolt seats, rods and building order of all trays of one option.
Runs in the conda environment mas26_t1:

    python assembly.py <folder with o2_*.npz, walls2.pkl> <output folder> <option>

Loads: trays are rigid, a bolt is a ball joint with springs (it does not stop turning: the unfavourable assumption).
  Supports: M4 rods in the slab every 500 mm, anchors in plaster walls every 500 mm, free walls stand on the floor and
  are tied through. Own weight x 1.35. A tray gets a rod, an anchor or a tie of its own when it has no 3 bolts to 2
  neighbours, when it sags over 20 mm, or when it drops over 10 mm after one of its bolts fails;
  a second and third one where that is not enough. Also tried: one bolt or one rod fails.
Seats: two beads carry 75 N at 5 MPa (an assumption for PETG under long load), and the limit grows with thickness squared.
Order: a tray can go up when it has a rod, an anchor or the floor, or two bolts to trays that hang already. The earlier
  tray carries the tongue, the later one covers it. An end tongue is only possible on the end printed last, so every tray
  gets the end that suits most of its bolts; the other end joints get a loose strip.
A design check with assumed stiffness, not a structural proof.
Writes <option>_supports.csv (tray, kind, place on the face), <option>_assembly.csv (tray, step, held by, top end) and <option>_seats.csv (bolt, force, beads).
"""

import heapq
import pickle
import sys

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from tray_cut import cut_standing
from tray_details import CUT, NEED_BOLTS, NEED_NEIGHBOURS, count, find_joints, place_bolts, repair

KG_M2 = 20  # of face, from the weight on the canvas
STIFF, SIDEWAYS = 300.0, 500.0  # N/mm of a bolt: along it, across it
SPACING = 500  # mm between rods and between anchors
SAG, DROP = 20, 10  # mm
SEAT = {2: 75, 3: 169, 4: 300}  # beads: N


# ===== Supports =====
def spread(points):
    """One point per square of the spacing."""
    return np.unique(np.round(points / SPACING).astype(int), axis=0, return_index=True)[1]


def find_supports(d, label, walls, alone):
    """Faces that carry a rod, an anchor or stand on the floor, and pairs of faces tied through a free wall.
    alone: supports of its own per tray, 0 to 3."""
    M, is_wall = d["mid"], d["is_wall"]
    ceiling = np.flatnonzero(~is_wall)
    rods = ceiling[spread(M[ceiling][:, :2])]
    nearest, wall, side = np.full(len(M), 1e9), np.full(len(M), -1), np.zeros(len(M))
    for k, w in enumerate(walls):
        along, across = [(M[:, 0] - w["A"][0]) * w[a][0] + (M[:, 1] - w["A"][1]) * w[a][1] for a in ("u", "n")]
        away = np.hypot(across, np.maximum(0, np.maximum(-along, along - w["length"])))
        mine = is_wall & (away < nearest)
        nearest[mine], wall[mine], side[mine] = away[mine], k, np.sign(across[mine])
    plaster = np.array([w["plain"] != "screens" or w["name"] == "booth_divider" for w in walls])

    def through(faces):
        """The face on the other side of the free wall, for every face."""
        out = []
        for a in faces:
            other = np.flatnonzero((wall == wall[a]) & (side == -side[a]))
            distance = np.linalg.norm(M[other] - M[a], axis=1)
            if len(other) and distance.min() < 600:
                out.append((a, other[distance.argmin()]))
        return out

    anchors, ties = [], []
    for k, w in enumerate(walls):
        for s in (1, -1) if plaster[k] else (1,):
            faces = np.flatnonzero((wall == k) & (side == s))
            if len(faces):
                along = (M[faces][:, :2] - w["A"]) @ w["u"]
                picked = faces[spread(np.stack([along, M[faces][:, 2]], axis=1))].tolist()
                anchors, ties = (anchors + picked, ties) if plaster[k] else (anchors, ties + through(picked))
    largest = np.lexsort((d["area"], label))[np.cumsum(np.bincount(label)) - 1]  # the largest face of every tray
    own = largest[alone > 0].tolist()
    for tray in np.flatnonzero(alone > 1):
        faces, first = np.flatnonzero(label == tray), M[largest[tray]]
        away = M[faces] - first
        second = np.linalg.norm(away, axis=1).argmax()  # as far from the first as the tray allows
        own.append(faces[second])
        if alone[tray] > 2:  # the third as far from the line between them
            line = away[second] / max(np.linalg.norm(away[second]), 1e-9)
            own.append(faces[np.linalg.norm(np.cross(away, line), axis=1).argmax()])
    own = np.array(own, int)
    behind = np.zeros(len(own), bool)
    behind[is_wall[own]] = plaster[wall[own[is_wall[own]]]]
    rods = np.r_[rods, own[~is_wall[own]]]
    anchors += own[behind].tolist()
    ties += through(own[is_wall[own] & ~behind])
    floor = np.flatnonzero(is_wall & (M[:, 2] < 110))
    floor = floor[np.unique(label[floor], return_index=True)[1]]
    return rods, np.array(anchors, int), floor, np.array(ties, int).reshape(-1, 2)


# ===== Loads =====
def springs(along, across, direction):
    return across * np.eye(3) + (along - across) * direction[:, :, None] * direction[:, None, :]


def arms(points, centre):
    """Movement of a point of a tray from the six movements of the tray (rotations in 1/100 rad)."""
    x, y, z = (points - centre).T / 100
    out = np.zeros((len(x), 3, 6))
    out[:, [0, 1, 2], [0, 1, 2]] = 1
    out[:, 0, 4], out[:, 0, 5] = z, -y
    out[:, 1, 3], out[:, 1, 5] = -z, x
    out[:, 2, 3], out[:, 2, 4] = y, -x
    return out


def nested(pairs, centre):
    """Numbering that keeps the solution sparse: halve the trays by position, those on the cut come last."""
    near = [[] for _ in centre]
    for a, b in pairs.tolist():
        near[a].append(b)
        near[b].append(a)

    def go(ids):
        if len(ids) < 40:
            return ids.tolist()
        v = centre[ids][:, np.ptp(centre[ids], axis=0).argmax()]
        half = v <= np.median(v)
        left, right = set(ids[half].tolist()), ids[~half]
        cut = np.array([any(q in left for q in near[i]) for i in right.tolist()], bool)
        if not len(right) or cut.all():
            return ids.tolist()
        return go(ids[half]) + go(right[~cut]) + right[cut].tolist()

    return np.array(go(np.arange(len(centre))))


def solve(points, a, b, k, centre, kg):
    """Forces in all connections (b = -1: to the building), movement of the trays, and what a failure does."""
    n, m = len(centre), len(points)
    Ja, Jb = arms(points, centre[a]), -arms(points, centre[b])
    Jb[b < 0] = 0
    column = np.concatenate([a[:, None] * 6 + np.arange(6), np.maximum(b, 0)[:, None] * 6 + np.arange(6)], axis=1)
    place = (np.repeat(np.arange(m * 3), 12), np.repeat(column[:, None], 3, axis=1).ravel())
    J = sp.csr_matrix((np.concatenate([Ja, Jb], axis=2).ravel(), place), shape=(m * 3, n * 6))
    K = J.T @ sp.bsr_matrix((k, np.arange(m), np.arange(m + 1))).tocsr() @ J + 1e-3 * sp.eye(n * 6)
    order = (nested(np.stack([a, b], axis=1)[b >= 0], centre)[:, None] * 6 + np.arange(6)).ravel()
    options = dict(SymmetricMode=True)
    factor = splu(K.tocsc()[order][:, order], permc_spec="NATURAL", options=options, diag_pivot_thresh=0.0)

    def moves(load):
        x = np.zeros_like(load)
        x[order] = factor.solve(load[order])
        return x

    def forces(u):
        return np.linalg.norm(np.einsum("eij,ej->ei", k, (J @ u).reshape(-1, 3)), axis=1)

    load = np.zeros(n * 6)
    load[2::6] = -kg * 9.81 * 1.35
    u = moves(load)
    F = forces(u)

    def without(e):
        """Largest force and extra sag after connection e fails; None: a tray comes loose."""
        Je = J[3 * e : 3 * e + 3].toarray().T
        X = np.stack([moves(c) for c in Je.T], axis=1)
        C = np.linalg.inv(k[e]) - Je.T @ X
        if np.linalg.cond(C) > 1e10:
            return None
        u2 = u + X @ np.linalg.solve(C, Je.T @ u)
        F2 = forces(u2)
        F2[e] = 0
        raised = F2 > F * 1.05
        return F2[raised].max() if raised.any() else 0, np.abs(u2 - u)[2::6].max()

    return F, -u[2::6], without


# ===== Building order =====
def building_order(centre, pair, bolts, held):
    """Step of every tray. Trays that never get two bolts to placed ones come last (step -1)."""
    n = len(centre)
    near = [[] for _ in range(n)]
    for (a, b), number in zip(pair.tolist(), bolts.tolist()):
        if number:
            near[a].append((b, number))
            near[b].append((a, number))
    # from one end of the room to the other
    sweep = np.round(centre[:, 0] / SPACING) * 1e4 + centre[:, 1]
    step, got = np.full(n, -1), np.zeros(n, int)
    ready = [(sweep[i], i) for i in np.flatnonzero(held)]
    heapq.heapify(ready)
    placed = 0
    while ready:
        _, i = heapq.heappop(ready)
        if step[i] >= 0:
            continue
        step[i] = placed
        placed += 1
        for j, number in near[i]:
            got[j] += number
            if step[j] < 0 and got[j] >= 2:
                heapq.heappush(ready, (sweep[j], j))
    return step


def tongues(joints, bolts, step, centre, up):
    """Top end of every tray (+1 / -1 along its build direction) and the end joints that need a loose strip instead."""
    a, b = joints["pair"].T
    end = (joints["kind"] == 1) & (bolts > 0) & (step[a] >= 0) & (step[b] >= 0)
    earlier, later = np.where(step[a] < step[b], a, b), np.where(step[a] < step[b], b, a)
    towards = np.sign(((centre[later] - centre[earlier]) * up[earlier]).sum(axis=1))
    vote = np.bincount(earlier[end], (towards * bolts)[end], len(step))
    top = np.where(vote < 0, -1, 1)
    return top, end & (towards != top[earlier])


if __name__ == "__main__":
    source, target, option = sys.argv[1:4]
    d = dict(np.load(f"{source}/o2_{option}.npz"))
    with open(f"{source}/walls2.pkl", "rb") as f:
        walls = pickle.load(f)
    surface = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "size", "panel")]
    label, axis, fit, lean, A, sizes, up, _ = cut_standing(*surface, walls, **CUT)
    n = len(A)
    centre = np.stack([np.bincount(label, d["mid"][:, k] * d["area"], n) for k in range(3)], axis=1) / A[:, None]
    joints = find_joints(d, label, axis, up)
    chosen = place_bolts(joints)
    repair(joints, chosen, n)
    bolts = np.array([len(c) for c in chosen])
    joint_of = np.repeat(np.arange(len(bolts)), bolts)
    spot = np.array([e for c in chosen for e in c])
    number, neighbours = count(joints, chosen, n)
    alone = ((number < NEED_BOLTS) | (neighbours < NEED_NEIGHBOURS)).astype(int)
    M, N, pair = d["mid"], d["normal"], joints["pair"]
    bolt_trays = pair[joint_of]
    few = np.flatnonzero(number[bolt_trays].min(axis=1) <= 4)  # bolts of trays that have few
    random = np.random.default_rng(0)
    for again in range(6):
        rods, anchors, floor, ties = find_supports(d, label, walls, alone)
        down = np.tile([0, 0, 1.0], (len(rods), 1))
        groups = [  # points, tray a, tray b, springs
            (joints["at"][spot], *bolt_trays.T, springs(STIFF, SIDEWAYS, joints["normal"][spot])),
            (M[ties].mean(axis=1), *label[ties].T, springs(STIFF, SIDEWAYS, N[ties[:, 0]])),
            (M[rods], label[rods], np.full(len(rods), -1), springs(STIFF, 5.0, down)),
            (M[anchors], label[anchors], np.full(len(anchors), -1), springs(STIFF, SIDEWAYS, N[anchors])),
            (M[floor], label[floor], np.full(len(floor), -1), springs(STIFF, STIFF, N[floor])),
        ]
        kind = np.repeat(np.arange(5), [len(g[0]) for g in groups])
        F, sag, without = solve(*[np.concatenate([g[i] for g in groups]) for i in range(4)], centre, A * KG_M2)
        tried = {}
        for which in (0, 2):
            ids = np.flatnonzero(kind == which)
            pick = [ids[np.argsort(-F[ids])[:40]], random.choice(ids, 10)] + ([few] if which == 0 else [])
            tried[which] = {e: without(e) for e in np.unique(np.concatenate(pick)).tolist()}
        loose = [e for e, r in tried[0].items() if r is None or r[1] > DROP]
        more = sag > SAG
        for a, b in bolt_trays[loose]:  # the tray of the two that is held less
            more[a if number[a] + 3 * alone[a] <= number[b] + 3 * alone[b] else b] = True
        few = np.array(loose, int)  # the next round tries these again
        more &= alone < 3
        if not more.any():
            break
        alone += more
    Fb, Fr = F[kind == 0], F[kind == 2]
    beads = np.select([Fb <= limit for limit in SEAT.values()], list(SEAT), 0)

    print(
        f"{option}: {n} trays, {len(spot)} bolts, {len(rods)} rods, {len(anchors)} anchors, {len(ties)} ties,"
        f" {(alone > 0).sum()} trays held on their own, {(alone > 1).sum()} of them more than once"
    )
    print(
        f"   sag: median {np.median(sag):.1f}, 99 % {np.percentile(sag, 99):.1f} mm, over 20 mm {(sag > 20).sum()}"
        " trays"
    )
    print(
        f"   bolts: median {np.median(Fb):.0f}, 99 % {np.percentile(Fb, 99):.0f} N | rods: 99 %"
        f" {np.percentile(Fr, 99):.0f} N"
    )
    print("   seats:", ", ".join(f"{b} beads {(beads == b).sum()}" for b in SEAT), f"| over 300 N {(beads == 0).sum()}")
    for name, which in (("bolt", 0), ("rod", 2)):
        worst = np.array([r for r in tried[which].values() if r is not None])
        print(f"   one {name} fails ({len(tried[which])} tried): at most {worst[:, 0].max():.0f} N,", end=" ")
        print(f"{worst[:, 1].max():.1f} mm more sag, loose {len(tried[which]) - len(worst)} times")
    print(f"   {again + 1} rounds of adding supports")

    held = np.zeros(n, bool)
    held[label[np.concatenate([rods, anchors, floor])]] = True
    step = building_order(centre, pair, bolts, held)
    top, strip = tongues(joints, bolts, step, centre, up)
    ends = (joints["kind"] == 1) & (bolts > 0)
    print(
        f"   order: {(step >= 0).sum()} trays can go up, {held.sum()} on their own support; not placed"
        f" {(step < 0).sum()}"
    )
    print(f"   end joints that need a loose strip because of the order: {strip.sum()} of {ends.sum()}")

    with open(f"{target}/{option}_assembly.csv", "w") as f:
        f.write("tray,step,own_support,top_end\n")
        f.writelines(f"{i},{step[i]},{int(held[i])},{top[i]}\n" for i in range(n))
    with open(f"{target}/{option}_supports.csv", "w") as f:
        f.write("tray,kind,x,y,z\n")
        for name, faces in (("rod", rods), ("anchor", anchors), ("tie", ties.ravel())):
            f.writelines(f"{label[i]},{name}," + ",".join(f"{v:.1f}" for v in M[i]) + "\n" for i in faces)
    with open(f"{target}/{option}_seats.csv", "w") as f:
        f.write("bolt,tray_a,tray_b,force_n,beads\n")
        f.writelines(f"{i},{a},{b},{q:.0f},{s}\n" for i, ((a, b), q, s) in enumerate(zip(pair[joint_of], Fb, beads)))
