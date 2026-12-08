"""UR10e simulation for Rhino 8 (CPython): real visual meshes posed by joint values, read from src/G6_ur10e_model_weijiun/ur10e.urdf.

Use (Grasshopper Python 3 component):
    import ur10e_sim
    meshes, frames, tcp = ur10e_sim.pose(base_plane, q_deg)

base_plane : the robot BASE frame as URScript / compas_urc / the teach pendant use it ("base" link), in mm.
             The URDF base_link is this frame turned 180 deg about Z (the URDF does that, we follow it).
q_deg      : 6 joint values in degrees [base, shoulder, elbow, wrist1, wrist2, wrist3] (same as the pendant).
returns    : meshes = 7 Rhino meshes (base..wrist3) in mm, frames = dict link -> Plane, tcp = tool0 Plane (flange).

FK follows the URDF: child = parent * T(origin xyz, rpy) * Rot(axis, q). rpy = Rz(yaw) Ry(pitch) Rx(roll).
Meshes are parsed once per Rhino session (cached in scriptcontext.sticky).
"""
import os, math
import xml.etree.ElementTree as ET
import Rhino.Geometry as rg
import scriptcontext as sc

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "G6_ur10e_model_weijiun")
URDF = os.path.join(DIR, "ur10e.urdf")
REVOLUTE = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint",
            "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]
MESH_LINKS = ["base_link_inertia", "shoulder_link", "upper_arm_link", "forearm_link",
              "wrist_1_link", "wrist_2_link", "wrist_3_link"]


def _f3(s):
    return [float(v) for v in (s or "0 0 0").split()]


def _xf(xyz, rpy):
    """URDF origin (m, rad) -> Rhino Transform in mm"""
    t = rg.Transform.Translation(xyz[0] * 1000.0, xyz[1] * 1000.0, xyz[2] * 1000.0)
    rz = rg.Transform.Rotation(rpy[2], rg.Vector3d.ZAxis, rg.Point3d.Origin)
    ry = rg.Transform.Rotation(rpy[1], rg.Vector3d.YAxis, rg.Point3d.Origin)
    rx = rg.Transform.Rotation(rpy[0], rg.Vector3d.XAxis, rg.Point3d.Origin)
    return t * rz * ry * rx


def _parse():
    root = ET.parse(URDF).getroot()
    joints = {}
    for j in root.findall("joint"):
        o = j.find("origin"); a = j.find("axis")
        joints[j.get("name")] = dict(
            type=j.get("type"), parent=j.find("parent").get("link"), child=j.find("child").get("link"),
            origin=_xf(_f3(o.get("xyz") if o is not None else None), _f3(o.get("rpy") if o is not None else None)),
            axis=rg.Vector3d(*_f3(a.get("xyz"))) if a is not None else rg.Vector3d.ZAxis)
    visuals = {}
    for l in root.findall("link"):
        v = l.find("visual")
        if v is None: continue
        o = v.find("origin"); m = v.find("geometry/mesh")
        visuals[l.get("name")] = (os.path.join(DIR, os.path.basename(m.get("filename"))),
                                  _xf(_f3(o.get("xyz")), _f3(o.get("rpy"))))
    return joints, visuals


def _obj(path):
    """minimal OBJ reader (v / f), metres -> mm"""
    m = rg.Mesh()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                x, y, z = line.split()[1:4]
                m.Vertices.Add(float(x) * 1000.0, float(y) * 1000.0, float(z) * 1000.0)
            elif line.startswith("f "):
                ids = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                for k in range(1, len(ids) - 1):
                    m.Faces.AddFace(ids[0], ids[k], ids[k + 1])
    m.Normals.ComputeNormals(); m.Compact()
    return m


def _model():
    key = "ur10e_sim_model_v1"
    if key not in sc.sticky:
        joints, visuals = _parse()
        meshes = {ln: (_obj(p), xf) for ln, (p, xf) in visuals.items()}
        sc.sticky[key] = (joints, meshes)
    return sc.sticky[key]


