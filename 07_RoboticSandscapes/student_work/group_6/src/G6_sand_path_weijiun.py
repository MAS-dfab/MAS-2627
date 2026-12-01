"""Example tamping path for the work box (placeholder design: 3 compacted strips = future walls between fins).

All heights are measured from the box INNER bottom (inner_bottom plane from the Work Box component), mm.
Each tamp point = 3 targets: above (hop) -> down to tamp depth -> back up. Between strips the tool goes to safe height.
In the real run the 'down' move is a ForceMode press (stop at target force); here it is a position target.
TCP planes point DOWN (Z = -box Z), X along the box long side.
"""
import Rhino.Geometry as rg


def tool_down(box_plane, x, y, z):
    o = box_plane.PointAt(x, y, z)
    return rg.Plane(o, box_plane.XAxis, -box_plane.YAxis)          # Z = X x (-Y) = -Z_box


def example_strips(box_plane, strips_y=(-100.0, 0.0, 100.0), x_range=(-240.0, 240.0), step=30.0,
                   layer_top=35.0, tamp_z=25.0, hop=10.0, safe=80.0):
    """returns (targets, tamp_points, labels). labels per target: 'safe' / 'hop' / 'tamp'."""
    targets, labels, pts = [], [], []
    n = int(round((x_range[1] - x_range[0]) / step)) + 1
    xs = [x_range[0] + i * step for i in range(n)]
    for k, y in enumerate(strips_y):
        row = xs if k % 2 == 0 else xs[::-1]                       # serpentine
        targets.append(tool_down(box_plane, row[0], y, safe)); labels.append("safe")
        for x in row:
            targets.append(tool_down(box_plane, x, y, layer_top + hop)); labels.append("hop")
            targets.append(tool_down(box_plane, x, y, tamp_z)); labels.append("tamp")
            targets.append(tool_down(box_plane, x, y, layer_top + hop)); labels.append("hop")
            pts.append(box_plane.PointAt(x, y, tamp_z))
        targets.append(tool_down(box_plane, row[-1], y, safe)); labels.append("safe")
    return targets, pts, labels


def from_input(items, box_plane):
    """user path -> (targets, points, labels).
    Planes  : used as TCP frames as they are (Z = tool axis, pointing into the sand).
    Curves  : polylines use their vertices, other curves are divided every 10 mm; each point becomes a tool-down frame.
    Points  : each point becomes a tool-down frame.
    Tool-down frame = X along the box long side, Z = -box Z (same as the example path). Mixed lists are fine, order kept."""
    targets = []
    for it in items:
        g = it.Value if hasattr(it, "Value") else it
        if isinstance(g, rg.Plane):
            targets.append(rg.Plane(g)); continue
        pts = []
        if isinstance(g, rg.Point3d):
            pts = [g]
        elif isinstance(g, rg.Point):
            pts = [g.Location]
        elif isinstance(g, rg.Polyline):
            pts = list(g)
        elif isinstance(g, rg.Curve):
            ok, pl = g.TryGetPolyline()
            if ok:
                pts = list(pl)
            else:
                ts = g.DivideByLength(10.0, True) or []
                pts = [g.PointAt(t) for t in ts] + ([g.PointAtEnd] if not g.IsClosed else [])
        for p in pts:
            targets.append(rg.Plane(p, box_plane.XAxis, -box_plane.YAxis))
    return targets, [t.Origin for t in targets], ["user"] * len(targets)


def at_param(targets, t):
    """plane at normalised arc-length t (0..1) along the TCP polyline (orientation of the segment start)."""
    pl = rg.Polyline([p.Origin for p in targets])
    crv = pl.ToPolylineCurve()
    t = max(0.0, min(1.0, float(t)))
    L = crv.GetLength()
    ok, par = crv.LengthParameter(t * L)
    i = min(int(par), len(targets) - 1)
    p = rg.Plane(targets[i]); p.Origin = crv.PointAt(par)
    done = crv.Trim(crv.Domain.T0, par) if par > crv.Domain.T0 + 1e-9 else None
    return p, crv, done, i
