"""Solver + player helpers for the sand_scape robot simulation (same split as the 05_3DP UR5 sim).

Solver component : Sim = sand_sim.solve(...)   (IK for every target + collision check, cached)
Player component : sand_sim.Player state, slider fit, Play, viewport timeline (a DisplayConduit, so it shows even
                   while the component preview is off and the geometry is drawn by the Custom Previews).
"""
import math
import Rhino
import Rhino.Geometry as rg
import scriptcontext as sc
import System
import System.Drawing as sd
import Grasshopper

import G6_ur10e_sim_weijiun as ur10e_sim
import G6_sand_path_weijiun as sand_path

VERSION = 8                  # bump when Sim changes, so cached Sims and the conduit are rebuilt
NEAR_LIMIT_DEG = 10.0        # joint closer than this to its limit = warning
SINGULAR_DEG = 5.0           # wrist A5 / elbow A3 within this of 0 or 180 deg = singular
SHOULDER_MM = 250.0          # wrist centre closer than this to the base axis = shoulder singularity (UR d4 = 174)
FLIP_DEG = 30.0              # joint jump between two targets reported as a flip ...
FLIP_DEG_PER_MM = 0.5        # ... when it is also large compared with the TCP move
SEED = [-244.01, -64.82, 109.19, -131.69, -90.17, 73.19]   # real robot pose at the box corner (2026-12-01), IK starts here
PLAY_SECONDS = 20.0          # whole path in about this time when Play is on
BLUE = sd.Color.FromArgb(40, 90, 230)
RED = sd.Color.FromArgb(230, 40, 40)
ORANGE = sd.Color.FromArgb(240, 130, 40)
MAGENTA = sd.Color.FromArgb(220, 40, 220)


LINK_NAMES = ["base", "shoulder", "upper arm", "forearm", "wrist 1", "wrist 2", "wrist 3"]


def _xf(pl):
    return rg.Transform.PlaneToPlane(rg.Plane.WorldXY, pl)


def flange_of(tcp_plane, tool_plane):
    """flange (tool0) plane for a TCP target; tool_plane = TCP in the flange frame"""
    ok, inv_tool = _xf(tool_plane).TryGetInverse()
    f = rg.Plane.WorldXY
    f.Transform(_xf(tcp_plane) * inv_tool)
    return f


def _mesh(g):
    if isinstance(g, rg.Mesh):
        return g
    if isinstance(g, rg.Brep):
        ms = rg.Mesh.CreateFromBrep(g, rg.MeshingParameters.FastRenderMesh)
        m = rg.Mesh()
        for x in ms or []:
            m.Append(x)
        return m
    if isinstance(g, rg.Extrusion):
        return _mesh(g.ToBrep())
    if isinstance(g, rg.Box):
        return rg.Mesh.CreateFromBox(g, 1, 1, 1)
    return None


def _angle_between(a, b):
    # rotation angle (deg) between two planes
    t = (a.XAxis * b.XAxis + a.YAxis * b.YAxis + a.ZAxis * b.ZAxis - 1.0) / 2.0
    return math.degrees(math.acos(max(-1.0, min(1.0, t))))


