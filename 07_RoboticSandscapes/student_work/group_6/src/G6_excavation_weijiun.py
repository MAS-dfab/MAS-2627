# region ===== IMPORTS =====
# Excavation shape simulation (weijiun, v1, 2026-12-07): the cavity the tools carve in the sand along a sequence,
# i.e. the shape the concrete will take. Geometry only: a sand voxel is removed when a tool passes through its centre,
# no sand physics (no collapse, no pushed sand).
import math
import time

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial.transform import Slerp

from compas.datastructures import Mesh

# endregion

# region ===== SETTINGS =====
VOXEL = 3.0                         # mm, sand voxel edge
TOOL_VOXEL_RATIO = 0.5              # tool voxels = sand voxel * this, so the inside test is finer than the sand grid
STEP = 0.5                          # voxels, the most a part of the tool in the sand moves between two tested poses
BOX = (0.0, 0.0, -73.0, 600.0, 400.0, 0.0)   # mm, sand inside the box (x0, y0, z0, x1, y1, z1 = sand top), as SandBox in GH
SHOVEL_PARTS = ("flat", "teeth")    # the shovel mesh is turned on the flange, as in the Sim and ShovelPreview
SHOVEL_ROTATION = 180.0             # degrees about flange z

# endregion

# region ===== TOOL =====
class ToolVoxels:
    """A tool mesh as solid voxels in flange coordinates, made once and then looked up for every pose.
        Attributes:
            name: str, the tool part (TCP_NAME)
            size: float, mm, voxel edge
            origin: numpy array (3,), mm, corner of voxel [0, 0, 0] in flange coordinates
            solid: numpy bool array (nx, ny, nz), True = inside the tool
            coarse: numpy array (n, 3), mm, centres of 2x2x2 blocks that hold solid, flange coordinates
    """

    def __init__(self, name, vertices, faces, size=1.5):
        self.name = name
        self.size = size                                      # mm
        vertices = np.asarray(vertices, dtype=float)
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        self.origin = low - size                              # one empty voxel around the tool
        shape = np.ceil((high - low) / size).astype(int) + 2
        self.solid = np.zeros(shape, dtype=bool)
        self.fill(vertices, faces)
        self.coarse = self.coarse_points()

    def __str__(self):
        return f"ToolVoxels ({self.name}, {self.size} mm, {self.solid.shape}, {int(self.solid.sum())} solid)"

    @classmethod
    def from_obj(cls, name, path, size=1.5):
        # reads a tools/*.obj (flange coordinates); the shovel parts are turned like in the Sim
        mesh = Mesh.from_obj(path)
        vertices, faces = mesh.to_vertices_and_faces()
        vertices = np.array(vertices, dtype=float)
        if name in SHOVEL_PARTS and SHOVEL_ROTATION:
            a = math.radians(SHOVEL_ROTATION)
            turn = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            vertices = vertices @ turn.T
        triangles = []
        for face in faces:                                    # quads and n-gons -> triangle fans
            triangles += [[face[0], face[k], face[k + 1]] for k in range(1, len(face) - 1)]
        return cls(name, vertices, triangles, size)

    def fill(self, vertices, triangles):
        # ray along z through every voxel column: inside = between the 1st and 2nd hit, the 3rd and 4th ... (closed mesh)
        nx, ny, nz = self.solid.shape
        cx = self.origin[0] + (np.arange(nx) + 0.5) * self.size + 1e-4   # tiny offset: rays never run exactly through an edge
        cy = self.origin[1] + (np.arange(ny) + 0.5) * self.size + 2e-4
        hit_i, hit_j, hit_z = [], [], []
        for a, b, c in vertices[np.asarray(triangles)]:
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-12:
                continue                                       # vertical triangle, a ray never hits it
            i0, i1 = np.searchsorted(cx, min(a[0], b[0], c[0])), np.searchsorted(cx, max(a[0], b[0], c[0]))
            j0, j1 = np.searchsorted(cy, min(a[1], b[1], c[1])), np.searchsorted(cy, max(a[1], b[1], c[1]))
            if i0 >= i1 or j0 >= j1:
                continue
            x, y = np.meshgrid(cx[i0:i1], cy[j0:j1], indexing="ij")
            w1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / det   # barycentric weights
            w2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / det
            w3 = 1.0 - w1 - w2
            inside = (w1 >= 0) & (w2 >= 0) & (w3 >= 0)
            if not inside.any():
                continue
            ii, jj = np.nonzero(inside)
            hit_i.append(ii + i0)
            hit_j.append(jj + j0)
            hit_z.append((w1 * a[2] + w2 * b[2] + w3 * c[2])[inside])
        if not hit_i:
            return
        hit_i, hit_j, hit_z = np.concatenate(hit_i), np.concatenate(hit_j), np.concatenate(hit_z)
        order = np.lexsort((hit_z, hit_j, hit_i))              # by column, then by height
        hit_i, hit_j, hit_z = hit_i[order], hit_j[order], hit_z[order]
        column = hit_i * ny + hit_j
        starts = np.nonzero(np.r_[True, column[1:] != column[:-1]])[0]
        ends = np.r_[starts[1:], len(column)]
        for s, e in zip(starts, ends):
            zs = (hit_z[s:e] - self.origin[2]) / self.size - 0.5        # heights in voxel units
            for p in range(0, e - s - 1, 2):                           # pairs of hits: in, out
                k0, k1 = int(math.ceil(zs[p])), int(math.floor(zs[p + 1]))
                if k1 >= k0:
                    self.solid[hit_i[s], hit_j[s], max(k0, 0):min(k1, nz - 1) + 1] = True

    def coarse_points(self):
        # centres of 2x2x2 voxel blocks that hold some solid: a light copy of the tool, to find where it is in the sand
        nx, ny, nz = (np.array(self.solid.shape) + 1) // 2 * 2
        padded = np.zeros((nx, ny, nz), dtype=bool)
        padded[:self.solid.shape[0], :self.solid.shape[1], :self.solid.shape[2]] = self.solid
        blocks = padded.reshape(nx // 2, 2, ny // 2, 2, nz // 2, 2).any(axis=(1, 3, 5))
        return self.origin + (np.argwhere(blocks) + 0.5) * 2 * self.size

    def contains(self, x, y, z):
        # True where the points (flange coordinates, numpy arrays of the same shape) are inside the tool
        i = np.floor((x - self.origin[0]) / self.size).astype(int)
        j = np.floor((y - self.origin[1]) / self.size).astype(int)
        k = np.floor((z - self.origin[2]) / self.size).astype(int)
        nx, ny, nz = self.solid.shape
        valid = (i >= 0) & (i < nx) & (j >= 0) & (j < ny) & (k >= 0) & (k < nz)
        result = np.zeros(x.shape, dtype=bool)
        result[valid] = self.solid[i[valid], j[valid], k[valid]]
        return result

# endregion

# region ===== SAND =====
class SandVoxels:
    """The sand in the box as a voxel grid, in the sand-box (wobj) frame.
        Attributes:
            size: float, mm, voxel edge
            origin: numpy array (3,), mm, corner of voxel [0, 0, 0] (box x0, y0; z = sand top - nz * size)
            shape: tuple (nx, ny, nz), number of voxels along x, y, z
            centres: list of 3 numpy arrays, mm, voxel centre coordinates along x, y and z
    """

    def __init__(self, box=BOX, size=VOXEL):
        self.size = size                                      # mm
        self.shape = tuple(int(math.ceil((box[3 + a] - box[a]) / size - 1e-6)) for a in range(3))
        self.origin = np.array([box[0], box[1], box[5] - self.shape[2] * size])   # z from the sand top down, so the surface is exact
        self.centres = [self.origin[a] + (np.arange(self.shape[a]) + 0.5) * size for a in range(3)]

    def __str__(self):
        return f"SandVoxels ({self.size} mm, {self.shape}, {self.count()} voxels)"

    def count(self):
        # number of voxels in the grid
        return self.shape[0] * self.shape[1] * self.shape[2]

    def empty(self):
        # a new grid with nothing removed
        return np.zeros(self.shape, dtype=bool)

    def inside(self, points, margin=0.0):
        # True for the points (n, 3) inside the sand grid, grown by margin mm
        low, high = self.origin - margin, self.origin + np.array(self.shape) * self.size + margin
        return np.all((points > low) & (points < high), axis=1)

    def carve(self, removed, tool, matrix):
        # marks the voxels whose centre is inside the tool placed by matrix (4x4, flange -> box);
        # only the voxels around the part of the tool that is in the sand are tested
        points = tool.coarse @ matrix[:3, :3].T + matrix[:3, 3]
        margin = 2 * tool.size                                # mm, half a coarse block diagonal, rounded up
        points = points[self.inside(points, margin)]
        if not len(points):
            return 0                                           # the tool is outside the sand (e.g. above it)
        ranges = []
        for a in range(3):
            first = int(math.ceil((points[:, a].min() - margin - self.origin[a]) / self.size - 0.5))
            last = int(math.floor((points[:, a].max() + margin - self.origin[a]) / self.size - 0.5))
            first, last = max(first, 0), min(last, self.shape[a] - 1)
            if first > last:
                return 0                                       # the tool is outside the sand (e.g. above it)
            ranges.append((first, last + 1))
        (i0, i1), (j0, j1), (k0, k1) = ranges
        x = self.centres[0][i0:i1, None, None]
        y = self.centres[1][None, j0:j1, None]
        z = self.centres[2][None, None, k0:k1]
        inverse = np.linalg.inv(matrix)                       # box -> flange coordinates
        r, t = inverse[:3, :3], inverse[:3, 3]
        tx = r[0, 0] * x + r[0, 1] * y + r[0, 2] * z + t[0]
        ty = r[1, 0] * x + r[1, 1] * y + r[1, 2] * z + t[1]
        tz = r[2, 0] * x + r[2, 1] * y + r[2, 2] * z + t[2]
        hit = tool.contains(tx, ty, tz)
        removed[i0:i1, j0:j1, k0:k1] |= hit
        return hit.size

# endregion

# region ===== SIMULATION =====
class ExcavationSim:
    """Carves the tools along every operation of a sequence out of the sand voxels.
        Attributes:
            sand: SandVoxels, the grid
            tools: dict, TCP_NAME -> ToolVoxels
            cavities: list of numpy bool arrays, the voxels each operation removes (on its own, order not counted)
            removed: numpy bool array, all removed voxels
            poses: int, tool poses tested (frames + in-between poses)
            tested: int, voxel tests done
    """

    def __init__(self, sand, tools):
        self.sand = sand
        self.tools = tools              # TCP_NAME -> ToolVoxels
        self.cavities = []
        self.removed = sand.empty()
        self.poses = 0
        self.tested = 0

    def __str__(self):
        return f"ExcavationSim ({len(self.cavities)} operations, {self.poses} poses, {self.volume():.1f} cm3 removed)"

    def run(self, operations):
        # every operation: place its tool on every frame and between frames, carve
        for operation in operations:
            cavity = self.sand.empty()
            tool = self.tools.get(operation.TCP_NAME)
            if tool is not None:
                for matrix in self.operation_poses(operation, tool):
                    self.tested += self.sand.carve(cavity, tool, matrix)
                    self.poses += 1
            self.cavities.append(cavity)
            self.removed |= cavity

    def operation_poses(self, operation, tool):
        # flange matrices of the operation: its frames plus in-between poses, so no part of the tool that is in the sand
        # moves more than one voxel between two poses (moves in the air get no in-between poses)
        frames = operation.get_frames()
        tcps = [frame_matrix(frame) for frame in frames]       # 4x4 TCP frames in the box
        # flange = frame * TCP^-1, as the shared operation.flange_transformation; TCP^-1 taken from it once
        tcp_inverse = np.linalg.inv(tcps[0]) @ np.array(operation.flange_transformation(frames[0]).matrix, dtype=float)
        matrices = [tcps[0] @ tcp_inverse]
        p0 = tool.coarse @ matrices[0][:3, :3].T + matrices[0][:3, 3]
        for a, b in zip(tcps[:-1], tcps[1:]):
            end = b @ tcp_inverse
            p1 = tool.coarse @ end[:3, :3].T + end[:3, 3]
            in_sand = self.sand.inside(p0, self.sand.size) | self.sand.inside(p1, self.sand.size)
            if in_sand.any():
                move = np.linalg.norm(p1[in_sand] - p0[in_sand], axis=1).max()     # mm
                steps = int(math.ceil(move / (STEP * self.sand.size)))
                if steps > 1:
                    matrices += [tcp @ tcp_inverse for tcp in between(a, b, steps)]
            matrices.append(end)
            p0 = p1
        return matrices

    def volume(self, removed=None):
        # cm3 of removed sand (all, or one cavity)
        removed = self.removed if removed is None else removed
        return int(removed.sum()) * self.sand.size ** 3 / 1000.0


def between(a, b, steps):
    # in-between 4x4 TCP frames of a linear move a -> b (UR movel: straight line, orientation turned evenly)
    t = np.arange(1, steps) / steps
    turn = Slerp([0.0, 1.0], Rotation.from_matrix([a[:3, :3], b[:3, :3]]))
    frames = np.repeat(np.eye(4)[None], len(t), axis=0)
    frames[:, :3, :3] = turn(t).as_matrix()
    frames[:, :3, 3] = a[:3, 3] + (b[:3, 3] - a[:3, 3]) * t[:, None]
    return frames


def frame_matrix(frame):
    # 4x4 matrix of a frame: columns = x, y, z axis and origin
    matrix = np.eye(4)
    matrix[:3, :3] = np.array([list(frame.xaxis), list(frame.yaxis), list(frame.zaxis)], dtype=float).T
    matrix[:3, 3] = list(frame.point)
    return matrix

# endregion

# region ===== MESH =====
def voxel_faces(removed, origin, size):
    # outside faces of the removed voxels: (vertices (n, 3) mm, quads (m, 4)), normals point out of the cavity (into the sand)
    shape = np.array(removed.shape)
    quads = []
    for axis, u, v in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):     # u x v = axis
        for side in (1, -1):
            neighbour = np.zeros_like(removed)                 # is the next voxel on this side removed too?
            if side == 1:
                index = [slice(None)] * 3
                index[axis] = slice(0, -1)
                source = [slice(None)] * 3
                source[axis] = slice(1, None)
            else:
                index = [slice(None)] * 3
                index[axis] = slice(1, None)
                source = [slice(None)] * 3
                source[axis] = slice(0, -1)
            neighbour[tuple(index)] = removed[tuple(source)]
            cells = np.argwhere(removed & ~neighbour)
            if not len(cells):
                continue
            c0 = cells.copy()
            c0[:, axis] += 1 if side == 1 else 0
            eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
            corners = [c0, c0 + eu, c0 + eu + ev, c0 + ev]
            if side == -1:
                corners = [c0, c0 + ev, c0 + eu + ev, c0 + eu]
            quads.append(np.stack(corners, axis=1))            # (m, 4, 3) corner indices
    if not quads:
        return np.zeros((0, 3)), np.zeros((0, 4), dtype=int)
    quads = np.concatenate(quads)
    ny, nz = shape[1] + 1, shape[2] + 1
    keys = (quads[:, :, 0] * ny + quads[:, :, 1]) * nz + quads[:, :, 2]
    unique, faces = np.unique(keys.ravel(), return_inverse=True)       # weld shared corners
    corner_index = np.stack([unique // (ny * nz), (unique // nz) % ny, unique % nz], axis=1)
    vertices = origin + corner_index * size
    return vertices, faces.reshape(-1, 4)

# endregion

# region ===== RUN =====
def simulate(operations, tool_voxels, box=BOX, size=VOXEL):
    # whole run: sand grid, carve, timing. tool_voxels = {TCP_NAME: ToolVoxels}. Returns (sim, seconds)
    start = time.time()
    sim = ExcavationSim(SandVoxels(box, size), tool_voxels)
    sim.run(operations)
    return sim, time.time() - start

# endregion
