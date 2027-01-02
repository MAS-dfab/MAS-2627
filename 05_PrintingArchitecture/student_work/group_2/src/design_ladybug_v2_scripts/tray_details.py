"""
TRAY DETAILS (towards Stage 10, off the canvas). Bolts and infill of every tray, for one option of the design.
Runs in the conda environment mas26_t1:

    python tray_details.py <folder with o2_*.npz (the surface), walls2.pkl> <output folder> <option>

Bolts (rules of Stage 8d-1): two M4 bolts per joint of 90 mm or longer, one in shorter ones, only where a screwdriver
reaches from the room. Every tray needs 3 bolts to 2 neighbours: where that fails, further bolts are added in the joints
it has, down to very short ones. What still fails is listed.
Joints: side or end tongue between trays built in the same direction, otherwise a loose printed strip.
Infill (Stage 8d-2): a wave in nearly flat trays, elsewhere a wall parallel to the face; one channel per bolt of the tray.
Writes <option>_bolts.csv, <option>_trays.csv and a picture of the corner section.
"""

import os
import pickle
import sys

import matplotlib
import numpy as np
from scipy.spatial import cKDTree

from tray_cut import cut_standing

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

TWO_FROM, SHORTEST, SPARE = 90, 50, 25  # mm: joint length for two bolts, for one, for a repair
APART = 40  # mm between two bolts
FLAT_FROM = 0.9  # as on the canvas
CUT = dict(
    bed_long=420, bed_short=297, bed_up=360, max_lean=30, min_m2=0.02, slender=3, stack=True, brim=12, tip=10, tongue=36
)
NEED_BOLTS, NEED_NEIGHBOURS = 3, 2
KINDS = ("side tongue", "end tongue", "loose strip")


# ===== Joints between trays =====
def reachable(M, N, points, normals):
    """True where a screwdriver (15 mm around its axis) gets to a point straight from the room: its path, 180 mm long,
    does not come near any face (M, N: centres and normals of the faces, about 53 mm wide)."""
    tree, free = cKDTree(M), np.ones(len(points), bool)
    for height in range(20, 181, 10):
        tip = points + normals * height
        distance, near = tree.query(tip, k=8)
        above = ((tip[:, None] - M[near]) * N[near]).sum(axis=2)
        beside = np.sqrt(np.maximum(distance**2 - above**2, 0))
        free &= ~((np.abs(above) < 15) & (beside < 38)).any(axis=1)
    return free


