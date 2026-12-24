# Archived from design_ladybug_v2.gh on 2026-12-24, component 'acoustic_iso' (ce980e1b-a8ba-4a00-9155-9108f677104b)
"""
ACOUSTIC ISO (Stage 4b). Reads the "iso" block that src/acoustics_pra.py writes per receiver when compas_acoustics is
installed (compas_acoustics.Analyser: ISO 3382-1 EDT, T20, T30, C50, C80, D50, Ts and STI after IEC 60268-16).
Mean of the receivers per space. It only reads data/acoustic_results.json; acoustic_check runs the simulation.
check_report is only wired so this component updates after a run. Keep the outputs: report, sti, t30_iso.
"""
import os
import json
import hashlib
from ghpythonlib import treehelpers as th

out_file = os.path.join(os.path.dirname(job_file), "acoustic_results.json")
lines, sti, t30_iso = [], [], []
if os.path.isfile(out_file):
    with open(out_file, encoding="utf-8") as f:
        res = json.load(f)
    with open(job_file, "rb") as f:
        fresh = res.get("job_md5") == hashlib.md5(f.read()).hexdigest()
    lines.append(f"pyroomacoustics {res['pyroomacoustics']} | {res.get('time', '?')} | " + ("current" if fresh else "STALE: run acoustic_check again"))
    for sp in res["spaces"]:
        iso = [r["iso"] for r in sp["receivers"] if "iso" in r]
        if not iso:
            lines.append(f"{sp['name']}: no iso values (compas_acoustics missing when it ran)")
            continue
        freqs = iso[0]["freqs"]

        def mean(key):
            return [sum(i[key][b] for i in iso if i[key][b] is not None) / max(1, sum(1 for i in iso if i[key][b] is not None)) for b in range(len(freqs))]

        s = sum(i["STI_overall"] for i in iso) / len(iso)
        rating = "excellent" if s > 0.75 else "good" if s > 0.6 else "fair" if s > 0.45 else "poor" if s > 0.3 else "bad"
        lines.append(f"{sp['name']} ({len(iso)} receivers) | STI {s:.2f} ({rating})")
        for key, unit in (("EDT", "s"), ("T30", "s"), ("C50", "dB"), ("C80", "dB"), ("D50", "%")):
            lines.append(f"    {key:4s} " + " | ".join(f"{int(f)}: {v:5.2f}" for f, v in zip(freqs, mean(key))) + f" {unit}")
        sti.append(s)
        t30_iso.append(mean("T30"))
else:
    lines.append("no results yet: run acoustic_check once")
report = "\n".join(lines)
t30_iso = th.list_to_tree(t30_iso)
ghenv.Component.Message = "ISO 3382 / STI"