def link_xforms(base_plane, q_deg):
    """dict link -> world Transform. base_plane = URScript base frame."""
    joints, _ = _model()
    q = dict(zip(REVOLUTE, [math.radians(v) for v in (list(q_deg) + [0] * 6)[:6]]))
    # base (URScript) -> base_link: URDF joint base_link->base is Rz(pi), so base_link = base * Rz(pi)
    T = {"base": rg.Transform.PlaneToPlane(rg.Plane.WorldXY, base_plane)}
    T["base_link"] = T["base"] * rg.Transform.Rotation(math.pi, rg.Vector3d.ZAxis, rg.Point3d.Origin)
    pending = dict(joints)
    while pending:
        moved = False
        for name, j in list(pending.items()):
            if j["parent"] not in T: continue
            x = T[j["parent"]] * j["origin"]
            if j["type"] in ("revolute", "continuous"):
                x = x * rg.Transform.Rotation(q.get(name, 0.0), j["axis"], rg.Point3d.Origin)
            T.setdefault(j["child"], x)
            del pending[name]; moved = True
        if not moved: break
    return T


def _plane(x):
    p = rg.Plane.WorldXY; p.Transform(x); return p


# ---------------------------------------------------------------- IK (numeric, UR10e DH = same as URDF tool0, checked)
DH_D = [180.7, 0.0, 0.0, 174.15, 119.85, 116.55]
DH_A = [0.0, -612.7, -571.55, 0.0, 0.0, 0.0]
DH_AL = [math.pi / 2, 0.0, 0.0, math.pi / 2, -math.pi / 2, 0.0]


def _mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def dh_fk(q_rad):
    """tool0 pose in the BASE frame as 4x4 list (mm)"""
    T = [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]
    for i in range(6):
        ct, st = math.cos(q_rad[i]), math.sin(q_rad[i]); ca, sa = math.cos(DH_AL[i]), math.sin(DH_AL[i])
        T = _mm(T, [[ct, -st * ca, st * sa, DH_A[i] * ct], [st, ct * ca, -ct * sa, DH_A[i] * st],
                    [0.0, sa, ca, DH_D[i]], [0.0, 0.0, 0.0, 1.0]])
    return T


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _rotvec(M):
    """rotation vector (axis * angle, rad) of a 3x3 rotation matrix, also right near 180 deg"""
    tr = M[0][0] + M[1][1] + M[2][2]
    ang = math.acos(max(-1.0, min(1.0, (tr - 1.0) / 2.0)))
    if ang < 1e-9:
        return [0.0, 0.0, 0.0]
    if math.pi - ang < 1e-3:                       # 180 deg: axis from the diagonal
        x = math.sqrt(max(0.0, (M[0][0] + 1) / 2.0))
        y = math.sqrt(max(0.0, (M[1][1] + 1) / 2.0))
        z = math.sqrt(max(0.0, (M[2][2] + 1) / 2.0))
        if x > 1e-6:
            y = math.copysign(y, M[0][1]); z = math.copysign(z, M[0][2])
        elif y > 1e-6:
            z = math.copysign(z, M[1][2])
        return [x * ang, y * ang, z * ang]
    k = ang / (2.0 * math.sin(ang))
    return [(M[2][1] - M[1][2]) * k, (M[0][2] - M[2][0]) * k, (M[1][0] - M[0][1]) * k]


def _err(q, P, R, w):
    """position error (mm) + w * rotation error (rad), rotation from R_target * R_now^T (no false zero at 180 deg)"""
    T = dh_fk(q)
    e = [T[0][3] - P[0], T[1][3] - P[1], T[2][3] - P[2]]
    Rn = [[T[i][j] for j in range(3)] for i in range(3)]
    M = [[sum(R[i][k] * Rn[j][k] for k in range(3)) for j in range(3)] for i in range(3)]   # R_target * R_now^T
    r = _rotvec(M)
    return e + [-w * v for v in r]