def find_joints(d, label, axis, up):
    """Edges shared by two trays, grouped into joints; "free" = a screwdriver gets there from the room."""
    V, Q, N, M = d["V"], d["Q"], d["normal"], d["mid"]
    edges = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), axis=1)
    face = np.tile(np.arange(len(Q)), 4)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, face = edges[order], face[order]
    same = (edges[1:] == edges[:-1]).all(axis=1)
    fa, fb, edge = face[1:][same], face[:-1][same], edges[1:][same]
    apart = label[fa] != label[fb]
    fa, fb, edge = fa[apart], fb[apart], edge[apart]
    a, b = np.minimum(label[fa], label[fb]), np.maximum(label[fa], label[fb])

    vector, middle = V[edge[:, 1]] - V[edge[:, 0]], V[edge].mean(axis=1)
    normal = N[fa] + N[fb]
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    free = reachable(M, N, middle, normal)
    number, joint = np.unique(a * len(axis) + b, return_inverse=True)
    pair = np.stack([number // len(axis), number % len(axis)], axis=1)
    lengths = np.linalg.norm(vector, axis=1)
    length = np.bincount(joint, lengths)
    along = np.bincount(joint, np.abs((vector * up[a]).sum(axis=1))) / length
    kind = np.where(axis[pair[:, 0]] != axis[pair[:, 1]], 2, np.where(along > 0.5, 0, 1))
    order = np.argsort(joint, kind="stable")
    members = np.split(order, np.flatnonzero(np.diff(joint[order])) + 1)
    return dict(pair=pair, length=length, kind=kind, members=members, free=free, at=middle, normal=normal)


def place_bolts(joints):
    """The edges that carry a bolt, per joint."""
    at, chosen = joints["at"], []
    for members, length in zip(joints["members"], joints["length"]):
        spots = members[joints["free"][members]]
        if length < SHORTEST or not len(spots):
            chosen.append([])
            continue
        far = np.linalg.norm(at[spots][:, None] - at[spots][None], axis=2)
        i, j = np.unravel_index(far.argmax(), far.shape)
        if length >= TWO_FROM and far[i, j] >= APART:
            chosen.append([spots[i], spots[j]])
        else:
            centre = at[members].mean(axis=0)
            chosen.append([spots[np.linalg.norm(at[spots] - centre, axis=1).argmin()]])
    return chosen


def count(joints, chosen, n):
    """Bolts and bolted neighbours of every tray."""
    each = np.array([len(c) for c in chosen])
    first, second = joints["pair"].T
    bolts = np.bincount(first, each, n) + np.bincount(second, each, n)
    neighbours = np.bincount(first, each > 0, n) + np.bincount(second, each > 0, n)
    return bolts.astype(int), neighbours.astype(int)


def repair(joints, chosen, n):
    """Adds bolts to trays that have too few: first joints without a bolt, then the longest joints."""
    of_tray = [[] for _ in range(n)]
    for k, (a, b) in enumerate(joints["pair"].tolist()):
        of_tray[a].append(k)
        of_tray[b].append(k)
    added = 0
    for _ in range(4):
        bolts, neighbours = count(joints, chosen, n)
        weak = np.flatnonzero((bolts < NEED_BOLTS) | (neighbours < NEED_NEIGHBOURS))
        before = added
        for tray in weak.tolist():
            for k in sorted(of_tray[tray], key=lambda k: (len(chosen[k]) > 0, -joints["length"][k])):
                members = joints["members"][k]
                spots = members[joints["free"][members]]
                if joints["length"][k] < SPARE or not len(spots):
                    continue
                if chosen[k]:
                    at = joints["at"]
                    gap = np.linalg.norm(at[spots][:, None] - at[chosen[k]][None], axis=2).min(axis=1)
                    if gap.max() < APART:
                        continue
                    chosen[k].append(spots[gap.argmax()])
                else:
                    chosen[k].append(spots[len(spots) // 2])
                added += 1
                break
        if added == before:
            break
    return added


# ===== Infill =====
def infill(d, label, n):
    """True where the infill is a wave: trays whose face is nearly flat."""
    area = np.bincount(label, d["area"], n)
    total = np.stack([np.bincount(label, d["normal"][:, k] * d["area"], n) for k in range(3)], axis=1)
    return np.linalg.norm(total, axis=1) / area >= FLAT_FROM, area


# ===== Corner section =====
def corner_section(centre, walls):
    w = next(w for w in walls if w["name"] == "model")
    along = (centre[:, :2] - w["A"][:2]) @ w["u"][:2]
    across = (centre[:, :2] - w["A"][:2]) @ w["n"][:2]
    beyond = along - w["length"] if w["joined"][0] else -along
    return (np.abs(beyond) < 700) & (np.abs(across) < 800) & (centre[:, 2] > 1900)


def draw(path, title, d, label, waved, inside, points, normals):
    elev, azim = np.radians((-28, -60))
    to_eye = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    points = points[normals @ to_eye > 0.1]  # bolts on the side that is seen
    figure = plt.figure(figsize=(9.6, 7.2), dpi=100)
    ax = figure.add_subplot(projection="3d", computed_zorder=False)
    faces = np.flatnonzero(inside[label])
    light = 0.55 + 0.45 * np.abs(d["normal"][faces] @ np.array([0.4, 0.5, 0.77]))
    tone = np.where(waved[label[faces]][:, None], (0.55, 0.72, 0.88), (0.95, 0.72, 0.48)) * light[:, None]
    shift = 0.9 + 0.2 * np.random.default_rng(1).random(len(inside))  # tells neighbours apart
    colour = np.clip(tone * shift[label[faces]][:, None], 0, 1)
    corners = d["V"][d["Q"][faces]]
    ax.add_collection3d(Poly3DCollection(corners, facecolors=colour, edgecolors="none"))
    ax.scatter(*points.T, s=7, c="black", depthshade=False, zorder=5)
    low, high = corners.min(axis=(0, 1)), corners.max(axis=(0, 1))
    ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]), zlim=(low[2], high[2]), title=title)
    ax.set_box_aspect(high - low)
    ax.view_init(elev=-28, azim=-60)
    ax.set_axis_off()
    figure.tight_layout()
    figure.savefig(path)


if __name__ == "__main__":
    source, target, option = sys.argv[1:4]
    os.makedirs(target, exist_ok=True)
    d = dict(np.load(f"{source}/o2_{option}.npz"))
    with open(f"{source}/walls2.pkl", "rb") as f:
        walls = pickle.load(f)
    surface = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "size", "panel")]
    label, axis, fit, lean, A, sizes, up, _ = cut_standing(*surface, walls, **CUT)
    n = len(axis)

    joints = find_joints(d, label, axis, up)
    chosen = place_bolts(joints)
    weak_before = np.array(count(joints, chosen, n))
    added = repair(joints, chosen, n)
    bolts, neighbours = count(joints, chosen, n)
    waved, area = infill(d, label, n)
    centre = np.stack([np.bincount(label, d["mid"][:, k] * d["area"], n) for k in range(3)], axis=1) / area[:, None]
    inside = corner_section(centre, walls)
    weak = (bolts < NEED_BOLTS) | (neighbours < NEED_NEIGHBOURS)

    rows = [(k, e) for k, edges in enumerate(chosen) for e in edges]
    joint_of, edge_of = np.array(rows).T
    with open(f"{target}/{option}_bolts.csv", "w") as f:
        f.write("tray_a,tray_b,joint,x,y,z,nx,ny,nz\n")
        for k, e in rows:
            a, b = joints["pair"][k]
            place = (
                ",".join(f"{v:.1f}" for v in joints["at"][e]) + "," + ",".join(f"{v:.3f}" for v in joints["normal"][e])
            )
            f.write(f"{a},{b},{KINDS[joints['kind'][k]]},{place}\n")
    with open(f"{target}/{option}_trays.csv", "w") as f:
        f.write("tray,area_m2,infill,bolts,neighbours,meets_rule,corner_section\n")
        for i in range(n):
            f.write(f"{i},{area[i]:.4f},{'wave' if waved[i] else 'parallel'},{bolts[i]},{neighbours[i]},")
            f.write(f"{int(not weak[i])},{int(inside[i])}\n")

    was = ((weak_before[0] < NEED_BOLTS) | (weak_before[1] < NEED_NEIGHBOURS)).sum()
    each = np.array([len(c) for c in chosen])
    print(f"{option}: {n} trays, {len(rows)} bolts ({added} added by the rule), median {np.median(bolts):.0f} per tray")
    print(
        f"   {(~fit).sum()} do not fit or are not stable | leaning too much: {(lean * A).sum() / A.sum():.2%} of the face"
    )
    print(f"   infill: wave in {waved.sum()} trays ({area[waved].sum() / area.sum():.0%} of the face), else parallel")
    for i, name in enumerate(KINDS):
        mine = (joints["kind"] == i) & (each > 0)
        print(f"   {name}: {mine.sum()} joints, {each[mine].sum()} bolts")
    print(f"   rule of 3 bolts to 2 neighbours: fails in {was} trays before, {weak.sum()} after the repair")
    print(f"      of these {(weak & (area < 0.02)).sum()} under 0.02 m2, {(bolts[weak] == 0).sum()} without any bolt")
    both = inside[joints["pair"][joint_of]].all(axis=1)
    print(f"   corner section: {inside.sum()} trays, {both.sum()} bolts, {(weak & inside).sum()} trays fail the rule")
    title = f"{option}: {inside.sum()} trays, {both.sum()} bolts (blue: wave, orange: parallel wall)"
    at, normal = joints["at"][edge_of[both]], joints["normal"][edge_of[both]]
    draw(f"{target}/{option}_section.png", title, d, label, waved, inside, at, normal)
