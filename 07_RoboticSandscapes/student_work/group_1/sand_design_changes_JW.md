# sand_design.gh — changes and integration guide

Reviewed on 7 December 2026. Source: the current saved `group_1/sand_design.gh`, compared with the teammate file captured immediately before integration (`teammate_base_before.gh`). The GH comparison uses that captured file, not a byte-for-byte Git commit snapshot. External Python/settings files were additionally checked against Git HEAD `b06ec72`.

## What changed

The original workflow and all 11 pre-existing Python component scripts are unchanged. Three features were added inside the Grasshopper definition:

1. **Spatial gradient:** choose how parameter values vary across the design, optionally using a separate guide curve.
2. **08 PREVIEW:** individual Custom Preview components and colour swatches, collected at the far right of the canvas.
3. **06B ESTIMATED CARVING SURFACE:** an optional, uncalibrated estimate of the carved sand surface, displayed beside the box.

So the additions are spatial gradients and previews, but the surface estimator is a separate preview feature worth identifying explicitly.

**No replacement Python modules or settings files are required.** `src/sand_operation_abb.py`, `send_to_robot_abb.py`, `data/settings.json`, and the existing `data/out_operations.json` are unchanged from the integration baseline. Their contents also match Git HEAD `b06ec72`, allowing for Git line-ending conversion. The three new scripts are embedded in the GH file; the optional surface estimator uses NumPy in Rhino's Python environment.

| Existing group | Change to integrate |
|---|---|
| 01 BOX | No script change. Reuse its outputs for the new components. |
| 02 GRID + CURVES | No script change. Reuse curves, grid lines and points for preview. |
| 03 MOTION VALUES | Add `Gradient position`, a toggle, a direction slider, a guide-curve parameter and a note panel. |
| 04 CURVE OPERATIONS | Replace the source connected to `Motion values (carve).u`. No script changes. |
| 05 TRAVEL + CHECK | No script changes. Reuse checked planes and tool-preview outputs. |
| 06 IMPRINT | No script change. Reuse the imprint mesh. |
| 06B ESTIMATED CARVING SURFACE | New optional group with its own embedded Python component. |
| 07 JOB + EXPORT | No script or export-format change. |
| 08 PREVIEW | New group with one geometry adapter and 15 Custom Preview / Colour Swatch pairs. |

The current file also has changed experimental slider/panel values, visibility/layout changes, and three extra unnamed groups. These are separate from the functional additions; do not overwrite your own experiment settings when copying the features.

## Recommended way to merge into your own GH file

Open both GH files manually in Grasshopper. Copy only the additions listed below, retaining your own original components and scripts. Reconnect external wires explicitly after pasting; do not assume connections to components outside the copied selection were retained.

1. Copy the five spatial-gradient objects listed in the next section into your 03 group.
2. Connect their inputs, then replace the existing source of `Motion values (carve).u` with `Gradient position.u`. This is the **only existing script-input connection that needs replacing**.
3. Copy the complete `08 PREVIEW / colours and visibility` group, including all its contents. Reconnect it using the tables below.
4. If wanted, also copy the complete `06B ESTIMATED CARVING SURFACE / uncalibrated preview only` group and reconnect it. You can omit this group and leave the preview adapter's optional `estimated` input empty.
5. Turn off the original geometry components' viewport previews where they duplicate the new previews. Use **Preview Off**, not Disable: their calculations must continue.

The spatial-gradient and preview adapter scripts are included at the end of this document if rebuilding the small components is easier than copying them.

## 1. Spatial gradient

### Objects to add in 03

- Python 3 component: `Gradient position`.
- Boolean Toggle: `Spatial gradient`; start with `False`.
- Number Slider: `Spatial direction [deg]`, 0–360; start with 0.
- Curve parameter: `Gradient guide curve`; optional, containing one open curve.
- Text panel: `Gradient basis`, explaining the three modes below.

Do not copy someone else's referenced Rhino guide geometry as a required input. Leave the guide empty or reference your own curve.

### Component inputs and wiring

