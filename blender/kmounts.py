"""Koshirae components: habaki, seppa, tsuba, fuchi, tsuka (+ito, mekugi),
menuki, kashira, saya (+koiguchi, kojiri, kurikata)."""
import math
import numpy as np
import bpy
import bmesh
import kprofile as KP
import kgeo as G
import ktsuba as TS
from kparts import DETAIL, NAKAGO_PROFILE, _place

ZC = KP.ZC


# ---------------------------------------------------------------------------
# section polygons (y, z) starting at the top, going down the +y side (CW)
# ---------------------------------------------------------------------------
def blade_poly(x, ji=(0.75, 0.5, 0.28, 0.12, 0.03)):
    top, bot, t, etas, etash = (float(a) for a in KP.blade_section(x))
    prof = KP.blade_half_profile(t, etas, etash, list(ji))
    right = [(yh, bot + eta * (top - bot)) for eta, yh, _ in prof[1:]]
    pts = [(0.0, top)] + right + [(-y, z) for y, z in reversed(right)]
    return np.array(pts)


def nakago_poly(x):
    top, bot, t = (float(a) for a in KP.nakago_section(x))
    right = [(f * t, bot + eta * (top - bot)) for eta, f, _ in NAKAGO_PROFILE[1:]]
    return np.array([(0.0, top)] + right + [(-y, z) for y, z in reversed(right)])


def oval(ry, rz, n, p=2.15, cz=ZC):
    """Superellipse starting at the top, going towards +y first (CW like the polys)."""
    a = np.pi / 2 - np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.stack([ry * np.sign(c) * np.abs(c) ** (2 / p), cz + rz * np.sign(s) * np.abs(s) ** (2 / p)], 1)


def ring3(x, poly2d):
    return np.column_stack([np.full(len(poly2d), x), poly2d[:, 0], poly2d[:, 1]])


def sweep_obj(name, coll, rings, pivot, mats, U=None, V=None, closed_profile=False,
              pole_start=None, pole_end=None, face_mat_rings=None, sharp_rings=()):
    """rings: list of (n,3) straight-space arrays. Default UV: u around, v by ring."""
    R = len(rings)
    n = len(rings[0])
    if closed_profile:
        rings = list(rings) + [rings[0]]
        R += 1
    P = np.vstack(rings)
    extra = []
    if pole_start is not None:
        extra.append(pole_start)
    if pole_end is not None:
        extra.append(pole_end)
    if extra:
        P = np.vstack([P, np.array(extra)])
    faces, corners = G.loft_faces(R, n, closed=True, pole_start=pole_start is not None,
                                  pole_end=pole_end is not None)
    if U is None:
        U = np.tile(np.arange(n + 1) / n, (R, 1))
    if V is None:
        V = np.tile(np.arange(R)[:, None] / max(R - 1, 1), (1, n + 1))
    uv = G.corners_to_uv(corners, U, V, lambda i, j: (U[0, j], V[0, j]) if i == -1 else (U[-1, j], V[-1, j]))
    face_mat = None
    if face_mat_rings is not None:
        fm = []
        for f in range(len(faces)):
            ri = corners[f][0][0]
            fm.append(face_mat_rings(ri if ri >= 0 else (0 if ri == -1 else R - 1)))
        face_mat = fm
    sharp = []
    for r in sharp_rings:
        for j in range(n):
            sharp.append((r * n + j, r * n + (j + 1) % n))
    Vb, loc = _place(P, pivot)
    me = G.make_mesh(name, Vb, faces, uv, sharp, materials=mats, face_mat=face_mat, recalc=False)
    if closed_profile:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    else:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    return G.new_object(name, me, coll, loc)


def auto_sharp(me, angle_deg=38):
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()


