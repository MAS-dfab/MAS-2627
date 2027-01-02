"""
PRINTABILITY (Stage 9, first pass, off the canvas). Checks every tray of one option on the 53 mm surface.
Runs in the conda environment mas26_t1:

    python printability.py <folder with o2_*.npz, walls2.pkl> <option>

  lean     angle of every face from the build direction of its tray; over 30 degrees it needs supports
  depth    room for face, infill and back: three beads of 3 mm and two gaps of one bead
  fit      trays over the bed, the height or the height their base can carry, and by how much
  slivers  trays under 0.005 m2 (about 70 x 70 mm)
  folds    angle between neighbouring faces of one tray; the nozzle has to turn round it
"""

import pickle
import sys

import numpy as np

from tray_cut import cut_standing
from tray_details import CUT

BEAD = 3
THIN = 5 * BEAD
SLIVER = 0.005
SHARP = 60  # degrees between two faces

if __name__ == "__main__":
    source, option = sys.argv[1:3]
    d = dict(np.load(f"{source}/o2_{option}.npz"))
    with open(f"{source}/walls2.pkl", "rb") as f:
        walls = pickle.load(f)
    surface = [d[k] for k in ("V", "Q", "normal", "mid", "area", "is_wall", "cavity", "size", "panel")]
    label, axis, fit, bad, A, sizes, up, (fa, fb, edge, long) = cut_standing(*surface, walls, **CUT)
    area, normal, n = d["area"], d["normal"], len(A)

    lean = np.degrees(np.arcsin(np.clip(np.abs((normal * up[label]).sum(axis=1)), 0, 1)))
    shares = [f"over {limit}: {area[lean > limit].sum() / area.sum():.2%}" for limit in (30, 35, 40, 45)]
    over = np.bincount(label, (lean > 30) * area, n)
    worst = np.sort(over)[::-1].cumsum() / over.sum()
    thin = d["cavity"] < THIN
    bed = np.array([CUT["bed_long"], CUT["bed_short"], CUT["bed_up"]]) - np.array([2, 2, 0]) * CUT["brim"]
    flat, tall = (sizes[:, :2] / bed[:2]).max(axis=1), sizes[:, 2] / bed[2]
    base = sizes[:, 2] / sizes[:, 3]
    inside = label[fa] == label[fb]
    fold = np.degrees(np.arccos(np.clip((normal[fa[inside]] * normal[fb[inside]]).sum(axis=1), -1, 1)))

    print(f"{option}: {n} trays, {area.sum():.0f} m2")
    print("   lean, share of the face", " | ".join(shares))
    print(
        f"   half of the leaning face is in {(worst < 0.5).sum() + 1} trays; {(over / A > 0.05).sum()} trays over 5 %"
    )
    print(
        f"   depth under {THIN} mm: {area[thin].sum() / area.sum():.2%} of the face, {len(np.unique(label[thin]))} trays"
    )
    print(f"   {(~fit).sum()} do not fit: bed {(flat > 1.0005).sum()}, height {(tall > 1.0005).sum()}, ", end="")
    print(f"base {(base > 1.0005).sum()} (of these {(base > 5).sum()} tip over: the weight is not above the base)")
    print(f"   slivers: {(A < SLIVER).sum()} trays, {A[A < SLIVER].sum():.2f} m2")
    print(f"   folds over {SHARP} degrees: {(fold > SHARP).sum()} of {len(fold)}, sharpest {fold.max():.0f} degrees")
