# Archived from design_ladybug_v2.gh on 2027-01-02, component 'arctic_preview' (22c6bd70-14fb-43f9-ac1e-d638eab39be3)
"""
ARCTIC PREVIEW. Sends the model to Rhino for drawings and videos, one layer per type of item under "v2 PREVIEW", and shows
it in the display mode "Arctic + Edges" (soft white shading, panel seams and edges as thin lines, white background).
Grasshopper's own previews cannot be drawn in Arctic, so real objects are needed; they are replaced at every update.
send_to_rhino OFF removes them again. Nothing else in the Rhino file is touched.
arctic_view ON switches the active view to Arctic + Edges (Grasshopper previews are hidden in that mode), OFF back to
Shaded. Choose what is shown with the show_* switches here, or with the layers in Rhino.
  landscape: the whole surface; with seams ON it is drawn panel by panel.   section: the piece to build, in colour.
  trays: the section as closed trays, pulled apart by explode_mm.
Keep the outputs: report.
"""

import scriptcontext as sc
import System.Drawing as sd
import Rhino
import Rhino.Geometry as rg
import Rhino.Display as rd

doc = Rhino.RhinoDoc.ActiveDoc
WHITE, INK, ACCENT = (
    sd.Color.FromArgb(255, 245, 245, 245),
    sd.Color.FromArgb(255, 40, 40, 40),
    sd.Color.FromArgb(255, 240, 150, 95),
)
MODE, PARENT, TAG = "Arctic + Edges", "v2 PREVIEW", "v2_preview"


def display_mode():
    """The display mode, made once from Rhino's own Arctic."""
    found = {m.EnglishName: m for m in rd.DisplayModeDescription.GetDisplayModes()}
    if MODE not in found:
        rd.DisplayModeDescription.CopyDisplayMode(found["Arctic"].Id, MODE)
    m = {m.EnglishName: m for m in rd.DisplayModeDescription.GetDisplayModes()}[MODE]
    a = m.DisplayAttributes
    a.MeshSpecificAttributes.ShowMeshWires = False
    a.ShowMeshEdges, a.ShowMeshNakedEdges, a.MeshNakedEdgeThickness = True, True, 1
    a.MeshEdgeThickness, a.MeshEdgeColor = 1, sd.Color.FromArgb(255, 70, 70, 70)  # creases of the trays
    a.MeshNakedEdgeColor = sd.Color.FromArgb(255, 70, 70, 70)
    a.ShowSurfaceEdges, a.SurfaceEdgeThickness, a.ShowIsoCurves, a.ShowCurves = True, 1, False, True
    a.UseCustomObjectColor = False
    a.FillMode = rd.DisplayPipelineAttributes.FrameBufferFillMode.SolidColor
    a.SetFill(sd.Color.White)
    a.DisableConduits = True
    for n in ("UseDocumentGrid", "DrawGrid", "DrawGridAxes", "DrawZAxis", "DrawWorldAxes"):
        setattr(a.ViewSpecificAttributes, n, False)
    rd.DisplayModeDescription.UpdateDisplayMode(m)
    return m


def layer(name, colour):
    parent = doc.Layers.FindByFullPath(PARENT, -1)
    if parent < 0:
        parent = doc.Layers.Add(PARENT, INK)
    index = doc.Layers.FindByFullPath(PARENT + "::" + name, -1)
    if index < 0:
        new = Rhino.DocObjects.Layer()
        new.Name, new.Color, new.ParentLayerId = name, colour, doc.Layers[parent].Id
        index = doc.Layers.Add(new)
    return index


def disc(p, r, h):
    return rg.Mesh.CreateFromCylinder(rg.Cylinder(rg.Circle(rg.Plane(p, rg.Vector3d.ZAxis), r), h), 1, 24)


