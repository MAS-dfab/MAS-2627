"""
MESH TOOLS (inside Rhino). Meshes from numpy arrays, filled in one block: much faster than point by point.
"""

import ctypes
import numpy as np
import System
import Rhino.Geometry as rg
from System.Runtime.InteropServices import GCHandle, GCHandleType


def net_array(values, kind):
    """A .NET array of points or mesh faces, filled in one block."""
    out = System.Array.CreateInstance(kind, len(values))
    pin = GCHandle.Alloc(out, GCHandleType.Pinned)
    ctypes.memmove(pin.AddrOfPinnedObject().ToInt64(), values.ctypes.data, values.nbytes)
    pin.Free()
    return out


def to_mesh(P, F):
    m = rg.Mesh()
    m.Vertices.AddVertices(net_array(np.ascontiguousarray(P, dtype=np.float64), rg.Point3d))
    m.Faces.AddFaces(net_array(np.ascontiguousarray(F, dtype=np.int32), rg.MeshFace))
    m.Normals.ComputeNormals()
    return m
