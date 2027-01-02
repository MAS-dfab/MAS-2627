# Stage 8e full check, off the canvas (2027-01-01). First argument(s): see the last lines; paths point to ~/simulation/office_v2_8e_*.
import sys, glob, numpy as np

H = sys.argv[1]
occ = np.array([int(x) for x in open(H + "/sched.csv").read().split()])
for v in ("bare", "drops", "cells", "blades"):
    b = f"C:/Users/micha/simulation/office_v2_8e_{v}/gl/imageless_annual_glare"
    out = []
    sun = np.array(
        [float(x) for x in open(glob.glob(b + "/results/**/sun-up-hours.txt", recursive=True)[0]).read().split()]
    ).astype(int)
    for f in sorted(glob.glob(b + "/results/**/gl_*.dgp", recursive=True)):
        x = np.loadtxt(f, ndmin=2) if True else 0
        x = x.reshape(-1, len(sun))
        out.append((f.split("gl_")[-1][:-4], 100 * (x[0][occ[sun] > 0] > 0.35).sum() / occ.sum()))
    print(v, {k: round(float(p), 1) for k, p in out})