For a newly built component, use **No Type Hint** on its inputs. In particular, `guide_curve` must arrive as Rhino geometry, not a document GUID. Preserve tree access on the first two inputs.

| Input | Access | Connect from |
|---|---|---|
| `planes` | Tree | 04 `Carve stations.planes` |
| `curve_u` | Tree | 04 `Carve stations.u` |
| `box_x` | Item | 01 `Box.box_x` |
| `box_y` | Item | 01 `Box.box_y` |
| `spatial` | Item | New `Spatial gradient` toggle |
| `direction` | Item | New `Spatial direction [deg]` slider |
| `guide_curve` | Item, Optional | New `Gradient guide curve` parameter |

Outputs, in order: `u`, `info`.

Replace this existing connection:

```text
Carve stations.u → Motion values (carve).u
```

With:

```text
Carve stations.u      → Gradient position.curve_u
Carve stations.planes → Gradient position.planes
Gradient position.u  → Motion values (carve).u
```

Remove the old direct source from `Motion values (carve).u`; do not leave both sources connected.

### Behaviour

| Setting | Parameter progression |
|---|---|
| Spatial = False | Original behaviour: 0 at each work curve's start, 1 at its end. |
| Spatial = True, guide empty | Project XY positions along the direction slider, normalized across the box. 0° = +X; 90° = +Y. |
| Spatial = True, guide connected | Find the nearest point on the guide in XY, then use its normalized arc length from start to end. |

The existing `Motion graph` maps this position to a weight, which interpolates the existing start/end values. It feeds both carving and stamping parameter calculations through the existing motion component. A parameter still only affects the motion classes that use it.

Carving depth continues to use the selected Large/Medium/Small depth range, interpolated with that weight. **The three depth panels have not been replaced by one shared depth panel.**

This addition does not change curve order, pattern assignment, work-point count/spacing, the `Z graph`, or robot export structure. Turning it off restores the original position input for the same design settings.

## 2. 08 PREVIEW — colour and visibility controls

Copy the entire group, including `Preview geometry`, `Plane display size [mm]`, the count panel, the 15 Custom Preview components, their swatches, and their row groups.

### Preview geometry inputs

Use **No Type Hint**. Keep all four tree inputs connected, including the stamp-target tree when it contains no targets. Mesh inputs are optional; `plane_size` is required.

| Input | Access | Connect from |
|---|---|---|
| `planes` | Tree | 04 `Carve stations.planes` |
| `station` | Tree | 04 `Carve stations.station` |
| `carve_targets` | Tree | 05 `Travel + check (carve).planes` |
| `stamp_targets` | Tree | 05 `Travel + check (stamps).planes` |
| `imprint` | Item, Optional | 06 `Imprint.imprint` |
| `estimated` | Item, Optional | 06B `Surface estimate.preview`, or leave empty |
| `carve_tool` | Item, Optional | 05 `Travel + check (carve).tool_preview` |
| `stamp_tool` | Item, Optional | 05 `Travel + check (stamps).tool_preview` |
| `plane_size` | Item | `Plane display size [mm]`; initial value 10 |

Outputs, in order: `work_frames`, `robot_frames`, `carve_path`, `stamp_path`, `imprint_view`, `estimated_view`, `carve_tool_view`, `stamp_tool_view`, `info`.

Use the **checked planes from 05** for robot preview, rather than the raw targets from 04. The adapter preserves all provided targets, including approach and retreat, and draws a separate path for each operation. These are planned TCP paths, not a robot-joint or collision simulation.

### Custom Preview connections

For each row, connect the listed geometry to Custom Preview `G`, and its own Colour Swatch to `M`. Allow empty geometry inputs for optional rows. Connect adapter `info` to the plane-count panel.

| Preview row | Geometry source |
|---|---|
| Box | 01 `Box.panels` |
| Sand imprint | Adapter `imprint_view` |
| Estimated sand (side) | Adapter `estimated_view` |
| Work planes | Adapter `work_frames` |
| Robot planes — ALL | Adapter `robot_frames` |
| Carving tool | Adapter `carve_tool_view` |
| Stamp tool | Adapter `stamp_tool_view` |
| Design curves | Existing `Design curves` parameter |
| Gradient guide | New `Gradient guide curve` parameter |
| Grid lines | 02 `Grid.grid_lines` |
| Grid points | 02 `Grid.points` |
| Carving robot path | Adapter `carve_path` |
| Stamp robot paths | Adapter `stamp_path` |
| Rejected geometry | Both 05 `blocked` outputs and 02 `Grid.excluded` |
| Attractor | Existing optional Attractor parameter |