class Sim(object):
    """IK + collision result for a whole path. len(sim) = number of targets.
    tool_plane : TCP in the flange frame. tool_geo : tool geometry in the flange frame (Meshes or Breps)."""

    def __init__(self, targets, labels, tamp_pts, base, tool_plane, tool_geo, seed, source):
        self.targets, self.labels, self.tamp_pts = targets, labels, tamp_pts
        self.base, self.tool_geo, self.source = base, tool_geo, source
        self.tool_planes = list(tool_plane) if isinstance(tool_plane, (list, tuple)) else [tool_plane] * len(targets)
        self.tool_plane = self.tool_planes[0]
        self.off = self.tool_plane.OriginZ
        self.flanges = [flange_of(t, tp) for t, tp in zip(targets, self.tool_planes)]
        self.qs, self.errs = [], []
        s = seed
        for f in self.flanges:
            q, e = ur10e_sim.ik_flange(f, base, s)
            self.qs.append(q)
            self.errs.append(e)
            s = q
        self.reach = [e <= 1.0 for e in self.errs]
        self.collisions = {}          # target index -> "part / obstacle"
        self.checked_every = 0

    def __len__(self):
        return len(self.targets)

    def __repr__(self):
        bad = self.reach.count(False)
        return "Sim(%s path, %d targets, %s, %d collisions)" % (
            self.source, len(self), "all reachable" if not bad else "%d out of reach" % bad, len(self.collisions))

    def clamp(self, i):
        return max(0, min(len(self) - 1, int(i)))

    def parts(self, i):
        """[(name, geometry)] robot links + tool at target i, world coords"""
        i = self.clamp(i)
        robot, frames, tool0 = ur10e_sim.pose(self.base, self.qs[i])
        out = list(zip(LINK_NAMES, robot))
        x = _xf(tool0)
        for k, g in enumerate(self.tool_geo):
            d = g.Duplicate()
            d.Transform(x)
            out.append(("tool %d" % k, d))
        return out, tool0

    def pose(self, i):
        """robot meshes, tool geometry, tool0 plane, q at target i"""
        parts, tool0 = self.parts(i)
        robot = [g for n, g in parts if not n.startswith("tool")]
        tool = [g for n, g in parts if n.startswith("tool")]
        return robot, tool, tool0, self.qs[self.clamp(i)]

    def check_collisions(self, obstacles, every=1):
        """Three checks, all written into self.collisions (target index -> "part / reason"), first found wins:
        1. robot links + tool against obstacles (box, divider ...), every N-th target and the last one
        2. self collision: tool / wrists / forearm against the base, shoulder and upper arm, same targets
        3. joint angles on every target: near a joint limit, wrist / elbow / shoulder singularity, joint flip
        A mesh hit = the meshes intersect (Intersection.MeshMeshFast) after a bounding-box test."""
        obs = []
        for k, g in enumerate(obstacles):
            m = _mesh(g)
            if m is not None and m.Vertices.Count:
                obs.append(("obstacle %d" % k, m, m.GetBoundingBox(True)))
        self.collisions, self.checked_every = {}, max(1, int(every))
        idx = list(range(0, len(self), self.checked_every))
        if idx and idx[-1] != len(self) - 1:
            idx.append(len(self) - 1)
        for i in idx:
            parts, _ = self.parts(i)
            meshes = [(name, _mesh(g)) for name, g in parts]
            meshes = [(name, m, m.GetBoundingBox(True)) for name, m in meshes if m is not None]
            hit = self._mesh_hits(meshes, obs)
            if hit:
                self.collisions[i] = hit
        for i, text in self.joint_issues().items():
            self.collisions.setdefault(i, text)

    def _mesh_hits(self, meshes, obs):
        # 1. obstacles
        for name, m, bb in meshes:
            for oname, om, obb in obs:
                if rg.BoundingBox.Intersection(bb, obb).IsValid:
                    lines = rg.Intersect.Intersection.MeshMeshFast(m, om)
                    if lines is not None and len(lines) > 0:
                        return "%s / %s" % (name, oname)
        # 2. self collision, only parts that are not next to each other
        moving = [x for x in meshes if x[0].startswith("tool") or x[0] in ("wrist 1", "wrist 2", "wrist 3", "forearm")]
        fixed = [x for x in meshes if x[0] in ("base", "shoulder", "upper arm")]
        for name, m, bb in moving:
            for fname, fm, fbb in fixed:
                if name == "forearm" and fname == "upper arm":
                    continue                       # elbow joint: the meshes touch there anyway
                if rg.BoundingBox.Intersection(bb, fbb).IsValid:
                    lines = rg.Intersect.Intersection.MeshMeshFast(m, fm)
                    if lines is not None and len(lines) > 0:
                        return "%s / self (%s)" % (name, fname)
        return ""

    def joint_issues(self):
        """joint angle problems per target: near limit, singular, flip (big joint jump for a small TCP move)"""
        issues = {}
        names = ["base", "shoulder", "upper arm", "forearm", "wrist 1", "wrist 2"]   # the link each joint moves
        prev, prev_p = None, None
        for i, q in enumerate(self.qs):
            for j, v in enumerate(q):
                limit = 180.0 if j == 2 else 360.0  # UR10e: elbow +-180, the other joints +-360 (URDF limits)
                if abs(v) > limit - NEAR_LIMIT_DEG:
                    issues.setdefault(i, "%s / joint %d near limit (%.0f deg)" % (names[j], j + 1, v))
            if abs(math.sin(math.radians(q[4]))) < math.sin(math.radians(SINGULAR_DEG)):
                issues.setdefault(i, "wrist 2 / wrist singular (A5 %.1f deg)" % q[4])
            if abs(math.sin(math.radians(q[2]))) < math.sin(math.radians(SINGULAR_DEG)):
                issues.setdefault(i, "forearm / elbow singular, arm straight (A3 %.1f deg)" % q[2])
            T = ur10e_sim.dh_fk([math.radians(v) for v in q])
            wc = [T[r][3] - T[r][2] * ur10e_sim.DH_D[5] for r in range(3)]   # wrist centre
            if math.hypot(wc[0], wc[1]) < SHOULDER_MM:
                issues.setdefault(i, "shoulder / shoulder singular (wrist centre %.0f mm from the base axis)" % math.hypot(wc[0], wc[1]))
            p = self.targets[i]
            if prev is not None:
                step = max(abs(a - b) for a, b in zip(q, prev))
                move = p.Origin.DistanceTo(prev_p.Origin)
                turn = _angle_between(p, prev_p)   # the tool itself turns (e.g. the scoop): joints may turn too
                if step > FLIP_DEG and step > 2.0 * turn + FLIP_DEG_PER_MM * move:
                    issues.setdefault(i, "wrist 3 / joint flip (%.0f deg for %.0f mm, tool turns %.0f deg)" % (step, move, turn))
            prev, prev_p = q, p
        return issues

    def hit_geometry(self, i):
        """the part that collides at target i (empty if none or not checked)"""
        i = self.clamp(i)
        if i not in self.collisions:
            return []
        name = self.collisions[i].split(" / ")[0]
        parts, _ = self.parts(i)
        return [g for n, g in parts if n == name]


