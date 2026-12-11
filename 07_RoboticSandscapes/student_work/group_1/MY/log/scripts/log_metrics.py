import ast, csv, glob, importlib.util, json, os, shutil, sys, time

# Day log data for the Python side: code metrics, settings snapshot, per-operation plan of a job, and every robot run log.
# Nothing is sent anywhere: the sender is loaded with the fake robot (tests/fake_rrc.py), only its planning functions are used.
# Run from group_1 in the mas26_t1 environment:
#   python MY/log/scripts/log_metrics.py                      -> the job in the sender's JOB line
#   python MY/log/scripts/log_metrics.py data/<job>.json      -> another job
# Writes MY/log/data/<date>_code_metrics.csv, <date>_settings.json, <date>_job_<name>.csv, runs_operations.csv, runs_summary.csv

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # group_1
DATA = os.path.join(os.path.dirname(HERE), "data")
DATE = time.strftime("%Y-%m-%d")
CODE = ["src/sand_operation_abb.py", "send_to_robot_abb.py", "src/abb_checks.py", 
        "src/abb_moves.py", "src/abb_lights.py","MY/send_to_robot_abb_test.py", 
        "tests/run_fake.py", "tests/fake_rrc.py"]

# DEFINITIONS
def write(name, rows):
    # one CSV with the keys of the first row as header
    with open(os.path.join(DATA, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def distance(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** 0.5

# 1. Code metrics per Python file (functions = top-level def, methods = def inside a class)
os.makedirs(DATA, exist_ok=True)
code = []
for path in CODE:
    text = open(os.path.join(GROUP, path), encoding="utf-8").read()
    lines = [l.strip() for l in text.splitlines()]
    tree = ast.parse(text)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    code.append(dict(file=path, lines=len(lines), code_lines=sum(1 for l in lines if l and not l.startswith("#")),
                     comment_lines=sum(1 for l in lines if l.startswith("#")),
                     functions=sum(1 for n in tree.body if isinstance(n, ast.FunctionDef)),
                     classes=len(classes), methods=sum(1 for c in classes for n in c.body if isinstance(n, ast.FunctionDef))))
write(f"{DATE}_code_metrics.csv", code)

# 2. The sender with the fake robot: same settings, same planning functions as a real run
sys.path.insert(0, os.path.join(GROUP, "tests"))
import fake_rrc
sys.modules["compas_rrc"] = fake_rrc
spec = importlib.util.spec_from_file_location("sender", os.path.join(GROUP, "send_to_robot_abb.py"))
sender = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sender)
shutil.copy(os.path.join(GROUP, "data", "settings.json"), os.path.join(DATA, f"{DATE}_settings.json"))

# 3. One job, per operation: moves, planned path length (travel / in the sand) and planned time (sender's own estimate)
job = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else sender.JOB
sender.JOB, sender.COUNT = job, 0
start = time.perf_counter()
operations = sender.load_operations()
rows, previous = [], None
for number, operation in enumerate(operations, start=1):
    kinds = [kind for _, _, kind in operation.get_targets()]
    travel = work = seconds = 0.0
    for (frame, speed, zone), kind in zip(sender.robot_moves(operation), kinds):
        if previous is not None:
            speed, override = sender.get_speed(previous, frame, speed)
            length = previous.point.distance_to_point(frame.point)
            seconds += length / (speed * override / 100)
            if kind == "work":
                work += length
            else:
                travel += length
        previous = frame
    rows.append(dict(operation=number, type=type(operation).__name__, tcp=operation.TCP, moves=len(kinds),
                     travel_mm=round(travel, 1), in_sand_mm=round(work, 1), planned_s=round(seconds, 2)))
cost = time.perf_counter() - start
write(f"{DATE}_job_{os.path.splitext(os.path.basename(job))[0]}.csv", rows)

# 4. Every run log: per operation planned vs actual time and the logged path length (the first move of a run has no start)
runs, summary = [], []
for path in sorted(glob.glob(os.path.join(GROUP, "data", "logs", "run_*.csv"))):
    name, ops, last = os.path.basename(path)[4:-4], {}, None
    where =  name.split("_", 2)[2] if name.count("_") >= 2 else "not recorded" #  run_<date>_<time>_<robotstudio|real>.csv; older logs have no target
    for r in csv.DictReader(open(path, encoding="utf-8")):
        point = [float(r[k]) for k in "xyz"]
        op = ops.setdefault(int(r["operation"]), dict(run=name, where=where, operation=int(r["operation"]), type=r["type"], tcp=r["tcp"],
                                                      moves=0, path_mm=0.0, planned_s=0.0, actual_s=0.0, lowest_z=point[2]))
        op["moves"] += 1
        op["path_mm"] += distance(last, point) if last else 0.0
        op["planned_s"] += float(r["planned_s"])
        op["actual_s"] += float(r["actual_s"])
        op["lowest_z"] = min(op["lowest_z"], point[2])
        last = point
    for op in ops.values():
        op.update(path_mm=round(op["path_mm"], 1), planned_s=round(op["planned_s"], 2), actual_s=round(op["actual_s"], 2),
                  actual_vs_planned=round(op["actual_s"] / op["planned_s"], 2) if op["planned_s"] else None)
        runs.append(op)
    if ops:
        planned, actual = sum(o["planned_s"] for o in ops.values()), sum(o["actual_s"] for o in ops.values())
        summary.append(dict(run=name, where=where, operations=len(ops), moves=sum(o["moves"] for o in ops.values()),
                            tcps=" ".join(sorted({o["tcp"] for o in ops.values()})), path_mm=round(sum(o["path_mm"] for o in ops.values()), 1),
                            lowest_z=min(o["lowest_z"] for o in ops.values()), planned_min=round(planned / 60, 2),
                            actual_min=round(actual / 60, 2), actual_vs_planned=round(actual / planned, 2) if planned else None))
if runs:
    write("runs_operations.csv", runs)
    write("runs_summary.csv", summary)

print(f"code: {len(code)} files; job {os.path.basename(job)}: {len(rows)} operations, "
      f"{sum(r['travel_mm'] + r['in_sand_mm'] for r in rows) / 1000:.1f} m, {sum(r['planned_s'] for r in rows) / 60:.1f} min planned, "
      f"planned in {cost:.2f} s; runs: {len(summary)} -> {DATA}")