Plane outlines and normal lines allow the swatches to control their colour. Meshes are duplicated and vertex colours are cleared only on the display copies; original meshes remain unchanged. The plane-size slider changes display size only.

Double-click a swatch to change colour/opacity. Use each Custom Preview's Preview On/Off to control visibility. Turn off duplicate native previews on geometry-producing components, including Grid if it is also visible. Do not disable the source components or alter their existing downstream connections.

## 3. Optional 06B — estimated carved surface

This group estimates a sand heightfield by sweeping the tool geometry, removing intersected material, redistributing a selected fraction around the cut, and relaxing slopes after each curve. It starts from a flat bed on every recompute and processes curves in order.

Copy the entire group from the current GH file, including its embedded `Surface estimate` script and controls. All inputs use Item access; use No Type Hint when rebuilding, especially for `carve_mesh` and `carve_tcp`.

| Input | External source / control |
|---|---|
| `sequence` | 04 `Curve operations.carving` |
| `checked` | 05 `Travel + check (carve).checked`; optional fallback exists, but connect it for checked preview |
| `carve_mesh` | 05 `Tool.carve_mesh` |
| `carve_tcp` | 05 `Tool.carve_tcp` |
| `folder` | 01 `Box.folder` |
| `preview_model` | Copied model-path panel; match the selected carving tool if fallback is used |
| `box_x`, `box_y` | 01 Box dimensions |
| `sand_z` | Existing `Sand Z [mm]` |
| `resolution` | `Resolution [mm]` |
| `pileup` | `Pileup ratio [0-1]` |
| `spread` | `Spread radius [mm]` |
| `slope` | `Slope assumption [deg]` |
| `update` | `Update surface` toggle |

Outputs: `surface` in box coordinates, `preview` shifted sideways by 1.25 × box width, and `info` for status/volume reporting. Connect `preview` to the 08 adapter's `estimated` input; keep `surface` out of motion-generation inputs.

The estimator is **uncalibrated and preview-only**. It does not measure the real sand, adjust stamping heights, or modify exported robot targets. It does not model cohesion or speed-dependent material behaviour. If this feature is not needed, omit 06B and its estimated-sand preview row; the remaining gradient and preview features still work.

## Experimental values are separate from feature integration

These notable values differ between the saved teammate baseline and the current saved file. They are experiment settings, not required settings for the added features. Keep your own values when merging.

| Control | Baseline | Current saved file |
|---|---|---|
| Count X | 23 | 17 |
| Count Y | 10 | 9 |
| X gap START [mm] | 50 | 30 |
| Row shift END [mm] | 12 | 0 |
| Edge margin [mm] | 30 | 50 |
| Large every | 3 | 1 |
| Large pattern | `34` | `1` |
| Large depth [mm] | `30,40` | `40,40` |

The existing Large/Medium/Small classification, numeric carving motions 1–5, letter stamp motions, Continuous option and robot checks were already in the teammate baseline. They are not new additions from this integration.

## Verification

- This review read the saved GH archive without opening or solving another GH document, and did not modify the GH file.
- All 96 original objects are retained. The saved file has 165 objects: 5 spatial controls/helper objects, 11 surface-estimator objects, 50 preview objects, and 3 additional unnamed groups.
- All 11 original Python script texts match the baseline exactly. Among original script inputs, only the source of `Motion values (carve).u` changed. Original floating-parameter source connections are unchanged.
- Earlier integration checks confirmed identical motion outputs with Spatial=False and identical robot outputs before/after adding the preview controls, with the same design inputs. Guide mapping was tested against expected normalized lengths.
- Current external motion-library, sender, settings and existing exported-JSON files were independently compared with the pre-integration hashes and Git HEAD.
- After merging into your own file, compare the same design with Spatial=False before/after; verify identical operation and target counts. Then test Spatial=True using a simple open guide. Check that preview toggles do not change the job output.
- No real-robot test or real-sand calibration was performed as part of this handoff review.

