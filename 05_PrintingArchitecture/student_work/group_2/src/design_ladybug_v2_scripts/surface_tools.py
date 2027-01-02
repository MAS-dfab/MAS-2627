"""
SURFACE TOOLS. Shared by the landscape components: smooth steps, lookups, and a surface from a grid of distances.
"""

import math
import numpy as np


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def cosfall(r, r_in, r_out):
    """1 inside r_in, cosine down to 0 at r_out."""
    return 0.5 * (1 + np.cos(math.pi * np.clip((r - r_in) / (r_out - r_in), 0.0, 1.0)))


def smooth_min(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def sample(grid, i, j):
    """Bilinear value of a 2D array at fractional indices, held at its edges."""
    i, j = np.clip(i, 0, grid.shape[0] - 1), np.clip(j, 0, grid.shape[1] - 1)
    i0, j0 = np.minimum(i.astype(int), grid.shape[0] - 2), np.minimum(j.astype(int), grid.shape[1] - 2)
    a, b = i - i0, j - j0
    return (grid[i0, j0] * (1 - a) + grid[i0 + 1, j0] * a) * (1 - b) + (
        grid[i0, j0 + 1] * (1 - a) + grid[i0 + 1, j0 + 1] * a
    ) * b


def within(corners, x, y):
    odd = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        if ay != by:
            odd ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return odd


def surface_net(F):
    """Vertices (index coordinates) and quads of the surface F = 0; quads face the positive side."""
    pos = F > 0
    c8 = [
        pos[i : F.shape[0] - 1 + i, j : F.shape[1] - 1 + j, k : F.shape[2] - 1 + k]
        for i in (0, 1)
        for j in (0, 1)
        for k in (0, 1)
    ]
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
            at = lambda i, j: tuple(
                slice(o, F.shape[k] - 1 + o) if k in (p, q) else slice(None)
                for k, o in ((k, i if k == p else j) for k in range(3))
            )
            for one, two, three, four in (((0, 0), (1, 1), (0, 1), (1, 0)), ((0, 1), (1, 0), (0, 0), (1, 1))):
                bad = np.argwhere((F[at(*one)] > 0) & (F[at(*two)] > 0) & (F[at(*three)] <= 0) & (F[at(*four)] <= 0))
                for cell in bad:
                    spots = [
                        tuple(int(v) + (o[0] if k == p else o[1] if k == q else 0) for k, v in enumerate(cell))
                        for o in (one, two)
                    ]
                    F[min(spots, key=lambda c: F[c])] = -1.0
                    fixed += 1
        if not fixed:
            break
    return F
