# Stage 8e full check, off the canvas (2027-01-01). First argument(s): see the last lines; paths point to ~/simulation/office_v2_8e_*.
import sys, os, glob, json, numpy as np
from honeybee_radiance_postprocess.results.annual_daylight import AnnualDaylight


def daylight(folder):
    rd = lambda m, g: np.loadtxt(f"{folder}/metrics/{m}/{g}")
    ext = {"da": "da", "udi": "udi", "udi_lower": "low", "udi_upper": "up"}
    D = {}
    for m in ("da", "udi", "udi_lower", "udi_upper"):
        for f in glob.glob(f"{folder}/metrics/{m}/dl_*"):
            D.setdefault(os.path.basename(f).split(".")[0][3:], {})[m] = np.atleast_1d(np.loadtxt(f))
    r = AnnualDaylight(folder + "/results")
    ase = r.annual_sunlight_exposure(direct_threshold=1000, occ_hours=250)
    hrs = ase[1] if len(ase) > 1 else None
    for i, g in enumerate(ase[-1] if isinstance(ase[-1], list) and isinstance(ase[-1][0], dict) else r.grids_info):
        D[g["full_id"][3:]]["ase"] = np.asarray(hrs[i])
    de = [k for k in D if "desk" in k]
    j = lambda m: np.concatenate([D[k][m] for k in de])
    a = j("ase")
    return {
        "sDA": 100 * np.mean(j("da") >= 50),
        "DA": j("da").mean(),
        "ASE": 100 * np.mean(a > 250),
        "UDI": j("udi").mean(),
        "dark": j("udi_lower").mean(),
        "bright": j("udi_upper").mean(),
        "kitchen DA": D["kitchen"]["da"].mean(),
        "model DA": D["model"]["da"].mean(),
        "meeting DA": D["meeting"]["da"].mean(),
    }


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p.split("simulation/")[-1][:28], {k: round(float(v), 1) for k, v in daylight(p).items()})