## Appendix A — exact Gradient position script

Use the input/output names and access settings listed above. This is a plain Python 3 script, not a Script_Instance class.

```python
import math as m
import Rhino.Geometry as rg
from Grasshopper import DataTree

# 1. Keep the original curve positions unless spatial mode is selected.
u = curve_u
info = "Along curve: start -> end"
if spatial:
    u = DataTree[float]()
    # 2. Measure a separate open guide in XY, or keep the box-direction fallback.
    guide = None
    if guide_curve is not None:
        guide = guide_curve.DuplicateCurve()
        guide.Transform(rg.Transform.PlanarProjection(rg.Plane.WorldXY))
        length = guide.GetLength()
        if not guide.IsValid or guide.IsClosed or length <= 1e-9:
            raise ValueError("Gradient guide curve must be open with non-zero length in XY.")
        info = "Guide curve: nearest XY point, length from start (0) to end (1)"
    else:
        dx, dy = m.cos(m.radians(direction)), m.sin(m.radians(direction))
        ends = [0.0, box_x * dx, box_y * dy, box_x * dx + box_y * dy]
        lo, hi = min(ends), max(ends)
        info = "Spatial: {} deg | 0=+X, 90=+Y, 180=-X, 270=-Y".format(direction)

    # 3. Map each work point without changing tree paths or point order.
    for path, branch in zip(planes.Paths, planes.Branches):
        u.EnsurePath(path)
        for plane in branch:
            p = plane.Origin
            if guide is not None:
                ok, t = guide.ClosestPoint(rg.Point3d(p.X, p.Y, 0))
                if not ok:
                    raise ValueError("Cannot find the nearest point on Gradient guide curve.")
                value = 0.0 if t <= guide.Domain.T0 else guide.GetLength(rg.Interval(guide.Domain.T0, t)) / length
            else:
                value = (p.X * dx + p.Y * dy - lo) / (hi - lo)
            u.Add(min(max(value, 0.0), 1.0), path)
ghenv.Component.Message = ("Guide curve" if guide_curve is not None else "Spatial") if spatial else "Along curve"
```

## Appendix B — exact Preview geometry script

```python
import Rhino.Geometry as rg

# 1. Show plane orientation as colourable outlines and short normal lines.
def outlines(items):
    r = plane_size / 2.0
    result = []
    for p in items:
        result.append(rg.Rectangle3d(p, rg.Interval(-r, r), rg.Interval(-r, r)).ToNurbsCurve())
        result.append(rg.LineCurve(p.Origin, p.Origin + p.ZAxis * r))
    return result

# 2. Keep only design work stations here; show all checked robot targets separately.
work = [p for pb, sb in zip(planes.Branches, station.Branches) for p, flag in zip(pb, sb) if flag]
work_frames = outlines(work)
carve = [list(b) for b in carve_targets.Branches]
stamp = [list(b) for b in stamp_targets.Branches]
robot_frames = outlines([p for b in carve + stamp for p in b])

# 3. Keep each operation's complete path, including approach and retreat.
carve_path = [rg.PolylineCurve([p.Origin for p in b]) for b in carve if len(b) > 1]
stamp_path = [rg.PolylineCurve([p.Origin for p in b]) for b in stamp if len(b) > 1]

# 4. Colour only preview copies; preserve source meshes and their vertex colours.
def plain_mesh(source):
    if source is None:
        return None
    view = source.DuplicateMesh()
    view.VertexColors.Clear()
    return view

imprint_view = plain_mesh(imprint)
estimated_view = plain_mesh(estimated)
carve_tool_view = plain_mesh(carve_tool)
stamp_tool_view = plain_mesh(stamp_tool)
info = "{} work planes | {} robot planes (all targets)".format(len(work), sum(len(b) for b in carve + stamp))
ghenv.Component.Message = "Display only"
```
