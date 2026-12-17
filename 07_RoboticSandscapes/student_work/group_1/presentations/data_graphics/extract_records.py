import ast, csv, glob, json, os, re, subprocess, sys, time

# Records for the data graphics, from what the project already logged: tests and where they ran, the requests to the team
# ("To fill in"), the Handover's open and closed items, and a fake-robot replay of every saved job version.
# Read only: nothing in the project changes, nothing is sent to a robot (tests/run_fake.py uses the fake robot).
# Run from group_1 in the mas26_t1 environment (the replay needs compas): python presentations/data_graphics/extract_records.py
# Writes next to this file: tests.csv, requests.csv, items.csv, replay.csv, code_tree.csv, deps.csv, folder_state.csv

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(os.path.dirname(HERE))   # group_1
LOG = os.path.join(GROUP, "data", "log", "project_log.md")
SESSIONS = os.path.join(GROUP, "data", "conversations", "conversation_0*.md")
HANDOVER = os.path.join(GROUP, "data", "conversations", "Handover.md")
MONTHS = {"Nov": 11, "Dec": 12, "November": 11, "December": 12}
PLACES = [("real", r"real robot|real powa|real gofa"), ("robotstudio", r"robotstudio"), ("fake", r"fake robot"),
          ("memory", r"in memory"), ("not tested", r"not tested|^–$")]   # most physical first
OPEN = r"outstanding|open"
CODE = {"src/sand_operation_abb.py": "motion library", "send_to_robot_abb.py": "sender", "src/abb_checks.py": "sender",
        "src/abb_moves.py": "sender", "src/abb_lights.py": "sender", "tests/run_fake.py": "fake robot", "tests/fake_rrc.py": "fake robot"}   # the pipeline Python, as in log_metrics.py

# Scripts of the current setup (pipeline, logging, these graphics), and what their names and path strings point to
SCRIPTS = [*CODE, "data/log/scripts/log_metrics.py", "data/log/scripts/gh_snapshot.py",
           "presentations/data_graphics/extract_history.py", "presentations/data_graphics/extract_records.py"]
MODULES = {"sand_operation_abb": "src/sand_operation_abb.py", "abb_checks": "src/abb_checks.py", "abb_lights": "src/abb_lights.py",
           "abb_moves": "src/abb_moves.py", "fake_rrc": "tests/fake_rrc.py", "compas_rrc": "compas_rrc (package)", "compas": "compas (package)",
           "Grasshopper": "Grasshopper (Rhino)"}
TOKENS = [(r"^settings\.json$", "data/settings.json"), (r"^out_stamping_gradient\.json$", "data/out_stamping_gradient.json"),
          (r"^docker-compose\.yml$", "docker/docker-compose.yml"), (r"^(logs|runs|run_\*\.csv)$", "data/log/runs"),
          (r"^send_to_robot_abb\.py$", "send_to_robot_abb.py"), (r"^run_fake\.py$", "tests/run_fake.py"), (r"^project_log\.md$", "data/log/project_log.md"),
          (r"^Handover\.md$", "data/conversations/Handover.md"), (r"^conversation_0\*\.md$", "data/conversations (session records)"), (r"^git$", "git (history)"),
          (r"^jobs$", "presentations/data_graphics/jobs")]
CALLS = {"join", "open", "glob", "run", "copy", "json_load", "load", "spec_from_file_location"}   # only strings handed to these count as file or process use
NAMES = {"data/log/scripts": {"DATA": "data/log/data"}, "presentations/data_graphics": {"JOBS": "presentations/data_graphics/jobs", "HERE": "presentations/data_graphics (tables)"}}
WRITES = r'"w"|"wb"|write\(|makedirs|LOGS\s*='                       # a line that writes (anything else that names a file reads it)
DOCUMENTED = [("sand_design_final.gh", "src/sand_operation_abb.py", "loads", "Handover.md 2, 9.2: GH components load the library"),
              ("sand_design_final.gh", "data/settings.json", "reads", "Handover.md 3.1: box size only in settings.json; the GH reads it"),
              ("sand_design_final.gh", "data/out_stamping_gradient.json", "writes", "Handover.md 4.1: 07 Export writes the job"),
              ("data/log/scripts/gh_snapshot.py", "sand_design_final.gh", "reads", "project_log.md: run in Rhino on the open master GH")]   # links the code cannot show (.gh is not read)

