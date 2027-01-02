# Stage 8e full check, off the canvas (2027-01-01). First argument(s): see the last lines; paths point to ~/simulation/office_v2_8e_*.
"""Room acoustics jobs for the three options: ceiling absorption on the ceiling, lining on the wall it hangs on, free walls
added to the ceiling (they are not in the geometry), height reduced to the remaining volume."""

import sys, json, re, copy, numpy as np

H = sys.argv[1]
base = json.load(open("data/acoustic_job.json"))
base["n_rays"] = 20000


def within(c, x, y):
    odd = np.zeros(len(x), bool)
    for (ax, ay), (bx, by) in zip(c, c[1:] + c[:1]):
        if ay != by:
            odd ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return odd


SOL = {"drops": None, "cells": None, "blades": None}
for v in ("bare", "drops", "cells", "blades"):
    job = copy.deepcopy(base)
    if v != "bare":
        z = np.load(f"{H}/ac_{v}.npz")
        A = z["alpha"] * z["area"][:, None]
        f = z["front"]
        m = z["mid"]
        iw = z["is_wall"]
        for s in job["spaces"]:
            c = [(x * 1000, y * 1000) for x, y in zip(*s["corners"])]
            q = within(c, f[:, 0], f[:, 1])
            S_ = s["volume"] / s["height"]
            # volume behind the surface: height field of the ceiling faces (plan area x drop) and wall thickness
            nz = -z["normal"][:, 2] * z["area"]
            up = q & ~iw
            drop = (nz[up] * (3400 - m[up][:, 2]) / 1000).sum()
            near = np.full(len(m), -1)
            best = np.full(len(m), 450.0)
            e = list(zip(c, c[1:] + c[:1]))
            for k, (a, b) in enumerate(e):
                a, b = np.array(a), np.array(b)
                L = np.linalg.norm(b - a)
                u = (b - a) / L
                r = m[:, :2] - a
                t = r @ u
                d = np.abs(r @ np.array([-u[1], u[0]]))
                d = np.where((t > -50) & (t < L + 50), d, 1e9)
                hit = d < best
                best[hit] = d[hit]
                near[hit] = k
            walls_v = 0.0
            rest = np.zeros(6)
            for k, (a, b) in enumerate(e):
                w = q & iw & (near == k)
                L = np.linalg.norm(np.array(b) - np.array(a)) / 1000
                if z["area"][w].sum() > 0.5 * L * s["height"]:
                    s["walls_alpha"][k] = np.minimum(0.95, A[w].sum(0) / (L * s["height"])).tolist()
                    walls_v += (best[w] * z["area"][w]).sum() / 1000 * 0.8
                else:
                    rest += A[w].sum(0)
            rest += A[q & iw & (near < 0)].sum(0)
            s["ceiling_alpha"] = np.minimum(0.97, (A[up].sum(0) + rest) / S_).tolist()
            V = s["volume"] - drop - walls_v
            s["height"] = V / S_
            print(
                v,
                s["name"][:12],
                f"ceiling drop {drop:.1f} m3, lining {walls_v:.1f} m3, height {s['height']:.2f} | ceiling alpha",
                np.round(s["ceiling_alpha"], 2)[2:5],
            )
    for sc in (0.1, 0.5, 0.7):
        job["scattering"] = sc
        json.dump(job, open(f"{H}/job_{v}_{sc}.json", "w"))
