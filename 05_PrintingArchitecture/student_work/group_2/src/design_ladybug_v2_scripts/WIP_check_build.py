# Stage 8e full check, off the canvas (2027-01-01). First argument(s): see the last lines; paths point to ~/simulation/office_v2_8e_*.
import sys, json, os, math

H = sys.argv[1]
from honeybee.model import Model
from honeybee.shademesh import ShadeMesh
from honeybee_radiance.modifier.material import Trans
from ladybug_geometry.geometry3d import Mesh3D, Point3D
import numpy as np


def stack(T, R, n):
    t, r = T, R
    for _ in range(n - 1):
        k = 1 - r * R
        t, r = t * T / k, r + t * t * R / k
    return t, r


def trans(n, name):
    t, r = stack(0.85, 0.09, n)
    s = 1 - 0.5**n
    td, ts = t * s, t * (1 - s)
    c = r + t
    print(f"{n} sheets: T {t:.3f} R {r:.3f} scattered {s:.0%} -> colour {c:.4f} trans {t/c:.4f} tspec {ts/t:.4f}")
    return Trans(name, c, c, c, 0, 0, t / c, ts / t)


old = json.load(open(os.path.expanduser("~/simulation/office_v2_petg/office_v2_petg.hbjson")))
print(
    "old model:",
    [
        {k: round(m[k], 4) for k in ("r_reflectance", "transmitted_diff", "transmitted_spec") if k in m}
        for m in old["properties"]["radiance"]["modifiers"]
        if m["type"] == "Trans"
    ],
)
trans(2, "check")
base = json.load(open(H + "/bare.hbjson"))
ID = {}
for v in ("drops", "cells", "blades"):
    m = Model.from_dict(base)
    m.identifier = m.display_name = "office_v2_8e_" + v

    def part(s):
        a, b = s.geometry.min, s.geometry.max
        return (abs(a.x - 12600) < 2 and abs(b.x - 12600) < 2 and a.y > 4390 and b.y < 9410) or (
            abs(a.x - 6300) < 2 and abs(b.x - 6300) < 2 and a.y > 1490 and b.y < 4510
        )

    out = [s for s in m.orphaned_shades if part(s)]
    m.remove_orphaned_shades() if False else None
    keep = [s for s in m.orphaned_shades if not part(s)]
    m._orphaned_shades = keep
    z = np.load(f"{H}/mesh_{v}.npz")
    V, Q = z["V"], z["Q"]
    u, i = np.unique(Q, return_inverse=True)
    i = i.reshape(-1, 4)
    tri = np.concatenate([i[:, [0, 1, 2]], i[:, [0, 2, 3]]])
    P = V[u]
    ar = np.linalg.norm(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]), axis=1) / 2
    tri = tri[ar > 1]
    sm = ShadeMesh("landscape", Mesh3D([Point3D(*p) for p in P.tolist()], [tuple(f) for f in tri.tolist()]))
    sm.properties.radiance.modifier = trans(3, "petg_3")
    m.add_shade_mesh(sm)
    json.dump(m.to_dict(), open(f"{H}/office_v2_8e_{v}.hbjson", "w"))
    print(v, "partitions removed", len(out), "shades", len(m.orphaned_shades), "triangles", len(tri))
base["identifier"] = base["display_name"] = "office_v2_8e_bare"
json.dump(base, open(H + "/office_v2_8e_bare.hbjson", "w"))
sc = json.load(open(H + "/sched.json"))
open(H + "/sched.csv", "w").write("\n".join(str(int(x)) for x in sc))
for v in ("drops", "cells", "blades", "bare"):
    c = {
        "model": f"{H}/office_v2_8e_{v}.hbjson",
        "wea": H + "/zurich.wea",
        "schedule": H + "/sched.csv",
        "radiance-parameters": "-ab 10 -ad 5000 -lw 2e-05 -dr 0",
        "min-sensor-count": 50,
    }
    json.dump(dict(c, **{"grid-filter": "dl_*"}), open(f"{H}/dl_{v}.json", "w"))
    json.dump(dict(c, **{"grid-filter": "gl_*", "min-sensor-count": 1}), open(f"{H}/gl_{v}.json", "w"))