# Folder state: rule-based class (first match) and cleaning state of every file in group_1
CLASSES = [("cache", r"__pycache__|\.pyc$"), ("pipeline code", r"^(send_to_robot_abb\.py|src/[^/]+\.py|tests/[^/]+\.py)$"),
           ("design GH", r"\.(gh|ghx)$"), ("job data", r"^data/out_.*\.json$"), ("run logs", r"^data/log/runs/"),
           ("settings / setup", r"^(data/settings\.json|docker/|\.vscode/|\.claude/settings|\.gitignore)"), ("log & metrics", r"^data/log/"),
           ("presentation", r"^presentations/"), ("tool models", r"^tools/"), ("robot backup / station", r"^(robotstudio|robot)/"),
           ("teammate reference", r"^(JW|PS)/"), ("copied library", r"^(compas_rrc_python|examples)/"), ("backup / archive", r"^(data/backups|MY/models)/"),
           ("docs", r"\.(md|txt|pdf)$"), ("other scripts", r"\.py$"), ("other", r".")]
IN_USE = [r"^sand_design_final\.gh$", r"^tools/single/[346]leg_stamp\.(3dm|sat)$", r"^robotstudio/backup/MAS_Sand_Scoop_real_new\.modx$",
          r"^(CLAUDE|AGENTS)\.md$", r"^\.claude/rules/", r"^data/conversations/(Handover|abb_robot_guide_and_progress)\.md$", r"^data/log/(project_log\.md|fabrics/)",
          r"^presentations/data_graphics/[^/]+\.(html|js|css|py|json)$", r"^data/log/runs/"]   # used by the current setup but not named in code
STATES = [("backup / duplicate", r"bak$|\.rhl$|/~\$|^~\$|^data/backups/|^robotstudio/backup/(?!MAS_Sand_Scoop_real_new)|_JW\.cpython"),
          ("generated (can be rebuilt)", r"__pycache__|\.pyc$|^data/log/data/|^presentations/data_graphics/(jobs/|[^/]+\.csv$)"),
          ("reference", r"^(JW|PS|examples|compas_rrc_python)/|^MY/ref_scripts/|^data/conversations/|^presentations/|^sand_design_stamping(_tilt)?\.gh$|^MY/models/gh/sand_design\.gh$")]   # in use and untracked are decided in code

# DEFINITIONS
def git(*args):
    # one git command inside group_1, read only
    return subprocess.run(["git", "-C", GROUP, *args], capture_output=True, check=True).stdout.decode("utf-8", errors="replace")

def call_name(node):
    # the called function's last name: os.path.join -> join
    f = node.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""

def write(name, rows):
    # one CSV with the keys of the first row as header
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def day_of(text):
    # the last "<day> <month>" in a heading -> 2026-MM-DD ("10-11 Dec" -> 11 Dec)
    found = re.findall(r"(\d{1,2}) (Nov|Dec|November|December)\b", text)
    return f"2026-{MONTHS[found[-1][1]]:02d}-{int(found[-1][0]):02d}" if found else ""

def places(text):
    # every place a test names, most physical first ("real+fake")
    low = text.lower().strip()
    return "+".join(p for p, rx in PLACES if re.search(rx, low)) or "unclear"

def english(text):
    # drop the Korean half of "English / 한국어" cells, and Markdown marks
    text = re.split(r"\s/\s(?=[^\x00-\x7F]*[가-힣])", text)[0]
    return re.sub(r"\*\*|`", "", text).strip()

