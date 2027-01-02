"""
CHECK MEETING ROOM (after Stage 8e, off the canvas). Why does the simulation miss the target of the meeting room?
Runs in the conda environment mas26_t1:

    python check_meeting_room.py <folder of the 8e acoustics> <results.json> [option ...]

Cases, for every option:
  as designed   the 8e job
  second wall   a second perforated wall on the walls of the room too
  furnished     carpet and six seated people, the surfaces as designed
Every octave band is simulated on its own: all bands get the absorption of the band that is read. The octave filters
overlap, so otherwise the slow decay of a neighbouring band can end up in the T30 of a band that decays fast.
"""

import copy
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from acoustics_pra import run_space
from panel_absorber import band_alpha

ROOM = "meeting"
CASES = ["as designed", "second wall", "furnished"]
READ_BANDS = [250, 500, 1000, 2000]
SCATTERING = [0.1, 0.5, 0.7]
HOLE, WALL, OPEN = 0.0013, 0.003, 0.02  # m, m, share
SOUND_SPEED = 343.0
CARPET = "carpet_6mm_closed_cell_foam"
PEOPLE, PERSON = 6, "audience_1_m2"  # 1 m2 each


# ===== Absorption =====
def second_wall_gain(faces, corners, bands):
    """Absorption of the room's wall faces with a second wall, divided by that with one wall (per band)."""
    x, y = faces["front"][:, 0], faces["front"][:, 1]
    (x0, x1), (y0, y1) = [(min(c) * 1000, max(c) * 1000) for c in corners]
    mine = faces["is_wall"] & (x > x0) & (x < x1) & (y > y0) & (y < y1)
    alpha, area = faces["alpha"][mine], faces["area"][mine]

    # the cavity was not saved: read it back from the absorption of the single wall
    depths = np.arange(10, 202, 2)
    tables = []
    for kind in ("hole", "double"):
        tables.append(
            np.array([[band_alpha(f, kind, HOLE, WALL, OPEN, d / 1000, SOUND_SPEED) for f in bands] for d in depths])
        )
    one, two = tables
    miss = np.abs(alpha[:, None, :] - one[None]).max(axis=2)
    at = miss.argmin(axis=1)
    print(f"  wall cavities {depths[at].min()}-{depths[at].max()} mm, largest misfit {miss.min(axis=1).max():.4f}")
    return (two[at] * area[:, None]).sum(axis=0) / (alpha * area[:, None]).sum(axis=0)


def room_cases(space, faces, bands, library):
    """The room as designed and its two variants."""
    gain = second_wall_gain(faces, space["corners"], bands)
    doubled = copy.deepcopy(space)
    for i, alpha in enumerate(space["walls_alpha"]):
        if alpha[bands.index(500)] > 0.1:  # a lined wall, not the glass
            doubled["walls_alpha"][i] = np.minimum(0.95, np.array(alpha) * gain).tolist()

    furnished = copy.deepcopy(space)
    corners = np.array(space["corners"])
    floor_m2 = np.ptp(corners[0]) * np.ptp(corners[1])
    carpet, person = [np.array(library[name]["alpha"]) for name in (CARPET, PERSON)]
    furnished["floor_alpha"] = ((carpet * (floor_m2 - PEOPLE) + person * PEOPLE) / floor_m2).tolist()
    return dict(zip(CASES, (space, doubled, furnished)))


# ===== Simulation =====
def simulate(task):
    """One case in one band; the readings are the mean of the receivers."""
    option, case, scattering, band, space, job = task
    space, job = copy.deepcopy(space), dict(job, scattering=scattering)
    i, n = job["bands_hz"].index(band), len(job["bands_hz"])
    for key in ("floor_alpha", "ceiling_alpha"):
        space[key] = [space[key][i]] * n
    space["walls_alpha"] = [[a[i]] * n for a in space["walls_alpha"]]
    out = run_space(space, job)
    t30 = float(np.mean([r["t30"][i] for r in out["receivers"]]))
    edt = float(np.mean([r["iso"]["EDT"][i] for r in out["receivers"]]))
    return dict(
        option=option,
        case=case,
        scattering=scattering,
        band=band,
        t30=t30,
        edt=edt,
        sabine=out["pra_sabine"][i],
        eyring=out["pra_eyring"][i],
        seconds=out["seconds"],
    )


def show(results, options):
    for option in options:
        for case in CASES:
            line = []
            for band in READ_BANDS:
                mine = [r for r in results if (r["option"], r["case"], r["band"]) == (option, case, band)]
                t30, edt = [[r[k] for r in mine] for k in ("t30", "edt")]
                line.append(
                    f"{band}: T30 {min(t30):.2f}-{max(t30):.2f} EDT {min(edt):.2f}-{max(edt):.2f} "
                    f"Sab {mine[0]['sabine']:.2f} Eyr {mine[0]['eyring']:.2f}"
                )
            print(f"{option:7s}{case:12s}", " | ".join(line))
    print("longest run", max(r["seconds"] for r in results), "s")


if __name__ == "__main__":
    folder, target = sys.argv[1:3]
    options = sys.argv[3:] or ["drops", "cells", "blades"]
    with open(os.path.join(HERE, "..", "..", "data", "acoustic_materials.json"), encoding="utf-8") as f:
        library = json.load(f)["materials"]
    tasks = []
    for option in options:
        print(option)
        with open(os.path.join(folder, f"job_{option}_0.5.json")) as f:
            job = json.load(f)
        space = next(s for s in job["spaces"] if s["name"] == ROOM)
        faces = np.load(os.path.join(folder, f"ac_{option}.npz"))
        for case, room in room_cases(space, faces, job["bands_hz"], library).items():
            tasks += [(option, case, s, b, room, job) for s in SCATTERING for b in READ_BANDS]
    with Pool(6) as pool:
        results = pool.map(simulate, tasks, chunksize=1)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    show(results, options)