def solve(targets_in, box_plane, base, disc_d, tool_plane=None, tool_mesh=None, seed=None,
          obstacles=None, collision=True, every=5):
    base = base or rg.Plane.WorldXY
    dd = float(disc_d) if disc_d else 40.0
    tamper_geo, off = ur10e_sim.tamper(rg.Plane.WorldXY, disc_d=dd)
    if not isinstance(tool_plane, rg.Plane):
        tool_plane = rg.Plane(rg.Point3d(0, 0, off), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
    tool_geo = [g for g in (tool_mesh or []) if isinstance(g, (rg.Mesh, rg.Brep))] or tamper_geo
    seed = [float(v) for v in seed][:6] if seed and len(seed) >= 6 else SEED
    if targets_in:
        tg, pts, labels = sand_path.from_input(targets_in, box_plane)
        source = "user"
    else:
        tg, pts, labels = sand_path.example_strips(box_plane)
        source = "example"
    if not tg:
        return None
    sig = (VERSION, source, str(base), str(tool_plane), dd, len(tool_mesh or []), tuple(seed),
           tuple((round(p.OriginX, 2), round(p.OriginY, 2), round(p.OriginZ, 2),
                  round(p.ZAxis.Z, 4), round(p.XAxis.X, 4)) for p in tg))
    cache = sc.sticky.get("sand_sim_solve")
    if cache and cache[0] == sig:
        sim = cache[1]
    else:
        sim = Sim(tg, labels, pts, base, tool_plane, tool_geo, seed, source)
        sc.sticky["sand_sim_solve"] = (sig, sim)
        sc.sticky.pop("sand_sim_coll", None)
    obstacles = [g for g in (obstacles or []) if g is not None] if collision else []
    meshes = [_mesh(g) for g in obstacles]
    csig = (id(sim), int(every or 1), tuple(str(m.GetBoundingBox(True)) for m in meshes if m is not None))
    if sc.sticky.get("sand_sim_coll") != csig:
        sim.check_collisions(obstacles, every or 1)
        sc.sticky["sand_sim_coll"] = csig
    return sim


# ---------------------------------------------------------------- player: slider fit, play, timeline
def as_int(v):
    return int(round(float(str(v).replace(",", "."))))


def as_dec(v):
    return System.Decimal.Parse(str(int(v)))


STATE = sc.sticky.setdefault("sand_sim_player", {"n": 1, "comp": None, "play": False, "bar": None, "show": True})


def index_slider():
    comp = STATE.get("comp")
    if comp is None:
        return None
    for p in comp.Params.Input:
        if p.Name == "Index":
            for s in p.Sources:
                if isinstance(s, Grasshopper.Kernel.Special.GH_NumberSlider):
                    return s
    return None


def _fit(doc):
    s = index_slider()
    if s is not None:
        s.Slider.Type = Grasshopper.GUI.Base.GH_SliderAccuracy.Integer
        s.Slider.Minimum = as_dec(0)
        s.Slider.Maximum = as_dec(max(STATE["n"] - 1, 1))
        s.ExpireSolution(False)


def _advance(doc):
    s = index_slider()
    if s is None or not STATE["play"]:
        return
    step = max(1, int(round(STATE["n"] / (PLAY_SECONDS * 25.0))))
    v = as_int(s.CurrentValue) + step
    if v >= STATE["n"] - 1:
        v, STATE["play"] = STATE["n"] - 1, False
    s.SetSliderValue(as_dec(v))
    s.ExpireSolution(False)


def tick(comp, sim, play):
    """call from the player's RunScript: keeps the slider max = len(sim)-1 and moves it while Play is on"""
    STATE["comp"], STATE["n"], STATE["play"] = comp, len(sim), bool(play)
    doc = comp.OnPingDocument()
    s = index_slider()
    if s is not None and as_int(s.Slider.Maximum) != len(sim) - 1:
        doc.ScheduleSolution(1, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_fit))
    if play and s is not None and as_int(s.CurrentValue) < len(sim) - 1:
        doc.ScheduleSolution(40, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(_advance))


