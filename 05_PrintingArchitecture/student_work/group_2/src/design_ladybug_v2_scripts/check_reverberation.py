"""
CHECK REVERBERATION (corrects the T30 table of Stage 8e, off the canvas). Every space of the 8e jobs, every octave band
simulated on its own (see check_meeting_room). Runs in the conda environment mas26_t1:

    python check_reverberation.py <folder of the 8e acoustics> <results.json> [option ...]
"""

import json
import os
import sys
from multiprocessing import Pool

from check_meeting_room import SCATTERING, simulate

BANDS = [500, 1000, 2000]


def show(results):
    for option, space in dict.fromkeys((r["option"], r["case"]) for r in results):
        line = []
        for band in BANDS:
            mine = [r for r in results if (r["option"], r["case"], r["band"]) == (option, space, band)]
            t30, edt = [[r[k] for r in mine] for k in ("t30", "edt")]
            line.append(
                f"{band}: T30 {min(t30):.2f}-{max(t30):.2f} EDT {min(edt):.2f}-{max(edt):.2f} "
                f"Eyr {mine[0]['eyring']:.2f}"
            )
        print(f"{option:7s}{space[:12]:13s}", " | ".join(line))
    print("longest run", max(r["seconds"] for r in results), "s")


if __name__ == "__main__":
    folder, target = sys.argv[1:3]
    options = sys.argv[3:] or ["bare", "drops", "cells", "blades"]
    tasks = []
    for option in options:
        with open(os.path.join(folder, f"job_{option}_0.5.json")) as f:
            job = json.load(f)
        for space in job["spaces"]:
            tasks += [(option, space["name"], s, b, space, job) for s in SCATTERING for b in BANDS]
    with Pool(5) as pool:
        results = pool.map(simulate, tasks, chunksize=1)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    show(results)
