"""
Acoustic check with pyroomacoustics (Stage 4 of design_ladybug_v2). Runs in the conda environment mas26_t1
(Python 3.12), not inside Rhino: Grasshopper writes data/acoustic_job.json, calls this script, and reads the results.

    python acoustics_pra.py <job.json> <results.json>

For every space in the job: an extruded room (plan polygon x height), one material per wall segment plus floor and
ceiling (energy absorption per octave band), a hybrid simulation (image sources up to max_order + ray tracing),
then per octave band: T30, T20, C50 and D50 at every receiver, and pyroomacoustics' own Sabine / Eyring
so the Grasshopper formulas can be compared number for number. With compas_acoustics installed, every receiver
also gets an "iso" block from compas_acoustics.Analyser (ISO 3382-1 parameters and STI, IEC 60268-16).
"""
import sys
import json
import time
import hashlib
import warnings
import numpy as np
import pyroomacoustics as pra

try:  # ISO 3382-1 / IEC 60268-16 analysis (EDT, T20, T30, C50, C80, D50, Ts, STI); reproduces the published BRAS CR2 values
    import compas_acoustics as ca
except ImportError:
    ca = None


def material(alpha, bands, scattering):
    return pra.Material(energy_absorption={"coeffs": list(alpha), "center_freqs": list(bands)}, scattering=scattering)


def theory_per_band(room, formula):
    """Sabine / Eyring per octave band from the room's walls (the per-band form of pyroomacoustics 0.11;
    0.10.x, which compas_acoustics needs, only returns one broadband value)."""
    # written out here: pyroomacoustics 0.10.1's rt60_eyring adds the air term with the wrong sign (+4mV), fixed in 0.11
    k = 24 * np.log(10) / room.c
    if formula == "eyring":
        def fn(S, V, a, m, c):
            return -k * V / (S * np.log(1 - a) - 4 * m * V)
    else:
        def fn(S, V, a, m, c):
            return k * V / (a * S + 4 * m * V)
    S = sum(w.area() for w in room.walls)
    nb = len(room.walls[0].absorption)
    out = []
    for i in range(nb):
        a_avg = sum(w.area() * w.absorption[i if len(w.absorption) > 1 else 0] for w in room.walls) / S
        m = 0.0 if room.air_absorption is None else float(room.air_absorption[i])
        out.append(float(fn(S, room.volume, a_avg, m, room.c)))
    return out


def clarity(h, fs, ms=50):
    """C50 (dB) and D50 (%) from an impulse response, counted from the direct sound (the largest peak)."""
    e = h.astype(float) ** 2
    n0 = int(np.argmax(np.abs(h)))
    n50 = n0 + int(ms / 1000 * fs)
    early, late = e[n0:n50].sum(), e[n50:].sum()
    c50 = 10 * np.log10(early / late) if late > 0 else float("inf")
    return float(c50), float(100 * early / (early + late))


def run_space(sp, job):
    t0 = time.time()
    fs, bands, sc = job["fs"], job["bands_hz"], job["scattering"]
    corners = np.array(sp["corners"], dtype=float)  # 2 x N, counter-clockwise, metres
    walls = [material(a, bands, sc) for a in sp["walls_alpha"]]
    room = pra.Room.from_corners(corners, fs=fs, max_order=job["max_order"], materials=walls, ray_tracing=True,
                                 air_absorption=True, temperature=job["temperature_c"], humidity=job["humidity_pct"])
    room.extrude(sp["height"], materials={"floor": material(sp["floor_alpha"], bands, sc),
                                          "ceiling": material(sp["ceiling_alpha"], bands, sc)})
    room.set_ray_tracing(n_rays=job["n_rays"], receiver_radius=job["receiver_radius"], energy_thres=1e-7)
    room.add_source(sp["source"])
    room.add_microphone_array(np.array(sp["receivers"], dtype=float).T)
    room.compute_rir()

    centers = [float(f) for f in room.octave_bands.centers]
    out = {"name": sp["name"], "band_centers": centers,
           "pra_sabine": theory_per_band(room, "sabine"),
           "pra_eyring": theory_per_band(room, "eyring"),
           "receivers": []}
    for m in range(len(sp["receivers"])):
        h = np.asarray(room.rir[m][0])
        per_band = room.octave_bands.analysis(h)  # samples x bands
        rec = {"t30": [], "t20": [], "c50": [], "d50": []}
        for b in range(per_band.shape[1]):
            hb = per_band[:, b]
            rec["t30"].append(float(pra.experimental.measure_rt60(hb, fs, decay_db=30)))
            rec["t20"].append(float(pra.experimental.measure_rt60(hb, fs, decay_db=20)))
            c50, d50 = clarity(hb, fs)
            rec["c50"].append(c50)
            rec["d50"].append(d50)
        rec["broadband_c50"], rec["broadband_d50"] = clarity(h, fs)
        if ca is not None:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                an = ca.Analyser(h.astype(float))
                an.sampling_rate = int(fs)
                res = an.analyse()
            nb = len(job["bands_hz"])
            rec["iso"] = {k: [None if v is None or v != v else float(v) for v in res[k][:nb]] for k in ("EDT", "T20", "T30", "C50", "C80", "D50", "Ts", "STI")}
            rec["iso"]["STI_overall"] = float(res["STI_overall"])
            rec["iso"]["freqs"] = [float(f) for f in res["freqs"][:nb]]
        out["receivers"].append(rec)
    out["seconds"] = round(time.time() - t0, 1)
    return out


if __name__ == "__main__":
    job_path, out_path = sys.argv[1], sys.argv[2]
    with open(job_path, "rb") as f:
        raw = f.read()
    job = json.loads(raw.decode("utf-8"))
    # the job's fingerprint lets Grasshopper tell whether these results still belong to the current room
    results = {"pyroomacoustics": pra.__version__, "job": job_path, "job_md5": hashlib.md5(raw).hexdigest(),
               "time": time.strftime("%d %b %H:%M"), "spaces": []}
    for sp in job["spaces"]:
        results["spaces"].append(run_space(sp, job))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    print(f"done: {len(results['spaces'])} spaces, {sum(s['seconds'] for s in results['spaces'])} s")