def tables(lines):
    # Markdown tables -> (line number, text before the table, header, rows)
    out, i = [], 0
    while i < len(lines) - 1:
        if lines[i].startswith("|") and re.match(r"^\|\s*:?-", lines[i + 1]):
            before = next((lines[k] for k in range(i - 1, max(i - 4, -1), -1) if lines[k].strip()), "")
            cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
            head, rows, j = cells(lines[i]), [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append(cells(lines[j]))
                j += 1
            out.append((i, before, head, rows))
            i = j
        else:
            i += 1
    return out

def sections(lines):
    # the log's day sections: (day, first line, last line); a section ends at the next "## " heading of any kind
    heads = [k for k, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    return [(day_of(lines[k]), k, heads[n + 1]) for n, k in enumerate(heads[:-1]) if day_of(lines[k])]

# 1. Tests: the log's "Tested:" lines and test tables, and each session record's "Tests and how they were done" table
tests = []
log = open(LOG, encoding="utf-8").read().splitlines()
for day, a, b in sections(log):
    for line in log[a:b]:
        m = re.match(r"^- \*\*Tested:\*\*\s*(.*)", line)
        if m:
            tests.append(dict(day=day, source="project_log", thing="day summary", result=english(m.group(1))[:200], where=places(m.group(1))))
    for _, before, head, rows in tables(log[a:b]):
        where = next((k for k, h in enumerate(head) if h.lower() in ("where", "how")), None)
        if where is None or head[0].lower() in ("run", "item", "group", "part", "type"):
            continue
        for r in rows:
            if len(r) > where:
                tests.append(dict(day=day, source="project_log", thing=english(r[0])[:120], result=english(r[1])[:200], where=places(r[where])))
for path in sorted(glob.glob(SESSIONS)):
    lines = open(path, encoding="utf-8").read().splitlines()
    day = day_of(" ".join(lines[:4]))
    for _, before, head, rows in tables(lines):
        if [h.split(" /")[0].lower() for h in head[:3]] == ["thing", "result", "how"]:
            for r in rows:
                tests.append(dict(day=day, source=os.path.basename(path), thing=english(r[0])[:120], result=english(r[1])[:200], where=places(r[2])))
write("tests.csv", tests)

# 2. Requests to the team: every "To fill in" table of the log, and whether the answer is still outstanding
requests = []
for day, a, b in sections(log):
    for _, before, head, rows in tables(log[a:b]):
        if "to fill in" in before.lower():
            for r in rows:
                value = english(r[1]) if len(r) > 1 else ""
                status = "not done" if "not done" in value.lower() else "outstanding" if re.search(OPEN, value.lower()) else "answered"
                requests.append(dict(day=day, list=english(before).strip(":"), item=english(r[0]), value=value, status=status))
write("requests.csv", requests)

# 3. The Handover's items: 8A-8D open, 8E closed with the day it closed
items, group = [], ""
hand = open(HANDOVER, encoding="utf-8").read().splitlines()
heads = {k: l for k, l in enumerate(hand) if re.match(r"^### 8[A-E]\.", l)}
for start, before, head, rows in tables(hand):
    above = [k for k in heads if k < start]
    if not above or start - max(above) > 6:
        continue
    group = heads[max(above)][4:6]
    for r in rows:
        closed = group == "8E"
        items.append(dict(id=r[0], group=group, status="closed" if closed else "open", closed_day=day_of(r[-1]) if closed else "",
                          item=english(r[1])[:160]))
write("items.csv", items)

# 4. Replay: every job version through today's sender on the fake robot (lift and count from settings.json apply)
settings = json.load(open(os.path.join(GROUP, "data", "settings.json"), encoding="utf-8"))
if settings.get("lift") or settings.get("count"):
    print(f"note: settings.json has lift {settings['lift']} / count {settings['count']}: the replay is a partial test run")
floor = -settings["box"]["depth"]
replay = []
for path in sorted(glob.glob(os.path.join(HERE, "jobs", "*.json"))):
    name = os.path.basename(path)
    start = time.perf_counter()
    run = subprocess.run([sys.executable, os.path.join(GROUP, "tests", "run_fake.py"), path], cwd=GROUP, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=600)
    seconds = round(time.perf_counter() - start, 1)
    found = re.search(r"\{\s*\"connected\".*\}", run.stdout, re.S)
    row = dict(file=name, day=name[:10], commit=name.split("_")[2], readable="no", operations="", targets="", moves="", extra_moves="",
               prompts="", lowest_target_mm="", floor_margin_mm="", rapid_errors="", stopped="", seconds=seconds, error="")
    if found:
        d = json.loads(found.group(0))
        stop = re.search(r"STOPPED: (.*)", run.stdout)
        row.update(readable="yes", operations=d["operations"], targets=d["targets"], moves=d["moves"], extra_moves=d["moves"] - d["targets"],
                   prompts=len(d["prompts"]), lowest_target_mm=round(d["lowest_target"], 1), floor_margin_mm=round(d["lowest_target"] - floor, 1),
                   rapid_errors=len(d["rapid_errors"]), stopped=stop.group(1).strip() if stop else "")
    else:
        row["error"] = (run.stderr.strip().splitlines() or ["no output"])[-1][:160]
    replay.append(row)
    print(f"{name[:48]:48} {row['readable']:3} {row['operations']!s:>4} ops {row['rapid_errors']!s:>2} RAPID errors {row['error'][:60]}")
write("replay.csv", replay)

# 5. Code tree of the pipeline Python today: part > file > class > method, or part > file > function, with lines each
tree = []
for path, part in CODE.items():
    text = open(os.path.join(GROUP, path), encoding="utf-8").read()
    nodes = ast.parse(text).body
    tree.append(dict(part=part, file=path, parent="", name=os.path.basename(path), kind="file", lines=len(text.splitlines())))
    for n in nodes:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            kind = "class" if isinstance(n, ast.ClassDef) else "function"
            tree.append(dict(part=part, file=path, parent="", name=n.name, kind=kind, lines=n.end_lineno - n.lineno + 1))
            if kind == "class":
                tree += [dict(part=part, file=path, parent=n.name, name=m.name, kind="method", lines=m.end_lineno - m.lineno + 1)
                         for m in n.body if isinstance(m, ast.FunctionDef)]
write("code_tree.csv", tree)

# 6. Dependencies of the current setup: imports, loads, runs, reads, writes, from the code of each script (+ the GH links the Handover documents)
deps = []
for path in SCRIPTS:
    text = open(os.path.join(GROUP, path), encoding="utf-8").read()
    lines = text.splitlines()
    names = next((v for k, v in NAMES.items() if path.startswith(k)), {})
    found = set()
    module = ast.parse(text)
    parent = {c: p for p in ast.walk(module) for c in ast.iter_child_nodes(p)}
    for n in ast.walk(module):
        targets = []
        if isinstance(n, ast.Import):
            targets = [(MODULES.get(a.name.split(".")[0]), "imports") for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module:
            targets = [(MODULES.get(n.module.split(".")[0]), "imports")]
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            # a path piece handed to a file or process call, directly or in a list ("settings.json" in os.path.join(...))
            p = parent.get(n)
            p = parent.get(p) if isinstance(p, (ast.List, ast.Tuple)) else p
            if isinstance(p, ast.Call) and call_name(p) in CALLS:
                line = lines[n.lineno - 1]
                for rx, target in TOKENS:
                    # the jobs folder counts only where it is globbed or opened (its definition line is not a use)
                    if re.search(rx, n.value) and not (target.endswith("/jobs") and not re.search(r"glob|open", line)):
                        kind = "loads" if "spec_from_file_location" in line else "runs" if target.endswith("run_fake.py") or target.startswith("git") else "writes" if re.search(WRITES, line) else "reads"
                        targets.append((target, kind))
        elif isinstance(n, ast.Name) and n.id in names:
            # a folder variable: counts where a line writes into it (HERE only then), or globs / copies with it
            line = lines[n.lineno - 1]
            if re.search(WRITES, line) or (n.id != "HERE" and re.search(r"copy\(|glob", line)):
                targets = [(names[n.id], "writes" if re.search(WRITES + r"|copy\(", line) else "reads")]
        for target, kind in targets:
            if target and target != path and (target, kind) not in found:
                found.add((target, kind))
                deps.append(dict(source=path, target=target, relation=kind, evidence=f"{path}:{getattr(n, 'lineno', '')}"))
deps += [dict(source=s, target=t, relation=k, evidence=e) for s, t, k, e in DOCUMENTED]
write("deps.csv", deps)

# 7. Folder state: every file in group_1 with its folder, rule-based class and cleaning state (the first rule that matches)
tracked = set(git("ls-files", "-z").split("\0"))
ignored = set(git("ls-files", "-z", "-o", "-i", "--exclude-standard").split("\0"))
used = {d["source"] for d in deps} | {d["target"] for d in deps}
state_rows = []
for top, dirs, files in os.walk(GROUP):
    dirs[:] = [d for d in dirs if d != ".git"]
    for f in files:
        rel = os.path.relpath(os.path.join(top, f), GROUP).replace("\\", "/")
        cls = next(c for c, rx in CLASSES if re.search(rx, rel))
        git_state = "tracked" if rel in tracked else "ignored" if rel in ignored else "untracked"
        # in use first (named by the setup's code or listed above), then backup, generated, reference, untracked; the rest = archive candidate
        if rel in used or any(re.search(rx, rel) for rx in IN_USE):
            state, rule = "in use", "named by the current setup" if rel in used else "used by the setup (documented)"
        else:
            state, rule = next(((s, rx) for s, rx in STATES if re.search(rx, rel)), ("untracked (new)" if git_state == "untracked" else "archive candidate", git_state))
        state_rows.append(dict(path=rel, folder=rel.split("/")[0] if "/" in rel else "(root)", cls=cls, state=state, rule=rule[:60], git=git_state,
                               bytes=os.path.getsize(os.path.join(top, f))))
write("folder_state.csv", sorted(state_rows, key=lambda r: r["path"]))

# 8. What was written
print(f"tests {len(tests)}, requests {len(requests)} ({sum(r['status'] == 'outstanding' for r in requests)} outstanding), "
      f"items {len(items)} ({sum(i['status'] == 'open' for i in items)} open), replay {len(replay)} jobs "
      f"({sum(r['readable'] == 'yes' for r in replay)} readable), code tree {len(tree)} nodes, dependencies {len(deps)}, files {len(state_rows)}")