class Timeline(Rhino.Display.DisplayConduit):
    """play symbol + track + index text at the top left of every viewport"""

    def DrawForeground(self, e):
        bar = STATE.get("bar")
        if not bar or not STATE.get("show", True):
            return
        n, i, label, reach_bad, ok_here, coll = bar
        d = e.Display
        width = e.Viewport.Bounds.Width
        bx, by, bs = 20, 30, 30
        x0, x1, y = bx + bs + 14, max(bx + bs + 200, width - 220), by + bs // 2
        d.Draw2dRectangle(sd.Rectangle(bx, by, bs, bs), BLUE, 2, sd.Color.FromArgb(40, 90, 110, 255))
        if STATE.get("play"):
            for xx in (bx + 10, bx + 18):
                d.Draw2dLine(sd.PointF(xx, by + 8), sd.PointF(xx, by + bs - 8), BLUE, 4)
        else:
            for k in range(13):
                h = 14 - k * 14.0 / 13
                d.Draw2dLine(sd.PointF(bx + 10 + k, y - h / 2), sd.PointF(bx + 10 + k, y + h / 2), BLUE, 1.5)
        f = i / float(max(n - 1, 1))
        d.Draw2dLine(sd.PointF(x0, y), sd.PointF(x1, y), sd.Color.FromArgb(150, 90, 110, 255), 2)
        xi = x0 + (x1 - x0) * f
        d.Draw2dLine(sd.PointF(x0, y), sd.PointF(xi, y), BLUE, 4)
        for k in reach_bad:                                   # magenta ticks below = out of reach
            xm = x0 + (x1 - x0) * k / float(max(n - 1, 1))
            d.Draw2dLine(sd.PointF(xm, y + 5), sd.PointF(xm, y + 12), MAGENTA, 1)
        for k in coll:                                        # red ticks above = collision
            xm = x0 + (x1 - x0) * k / float(max(n - 1, 1))
            d.Draw2dLine(sd.PointF(xm, y - 12), sd.PointF(xm, y - 5), RED, 2)
        c = BLUE if ok_here else RED
        d.Draw2dRectangle(sd.Rectangle(int(xi) - 5, y - 11, 10, 22), c, 1, c)
        d.Draw2dText("%d / %d" % (i, n - 1), c, rg.Point2d(x1 + 14, by - 4), False, 24, "Arial")
        d.Draw2dText(label, ORANGE if label == "tamp" else BLUE, rg.Point2d(x1 + 14, by + 24), False, 12, "Arial")
        if STATE.get("hit_text"):
            d.Draw2dText("COLLISION: " + STATE["hit_text"], RED, rg.Point2d(x0, by + bs + 8), False, 14, "Arial")


def timeline(show, sim, i):
    """update the bar data and make sure exactly one conduit is on"""
    STATE["show"] = show is not False
    j = sim.clamp(i)
    coll = getattr(sim, "collisions", {})
    STATE["hit_text"] = coll.get(j, "")
    STATE["bar"] = (len(sim), j, sim.labels[j], [k for k, ok in enumerate(sim.reach) if not ok],
                    sim.reach[j] and j not in coll, sorted(coll))
    con = sc.sticky.get("sand_sim_conduit")
    if con is not None and getattr(con, "version", 0) != VERSION:
        con.Enabled = False                     # module was reloaded: replace the old conduit
        con = None
    if con is None:
        con = Timeline()
        con.version = VERSION
        sc.sticky["sand_sim_conduit"] = con
    con.Enabled = True


