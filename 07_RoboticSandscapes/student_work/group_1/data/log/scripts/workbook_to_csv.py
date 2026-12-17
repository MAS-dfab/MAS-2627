import csv, datetime, html, os, re, sys, zipfile

# The fabric workbook (data/for_pasathorn.xlsx) -> data/log/fabrics/fabric_runs.csv and fabrics.csv, read by the data graphics page.
# A run with two fabrics gets one combined row in fabrics.csv (e.g. elastic+mesh / pinned+loose); its settings are set by eye (17 Dec).
# Standard library only. Close the workbook in Excel first. Run from group_1 in any Python 3:
#   python data/log/scripts/workbook_to_csv.py            -> checks the workbook and prints what would change, writes nothing
#   python data/log/scripts/workbook_to_csv.py --write    -> writes both CSVs

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # group_1
BOOK = os.path.join(GROUP, "data", "for_pasathorn.xlsx")
OUT = os.path.join(GROUP, "data", "log", "fabrics")
WRITE = "--write" in sys.argv
FABRICS = {"none", "elastic", "mesh", "plastic"}
FIXINGS = {"pinned", "loose", "none"}   # "none": bare sand, nothing to fix

# DEFINITIONS
def column(ref):
    # "A" -> 0, "AA" -> 26
    n = 0
    for c in ref:
        n = n * 26 + ord(c) - 64
    return n - 1

def text(xml):
    # the text of a cell or a shared string, entities decoded
    return html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>", xml, re.S)))

