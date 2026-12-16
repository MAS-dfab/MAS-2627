import csv, json, os, subprocess
from collections import Counter

# History data for the data graphics: every saved version of the job files, and the Git activity of group_1.
# Read only: uses git log / git show, changes nothing in the project and commits nothing.
# Run with any Python 3 (no packages needed): python presentations/data_graphics/extract_history.py
# Writes next to this file: jobs/<date>_<time>_<commit>_<job>.json, jobs/jobs_index.csv, git_commits.csv, git_activity.csv

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(os.path.dirname(HERE))   # group_1
JOBS = os.path.join(HERE, "jobs")
JOB_FILES = "data/out_*.json"                    # every job file the GH files exported
AREAS = {".gh": "gh", ".ghx": "gh", ".py": "python", ".md": "docs", ".pdf": "docs", ".txt": "docs",
         ".json": "data", ".csv": "data", ".3dm": "models", ".3dmbak": "models", ".sat": "models", ".satbak": "models",
         ".stp": "models", ".stpbak": "models", ".rhl": "models", ".modx": "robot", ".cfg": "robot", ".png": "images",
         ".jpg": "images", ".yml": "setup", ".stl": "models", ".obj": "models"}
ROBOT_FOLDERS = ("robot", "robotstudio")        # controller backups and stations: every file there counts as robot

# DEFINITIONS
def git(*args, raw=False):
    # one git command inside group_1; paths in the output are relative to group_1 (--relative)
    out = subprocess.run(["git", "-C", GROUP, *args], capture_output=True, check=True).stdout
    return out if raw else out.decode("utf-8", errors="replace")

def write(path, rows):
    # one CSV with the keys of the first row as header
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def commits(*args):
    # (header fields, lines below the header) per commit; header = hash, short hash, date, author, parents, subject
    blocks = []
    for line in git("log", "--relative", "--no-renames", "--date=iso-strict", "--format=@%H|%h|%ad|%an|%P|%s", *args).splitlines():
        if line.startswith("@"):
            blocks.append((line[1:].split("|", 5), []))
        elif line.strip() and blocks:
            blocks[-1][1].append(line)
    return blocks

def span(values):
    # "min-max" rounded, or empty when there are no values
    return f"{min(values):.1f}-{max(values):.1f}" if values else ""

# 1. Every version of every job file (oldest first); identical content is written only once
os.makedirs(JOBS, exist_ok=True)
index, seen = [], set()
for (full, short, date, author, parents, subject), changes in reversed(commits("--name-status", "--", JOB_FILES)):
    for change in changes:
        status, path = change.split("\t")[0], change.split("\t")[-1]
        if status == "D":
            continue
        blob = git("rev-parse", f"{full}:./{path}").strip()
        if blob in seen:
            continue
        seen.add(blob)
        content = git("show", f"{full}:./{path}", raw=True)
        row = dict(file="", day=date[:10], time=date[11:16], commit=short, author=author, source=path, valid="yes",
                   operations=0, types="", shapes="", depth_mm="", tilt_deg="", sand_z="", subject=subject)
        # broken files (e.g. the merge of 14 Dec) are listed but not written
        try:
            job = json.loads(content.decode("utf-8-sig"))
        except ValueError:
            row["valid"] = "no"
            index.append(row)
            continue
        ops = job.get("operations", []) if isinstance(job, dict) else job
        params = [op.get("params", {}) for op in ops if isinstance(op, dict)]
        name = f"{date[:10]}_{date[11:13]}{date[14:16]}_{short}_{os.path.splitext(os.path.basename(path))[0]}.json"
        with open(os.path.join(JOBS, name), "wb") as f:
            f.write(content)
        row.update(file=name, operations=len(ops),
                   types=" ".join(f"{k}:{v}" for k, v in Counter(op.get("type", "?") for op in ops if isinstance(op, dict)).items()),
                   shapes=" ".join(f"{k}:{v}" for k, v in Counter(p["stamp_shape"] for p in params if p.get("stamp_shape")).items()),
                   depth_mm=span([p["depth"] for p in params if "depth" in p]),
                   tilt_deg=span([p["tilt"] for p in params if "tilt" in p]),
                   sand_z=span([op["frame"][0][2] for op in ops if isinstance(op, dict) and op.get("type") == "Press"]))
        index.append(row)
write(os.path.join(JOBS, "jobs_index.csv"), index)

# 2. Git activity of group_1: one row per commit, one row per changed file (binary files have no line counts)
commit_rows, file_rows = [], []
for (full, short, date, author, parents, subject), lines in reversed(commits("--numstat", "--", ".")):
    commit_rows.append(dict(commit=short, day=date[:10], time=date[11:16], author=author,
                            merge="yes" if len(parents.split()) > 1 else "no", files=len(lines), subject=subject))
    for line in lines:
        added, removed, path = line.split("\t", 2)
        folder = path.split("/")[0] if "/" in path else "."
        file_rows.append(dict(day=date[:10], time=date[11:16], commit=short, author=author, path=path, folder=folder,
                              area="robot" if folder in ROBOT_FOLDERS else AREAS.get(os.path.splitext(path)[1].lower(), "other"),
                              added="" if added == "-" else added, removed="" if removed == "-" else removed,
                              binary="yes" if added == "-" else "no"))
write(os.path.join(HERE, "git_commits.csv"), commit_rows)
write(os.path.join(HERE, "git_activity.csv"), file_rows)

# 3. What was written
for row in index:
    print(f"{row['day']} {row['time']} {row['commit']} {row['source']:<32} {row['valid']:<3} {row['operations']:>4} ops  {row['shapes'] or row['types']}")
print(f"{sum(r['valid'] == 'yes' for r in index)} job versions written, {sum(r['valid'] == 'no' for r in index)} broken skipped")
print(f"{len(commit_rows)} commits, {len(file_rows)} file changes ({commit_rows[0]['day']} to {commit_rows[-1]['day']})")