# ---------------------------------------------------------------- course workflow: Sequence (sand_operation) -> Sim
# sim-only placeholder for where the box sits in front of the robot, used while config.json still has the
# placeholder wobj (0,0,0 / 100,0,0 / 0,100,0). From the photo, NOT measured. Never written to config.json.
# 2026-12-01: copy of the measured wobj in G6_config.json (TCP Sand_01), only a fallback if the config is reset
SIM_WOBJ_PLACEHOLDER = ((581.47, -1046.06, 85.72), (589.22, -448.10, 82.43), (181.28, -1045.00, 82.41))
TOOL_TURN_DEG = 180.0        # the shovel is mounted turned 180 deg about the flange z-axis vs config.json / the obj


def wobj_points(config):
    w = config["wobj"]
    pts = (tuple(w["origin"]), tuple(w["xaxis"]), tuple(w["xypoint"]))
    placeholder = pts == ((0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (0.0, 100.0, 0.0))
    return (SIM_WOBJ_PLACEHOLDER if placeholder else pts), placeholder


def robot_base_in_box(origin, xaxis, xypoint):
    """wobj (box frame in robot BASE coords, like send_to_robot.py) -> the robot BASE plane in box coords"""
    o = rg.Point3d(*origin)
    wobj = rg.Plane(o, rg.Point3d(*xaxis) - o, rg.Point3d(*xypoint) - o)
    ok, inv = rg.Transform.PlaneToPlane(rg.Plane.WorldXY, wobj).TryGetInverse()
    base = rg.Plane.WorldXY
    base.Transform(inv)
    return base


def _plane(frame):
    return rg.Plane(rg.Point3d(*frame.point), rg.Vector3d(*frame.xaxis), rg.Vector3d(*frame.yaxis))


def _turn_xf():
    return rg.Transform.Rotation(math.radians(TOOL_TURN_DEG), rg.Vector3d.ZAxis, rg.Point3d.Origin)


def _turned(plane):
    p = rg.Plane(plane)
    p.Transform(_turn_xf())
    return p


def solve_sequence(sequence, config, tool_mesh, obstacles=None, every=1, seed=None, tool_tcp=None, turn_deg=TOOL_TURN_DEG):
    """sand_operation.Sequence (frames in the box frame) -> Sim placed in the box frame.
    Each frame uses the TCP of its operation class, or tool_tcp (rg.Plane, flange coords) for every frame if given.
    turn_deg turns the TCP and the tool mesh about the flange z-axis (shovel 180, spiral tool 0).
    Returns (sim, wobj_is_placeholder)."""
    turn = rg.Transform.Rotation(math.radians(turn_deg), rg.Vector3d.ZAxis, rg.Point3d.Origin)
    targets, tools, labels = [], [], []
    for op in sequence.operations:
        frames = op.get_frames()
        for k, f in enumerate(frames):
            targets.append(_plane(f))
            tcp = rg.Plane(tool_tcp) if tool_tcp is not None else _plane(op.TCP)
            tcp.Transform(turn)
            tools.append(tcp)
            labels.append("%s %d/%d" % (op.__class__.__name__, k + 1, len(frames)))
    if not targets:
        return None, True
    pts, placeholder = wobj_points(config)
    base = robot_base_in_box(*pts)
    seed = [float(v) for v in seed][:6] if seed and len(seed) >= 6 else SEED
    geo = []
    for g in (tool_mesh or []):
        if isinstance(g, (rg.Mesh, rg.Brep)):
            g = g.Duplicate()
            g.Transform(turn)         # the real tool sits turned on the flange, like its TCP
            geo.append(g)
    sig = (VERSION, "seq", str(base), tuple(str(t) for t in tools), len(geo), tuple(seed),
           tuple((round(p.OriginX, 2), round(p.OriginY, 2), round(p.OriginZ, 2),
                  round(p.ZAxis.X, 4), round(p.ZAxis.Y, 4), round(p.ZAxis.Z, 4), round(p.XAxis.X, 4)) for p in targets))
    cache = sc.sticky.get("sand_sim_seq")
    if cache and cache[0] == sig:
        sim = cache[1]
    else:
        sim = Sim(targets, labels, [t.Origin for t in targets], base, tools, geo, seed, "sequence")
        sc.sticky["sand_sim_seq"] = (sig, sim)
        sc.sticky.pop("sand_sim_seq_coll", None)
    obstacles = [g for g in (obstacles or []) if g is not None]
    meshes = [_mesh(g) for g in obstacles]
    csig = (id(sim), int(every or 1), tuple(str(m.GetBoundingBox(True)) for m in meshes if m is not None))
    if sc.sticky.get("sand_sim_seq_coll") != csig:
        sim.check_collisions(obstacles, every or 1)
        sc.sticky["sand_sim_seq_coll"] = csig
    return sim, placeholder
