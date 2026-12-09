import csv, json, os, time
import Grasshopper

# Snapshot of the open sand_design.gh for the day log: every design input (sliders, panels, value lists, graphs,
# toggles, referenced geometry), the viewer panels (results), and per script component: lines, functions, classes, solve time.
# Run inside Rhino (Script Editor, or the LAMCP bridge) while the GH file is open and solved. It only reads the canvas.
# Writes MY/log/data/<date>_gh_parameters.json and MY/log/data/<date>_gh_components.csv

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else LOG_SCRIPTS   # LOG_SCRIPTS: set by the caller
DATA = os.path.join(os.path.dirname(HERE), "data")
DATE = time.strftime("%Y-%m-%d")

# DEFINITIONS
def code_metrics(text):
    # lines, code lines, comment lines, functions (def), classes in one script
    lines = text.splitlines()
    stripped = [l.strip() for l in lines]
    return dict(lines=len(lines), code_lines=sum(1 for l in stripped if l and not l.startswith("#")),
                comment_lines=sum(1 for l in stripped if l.startswith("#")),
                functions=sum(1 for l in stripped if l.startswith("def ")), classes=sum(1 for l in stripped if l.startswith("class ")))

# 1. The open document and the groups each object sits in
doc = Grasshopper.Instances.ActiveCanvas.Document
groups = {}
for g in doc.Objects:
    if g.GetType().Name == "GH_Group":
        for member in g.ObjectIDs:
            groups.setdefault(str(member), []).append(g.NickName)

# 2. Design inputs and results, by object type
inputs, results = [], []
for o in doc.Objects:
    kind, where = o.GetType().Name, groups.get(str(o.InstanceGuid), [])
    row = dict(name=o.NickName, type=kind, groups=where)
    if kind == "GH_NumberSlider":
        s = o.Slider
        inputs.append(dict(row, value=float(str(s.Value)), min=float(str(s.Minimum)), max=float(str(s.Maximum)), decimals=int(s.DecimalPlaces)))
    elif kind == "GH_ValueList":
        inputs.append(dict(row, selected=[i.Name for i in o.SelectedItems], options=[i.Name for i in o.ListItems]))
    elif kind == "GH_BooleanToggle":
        inputs.append(dict(row, value=bool(o.Value)))
    elif kind == "GH_GraphMapper":
        c = o.Container
        graph = o.Graph.GetType().Name if o.Graph else None
        samples = [round(float(c.ValueAt(c.X0 + (c.X1 - c.X0) * t)), 4) for t in (0, 0.25, 0.5, 0.75, 1)] if graph else []
        inputs.append(dict(row, graph=graph, x=[c.X0, c.X1], y=[c.Y0, c.Y1], samples_at_0_25_50_75_100=samples))
    elif kind == "GH_Panel":
        text = str(o.UserText)
        if o.SourceCount == 0:
            inputs.append(dict(row, value=text))
        else:
            results.append(dict(row, text="\n".join(str(v) for v in o.VolatileData.AllData(True))[:1500]))
    elif kind.startswith("Param_"):
        inputs.append(dict(row, referenced_items=o.PersistentDataCount, items_now=o.VolatileDataCount, wired=o.SourceCount > 0))

# 3. Script components: code size and the time of their last solve
components = []
for o in doc.Objects:
    if not o.GetType().FullName.startswith("RhinoCodePluginGH") or o.NickName == "LAMCP":
        continue   # LAMCP is the AI bridge, not part of the design
    ok, text = o.TryGetSource()
    components.append(dict(name=o.NickName, groups="; ".join(groups.get(str(o.InstanceGuid), [])), inputs=o.Params.Input.Count,
                           outputs=o.Params.Output.Count, solve_ms=round(o.ProcessorTime.TotalMilliseconds, 1), **code_metrics(text if ok else "")))

# 4. Totals for the whole canvas
counts = {}
for o in doc.Objects:
    counts[o.GetType().Name] = counts.get(o.GetType().Name, 0) + 1
params = [p for o in doc.Objects for p in (o.Params.Input if hasattr(o, "Params") else [o] if isinstance(o, Grasshopper.Kernel.IGH_Param) else [])]
wires = sum(p.SourceCount for p in params)   # every wire ends at exactly one input
summary = dict(date=DATE, file=doc.FilePath, objects=doc.ObjectCount, wires=wires, object_types=counts,
               script_components=len(components), script_lines=sum(c["lines"] for c in components),
               solve_ms_scripts=round(sum(c["solve_ms"] for c in components), 1))

# 5. Write the two files
os.makedirs(DATA, exist_ok=True)
with open(os.path.join(DATA, f"{DATE}_gh_parameters.json"), "w", encoding="utf-8") as f:
    json.dump(dict(summary=summary, inputs=inputs, results=results), f, indent=1)
with open(os.path.join(DATA, f"{DATE}_gh_components.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(components[0]))
    w.writeheader()
    w.writerows(components)
print(f"{len(inputs)} inputs, {len(results)} result panels, {len(components)} script components -> {DATA}")
