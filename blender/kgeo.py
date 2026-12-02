"""Mesh construction helpers (lofting rings into bpy meshes)."""
import bpy
import bmesh
import numpy as np


def loft_faces(R, n, closed=True, pole_end=False, pole_start=False):
    """Quad faces between R rings of n verts. Returns (faces, corner (ring, col) idx).

    Column index for the wrap-around face uses n (not 0) so per-corner UVs can
    be looked up in a (R, n+1) table without a seam artefact.
    Pole vertices (if any) are appended after the rings: start pole index R*n,
    end pole index R*n + pole_start.
    """
    faces, corners = [], []
    ncol = n if closed else n - 1
    for i in range(R - 1):
        for j in range(ncol):
            j1 = (j + 1) % n
            faces.append((i * n + j, i * n + j1, (i + 1) * n + j1, (i + 1) * n + j))
            corners.append(((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)))
    base = R * n
    if pole_start:
        for j in range(ncol):
            j1 = (j + 1) % n
            faces.append((base, j1, j))
            corners.append(((-1, j), (0, j + 1), (0, j)))
    if pole_end:
        p = base + (1 if pole_start else 0)
        i = R - 1
        for j in range(ncol):
            j1 = (j + 1) % n
            faces.append((i * n + j, i * n + j1, p))
            corners.append(((i, j), (i, j + 1), (-2, j)))
    return faces, corners


def make_mesh(name, verts, faces, corner_uv=None, sharp_pairs=None, smooth=True,
              recalc=True, materials=None, face_mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts, dtype=np.float64).tolist(), [], [tuple(f) for f in faces])
    if corner_uv is not None:
        uvl = me.uv_layers.new(name="UVMap")
        flat = np.asarray(corner_uv, dtype=np.float32).reshape(-1)
        uvl.data.foreach_set("uv", flat)
    if materials:
        for m in materials:
            me.materials.append(m)
        if face_mat is not None:
            me.polygons.foreach_set("material_index", np.asarray(face_mat, dtype=np.int32))
    if smooth:
        me.shade_smooth()
    if sharp_pairs:
        ev = np.zeros(len(me.edges) * 2, dtype=np.int64)
        me.edges.foreach_get("vertices", ev)
        ev = ev.reshape(-1, 2)
        keys = set((min(a, b), max(a, b)) for a, b in sharp_pairs)
        flags = np.array([(min(a, b), max(a, b)) in keys for a, b in ev], dtype=bool)
        attr = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        attr.data.foreach_set("value", flags)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    me.update()
    return me


def corners_to_uv(corners, U, V, pole_uv=None):
    """U: (R,) or (R,n+1); V: (R, n+1). corners from loft_faces."""
    out = []
    U = np.asarray(U)
    for f in corners:
        for (i, j) in f:
            if i < 0:
                out.append(pole_uv(i, j) if pole_uv else (0.0, 0.0))
                continue
            u = U[i, j] if U.ndim == 2 else U[i]
            out.append((u, V[i, j]))
    return out


def link(obj, coll):
    coll.objects.link(obj)
    return obj


def new_object(name, me, coll, location=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = location
    if parent is not None:
        ob.parent = parent
    return ob


def resample_closed(poly, n):
    """Uniform arc-length resample of a closed 2D polygon (m,2) -> (n,2)."""
    P = np.asarray(poly, dtype=np.float64)
    Q = np.vstack([P, P[:1]])
    seg = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], n, endpoint=False)
    x = np.interp(t, s, Q[:, 0])
    y = np.interp(t, s, Q[:, 1])
    return np.stack([x, y], axis=1)


def offset_closed(poly, d, smooth_iter=6):
    """Outward offset of a closed CCW polygon with Laplacian smoothing."""
    P = np.asarray(poly, dtype=np.float64)
    for _ in range(smooth_iter):
        P = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    N = np.stack([T[:, 1], -T[:, 0]], axis=1)
    # make sure normals point outward
    c = P.mean(0)
    if np.mean(np.sum((P - c) * N, axis=1)) < 0:
        N = -N
    return P + N * d


def superellipse(ry, rz, n, p=2.0, cy=0.0, cz=0.0, phase=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + phase
    c, s = np.cos(a), np.sin(a)
    y = ry * np.sign(c) * np.abs(c) ** (2.0 / p)
    z = rz * np.sign(s) * np.abs(s) ** (2.0 / p)
    return np.stack([y + cy, z + cz], axis=1)