def sheet(book, name):
    # one worksheet by its tab name, as rows of text; dates and times stay Excel day numbers
    names = dict(re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', book.read("xl/workbook.xml").decode("utf-8")))
    rels = book.read("xl/_rels/workbook.xml.rels").decode("utf-8")   # sheet id -> file (attribute order differs between Excel and other tools)
    targets = {**{i: t for t, i in re.findall(r'Target="([^"]+)"[^>]*Id="([^"]+)"', rels)}, **dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', rels))}
    shared = [text(s) for s in re.findall(r"<si>(.*?)</si>", book.read("xl/sharedStrings.xml").decode("utf-8"), re.S)] if "xl/sharedStrings.xml" in book.namelist() else []
    xml = book.read("xl/" + targets[names[name]].lstrip("/").replace("xl/", "", 1)).decode("utf-8")
    rows = []
    for row in re.findall(r"<row[^>]*>(.*?)</row>", xml, re.S):
        cells = {}
        for ref, attrs, body in re.findall(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', row, re.S):
            kind, value = re.search(r't="(\w+)"', attrs), re.search(r"<v>(.*?)</v>", body or "")
            kind = kind.group(1) if kind else "n"
            cells[column(ref)] = (shared[int(value.group(1))] if kind == "s" and value else text(body or "") if kind == "inlineStr"
                                  else html.unescape(value.group(1)) if value else "")
        rows.append([cells.get(i, "") for i in range(max(cells) + 1 if cells else 0)])
    return rows

def join(cell, allowed, what, run):
    # "elastic, mesh" -> "elastic+mesh"; every part must be an allowed word
    parts = [p.strip().lower() for p in re.split(r"[,+/]", cell) if p.strip()]
    unknown = [p for p in parts if p not in allowed]
    if unknown:
        sys.exit(f"run {run}: unknown {what} {unknown} (allowed: {sorted(allowed)})")
    return "+".join(parts)

def number(value, digits=1):
    # Excel numbers as plain text: -32 -> -32.0
    return f"{float(value):.{digits}f}" if str(value).strip() else ""

# 1. Read both sheets (header = first row; rows without a run or fabric name are skipped)
with zipfile.ZipFile(BOOK) as book:
    runs_rows, fabric_rows = sheet(book, "fabric_runs"), sheet(book, "fabrics")
run_head, fab_head = runs_rows[0], fabric_rows[0]
runs = [dict(zip(run_head, r + [""] * (len(run_head) - len(r)))) for r in runs_rows[1:] if r and r[0]]
fabrics = [dict(zip(fab_head, r + [""] * (len(fab_head) - len(r)))) for r in fabric_rows[1:] if r and r[0]]

# 2. Runs: date and start back from Excel day numbers (checked against the run name), fabric and fixing cleaned
for r in runs:
    day = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(r["date"])))
    minutes = round(float(r["start"]) % 1 * 24 * 60)
    r["date"], r["start"] = day.strftime("%d.%m.%Y"), f"{minutes // 60:02d}:{minutes % 60:02d}"
    if r["run"][9:13] != r["start"].replace(":", "") or r["run"][:8] != day.strftime("%Y%m%d"):
        sys.exit(f"run {r['run']}: date {r['date']} {r['start']} does not match the run name")
    r["sand_z_mm"], r["time_min"] = number(r["sand_z_mm"]), number(r["time_min"])
    for key in ("travel_m", "presses_m", "toolpath_m"):   # toolpath lengths [m] from the run logs (17 Dec)
        if key in r: r[key] = number(r[key], 2)
    r["fabric"] = join(r["fabric"], FABRICS, "fabric", r["run"]) if r["fabric"].strip() else ""
    r["fixing"] = join(r["fixing"], FIXINGS, "fixing", r["run"]) if r["fixing"].strip() else ""
    if r["fixing"] and r["fabric"].count("+") != r["fixing"].count("+"):
        sys.exit(f"run {r['run']}: {r['fabric']} needs one fixing per fabric, got {r['fixing']}")

# 3. Fabrics: one combined row per two-fabric pair used by a run (thickness = sum of the layers; settings by eye)
for f in fabrics:
    f["fabric"], f["fixing"] = join(f["fabric"], FABRICS, "fabric", "fabrics sheet"), join(f["fixing"], FIXINGS, "fixing", "fabrics sheet")
known = {(f["fabric"], f["fixing"]) for f in fabrics}
for r in runs:
    pair = (r["fabric"], r["fixing"])
    if "+" in r["fabric"] and pair not in known:
        layers = list(zip(r["fabric"].split("+"), r["fixing"].split("+")))
        parts = [next((f for f in fabrics if (f["fabric"], f["fixing"]) == layer), None) for layer in layers]
        if None in parts:
            sys.exit(f"run {r['run']}: layer {layers[parts.index(None)]} is not a row of the fabrics sheet")
        thick = [p["thickness_mm"] for p in parts]
        row = {k: "" for k in fab_head}
        row.update(fabric=r["fabric"], fixing=r["fixing"], description=" + ".join(p["description"] for p in parts),
                   thickness_mm=f"{sum(float(t) for t in thick):g}" if all(thick) else "", settings_source="to set (combined)",
                   notes="two fabrics in one run; settings to be set by eye")
        fabrics.append(row)
        known.add(pair)
missing = [r["run"] for r in runs if r["fabric"] and (r["fabric"], r["fixing"]) not in known]
if missing:
    sys.exit(f"runs without a matching fabrics row: {missing}")

# 4. Write both CSVs (UTF-8, CRLF; unnamed columns left out), or only say what would change
for name, head, rows in [("fabric_runs.csv", run_head, runs), ("fabrics.csv", fab_head, fabrics)]:
    head = [h for h in head if h.strip()]
    path = os.path.join(OUT, name)
    old = list(csv.reader(open(path, encoding="utf-8"))) if os.path.isfile(path) else []
    new = [head] + [[str(row.get(k, "")) for k in head] for row in rows]
    changed = sum(1 for i in range(max(len(old), len(new))) if (old[i] if i < len(old) else None) != (new[i] if i < len(new) else None))
    print(f"{name}: {len(rows)} rows, {len(head)} columns; {changed} line(s) differ from the file now")
    if WRITE:
        os.makedirs(OUT, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\r\n").writerows(new)
empty = [r["run"] for r in runs if not r["fabric"]]
print(f"runs {len(runs)} (fabric filled {len(runs) - len(empty)}, empty {len(empty)}); {'written to' if WRITE else 'nothing written (add --write) for'} {OUT}")
for f in fabrics:
    blank = [k for k in fab_head if k.strip() and k != "notes" and not str(f.get(k, "")).strip()]
    if blank: print(f"fabrics row {f['fabric']} / {f['fixing']}: empty {blank}")