def ellipsoid(c, r, nu=24, nv=14, rot=None):
    vs, fs = [], []
    for i in range(1, nv):
        th = math.pi * i / nv
        for j in range(nu):
            ph = 2 * math.pi * j / nu
            vs.append((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
    vs.append((0, 0, 1))
    vs.append((0, 0, -1))
    top, bot = len(vs) - 2, len(vs) - 1
    for i in range(nv - 2):
        for j in range(nu):
            a, b = i * nu + j, i * nu + (j + 1) % nu
            fs.append((a, b, b + nu, a + nu))
    for j in range(nu):
        fs.append((top, (j + 1) % nu, j))
        k = (nv - 2) * nu
        fs.append((bot, k + j, k + (j + 1) % nu))
    V = np.array(vs) * np.asarray(r)
    if rot is not None:
        V = V @ np.asarray(rot).T
    return V + np.asarray(c), fs


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def torus(c, axis, R, r, nu=32, nv=12):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.array([1.0, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 0, 1.0])
    e1 = np.cross(axis, a)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    vs, fs = [], []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        d = math.cos(u) * e1 + math.sin(u) * e2
        for j in range(nv):
            v = 2 * math.pi * j / nv
            vs.append(np.asarray(c) + d * (R + r * math.cos(v)) + axis * r * math.sin(v))
    for i in range(nu):
        for j in range(nv):
            a0 = i * nv + j
            fs.append((a0, i * nv + (j + 1) % nv, ((i + 1) % nu) * nv + (j + 1) % nv, ((i + 1) % nu) * nv + j))
    return np.array(vs), fs


def merge_parts(parts):
    V, F, M = [], [], []
    off = 0
    for verts, faces, mi in parts:
        V.append(verts)
        F += [tuple(i + off for i in f) for f in faces]
        M += [mi] * len(faces)
        off += len(verts)
    return np.vstack(V), F, M


# ---------------------------------------------------------------------------
# Habaki
# ---------------------------------------------------------------------------
def build_habaki(coll, mat, detail):
    n = DETAIL[detail]["ring"] + 16
    x0, x1 = KP.X_HABAKI
    xs = np.linspace(x0 + 0.0018, x1 - 0.0018, 10 if detail == "high" else 4)
    h = lambda x: 0.0021 + (0.0015 - 0.0021) * (x - x0) / (x1 - x0)
    def sec(x, off):
        P = G.resample_closed(blade_poly(x), n)
        return ring3(x, G.offset_closed(P, off, smooth_iter=8 if off > 0.0003 else 0))
    rings = [sec(x0, 0.00004), sec(x0, h(x0) * 0.55), sec(x0 + 0.0006, h(x0) * 0.9)]
    rings += [sec(x, h(x)) for x in xs]
    rings += [sec(x1 - 0.0006, h(x1) * 0.9), sec(x1, h(x1) * 0.55), sec(x1, 0.00004)]
    R = len(rings)
    xs_all = np.array([r[0, 0] for r in rings])
    U = np.tile(np.arange(n + 1) / n, (R + 1, 1))
    V = np.tile(np.concatenate([(xs_all - x0) / (x1 - x0), [0.0]])[:, None], (1, n + 1))
    mid = 0.5 * sum(float(a) for a in KP.blade_section(0.0)[:2])
    return sweep_obj("Habaki", coll, rings, (0.0, 0.0, mid), [mat], U, V, closed_profile=True,
                     sharp_rings=())


# ---------------------------------------------------------------------------
# Seppa
# ---------------------------------------------------------------------------
def build_seppa(coll, name, mat, xr, detail):
    n = DETAIL[detail]["ring"] + 16
    x0, x1 = min(xr), max(xr)
    xm = 0.5 * (x0 + x1)
    hole = G.resample_closed(G.offset_closed(nakago_poly(xm), 0.00025, 0), n)
    out = G.resample_closed(oval(0.0134, 0.0182, 256, 2.3), n)
    rnd = (out - [0, ZC]) * 0.985 + [0, ZC]
    rings = [ring3(x0, hole), ring3(x0, rnd), ring3(x0 + 0.00025, out),
             ring3(x1 - 0.00025, out), ring3(x1, rnd), ring3(x1, hole)]
    # planar UV (y, z) so the chased gold reads the same on both faces
    U = np.zeros((len(rings) + 1, n + 1))
    V = np.zeros_like(U)
    for i, r in enumerate(rings + [rings[0]]):
        rr = np.vstack([r, r[:1]])
        U[i] = rr[:, 1] / 0.03 + 0.5
        V[i] = (rr[:, 2] - ZC) / 0.03 + 0.5
    return sweep_obj(name, coll, rings, (xm, 0.0, ZC), [mat], U, V, closed_profile=True)


# ---------------------------------------------------------------------------
# Tsuba: openwork plate (curve fill + bevel) + raised mimi (rim)
# ---------------------------------------------------------------------------
def build_tsuba(coll, mat, detail):
    res = DETAIL[detail]["tsuba_res"]
    x0, x1 = KP.X_TSUBA
    xm = 0.5 * (x0 + x1)
    th = (x1 - x0)
    cu = bpy.data.curves.new("TsubaPlate", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = th * 0.5 - 0.00035
    cu.bevel_depth = 0.00035
    cu.bevel_resolution = 2 if detail == "high" else 0
    polys = [G.resample_closed(TS.outline(512), 240 if detail == "high" else 96)]
    polys += [G.resample_closed(h, max(24, int(len(h) * (1.0 if detail == "high" else 0.4)))) for h in TS.holes()]
    for P in polys:
        sp = cu.splines.new("POLY")
        sp.points.add(len(P) - 1)
        for k, (a, b) in enumerate(P):
            sp.points[k].co = (a, b, 0, 1)
        sp.use_cyclic_u = True
    cob = bpy.data.objects.new("TsubaPlateTmp", cu)
    coll.objects.link(cob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(cob.evaluated_get(dg))
    bpy.data.objects.remove(cob)
    bpy.data.curves.remove(cu)
    # map curve-local (p, q, w) -> sword straight space (x, y, z)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    plate = np.column_stack([xm + co[:, 2], co[:, 0], ZC + co[:, 1]])
    pf = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    # rim: rounded tube swept around the outline
    m = 160 if detail == "high" else 64
    path = G.resample_closed(TS.outline(1024), m)
    T = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nn = np.stack([T[:, 1], -T[:, 0]], 1)
    if np.mean(np.sum(path * Nn, 1)) < 0:
        Nn = -Nn
    k = 16 if detail == "high" else 8
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    rr, rx = TS.RIM_W * 0.5, th * 0.5 + 0.0006
    cr = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.55 * rr
    cx = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.55 * rx
    rings = []
    for i in range(m):
        c = path[i] - Nn[i] * (rr - 0.0004)
        pts = c[None, :] + Nn[i][None, :] * cr[:, None]
        rings.append(np.column_stack([xm + cx, pts[:, 0], ZC + pts[:, 1]]))
    rings.append(rings[0])
    rimV = np.vstack(rings)
    rf, _ = G.loft_faces(m + 1, k, closed=True)
    verts = np.vstack([plate, rimV])
    faces = pf + [tuple(i + len(plate) for i in f) for f in rf]
    Vb, loc = _place(verts, (xm, 0.0, ZC))
    me = bpy.data.meshes.new("Tsuba")
    me.from_pydata(Vb.tolist(), [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            yv, zv = l.vert.co.y, l.vert.co.z + loc[2] - ZC
            l[uvl].uv = (yv / TS.D_TEX + 0.5, zv / TS.D_TEX + 0.5)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    auto_sharp(me, 40)
    return G.new_object("Tsuba", me, coll, loc)


# ---------------------------------------------------------------------------
# Fuchi / Kashira
# ---------------------------------------------------------------------------
FY, FZ = 0.01295, 0.01665


def _cyl_uv(rings, n, close):
    R = len(rings) + (1 if close else 0)
    U = np.tile(np.arange(n + 1) / n, (R, 1))
    xs = [r[0, 0] for r in rings] + ([rings[0][0, 0]] if close else [])
    V = np.tile((np.array(xs) / 0.088)[:, None], (1, n + 1))
    return U, V


def build_fuchi(coll, mat, detail):
    n = DETAIL[detail]["ring"] + 16
    ov = G.resample_closed(oval(FY, FZ, 256, 2.1), n)
    hole = G.resample_closed(G.offset_closed(nakago_poly(-0.009), 0.0003, 0), n)
    x0, x1 = KP.X_FUCHI[1], KP.X_FUCHI[0]   # front (tsuba side), back
    def S(s):
        return (ov - [0, ZC]) * s + [0, ZC]
    rings = [ring3(x0, hole), ring3(x0, S(0.955)), ring3(x0 - 0.00025, S(0.99)), ring3(x0 - 0.0007, S(1.0)),
             ring3(x0 - 0.004, S(1.004)), ring3(x1 + 0.004, S(1.006)),
             ring3(x1 + 0.0006, S(1.0)), ring3(x1 + 0.00015, S(0.985)), ring3(x1, S(0.95)),
             ring3(x1, S(0.93)), ring3(x0 - 0.0016, S(0.93))]
    U, V = _cyl_uv(rings, n, True)
    return sweep_obj("Fuchi", coll, rings, (x0, 0.0, ZC), [mat], U, V, closed_profile=True)


def build_kashira(coll, mat, gold, detail):
    n = DETAIL[detail]["ring"] + 16
    ov = G.resample_closed(oval(FY, FZ, 256, 2.1), n)
    def S(s):
        return (ov - [0, ZC]) * s + [0, ZC]
    x0 = KP.X_KASHIRA[1]
    prof = [(0.0, 0.93), (0.0, 1.0), (-0.0004, 1.012), (-0.006, 1.022), (-0.014, 1.02), (-0.0185, 1.0),
            (-0.0212, 0.95), (-0.0228, 0.84), (-0.0236, 0.66), (-0.0240, 0.42), (-0.02415, 0.2)]
    rings = [ring3(x0 + dx, S(s)) for dx, s in prof]
    U, V = _cyl_uv(rings, n, False)
    pole = np.array([x0 - 0.02418, 0.0, ZC])
    ob = sweep_obj("Kashira", coll, rings, (x0, 0.0, ZC), [mat, gold], U, V, pole_end=pole)
    # shitodome eyelets on both faces
    me = ob.data
    xe = x0 - 0.011
    parts = []
    for sgn in (1, -1):
        c = np.array([xe, sgn * (FY * 1.02 + 0.00025), ZC])
        tv, tf = torus(c, (0, 1, 0), 0.0019, 0.00062, 28 if detail == "high" else 12, 10 if detail == "high" else 6)
        parts.append((tv, tf, 1))
    V2, F2, M2 = merge_parts(parts)
    V2b, _ = _place(V2, (x0, 0.0, ZC))
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    base = len(bm.verts)
    nv = [bm.verts.new(p) for p in V2b]
    for f in F2:
        face = bm.faces.new([nv[i] for i in f])
        face.material_index = 1
        face.smooth = True
        for l in face.loops:
            l[uvl].uv = (l.vert.co.x * 30, l.vert.co.z * 30)
    bm.to_mesh(me)
    bm.free()
    return ob


# ---------------------------------------------------------------------------
# Tsuka core (samegawa) + ito wrapping + mekugi
# ---------------------------------------------------------------------------
P_EXP = 2.15


def surf(x, phi, lift=0.0):
    """Point + outward normal on the handle core at (x, phi). phi=0 omote (+y)."""
    s = KP.tsuka_scale(x)
    ry, rz = KP.TSUKA_RY * s, KP.TSUKA_RZ * s
    c, sn = np.cos(phi), np.sin(phi)
    e = 2 / P_EXP
    y = ry * np.sign(c) * np.abs(c) ** e
    z = rz * np.sign(sn) * np.abs(sn) ** e
    # normal of a superellipse ~ gradient of |y/ry|^p + |z/rz|^p
    gy = np.sign(y) * np.abs(y / ry) ** (P_EXP - 1) / ry
    gz = np.sign(z) * np.abs(z / rz) ** (P_EXP - 1) / rz
    nrm = np.stack([np.zeros_like(gy), gy, gz], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-12
    P = np.stack([np.broadcast_to(x, y.shape), y, ZC + z], -1)
    return P + nrm * np.asarray(lift)[..., None], nrm


def build_tsuka_core(coll, mat, detail):
    d = DETAIL[detail]
    n = d["ring"] + 32
    x0, x1 = KP.X_TSUKA
    xs = np.linspace(x1, x0, d["tsuka_rings"])[::-1]
    phi = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = [surf(np.full(n, x), phi)[0] for x in xs]
    U = np.tile(((xs - x1) / (x0 - x1))[:, None], (1, n + 1))
    V = np.tile(np.arange(n + 1) / n, (len(xs), 1))
    return sweep_obj("Tsuka", coll, rings, (x0, 0.0, ZC), [mat], U, V,
                     pole_start=np.array([x0, 0.0, ZC]), pole_end=np.array([x1, 0.0, ZC]))


def ito_params():
    x0, x1 = KP.X_ITO
    pitch = (x0 - x1) / 9.25
    return x0 + 0.004, pitch


def diamond_centres():
    """x of the open diamonds on the omote face (between front crossings)."""
    xs, P = ito_params()
    return [xs - k * P - 0.75 * P for k in range(0, 10)]


def crossing_x(k):
    xs, P = ito_params()
    return xs - k * (P / 2) - P / 4


MENUKI = {"Menuki_Omote": (diamond_centres()[2], 0.0), "Menuki_Ura": (diamond_centres()[6] - 0.5 * ito_params()[1], np.pi)}
MENUKI_SCALE = 0.74


def build_ito(coll, mat, detail):
    d = DETAIL[detail]
    xs, P = ito_params()
    W = 0.47 * P
    T = 0.00105
    steps = d["ito_steps"]
    na = d["ito_across"]
    halves = int(np.ceil((xs - (KP.X_ITO[1] - 0.004)) / (P / 2)))
    wa = np.linspace(-1, 1, na)
    prof = np.sqrt(np.clip(1 - np.abs(wa) ** 4, 0, 1))
    prof[0] = prof[-1] = 0.0
    all_v, all_f, all_uv = [], [], []
    for which in (0, 1):
        rings, us = [], []
        acc = 0.0
        prev = None
        for hk in range(halves):
            tau = np.linspace(0, 1, steps, endpoint=False) if hk < halves - 1 else np.linspace(0, 1, steps)
            ramp = tau - 0.85 * np.sin(2 * np.pi * tau) / (2 * np.pi)
            x = xs - hk * P / 2 - (P / 2) * ramp
            front = hk % 2 == 0
            phiA = (np.pi / 2 - np.pi * tau) if front else (-np.pi / 2 - np.pi * tau)
            phi = phiA if which == 0 else -phiA
            on_top = ((hk // 1) + which) % 2 == 0
            cross = np.exp(-((tau - 0.5) / 0.11) ** 2)
            lift = 0.00025 + (0.0009 * cross if on_top else -0.00008 * cross)
            lift = lift + (0.00012 if which == 0 else 0.0) * (1 - cross)
            # bulge over the menuki
            for (mx, mphi) in MENUKI.values():
                dphi = np.angle(np.exp(1j * (phi - mphi)))
                lift = lift + 0.0011 * np.exp(-((x - mx) / 0.016) ** 2 - (dphi / 0.6) ** 2)
            C, Nn = surf(x, phi, lift)
            Tg = np.gradient(C, axis=0)
            if prev is not None and len(C) > 1:
                Tg[0] = C[1] - prev
            Tg /= np.linalg.norm(Tg, axis=1, keepdims=True) + 1e-12
            B = np.cross(Nn, Tg)
            B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
            narrow = 1 - 0.22 * cross * (1 if on_top else 0)
            ridge = 0.25 * T * cross * on_top
            hishi = 0.35 * T * np.exp(-((tau - 0.5) / 0.2) ** 2)
            for i in range(len(tau)):
                off = (B[i][None, :] * (W / 2 * narrow[i]) * wa[:, None]
                       + Nn[i][None, :] * (T * prof + ridge[i] * (1 - np.abs(wa)) + hishi[i] * np.abs(wa) ** 3 * prof)[:, None])
                rings.append(C[i][None, :] + off)
                if prev is not None:
                    acc += np.linalg.norm(C[i] - prev)
                prev = C[i]
                us.append(acc / 0.02)
        R = len(rings)
        faces, corners = G.loft_faces(R, na, closed=False)
        # loft winding gives B x T = -N (inward); flip so ribbons face outward
        faces = [f[::-1] for f in faces]
        corners = [c[::-1] for c in corners]
        Ua = np.tile(np.array(us)[:, None], (1, na + 1))
        Va = np.tile(np.concatenate([(wa + 1) / 2, [1.0]])[None, :], (R, 1))
        uv = G.corners_to_uv(corners, Ua, Va)
        off = sum(len(v) for v in all_v)
        all_v.append(np.vstack(rings))
        all_f += [tuple(i + off for i in f) for f in faces]
        all_uv += uv
    verts = np.vstack(all_v)
    pivot = (KP.X_TSUKA[0], 0.0, ZC)
    Vb, loc = _place(verts, pivot)
    me = G.make_mesh("Tsuka_Ito", Vb, all_f, all_uv, None, materials=[mat], recalc=False)
    return G.new_object("Tsuka_Ito", me, coll, loc)


def mekugi_x():
    dc = diamond_centres()
    return min(dc, key=lambda v: abs(v - (-0.072)))


def build_mekugi(coll, mat, detail):
    x = mekugi_x()
    n = 32 if detail == "high" else 12
    ys = np.array([-1.0, -0.98, -0.9, 0.9, 0.98, 1.0]) * (KP.TSUKA_RY * KP.tsuka_scale(x) + 0.0018)
    rs = np.array([0.0, 0.0022, 0.0029, 0.0029, 0.0022, 0.0])
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = []
    for y, r in zip(ys[1:-1], rs[1:-1]):
        rings.append(np.column_stack([x + r * np.cos(a), np.full(n, y), ZC + r * np.sin(a)]))
    U = np.tile(np.arange(n + 1) / n, (len(rings), 1))
    V = np.tile(np.linspace(0, 1, len(rings))[:, None], (1, n + 1))
    return sweep_obj("Mekugi", coll, rings, (x, 0.0, ZC), [mat], U, V,
                     pole_start=np.array([x, ys[0], ZC]), pole_end=np.array([x, ys[-1], ZC]))


def build_menuki(coll, name, gold, shakudo, detail):
    mx, mphi = MENUKI[name]
    hi = detail == "high"
    nu, nv = (24, 14) if hi else (10, 6)
    parts = []
    # local frame: a along -x (head towards the fuchi), b across the face, h up
    parts.append(ellipsoid((0.0095, 0, 0.0021), (0.0046, 0.0029, 0.0024), nu, nv) + (0,))
    for sgn in (1, -1):
        parts.append(ellipsoid((0.0142, sgn * 0.0019, 0.0023), (0.0021, 0.0021, 0.0019), nu, nv) + (1,))
    a = 0.0045
    for k in range(9):
        r = 0.00165 - 0.00008 * k
        parts.append(ellipsoid((a, 0, 0.0016), (0.0016, r, r * 0.95), nu // 2 + 4, nv // 2 + 3) + (0,))
        a -= 0.0027
    for sgn in (1, -1):
        for (ac, bc, ra, rb, ang) in ((0.0098, 0.0080, 0.0029, 0.0076, -0.18), (0.0062, 0.0076, 0.0033, 0.0071, 0.22)):
            Rm = rotz(sgn * ang)
            parts.append(ellipsoid((ac, sgn * bc, 0.0021), (ra, rb, 0.00042), nu, max(nv // 2, 4), Rm) + (0,))
    V, F, M = merge_parts(parts)
    V = V * MENUKI_SCALE
    # wrap onto the handle face
    x = mx - V[:, 0]
    s = KP.tsuka_scale(mx)
    rface = KP.TSUKA_RZ * s
    phi = mphi + (V[:, 1] if mphi == 0 else -V[:, 1]) / rface
    P, Nn = surf(x, phi, 0.0)
    W3 = P + Nn * (V[:, 2:3] - 0.0003)
    pivot = surf(np.array([mx]), np.array([mphi]))[0][0]
    Vb, loc = _place(W3, pivot)
    me = bpy.data.meshes.new(name)
    me.from_pydata(Vb.tolist(), [], F)
    me.polygons.foreach_set("material_index", np.array(M, dtype=np.int32))
    me.materials.append(gold)
    me.materials.append(shakudo)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / 0.03, l.vert.co.z / 0.03 + l.vert.co.y / 0.03)
    bm.to_mesh(me)
    bm.free()
    return G.new_object(name, me, coll, loc)


# ---------------------------------------------------------------------------
# Saya + koiguchi + kojiri + kurikata
# ---------------------------------------------------------------------------
def saya_dims(x):
    xb = np.clip(x, 0.0, KP.L - 0.01)
    w = KP.W0 + (KP.WS - KP.W0) * (xb / KP.XY) + 0.0007 * np.exp(-xb / 0.035)
    w = np.where(xb > KP.XY, KP.WS * (1 - 0.18 * ((xb - KP.XY) / KP.K) ** 2), w)
    cz = -w / 2 + 0.0005
    rz = w / 2 + 0.0053
    ry = 0.0119 + (0.0095 - 0.0119) * (xb / KP.L)
    return ry, rz, cz


def saya_ring(x, n, s=1.0, p=2.35):
    ry, rz, cz = (float(a) for a in saya_dims(x))
    return ring3(x, oval(ry * s + (s - 1) * 0.002, rz * s + (s - 1) * 0.002, n, p, cz))


def build_saya(coll, lac, horn, dark, detail):
    d = DETAIL[detail]
    n = d["ring"] + 32
    xa, xb = 0.0215, KP.L + 0.0075
    xs = np.linspace(xa, xb, d["saya"])
    rings = [saya_ring(x, n) for x in xs]
    U = np.tile((xs / 0.075)[:, None], (1, n + 1))
    V = np.tile(np.arange(n + 1) / n, (len(xs), 1))
    saya = sweep_obj("Saya", coll, rings, (0.0, 0.0, ZC), [lac], U, V)
    # koiguchi: horn mouth with the blade-shaped opening
    slot = G.resample_closed(G.offset_closed(blade_poly(0.004), 0.0007, 4), n)
    kx = [0.0, 0.0225]
    kr = [ring3(0.03, slot), ring3(0.0, slot), saya_ring(0.0, n, 0.93), saya_ring(0.0004, n, 0.99),
          saya_ring(0.0014, n, 1.03), saya_ring(0.0215, n, 1.03), saya_ring(0.0228, n, 1.005),
          saya_ring(0.0235, n, 0.985)]
    U = np.tile(np.arange(n + 1) / n * 2.0, (len(kr), 1))
    V = np.tile(np.array([r[0, 0] for r in kr])[:, None] / 0.05, (1, n + 1))
    pole = np.array([0.03, 0.0, float(np.mean(slot[:, 1]))])
    koi = sweep_obj("Koiguchi", coll, kr, (0.0, 0.0, ZC), [horn, dark], U, V, pole_start=pole,
                    face_mat_rings=lambda r: 1 if r < 1 else 0, sharp_rings=(1,))
    # kojiri
    x0 = KP.L + 0.002
    prof = [(0.0, 0.965), (0.0, 1.012), (0.0008, 1.035), (0.035, 1.035), (0.041, 1.0), (0.0455, 0.9),
            (0.0482, 0.72), (0.0496, 0.45), (0.0501, 0.2)]
    kr = [saya_ring(x0 + dx, n, s) for dx, s in prof]
    U = np.tile(np.arange(n + 1) / n * 2.0, (len(kr), 1))
    V = np.tile(np.array([dx for dx, _ in prof])[:, None] / 0.05, (1, n + 1))
    ry, rz, cz = (float(a) for a in saya_dims(x0))
    koj = sweep_obj("Kojiri", coll, kr, (x0, 0.0, ZC), [horn], U, V,
                    pole_end=np.array([x0 + 0.0502, 0.0, cz]))
    # kurikata: knob with a cord slot, on the omote face
    kxc = 0.118
    ry, rz, cz = (float(a) for a in saya_dims(kxc))
    cu = bpy.data.curves.new("Kurikata", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = 0.0034
    cu.bevel_depth = 0.0012
    cu.bevel_resolution = 3 if detail == "high" else 1
    def stadium(w, h, m=48):
        t = np.linspace(0, 2 * np.pi, m, endpoint=False)
        return np.stack([w / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.45,
                         h / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.45], 1)
    for P in (stadium(0.024, 0.0105), stadium(0.0105, 0.0042)):
        sp = cu.splines.new("POLY")
        sp.points.add(len(P) - 1)
        for k, (a, b) in enumerate(P):
            sp.points[k].co = (a, b, 0, 1)
        sp.use_cyclic_u = True
    cob = bpy.data.objects.new("KuriTmp", cu)
    coll.objects.link(cob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(cob.evaluated_get(dg))
    bpy.data.objects.remove(cob)
    bpy.data.curves.remove(cu)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    # curve (a, b, w) -> x = kxc + a, z = cz - 0.003 + b * 0.55, y = surface + w
    kc = np.column_stack([kxc + co[:, 0], ry + 0.0028 + co[:, 2], cz - 0.0035 + co[:, 1]])
    Vb, loc = _place(kc, (kxc, ry, cz - 0.0035))
    me.vertices.foreach_set("co", Vb.ravel())
    me.materials.append(horn)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x / 0.03, l.vert.co.z / 0.03)
    bm.to_mesh(me)
    bm.free()
    auto_sharp(me, 50)
    kuri = G.new_object("Kurikata", me, coll, loc)
    return saya, koi, koj, kuri
