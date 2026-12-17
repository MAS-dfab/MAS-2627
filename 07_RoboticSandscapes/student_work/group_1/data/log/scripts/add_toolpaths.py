import csv, math, os, sys

# Toolpath lengths per run in the sand, from the run logs, into the fabric_runs sheet of data/for_pasathorn.xlsx (columns travel_m, presses_m, toolpath_m).
# travel = every logged move that does not go down to the bottom of a stamp; presses = hover -> bottom -> hover of every stamp; toolpath = both [m].
# Needs openpyxl (pip install openpyxl). Close the workbook in Excel first. Run from group_1:
#   python data/log/scripts/add_toolpaths.py            -> prints the lengths, saves nothing
#   python data/log/scripts/add_toolpaths.py --write    -> writes them into the workbook; then run workbook_to_csv.py --write for the CSV

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # group_1
BOOK = os.path.join(GROUP, "data", "for_pasathorn.xlsx")
RUNS = os.path.join(GROUP, "data", "log", "runs")
WRITE = "--write" in sys.argv
KIND = {1: "travel", 2: "hover", 3: "bottom", 4: "hover", 5: "travel"}   # the moves of one Press in the run log (move column)
COLUMNS = ("travel_m", "presses_m", "toolpath_m")

try:
    import openpyxl
except ImportError:
    sys.exit("openpyxl is missing: pip install openpyxl (in the environment you run this with)")

# DEFINITIONS
def lengths(run):
    # travel, presses and total in metres from one real run log
    rows = list(csv.DictReader(open(os.path.join(RUNS, f"run_{run}_real.csv"), encoding="utf-8")))
    pts = [(KIND.get(int(r["move"]), "other"), (float(r["x"]), float(r["y"]), float(r["z"]))) for r in rows]
    total = sum(math.dist(a[1], b[1]) for a, b in zip(pts, pts[1:]))
    travel = sum(math.dist(a[1], b[1]) for a, b in zip(pts, pts[1:]) if "bottom" not in (a[0], b[0]))
    return round(travel / 1000, 2), round((total - travel) / 1000, 2), round(total / 1000, 2)

# 1. The fabric_runs sheet; a missing column is added at the end of the header
book = openpyxl.load_workbook(BOOK)
sheet = book["fabric_runs"]
header = [c.value for c in sheet[1]]
for name in COLUMNS:
    if name not in header:
        sheet.cell(row=1, column=len(header) + 1, value=name)
        header.append(name)
cols = {name: header.index(name) + 1 for name in ("run",) + COLUMNS}

# 2. One run log per row (a row without its log is skipped and named)
done, missing = 0, []
for r in range(2, sheet.max_row + 1):
    run = str(sheet.cell(row=r, column=cols["run"]).value or "").strip()
    if not run:
        continue
    if not os.path.isfile(os.path.join(RUNS, f"run_{run}_real.csv")):
        missing.append(run)
        continue
    values = lengths(run)
    print(f"{run}: travel {values[0]} m, presses {values[1]} m, toolpath {values[2]} m")
    for name, value in zip(COLUMNS, values):
        sheet.cell(row=r, column=cols[name], value=value)
    done += 1

# 3. Save only with --write
if missing:
    print("no run log for:", ", ".join(missing))
if WRITE:
    book.save(BOOK)
print(f"{done} runs {'written to' if WRITE else 'computed, nothing saved (add --write) for'} {BOOK}")
