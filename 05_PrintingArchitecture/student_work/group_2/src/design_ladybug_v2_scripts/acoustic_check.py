# Archived from design_ladybug_v2.gh on 2026-12-24, component 'acoustic_check' (b2dc39e1-b998-4045-89c3-97c925344c7c)
"""
ACOUSTIC CHECK (Stage 4). With run on, calls src/acoustics_pra.py with the mas26_t1 Python (pyroomacoustics) on the
job that acoustic_spaces wrote, then reads data/acoustic_results.json. With run off it only reads that file, so the
last results stay visible; they are marked STALE when the job (room, materials, partitions) has changed since.
Compares pyroomacoustics' own Sabine / Eyring with the Grasshopper values and reports the simulated T30, C50, D50
per octave band (mean of the receivers). Keep the outputs: report, t30, c50, d50.
"""
import os
import json
import hashlib
import subprocess
from ghpythonlib import treehelpers as th

out_file = os.path.join(os.path.dirname(job_file), "acoustic_results.json")
with open(job_file, "rb") as f:
    raw = f.read()
job = json.loads(raw.decode("utf-8"))
note = ""

# ===== Run pyroomacoustics in the conda environment (blocks Grasshopper for a few seconds) =====
if run:
    # an explicit environment: otherwise the child inherits Rhino's Python 3.9 paths and fails ("SRE module mismatch")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    proc = subprocess.run([python_exe, script, job_file, out_file], capture_output=True, text=True, timeout=900, env=env)
    note = proc.stdout.strip() if proc.returncode == 0 else f"FAILED: {proc.stderr.strip()[-600:]}"

# ===== Read the last results and compare =====
lines, t30, c50, d50 = [], [], [], []
if os.path.isfile(out_file):
    with open(out_file, encoding="utf-8") as f:
        res = json.load(f)
    fresh = res.get("job_md5") == hashlib.md5(raw).hexdigest()
    lines.append(f"pyroomacoustics {res['pyroomacoustics']} | results of {res.get('time', '?')} "
                 + ("(match the current job)" if fresh else "| STALE: the room or materials changed, run again") + (f" | {note}" if note else ""))
    bands = job["bands_hz"]
    nb = len(bands)
    for sj, sr in zip(job["spaces"], res["spaces"]):
        rec = sr["receivers"]
        t = [sum(r["t30"][b] for r in rec) / len(rec) for b in range(nb)]
        cl = [sum(r["c50"][b] for r in rec) / len(rec) for b in range(nb)]
        dd = [sum(r["d50"][b] for r in rec) / len(rec) for b in range(nb)]
        diff = max(abs(a - b) for a, b in zip(sj["eyring"], sr["pra_eyring"][:nb]))
        lines.append(f"{sj['name']} ({sr['seconds']} s, {len(rec)} receivers) | Grasshopper vs pyroomacoustics Eyring: max diff {diff:.4f} s")
        lines.append("    T30     " + " | ".join(f"{bands[b]}: {t[b]:4.2f}" for b in range(nb)) + " s")
        lines.append("    T30 / Eyring " + " | ".join(f"{t[b] / sj['eyring'][b]:4.2f}" for b in range(nb)))
        lines.append("    C50 dB  " + " | ".join(f"{cl[b]:5.1f}" for b in range(nb)) + f" | D50 % " + " | ".join(f"{d:3.0f}" for d in dd))
        t30.append(t)
        c50.append(cl)
        d50.append(dd)
else:
    lines.append("no results yet: switch run on once" + (f" | {note}" if note else ""))
report = "\n".join(lines)
t30, c50, d50 = th.list_to_tree(t30), th.list_to_tree(c50), th.list_to_tree(d50)
ghenv.Component.Message = "running done" if run else "reading last results"