def _solve(M, b):
    n = len(b); A = [row[:] + [b[i]] for i, row in enumerate(M)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(A[r][c])); A[c], A[p] = A[p], A[c]
        for r in range(n):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [A[r][k] - f * A[c][k] for k in range(n + 1)]
    return [A[i][n] / A[i][i] for i in range(n)]


def ik_flange(flange_world, base_plane, seed_deg, iters=60, tol=0.05):
    """numeric IK (damped least squares) for a tool0 plane in WORLD coords. Returns (q_deg, pos_err_mm)."""
    pl = rg.Plane(flange_world); pl.Transform(rg.Transform.PlaneToPlane(base_plane, rg.Plane.WorldXY))
    P = [pl.OriginX, pl.OriginY, pl.OriginZ]
    R = [[pl.XAxis.X, pl.YAxis.X, pl.ZAxis.X], [pl.XAxis.Y, pl.YAxis.Y, pl.ZAxis.Y], [pl.XAxis.Z, pl.YAxis.Z, pl.ZAxis.Z]]
    q = [math.radians(v) for v in seed_deg]; w = 300.0
    for _ in range(iters):
        e = _err(q, P, R, w)
        if max(abs(v) for v in e) < tol: break
        J = [[0.0] * 6 for _ in range(6)]
        for k in range(6):
            dq = q[:]; dq[k] += 1e-6; ek = _err(dq, P, R, w)
            for i in range(6): J[i][k] = (ek[i] - e[i]) / 1e-6
        JtJ = [[sum(J[r][i] * J[r][j] for r in range(6)) + (1e-3 if i == j else 0.0) for j in range(6)] for i in range(6)]
        Jte = [sum(J[r][i] * e[r] for r in range(6)) for i in range(6)]
        d = _solve(JtJ, Jte); q = [q[i] - d[i] for i in range(6)]
    e = _err(q, P, R, w)
    qd = [math.degrees(v) for v in q]
    qd = [s + ((v - s + 180.0) % 360.0 - 180.0) for v, s in zip(qd, seed_deg)]   # stay next to the seed (no wrist flips)
    pos = math.sqrt(e[0] ** 2 + e[1] ** 2 + e[2] ** 2)
    rot = math.degrees(math.sqrt(e[3] ** 2 + e[4] ** 2 + e[5] ** 2) / w)
    return qd, pos if rot < 0.5 else pos + 100.0 + rot   # orientation not reached = out of reach


# ---------------------------------------------------------------- simple tamper tool (plate + shaft + disc), TCP = disc bottom
def tamper(tool0_plane, disc_d=40.0, shaft_d=20.0, shaft_len=150.0, plate_d=63.0, plate_t=10.0, disc_t=10.0):
    """returns (list of Breps, tcp_offset_mm). Tool axis = tool0 Z."""
    parts, z = [], 0.0
    for dia, h in ((plate_d, plate_t), (shaft_d, shaft_len), (disc_d, disc_t)):
        pl = rg.Plane(tool0_plane); pl.Origin = tool0_plane.PointAt(0, 0, z)
        parts.append(rg.Cylinder(rg.Circle(pl, dia / 2.0), h).ToBrep(True, True)); z += h
    return parts, z


def tcp_to_flange(tcp_plane, offset):
    f = rg.Plane(tcp_plane); f.Origin = tcp_plane.PointAt(0, 0, -offset); return f


def pose(base_plane, q_deg):
    _, meshes = _model()
    T = link_xforms(base_plane, q_deg)
    out = []
    for ln in MESH_LINKS:
        m, vx = meshes[ln]
        d = m.DuplicateMesh(); d.Transform(T[ln] * vx); out.append(d)
    frames = {k: _plane(v) for k, v in T.items()}
    return out, frames, frames.get("tool0")