def pulled_apart(trays):
    """Every tray moved away from the middle of the section, evenly in all directions."""
    boxes = [t.GetBoundingBox(True) for t in trays]
    whole = rg.BoundingBox.Unset
    for b in boxes:
        whole.Union(b)
    out = []
    for t, b in zip(trays, boxes):
        t = t.DuplicateMesh()
        t.Translate((b.Center - whole.Center) * (explode_mm / 1000))
        t.Unweld(0.9, True)  # sharp edges are drawn as lines
        out.append(t)
    return out


# ===== What goes on which layer =====
some = lambda items: [g for g in (items or []) if g is not None]
floor = []
if room_brep:
    b = room_brep.GetBoundingBox(True)
    floor = [
        rg.Mesh.CreateFromBox(
            rg.BoundingBox(rg.Point3d(b.Min.X, b.Min.Y, b.Min.Z - 60), rg.Point3d(b.Max.X, b.Max.Y, b.Min.Z - 1)),
            1,
            1,
            1,
        )
    ]
whole = some(panels) if show_seams and some(panels) else some(landscape)
hidden_by_section = show_section or show_trays
items = [
    ("landscape", WHITE, show_landscape, some([section_rest]) if hidden_by_section and section_rest else whole),
    ("section", ACCENT, show_section and not show_trays, some(section)),
    ("trays", ACCENT, show_trays, pulled_apart(some(section_trays)) if show_trays and some(section_trays) else []),
    ("floor", WHITE, show_floor, floor),
    ("windows", INK, show_windows, some(windows)),
    ("glass wall", INK, show_glass_wall, some(part_glass)),
    ("lights", INK, show_lights, [disc(p, 95, 25) for p in some(lights)]),
    ("services", INK, show_services, [disc(p + rg.Vector3d(0, 0, -40), 60, 40) for p in some(service_points)]),
    ("ducts", INK, show_ducts, some(ducts)),
    ("plan drawing", INK, show_plan, some(plan_curves)),
]

# ===== Replace the objects =====
undo, doc.UndoRecordingEnabled = doc.UndoRecordingEnabled, False
for o in list(doc.Objects.FindByUserString(TAG, "*", True) or []):
    doc.Objects.Delete(o.Id, True)
count = {}
if send_to_rhino:
    for name, colour, on, shapes in items:
        index = layer(name, colour)
        doc.Layers[index].IsVisible = bool(on)
        if not on:
            continue
        for g in shapes:
            a = Rhino.DocObjects.ObjectAttributes()
            a.LayerIndex = index
            a.SetUserString(TAG, name)
            if isinstance(g, rg.Brep) and name in ("windows", "glass wall"):  # outlines: glass is see-through
                for e in g.DuplicateNakedEdgeCurves(True, False):
                    doc.Objects.AddCurve(e, a)
            else:
                doc.Objects.Add(g, a)
        count[name] = len(shapes)
doc.UndoRecordingEnabled = undo

# ===== View: only when the switch changes, so the user's own view choice is left alone =====
key = f"arctic_view_{ghenv.Component.InstanceGuid}"
if sc.sticky.get(key) != bool(arctic_view):
    view = doc.Views.ActiveView
    if arctic_view:
        view.ActiveViewport.DisplayMode = display_mode()
    elif key in sc.sticky:
        view.ActiveViewport.DisplayMode = {m.EnglishName: m for m in rd.DisplayModeDescription.GetDisplayModes()}[
            "Shaded"
        ]
    sc.sticky[key] = bool(arctic_view)
doc.Views.Redraw()
missing = [n for n, _c, on, shapes in items if on and not shapes]
report = "\n".join(
    [
        "sent to Rhino: " + ", ".join(f"{n} ({k})" for n, k in count.items() if k)
        if send_to_rhino
        else "off: nothing in Rhino"
    ]
    + (
        [f"nothing to show for: {', '.join(missing)} (seams, section and trays need cut_panels ON)"]
        if send_to_rhino and missing
        else []
    )
)
ghenv.Component.Message = "in Rhino" if send_to_rhino else "off"
